# Arquitectura de ingesta y procesamiento

## Responsabilidades

| Componente | Responsabilidad |
|---|---|
| Cliente de carga | Subir documentos individuales, iniciar lotes y consultar su progreso |
| API de ingesta | Autenticar al operador, aceptar documentos o lotes y exponer su estado |
| Enumerador de lotes | Recorrer una fuente registrada por páginas, validar referencias y registrar trabajos con checkpoint |
| Almacén de archivos | Conservar documentos originales y artefactos derivados mediante referencias durables |
| Catálogo de procesamiento | Guardar fuentes registradas, lotes, trabajos, versiones, manifiestos de chunks y outbox |
| Publicador de trabajos | Leer el outbox y publicar referencias en la cola; tolerar publicaciones repetidas |
| Cola de documentos | Entregar trabajos, regular su distribución y separar los agotados para revisión |
| Worker de procesamiento | Extraer, limpiar, dividir, persistir resultados y actualizar el estado |

La API es **stateless**: ninguna sesión, archivo temporal o tarea en memoria es necesaria para atender la siguiente petición. Los temporales de una subida no son almacenamiento definitivo. El worker puede usar temporales durante un intento y eliminarlos al terminar.

## Aceptación individual durable

1. Validar tipo, tamaño y metadata del archivo con límites configurados.
2. Guardar el archivo en el almacén durable y comprobar su integridad.
3. En una transacción del catálogo, registrar la clave de idempotencia, el trabajo y el evento de outbox.
4. Responder `202 Accepted`. El publicador entrega posteriormente el evento a la cola.

El archivo se guarda antes de la transacción. Si esta falla, no se devuelve aceptación; un recolector elimina archivos huérfanos tras el período de gracia configurado. Si la cola falla, el outbox conserva el trabajo pendiente. La publicación y el consumo admiten entrega **al menos una vez**.

## Aceptación y enumeración de lotes

La API valida el acceso a `source_id` y su prefijo, registra lote, idempotencia y evento de inicio en una transacción y devuelve `202` con `batch_id`. El enumerador adquiere una concesión renovable sobre el lote y recorre la fuente en segundo plano.

La configuración de la fuente identifica el contenido principal y su metadata; para el dataset UNAL selecciona `documentos/<id>/raw/documento.html` y `documentos/<id>/metadata.json`. Assets, copias locales y conversiones auxiliares permanecen asociados al documento. Cada entrada se conserva mediante una referencia inmutable y su hash antes de registrar el trabajo.

La carga individual y el enumerador usan el mismo registro idempotente por `(document_id, input_sha256, pipeline_version)`. Cada registro de lote vincula el documento con el trabajo creado o reutilizado. Trabajos nuevos y sus eventos de outbox se confirman antes de avanzar el checkpoint; un reinicio puede repetir la página sin duplicar resultados.

El enumerador limita los registros en vuelo y pausa al alcanzar el umbral configurado de trabajos pendientes. Al terminar el recorrido fija `discovery_complete` y el total descubierto. La configuración de procesamiento queda fijada al crear el lote.

## Módulos de procesamiento

El worker coordina módulos con contratos independientes:

| Módulo | Entrada | Salida persistida |
|---|---|---|
| Extracción | Original y parser seleccionado | Bloques con estructura y procedencia |
| Limpieza | Bloques extraídos | Documento normalizado |
| Chunking | Documento normalizado y estrategia | Chunks con metadata |
| Persistencia | Artefactos y comprobantes de etapas | Referencias durables y estado de la versión |

Cada módulo puede ejecutarse y probarse por separado. Sus artefactos registran versión del módulo, configuración y hash de la entrada. Si cambia el chunking, se reutiliza la normalización compatible; si cambia la limpieza, se reutiliza la extracción compatible. Un artefacto se reutiliza solo si coincide esa identidad. El worker conserva la coordinación y la confirmación final de la versión.

## Ejecución por documento

El worker toma una concesión temporal del trabajo, carga el documento y verifica su hash. Selecciona el parser según el formato y extrae bloques con títulos, artículos, parágrafos, tablas, enlaces y marcas normativas. Guarda los bloques extraídos. El módulo de limpieza elimina navegación, scripts y ruido conservando el contenido y su orden, y persiste el documento normalizado antes del chunking.

La estrategia de chunking depende de la estructura y la configuración. Para normas se priorizan artículos y parágrafos; para documentos sin esa estructura se usan títulos y párrafos con división recursiva como respaldo. Las unidades extensas se subdividen por un límite de tokens conservando jerarquía y referencias a los bloques de origen. La limpieza no resume ni determina vigencia jurídica.

Los resultados se escriben en una ubicación de versión inmutable. Una transacción registra el manifiesto completo, activa la versión y marca el trabajo `completed`. Solo entonces se confirma el mensaje. Un fallo anterior conserva activa la versión previa y permite repetir el intento sin publicar chunks parciales. Un fallo terminal se registra junto con un evento de revisión en el outbox; el publicador lo envía a la cola de revisión.

## Invariantes

- Un trabajo corresponde a un documento; una cola contiene referencias, nunca los archivos completos.
- Un `202` de ingesta individual implica archivo durable y trabajo recuperable. Un `202` de lote implica una solicitud durable de enumeración.
- El enumerador y los workers pueden avanzar en paralelo; el lote termina cuando concluye el descubrimiento y todos sus documentos están resueltos.
- Un trabajo reutilizado se vincula al lote sin volver a encolarse si ya está completado.
- Solo un intento posee la concesión vigente de un trabajo; el token de concesión impide que un intento vencido active resultados.
- La repetición de mensajes no duplica versiones ni chunks. La clave lógica es `(document_id, input_sha256, pipeline_version)`.
- Una versión nueva no borra el original ni reemplaza una versión activa hasta completarse.
- Los fallos de un documento no detienen el resto del lote.
- Un asset faltante no se presenta como descargado. Sin texto extraíble no se generan chunks ficticios.

## Compatibilidad

La salida interna incorpora versiones y hashes. Un exportador de snapshot conserva los campos de [datos/chunks.jsonl](../../datos/README.md) y los IDs semánticos `<norma>#art-<n>`, con sufijos deterministas para parágrafos o fragmentos. El ID externo estable se distingue de la clave interna por versión. El exportador usa `vigente: "no sé"` cuando no existe una valoración revisada y no sobrescribe automáticamente el corpus del repositorio.
