# Contratos

## Documento de entrada

La API recibe el archivo original y su metadata mediante `multipart/form-data`:

| Campo | Contenido |
|---|---|
| `file` | Un documento HTML, Markdown o texto plano |
| `metadata` | JSON con `document_id` y los datos de procedencia disponibles |

Ejemplo de metadata enviada por el cliente de carga:

```json
{
  "document_id": "unal:34164",
  "norma_slug": "resolucion-435-1998-rectoria",
  "tipo": "Resolución",
  "organo": "Rectoría",
  "numero": "435",
  "anio": 1998,
  "source_url": "https://legal.unal.edu.co/rlunal/home/doc.jsp?d_i=34164",
  "captured_at": "2026-12-08T06:00:00Z"
}
```

`document_id` es obligatorio; los demás campos se conservan cuando están disponibles. El tipo de norma aporta identidad y filtros; el chunker usa la estructura reconocida del contenido.

El cliente del dataset toma `raw/documento.html` y los datos disponibles de `metadata.json`. El servidor calcula los hashes y registra el formato, tamaño, codificación y versión de procesamiento. El HTML se decodifica según su declaración de charset; la representación normalizada se guarda en UTF-8.

Los assets y sus incidencias permanecen asociados al original en el archivo del dataset. El procesamiento textual usa el contenido principal, sus tablas, enlaces y marcas normativas. Cuando falta contenido que solo existe en una imagen, lo señala para revisión. El HTML se interpreta como datos: no se ejecutan scripts ni se descargan sus enlaces.

## API v1

Todas las operaciones requieren una identidad autorizada. Los identificadores se consultan dentro del mismo ámbito de acceso.

| Operación | Contrato |
|---|---|
| `POST /v1/ingestions` | Campos `file` y `metadata`, cabecera `Idempotency-Key`; acepta un documento |
| `GET /v1/jobs/{job_id}` | Estado, intentos, fechas, versión y errores o advertencias |
| `POST /v1/batches` | JSON con fuente registrada y prefijo, cabecera `Idempotency-Key`; inicia un lote |
| `GET /v1/batches/{batch_id}` | Estado del recorrido y conteos de documentos |
| `GET /v1/batches/{batch_id}/items?cursor=...&limit=...` | Página de documentos vinculados, su `job_id`, estado o error de registro |
| `POST /v1/documents/{document_id}/reprocess` | Reprocesa una entrada conservada con la configuración vigente; requiere `Idempotency-Key` |
| `GET /v1/documents/{document_id}/versions/{version_id}/chunks` | Exporta los chunks de una versión completada como JSONL |

Una ingesta individual nueva responde `202`, con `Location: /v1/jobs/{job_id}`:

```json
{"job_id":"job-123","document_id":"unal:34164","status":"accepted","status_url":"/v1/jobs/job-123"}
```

- La misma clave y el mismo contenido devuelven el mismo `job_id` y estado actual (`202` si sigue activo; `200` si terminó).
- La misma clave con contenido distinto devuelve `409`. Una clave distinta para la misma versión lógica reutiliza el trabajo existente.
- El fingerprint se calcula sobre los bytes del documento y la metadata que afecta al procesamiento. El trabajo conserva la configuración y versión del parser, limpieza y estrategia de chunking.
- `400`: archivo o metadata inválidos; `401/403`: acceso; `413`: tamaño superior al límite; `415`: formato no admitido; `429`: capacidad de admisión, con `Retry-After`; `503`: no se pudo aceptar de forma durable. Los rechazos no crean un trabajo aceptado.

## Lote desde almacenamiento

```json
{"source_id":"corpus-unal","prefix":"documentos/"}
```

`source_id` resuelve una carpeta o almacenamiento registrado en la configuración del sistema. `prefix` es relativo a esa raíz y está sujeto a autorización; se rechazan rutas que escapen de ella. Las referencias resueltas, incluidos enlaces simbólicos, deben permanecer dentro de la fuente autorizada.

La creación responde `202` con `Location: /v1/batches/{batch_id}` después de guardar el lote y su evento de inicio:

```json
{"batch_id":"batch-123","status":"accepted","status_url":"/v1/batches/batch-123"}
```

