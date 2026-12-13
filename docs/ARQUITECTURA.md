# Arquitectura

Este documento describe la arquitectura objetivo del refactor: un **RAG agéntico** sobre la normativa de la Universidad Nacional de Colombia. Un agente recibe la pregunta del usuario, decide cómo buscar (reformulando la consulta y combinando herramientas) y responde citando el texto literal de la norma.

Hay dos mitades que se tocan solo a través de las bases de datos:

1. **El pipeline de procesamiento** (offline): convierte las normas en estructuras listas para buscar.
2. **El agente y sus herramientas** (en línea): consulta esas estructuras para responder.

```mermaid
flowchart LR
    subgraph Pipeline["Pipeline de procesamiento (offline)"]
        A[Descarga] --> B[Conversión a Markdown]
        B --> C[Árbol de la norma]
        C --> D[Resúmenes jerárquicos]
        C --> E[Chunks + embeddings]
        C --> F[Grafo normativo]
    end

    subgraph Datos["Almacenamiento"]
        M[(MinIO<br/>documentos)]
        P[(Postgres + pgvector<br/>árbol, chunks, vectores)]
        N[(Neo4j<br/>grafo)]
    end

    subgraph Consulta["Consulta (en línea)"]
        U[Usuario] --> AG[Agente]
        AG --> T1[explorar_arbol]
        AG --> T2[buscar_semantico]
        AG --> T3[buscar_palabras]
        AG --> T4[consultar_grafo]
        AG --> T5[leer_articulos]
        AG --> V[verificar_cita]
        V --> R[Respuesta con cita]
    end

    A --> M
    B --> M
    C --> P
    D --> P
    E --> P
    F --> N
    T1 --> P
    T2 --> P
    T3 --> P
    T4 --> N
    T5 --> P
```

## 1. Por qué una normativa pide más que un RAG ingenuo

Un RAG ingenuo (partir en chunks, buscar los k más parecidos y pasárselos al modelo) falla en preguntas que son comunes en normativa:

| Tipo de pregunta | Ejemplo | Qué falla en el RAG ingenuo | Qué lo resuelve |
|---|---|---|---|
| Coloquial | «Ya me llegó el correo de que pasé a la Nacho, ¿ya soy estudiante?» | Las palabras del usuario no son las de la norma | Reformular la consulta antes de buscar |
| Por tema amplio | «¿Qué dice el estatuto sobre cancelaciones?» | La respuesta está repartida en varios artículos | Navegar el árbol: la sección completa |
| Por vigencia | «¿Sigue vigente el artículo 42?» | El chunk no sabe que otra norma lo modificó | Grafo de modificaciones y derogatorias |
| Por referencia | «¿Cuál es el mínimo de créditos del que habla el art. 15?» | El art. 15 remite a los arts. 9 y 10 | Grafo de remisiones entre artículos |
| Con término exacto | «¿Qué es el P.A.P.A.?» | Los embeddings diluyen siglas y números | Búsqueda por palabras (BM25) |

Ninguna herramienta resuelve todas. Por eso el diseño le da varias al agente y lo deja elegir.

## 2. El modelo de datos: la norma como árbol

Todo parte de reconocer que una norma tiene estructura:

```
Norma (Acuerdo 008 de 2008 del CSU)
└── Capítulo I: Del proceso de formación
    ├── Sección: De la calidad de estudiante
    │   └── Artículo 1
    │       └── Parágrafo
    ├── Sección: De la inscripción
    │   ├── Artículo 8
    │   ├── Artículo 9
    │   └── Artículo 10
    │       └── Parágrafo
    └── ...
```

Cada elemento de ese árbol es un **nodo**. El artículo (o el parágrafo) es la **unidad de cita**: lo que se muestra, se cita y se verifica. Los niveles de arriba (norma, capítulo, sección) son la **unidad de navegación**: llevan un resumen generado que el agente lee para decidir dónde bajar.

### Tablas principales (Postgres)

