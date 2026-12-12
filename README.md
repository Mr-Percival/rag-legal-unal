# RAG Legal UNAL: refactor agéntico

Proyecto del **Semillero AtarraIA (Redes Neuronales)** de la Universidad Nacional de Colombia, sede Medellín.

Un sistema al que le preguntas por la normativa de la UNAL (acuerdos, resoluciones, estatutos y reglamentos) y te responde **citando el texto exacto de la norma**, no inventándose la respuesta.

> Esta rama (`refactor/graph-pageindex-naive-rag`) es una propuesta de rediseño. Cambia un pipeline fijo de «buscar y responder» por un **agente** que elige cómo buscar entre varias herramientas. El detalle técnico está en [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md).

## La idea en una frase

En lugar de buscar siempre de la misma forma, un agente lee la pregunta, la reformula con el vocabulario de la norma, elige la herramienta de búsqueda que mejor sirve (por significado, por palabras clave, por la estructura del documento o por las relaciones entre normas), puede hacer varias consultas y responde citando un artículo cuya cita se verifica por código.

## Por qué cambiar el enfoque

Un RAG ingenuo parte las normas en pedazos, busca los 5 más parecidos a la pregunta y se los pasa a un modelo de lenguaje. Funciona como punto de partida, pero la normativa tiene características que lo hacen quedarse corto:

- **La gente no pregunta como está escrita la norma.** «Ya me llegó el correo de que pasé, ¿ya soy estudiante?» no comparte palabras con «la calidad de estudiante se adquiere mediante la matrícula inicial». Hay que **reformular** antes de buscar.
- **Las normas tienen estructura.** Norma > capítulo > sección > artículo > parágrafo. Una pregunta como «¿qué dice el estatuto sobre cancelaciones?» se responde con una sección completa, no con un pedazo suelto. Hay que poder **navegar el árbol** del documento.
- **Las normas se modifican, se derogan y se citan entre sí.** Un artículo puede estar modificado por un acuerdo posterior, o remitir a otros artículos («los Artículos 9 y 10 de este estatuto»). Eso es un **grafo**, y un buscador de pedazos no lo ve.
- **Algunas preguntas dependen de un término exacto.** Siglas como «P.A.P.A.» o números de artículo se encuentran mejor **por palabras clave** que por significado.

Ninguna técnica de búsqueda gana en todos los casos. La propuesta es darle varias a un agente y dejar que elija.

## Cómo funciona

### 1. Procesamiento de las normas (una vez por norma)

```
Norma original (PDF/HTML)
   │  se guarda tal cual                                 → MinIO
   ▼
Markdown limpio                                          → MinIO
   │
   ▼
Árbol de la norma: capítulos, secciones, artículos       → Postgres
   │
   ├──► Resúmenes de cada sección, capítulo y norma      → Postgres
   ├──► Embeddings de cada artículo con su contexto      → Postgres (pgvector)
   └──► Grafo: contiene, modifica, deroga, remite a      → Neo4j
```

- **El artículo es la unidad.** Se busca, se cita y se verifica por artículo (o parágrafo). Las normas no se cortan en ventanas de tamaño fijo.
- **Los resúmenes sirven para navegar, no para citar.** Cada sección y capítulo lleva un resumen que el agente lee para decidir por dónde bajar. Lo que se cita siempre es el texto literal del artículo.
- **Cada etapa se puede repetir.** Los identificadores son fijos (`acuerdo-008-2008-csu#art-15`) y cada etapa guarda su estado. Si algo falla, se vuelve a correr y sigue donde iba. Si una norma cambia, se reprocesa solo lo que depende de ella.

### 2. Respuesta a una pregunta

El agente tiene estas herramientas:

| Herramienta | Qué hace | Ejemplo de uso |
|---|---|---|
| `explorar_arbol` | Muestra las partes de una norma con su resumen | «¿Qué dice el estatuto sobre cancelaciones?» |
| `buscar_semantico` | Busca artículos por significado (embeddings) | «¿Me pueden sacar de la universidad si me va mal?» |
| `buscar_palabras` | Busca artículos por palabras clave (BM25) | «¿Cómo se calcula el P.A.P.A.?» |
| `consultar_grafo` | Muestra qué modifica, deroga o reglamenta un artículo, y a qué remite | «¿Sigue vigente el artículo 42?» |
| `leer_articulos` | Trae el texto literal de los artículos | Antes de responder, para citar |

Con ellas, el agente:

1. Decide si necesita buscar o si puede responder con la conversación.
2. Reformula la pregunta en una o varias consultas con el lenguaje de la norma.
3. Elige herramientas, consulta y junta lo que encuentra.
4. Responde citando el artículo y una frase copiada literalmente.
5. Antes de mostrar la respuesta, el sistema **comprueba por código** que la frase citada existe en ese artículo. Si no existe, responde «no encontré sustento».

Las herramientas también se exponen como un **servidor MCP**, para que cualquier asistente compatible pueda consultarlas. El acceso queda restringido a cuentas `@unal.edu.co`.

### 3. Medición

Cada herramienta y el agente completo se miden contra un examen de preguntas con su artículo correcto ([`datos/preguntas.jsonl`](datos/preguntas.jsonl)). Se mide qué tan seguido el artículo correcto aparece entre los primeros 5 resultados, si la cita pasa la verificación, si el sistema se abstiene cuando la norma no responde la pregunta, y cuánto cuesta cada respuesta. El RAG ingenuo es la línea base: una herramienta o un cambio se adopta solo si mejora el número.

## Infraestructura

| Servicio | Para qué |
|---|---|
| **Postgres 17 + pgvector** | Fichas de las normas, árbol de artículos, embeddings, estado del pipeline y registro de uso |
| **Neo4j 5** | Grafo de relaciones entre normas y artículos |
| **MinIO** | Documentos originales y su versión en Markdown |

Cada servicio corre con Docker Compose y lee sus credenciales de un `.env` propio:

```bash
docker compose up -d     # dentro de la carpeta de cada servicio
```

## Estado

| Pieza | Estado |
|---|---|
| Corpus inicial: Estatuto Estudiantil (Acuerdo 008 de 2008) en Markdown | Listo ([`datos/normas/`](datos/normas/)) |
| Examen de preguntas | Listo ([`datos/preguntas.jsonl`](datos/preguntas.jsonl)) |
| Bases de datos (Postgres, Neo4j, MinIO) | Listas para levantar con Docker Compose |
| Árbol de la norma (parser) | Por hacer |
| Embeddings y búsqueda semántica | Por hacer |
| Búsqueda por palabras (BM25) | Por hacer |
| Resúmenes jerárquicos | Por hacer |
| Grafo normativo | Por hacer |
| Agente, verificación de cita y servidor MCP | Por hacer |
| Evaluación comparada contra el RAG ingenuo | Por hacer |

## Mapa del repositorio

| Ruta | Qué hay |
|---|---|
| [`docs/ARQUITECTURA.md`](docs/ARQUITECTURA.md) | El diseño completo: modelo de datos, pipeline, herramientas, evaluación y decisiones abiertas |
| [`docs/DATOS.md`](docs/DATOS.md) | El corpus: cómo obtenerlo del Drive, cómo está organizado y su estructura (árbol por documento, grafo entre documentos) |
| [`datos/normas/`](datos/normas/) | El corpus: una norma por archivo Markdown, con su ficha arriba |
| [`datos/preguntas.jsonl`](datos/preguntas.jsonl) | El examen |
| [`docs/`](docs/) | Documentación técnica del proyecto |

## Licencia

[MIT](LICENSE).