La misma clave y solicitud devuelven el mismo lote; una solicitud diferente con esa clave devuelve `409`. Una clave nueva inicia otro recorrido y reutiliza los trabajos de versiones lógicas ya registradas. Una fuente inexistente devuelve `404`; acceso denegado, `403`; un prefijo inválido, `400`.

El estado del lote distingue `accepted`, `enumerating`, `processing`, `completed`, `completed_with_errors` y `failed`. `failed` representa un fallo del recorrido que agotó su recuperación. Los fallos de documentos o rechazos de registro se reflejan en `completed_with_errors` al terminar el resto. Las advertencias se contabilizan aparte.

El progreso expone `discovery_complete` y `total`; los contadores se agrupan en `counts`: `discovered`, `created`, `reused`, `rejected`, `pending`, `processing`, `completed`, `failed` y `completed_with_warnings`. `total` es `null` mientras se enumera y toma el valor de `discovered` al cerrar el recorrido. `created + reused + rejected = discovered`; los estados de procesamiento corresponden a los trabajos creados o reutilizados. `pending` agrupa trabajos `accepted` o `retry_wait`; `completed_with_warnings` es un subconjunto de `completed`. Cada documento tiene un único vínculo con su trabajo lógico dentro del lote.

Ejemplo de progreso durante el recorrido:

```json
{
  "batch_id": "batch-123",
  "status": "enumerating",
  "discovery_complete": false,
  "total": null,
  "counts": {
    "discovered": 500,
    "created": 450,
    "reused": 40,
    "rejected": 10,
    "pending": 300,
    "processing": 4,
    "completed": 180,
    "failed": 6,
    "completed_with_warnings": 15
  }
}
```

La enumeración usa páginas y checkpoints durables. Las respuestas de elementos son paginadas. Un evento de inicio repetido no inicia enumeraciones concurrentes del mismo lote; la concesión permite retomarlo tras una caída.

## Mensaje de cola

```json
{"schema_version":"1","job_id":"job-123","document_id":"unal:34164","input_ref":"objects/inputs/input-456","input_sha256":"<hash>","pipeline_version":"pipeline-v1"}
```

El catálogo es la fuente de verdad. El worker verifica que el mensaje coincide con el trabajo y resuelve `input_ref` dentro del almacén autorizado.

## Representación intermedia

La extracción y la limpieza guardan artefactos separados: bloques extraídos y documento normalizado. Cada artefacto registra la versión del módulo, su configuración y el hash de entrada para poder reutilizarlo. Después de la limpieza se obtiene un documento estructurado. Cada bloque conserva su tipo, orden, texto y ubicación en el original. Ejemplo ilustrativo:

```json
{
  "document_id": "unal:ejemplo",
  "blocks": [
    {"id":"b1","type":"heading","level":1,"text":"Capítulo I"},
    {"id":"b2","type":"article","label":"Artículo 1","text":"Contenido del artículo.","source_anchor":"1"},
    {"id":"b3","type":"paragraph","label":"Parágrafo 1","parent_id":"b2","text":"Contenido del parágrafo."}
  ]
}
```

Las tablas conservan filas y encabezados. Las marcas de texto derogado o modificado se conservan con el bloque correspondiente. Esta representación es la entrada del chunker; Markdown es una exportación legible de ella.

## Salida

Por documento y versión se conservan original, bloques extraídos, documento normalizado, metadata, chunks y comprobantes de procesamiento. Un chunk interno contiene:

```json
{"id":"norma-ejemplo#art-1","document_id":"unal:ejemplo","version_id":"version-789","pipeline_version":"pipeline-v1","chunking_strategy":"normative_structure","ordinal":0,"articulo":"Artículo 1","jerarquia":"Capítulo I > Artículo 1","texto":"Contenido del artículo.","source_block_ids":["b2"],"source_anchor":"1","input_sha256":"<hash>","text_sha256":"<hash>"}
```

La combinación `(version_id, id)` es única. El chunk conserva el enlace de procedencia cuando existe; `source_anchor` puede ser `null`. Un trabajo completado informa `version_id`, `chunk_count` y `warnings`; uno fallido informa `error_code`, `stage` y `retryable`.