```
documentos            una fila por norma
  id                  'acuerdo-008-2008-csu'
  tipo, numero, anio  'acuerdo', 8, 2008
  organo              'Consejo Superior Universitario'
  titulo, tema
  enlace_fuente       URL del Régimen Legal
  objeto_original     ruta en MinIO del archivo descargado (PDF/HTML)
  objeto_markdown     ruta en MinIO del Markdown convertido
  hash_contenido      para detectar cambios y reprocesar
  vigencia            'vigente' | 'parcial' | 'derogada' | 'sin clasificar'

nodos                 el árbol: una fila por norma, capítulo, sección, artículo, parágrafo
  id                  'acuerdo-008-2008-csu#art-15-par-1'
  documento_id        → documentos
  padre_id            → nodos (auto-referencia: con esto basta para todo el árbol)
  tipo                'norma' | 'titulo' | 'capitulo' | 'seccion' | 'articulo' | 'paragrafo' | 'numeral'
  rotulo              'Artículo 15', 'Capítulo I: Del proceso de formación'
  texto               texto LITERAL de la norma (vacío en nodos que solo agrupan)
  orden               posición entre hermanos
  ruta                'Acuerdo 008 de 2008 > Capítulo I > De las cancelaciones > Artículo 15'
  resumen             resumen generado (en nodos que agrupan)

chunks_embeddings     un vector por artículo o parágrafo
  nodo_id             → nodos
  texto_indexado      ruta + texto: lo que se embebe y se indexa
  embedding           vector(d)
  modelo              nombre del modelo de embeddings

estado_procesamiento  una fila por nodo, una columna por etapa
  nodo_id
  resumen_estado      'pendiente' | 'listo' | 'error'
  embedding_estado
  grafo_estado
```

Tres reglas que hacen el pipeline seguro de repetir:

- **IDs deterministas.** El ID sale de la norma y la posición (`acuerdo-008-2008-csu#art-15`), no de un contador. Reprocesar produce los mismos IDs.
- **Estado por etapa.** Cada etapa toma solo lo que está `pendiente` en su columna. Si se cae a la mitad, se vuelve a correr y sigue donde iba.
- **Invalidación en cascada.** Si cambia el `hash_contenido` de una norma, sus nodos vuelven a `pendiente` en todas las etapas de abajo.

## 3. El pipeline de procesamiento

Cada etapa es un comando independiente y repetible. Se pueden correr todas con `python -m rag_legal.pipeline`.

| # | Etapa | Lee | Escribe | Cómo |
|---|---|---|---|---|
| 1 | **Descarga** | Régimen Legal de la UNAL | MinIO `normas-originales/`, `documentos` | Guarda el original tal cual (PDF o HTML) con su ficha |
| 2 | **Conversión** | MinIO `normas-originales/` | MinIO `normas-markdown/` | HTML → limpieza; PDF → extractor de PDF a Markdown. Un humano revisa el resultado |
| 3 | **Árbol** | MinIO `normas-markdown/` | `nodos` | Parser por reglas: «CAPÍTULO», títulos en mayúsculas, «ARTÍCULO N.», «PARÁGRAFO». Sin LLM: es determinista y se prueba con tests |
| 4 | **Resúmenes jerárquicos** | `nodos` | `nodos.resumen` | De abajo hacia arriba: los artículos de una sección → resumen de la sección; las secciones → resumen del capítulo; los capítulos → resumen de la norma. LLM con temperatura baja |
| 5 | **Chunks y embeddings** | `nodos` (artículos y parágrafos) | `chunks_embeddings` | `texto_indexado = ruta + texto`. Se embebe el texto **literal** con su contexto, no un resumen: la cita tiene que salir de aquí |
| 6 | **Grafo normativo** | `nodos`, `documentos` | Neo4j | Ver sección 4 |

### Decisiones de esta etapa

