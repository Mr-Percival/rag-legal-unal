# Datos: el corpus del Régimen Legal UNAL

Este documento describe el corpus con el que trabaja el proyecto: de dónde sale, cómo se obtiene y prepara en local, y cómo está organizado por dentro. Complementa [`ARQUITECTURA.md`](ARQUITECTURA.md), que explica qué hace el pipeline con estos datos.

## 1. Origen

Todo el corpus viene del **Régimen Legal de la Universidad Nacional** (`legal.unal.edu.co/rlunal`). Cada documento tiene una página `doc.jsp?d_i=<id>`, y ese `d_i` es el identificador que se usa en todo el proyecto.

Ramon Colmenares capturó el catálogo completo el **8 de diciembre de 2026** y lo publicó como el dataset *«RAG Legal UNAL - Dataset 2026-12-08»* en la carpeta compartida de Drive del equipo. El dataset tiene:

- **32.693 documentos** con su HTML verificado.
- **15.068 resoluciones** identificadas, de las cuales 14.907 están catalogadas.

El sitio pide resolver un captcha antes de mostrar documentos. Al resolverlo, el servidor deja una cookie de sesión. Para una nueva captura, un script puede reutilizar esa cookie y descargar sin volver a resolver el captcha. Si se hace, conviene ir despacio y con pausas entre peticiones, para no saturar un servidor de la universidad. Con el dataset actual esto no hace falta.

> La captura es una foto del 8 de diciembre de 2026. Las normas cambian, así que cada documento guarda la fecha en que se consultó (`fuente.consultada_en` en su `metadata.json`).

## 2. Cómo obtenerlo en local

Los datos **no se versionan en git**: `datos/ramon/` está en `.gitignore`.

### 2.1 Descargar de Drive

Drive parte una carpeta grande en varios zips, cada uno con una mezcla de archivos. El archivo más grande (la parte 01, de 4,5 GB) no cabe en un zip y se descarga suelto, con un sufijo en el nombre (`documentos-parte-01-de-09-001.tar.gz`). Los catálogos `documentos.csv` y `documentos.jsonl` vienen dentro de alguno de los zips.

El contenido completo de la carpeta es:

| Archivo | Qué es |
|---|---|
| `documentos-parte-01-de-09.tar.gz` … `09-de-09` | Los documentos, repartidos en 9 partes |
| `catalogo-y-auditoria.tar.gz` | El catálogo crudo y los registros de auditoría de la captura |
| `documentos-parte-XX-de-09.tar.gz.json` | El manifiesto de cada parte |
| `SHA256SUMS.txt` | Las huellas SHA-256 de los 10 comprimidos |
| `extraer-dataset.command` | Script de bash que verifica las huellas y descomprime |
| `documentos.csv`, `documentos.jsonl` | El catálogo: una fila por documento |
| `exportacion.json` | Datos de la exportación |
| `incidencias_documentales.json` | Candidatos que no se pudieron descargar bien |
| `LEEME.txt` | Instrucciones de extracción |

### 2.2 Juntar los archivos en una carpeta

```bash
mkdir -p datos/ramon/dataset-2026-12-08
cd datos/ramon
for z in *.zip; do unzip -q -n -j "$z" -d dataset-2026-12-08; done
mv documentos-parte-01-de-09-001.tar.gz dataset-2026-12-08/documentos-parte-01-de-09.tar.gz
```

`-j` descarta la carpeta interna del zip y `-n` no sobrescribe archivos repetidos.

### 2.3 Verificar y extraer

```bash
cd datos/ramon/dataset-2026-12-08
bash extraer-dataset.command --verificar   # solo comprueba las huellas
bash extraer-dataset.command               # verifica y descomprime
```

El script solo usa `tar` y `sha256sum`, no descarga nada y se niega a extraer sobre una carpeta que ya exista. Los «diez comprimidos» que menciona el LEEME son las 9 partes más `catalogo-y-auditoria.tar.gz`. Si falta alguno o una huella no coincide, se detiene sin extraer nada.

El resultado queda en `dataset-extraido/dataset_unal/`. Después de extraer, se pueden borrar los zips de Drive y los `.tar.gz`.

### 2.4 Espacio en disco

| Qué | Tamaño |
|---|---|
| Comprimidos (`.tar.gz`) | ~9,4 GB |
| Extraído | **~46 GB** |

Casi todo el espacio extraído son los `assets` de cada documento: estilos, fuentes, scripts e imágenes de la página web, repetidos en cada carpeta. El texto de las normas es una fracción mínima.

## 3. Organización en disco

