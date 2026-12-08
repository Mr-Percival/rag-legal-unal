# ADR-0002 · Versiones inmutables e idempotencia

- Estado: Propuesto
- Fecha: 2026-12-08

## Contexto

Las peticiones y los mensajes se pueden repetir. Una norma puede cambiar y el pipeline también. Sobrescribir chunks durante un intento deja resultados incompletos o mezcla versiones.

## Decisión

Identificar cada ejecución lógica por `(document_id, input_sha256, pipeline_version)` y cada petición por una clave de idempotencia ligada a su fingerprint. Conservar originales y resultados por versión. Activar una versión y completar su trabajo en una transacción, después de escribir todos sus artefactos. La concesión vigente autoriza ese commit.

Los IDs semánticos de chunks son estables dentro de una versión; su clave interna incluye `version_id`. Una reingesta fallida mantiene la versión anterior activa. Los cambios de código, reglas de limpieza, chunking o configuración que afecten resultados incrementan `pipeline_version`.

## Consecuencias

Repetir un trabajo no duplica resultados y se puede reconstruir su procedencia. Aumentan el almacenamiento y la necesidad de políticas de retención. Los hashes demuestran integridad y detección de cambios, no vigencia jurídica.

## Alternativas consideradas

Deduplicar solo por ID del documento impediría sus actualizaciones. Deduplicar por nombre de archivo confundiría documentos distintos o ignoraría contenido actualizado. Sobrescribir en sitio impediría conservar la última versión completa durante un fallo.

## Verificación

Escenarios `@ING02`, `@RE01`, `@RE02` y `@RE03` de [carga](../features/carga.feature) y [reingesta](../features/reingesta.feature).