- **El artículo es el chunk.** No hay ventanas de tamaño fijo ni solapamiento: los artículos ya son unidades con sentido. Un artículo muy largo se parte por parágrafos o numerales, nunca a la mitad de una frase.
- **Se embebe el texto literal, no un resumen.** Resumir sirve para navegar (etapa 4), pero el agente tiene que citar palabra por palabra, así que lo que se recupera es el artículo.
- **El contexto va antepuesto solo en el índice.** `texto_indexado` lleva la ruta (norma > capítulo > sección); `nodos.texto` queda literal para citar y verificar.
- **Dimensión del embedding ≤ 2000**, o guardada como `halfvec`. Los índices HNSW de pgvector no aceptan vectores más grandes, y sin índice cada búsqueda recorre la tabla completa.

## 4. El grafo (Neo4j)

El grafo se construye en dos capas, de la más confiable a la más experimental:

**Capa 1: grafo normativo (determinista).** Se arma con reglas a partir del árbol y de las notas que ya traen los textos («Modificado por el Art. 1, Acuerdo CSU 040 de 2012», «Reglamentado por la Resolución…», «Ver Artículos 9 y 10»):

```
(:Norma)-[:CONTIENE]->(:Capitulo)-[:CONTIENE]->(:Seccion)-[:CONTIENE]->(:Articulo)
(:Norma|Articulo)-[:MODIFICA]->(:Norma|Articulo)
(:Norma|Articulo)-[:DEROGA]->(:Norma|Articulo)
(:Norma)-[:REGLAMENTA]->(:Norma|Articulo)
(:Articulo)-[:REMITE_A]->(:Articulo)
```

Esta capa es la que responde «¿está vigente?», «¿qué lo modificó?» y «¿a qué otros artículos remite?». Un LLM solo interviene para las relaciones que las reglas no logran leer, y lo que extraiga queda marcado con su origen.

**Capa 2: grafo de conocimiento (experimental).** Entidades y conceptos (estudiante de posgrado, cupo de créditos, Consejo de Facultad…) extraídos con un LLM, por ejemplo con LightRAG sobre Neo4j. Sirve para preguntas que entrelazan ideas de varias normas. Entra solo si la medición muestra que suma frente a la capa 1.

## 5. El agente y sus herramientas

Cada herramienta recibe una consulta o un ID y devuelve nodos con su `id`, `ruta` y `texto`. Así el agente siempre puede citar lo que encontró.

| Herramienta | Entrada | Devuelve | Cuándo la usa el agente |
|---|---|---|---|
| `explorar_arbol` | `nodo_id?` | Los hijos del nodo con su resumen. Sin argumento: las normas disponibles | Para orientarse, y en preguntas por tema amplio («¿qué dice sobre cancelaciones?») |
| `buscar_semantico` | `consulta`, `k`, filtros (norma, vigencia) | Los k artículos más cercanos por embeddings | Preguntas en lenguaje natural, por significado |
| `buscar_palabras` | `consulta`, `k`, filtros | Los k artículos con mejor BM25 | Siglas, números, términos exactos («P.A.P.A.», «artículo 42») |
| `consultar_grafo` | `nodo_id` o norma | Modificaciones, derogatorias, reglamentaciones y remisiones | Vigencia, historial y artículos relacionados |
| `leer_articulos` | lista de `nodo_id` | El texto literal completo | Antes de responder: para leer y citar el texto exacto |

El recorrido típico va de lo general a lo particular: orientarse (árbol), encontrar candidatos (búsquedas), revisar relaciones (grafo) y leer el texto exacto antes de responder.

### Lo que hace el agente

1. **Decide si necesita buscar.** Un saludo o una aclaración sobre la conversación no requiere herramientas.
2. **Reformula.** Convierte «¿me pueden echar si me va mal?» en consultas con el vocabulario de la norma: «pérdida de la calidad de estudiante», «Promedio Aritmético Ponderado Acumulado».
3. **Hace varias consultas si hace falta**, con varias herramientas, y junta los resultados.
4. **Responde citando.** Cada afirmación lleva `id` del artículo y una `cita_literal` copiada del texto.
5. **Verifica.** `verificar_cita` comprueba por código que cada cita literal existe en el artículo citado. Si no existe, la respuesta no sale y se dice «no encontré sustento».