```
dataset-2026-12-08/
├── documentos.csv / documentos.jsonl     ← catálogo plano
├── exportacion.json, incidencias_documentales.json, LEEME.txt, SHA256SUMS.txt
└── dataset-extraido/dataset_unal/
    ├── documentos/<id>/                  ← un documento por carpeta (32.693)
    ├── catalogo/                         ← catálogo crudo, páginas del listado, evidencias, auditoría
    ├── no_documentos/                    ← entradas del catálogo que no son documentos
    ├── auditoria_cierre_en_revision.json
    └── assets_pendientes_final_revision.json
```

### 3.1 El catálogo: `documentos.csv`

Es una **lista plana**, con una fila por documento. Sirve de índice, pero no trae la estructura interna ni las relaciones.

| Columna | Ejemplo |
|---|---|
| `id` | `34091` (el `d_i` del Régimen Legal) |
| `tipo` | `Acuerdo` |
| `tipo_procedencia`, `tipo_catalogo` | De dónde se sacó el tipo (`catalogo`) |
| `titulo` | `ACUERDO 009 (Acta 02 del 25 de febrero) Derogado por art. 8, Acuerdo CSU 029 de 2010. "Por el cual se exime…"` |
| `nombre_archivo` | `acuerdo-9-2002-consejo-superior-universitario-34091.md` |
| `source_url` | `https://legal.unal.edu.co/rlunal/home/doc.jsp?d_i=34091` |
| `html_path` | `dataset_unal/documentos/34091/raw/documento.html` |
| `sha256` | Huella del HTML original |

Los documentos por tipo son:

| Tipo | Cantidad |
|---|---|
| Acuerdo | 16.651 |
| Resolución | 15.068 |
| Circular | 469 |
| Concepto | 265 |
| Sin clasificación | 130 |
| Sentencia | 53 |
| Circular conjunta | 25 |
| Ley, instructivo, nota, decreto, convención colectiva, anexo | 32 |

Y los órganos que más expiden:

| Órgano | Documentos |
|---|---|
| Rectoría | 6.036 |
| Consejo Superior Universitario | 5.395 |
| Consejo Directivo (nombre anterior del CSU) | 3.625 |
| Consejo Académico | 1.947 |
| Consejo de Facultad de Medicina, Sede Bogotá | 1.450 |
| Consejo de Facultad de Ciencias, Sede Bogotá | 1.169 |
| Consejos de Sede Bogotá, Medellín y Manizales | ~900 cada uno |

Ningún documento necesitó OCR: todos traen texto extraíble.

### 3.2 Un documento: `documentos/<id>/`

Por ejemplo, para el Acuerdo 009 de 2002 del CSU:

| Archivo | Qué es | Uso en el proyecto |
|---|---|---|
| `raw/documento.html` | La página original del Régimen Legal | Fuente original; va a MinIO |
| `raw/temas.html`, `raw/*respuesta.json` | Página de temas y cabeceras de la respuesta HTTP | Trazabilidad |
| `texto.txt` | El texto limpio, con un artículo o parágrafo por línea | **Entrada del parser del árbol** |
| `metadata.json` | La ficha del documento y sus enlaces | **Tabla `documentos` y aristas del grafo** |
| `<nombre>.md` | La ficha en frontmatter más el texto en Markdown | Repite `metadata.json` + `texto.txt` |
| `local.html`, `assets/` | Copia de la página para verla sin internet | No se usa |
| `archivo.json`, `assets-manifest.json`, `assets_manifest.json` | Inventario de archivos y recursos | Auditoría |

Los campos principales de `metadata.json` son:

| Campo | Contenido |
|---|---|
| `id`, `tipo`, `numero`, `año`, `organo` | La identificación de la norma |
| `titulo` | Título completo, incluidas las notas de vigencia |
| `fecha_expedicion`, `fecha_entrada_vigencia` | En formato `dd/mm/aaaa` |
| `temas_texto_fuente` | Tema, subtema y descripción según el Régimen Legal |
| `enlaces_documentos_relacionados` | Enlaces a otras normas (ver la sección 4.2) |
| `evidencias_normativas` | Frases que mencionan modificaciones, derogaciones, etc., con su tipo (`tipos_mencionados`) |
| `enlaces_externos`, `imagenes`, `recursos_embebidos` | Otros recursos del documento |
| `fuente` | URL, fecha de consulta (`consultada_en`), huella y tamaño del HTML |
| `texto_extraible`, `ocr_aplicado`, `advertencias` | Calidad de la extracción |

> **El número no identifica una norma.** Hay tres «Acuerdo 008 de 2008»: el del Consejo Superior (Estatuto Estudiantil, `id` 34983), el del Consejo de Sede Medellín (`37869`) y el del Consejo de Sede Bogotá (`38078`). La llave segura es el `id`; la combinación tipo + número + año + órgano también sirve.