La verificación de cita es un paso del sistema, no una herramienta que el agente decida usar: se aplica siempre a la salida.

### Cómo se expone

- **Servidor MCP** (HTTP con streaming): las herramientas de la tabla quedan disponibles para cualquier cliente MCP, como asistentes de chat o editores con agentes. El acceso se restringe con OAuth a cuentas `@unal.edu.co`.
- **API de chat**: el agente propio, para la interfaz web del proyecto.

## 6. Evaluación

Ningún cambio se adopta sin número. El examen (`datos/preguntas.jsonl`) tiene preguntas con el artículo correcto y preguntas sin sustento en la normativa.

| Qué se mide | Métrica | Contra qué |
|---|---|---|
| Cada herramienta de búsqueda | recall@5, MRR | El buscador ingenuo de referencia |
| El agente completo | % de respuestas con el artículo correcto citado | El RAG ingenuo de punta a punta |
| Las citas | % de citas que pasan la verificación | — |
| La abstención | % de preguntas sin sustento donde se abstiene | — |
| El costo | tokens y llamadas por pregunta | — |

Cada llamada a un LLM o a un modelo de embeddings registra tokens y costo en una tabla de uso. Así el costo por pregunta se mide igual que la calidad.

## 7. Infraestructura

| Servicio | Para qué | Contenedor |
|---|---|---|
| Postgres 17 + pgvector | Documentos, árbol, chunks, embeddings, estado del pipeline, uso | `rag-legal-unal-postgres` |
| Neo4j 5 + APOC | Grafo normativo y grafo de conocimiento | `rag-legal-unal-neo4j` |
| MinIO | Archivos originales y Markdown convertido (API compatible con S3) | `rag-legal-unal-minio` |

Cada servicio tiene su `docker-compose.yaml` y un `.env` con credenciales y puertos, que nunca se sube a git.

## 8. Estructura del código propuesta

```
src/rag_legal/
├── config.py               variables de entorno
├── almacenamiento/         clientes de Postgres (modelos + migraciones), Neo4j y MinIO
├── pipeline/
│   ├── descargar.py        etapa 1
│   ├── convertir.py        etapa 2
│   ├── arbol.py            etapa 3
│   ├── resumir.py          etapa 4
│   ├── indexar.py          etapa 5
│   └── grafo.py            etapa 6
├── herramientas/           una por herramienta del agente
├── agente/                 bucle del agente, prompts y verificar_cita
├── mcp/                    servidor MCP
└── api/                    API de chat
evaluacion/                 examen y scripts de medición
tests/
```

## 9. Decisiones abiertas

| Decisión | Opciones | Criterio |
|---|---|---|
| Vectores | pgvector (todo en Postgres) o Qdrant | Empezar con pgvector: una base menos. Pasar a Qdrant solo si el volumen o los filtros lo piden |
| BM25 | **Decidido:** BM25 en memoria con una librería de Python, sobre los chunks leídos de Postgres. Descartados por ahora Elasticsearch (un servicio más que sincronizar) y `tsvector` (no es BM25 de verdad) | Si el examen muestra que no alcanza, probar `pg_search` (BM25 dentro de Postgres) |
| Modelo de embeddings | Multilingüe, con dimensión ≤ 2000 | recall@5 en el examen y costo |
| LLM del agente | Cualquier proveedor con llamadas a herramientas | Calidad en el examen, costo y latencia |
| Marco del agente | Bucle propio o un framework de agentes | Empezar con bucle propio; cambiar si la complejidad lo justifica |
| Grafo de conocimiento (capa 2) | LightRAG u otra extracción con LLM | Solo si mejora el examen frente a la capa 1 |