## 4. Estructura lógica: un árbol dentro, un grafo entre documentos

### 4.1 Dentro de cada documento: un árbol

Cada norma tiene una jerarquía interna. Por ejemplo, el Estatuto Estudiantil (`documentos/34983/texto.txt`):

```
Acuerdo 008 de 2008 (CSU)
└─ CAPÍTULO I
   ├─ ARTÍCULO 1
   │   └─ PARÁGRAFO
   ├─ ARTÍCULO 2. Admisión
   ├─ ...
   └─ ARTÍCULO 62
```

En `texto.txt`, los marcadores `TÍTULO`, `CAPÍTULO`, `ARTÍCULO` y `PARÁGRAFO` aparecen al inicio de línea. El árbol se arma con reglas, sin un LLM, y alimenta la tabla `nodos` y la herramienta `explorar_arbol` (ver `ARQUITECTURA.md`).

El árbol es la estructura **de un documento**. No sirve para organizar el corpus por temas, porque los documentos no forman un árbol entre sí.

### 4.2 Entre documentos: un grafo

Una norma puede modificar a muchas, y muchas pueden reglamentar a una sola. La captura ya trae extraídos esos enlaces en `enlaces_documentos_relacionados`:

- **12.934 documentos** enlazan con otras normas.
- Hay **25.890 enlaces** entre documentos en total.
- El Estatuto Estudiantil, por sí solo, enlaza con **96 normas**.

Cada enlace tiene esta forma:

```json
{
  "id": "38985",
  "url": "https://legal.unal.edu.co/rlunal/home/doc.jsp?d_i=38985",
  "referencias": [
    {
      "texto": "Derogado por art. 8, Acuerdo CSU 029 de 2010.",
      "url_resuelta": "https://legal.unal.edu.co/rlunal/normas/Norma1.jsp?i=38985#8",
      "fragmento": "#8"
    }
  ],
  "fragmentos": ["8"]
}
```

- `id` es el documento destino.
- `fragmento` es el **artículo** destino. Así, las aristas pueden ir de artículo a artículo, no solo de norma a norma.

**El tipo de relación no siempre está en el enlace.** En la mayoría de los casos el texto del vínculo es solo un número («22», «art. 1») y el verbo está en la frase que lo rodea, por ejemplo «Ver Acuerdos CSU **22** de 1986». Contando los textos de las referencias:

| El texto del enlace contiene | Referencias |
|---|---|
| «derog…» | 3.069 |
| «modific…» | 166 |
| «reglament…» | 32 |
| «aclara», «adiciona», «sustitu…», «ver» | 80 |
| Solo un número u otra cosa | ~32.500 |

Para tipar esas aristas hay que leer la frase que rodea el enlace, en el HTML o en `texto.txt`. Las fórmulas se repiten mucho («Derogado por», «Modificado por», «Reglamentado por», «Exceptuado por», «Ver»), así que alcanza con reglas. `evidencias_normativas` ayuda, porque ya marca las frases que hablan de modificación o derogación.

### 4.3 Juntos en Neo4j

```
(Acuerdo 028/2024) ──EXCEPTÚA (art. 1)──▶ (Art. 4) ◀──CONTIENE── (Cap. I) ◀──CONTIENE── (Acuerdo 008/2008)
                                                                                              ▲
(Resolución 035/2014 VRA) ──────────────────────REGLAMENTA────────────────────────────────────┘
```

| Aristas | Origen | Herramienta del agente |
|---|---|---|
| `CONTIENE` | El árbol interno de cada documento (`texto.txt`) | `explorar_arbol` |
| `MODIFICA`, `DEROGA`, `REGLAMENTA`, `EXCEPTÚA`, `REMITE_A` | `enlaces_documentos_relacionados` + la frase alrededor | `consultar_grafo` |

## 5. Qué toma el pipeline de cada documento

| Etapa (ver `ARQUITECTURA.md`) | Entrada |
|---|---|
| 1. Descarga → MinIO | `raw/documento.html` (ya descargado) |
| 2. Conversión | Casi innecesaria: `texto.txt` ya viene limpio |
| 3. Árbol | `texto.txt` |
| Tabla `documentos` | `metadata.json` |
| 6. Grafo normativo | `enlaces_documentos_relacionados` + `evidencias_normativas` |

## 6. Alcance

El corpus cubre toda la universidad: todas las sedes, facultades y épocas, y temas de personal docente, administrativo, financiero y académico. Para un asistente de normativa estudiantil de pregrado hay que filtrar por tipo, órgano, tema y vigencia. Ese filtro está pendiente, y conviene empezar por el Estatuto Estudiantil (`34983`) y las normas que lo reglamentan o modifican: sus 96 vecinos en el grafo.
