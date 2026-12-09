# Operación y carga masiva

## Primer despliegue

API, enumerador, publicador y worker pueden ejecutarse como procesos separados en una misma máquina o plataforma. Se mantienen almacenamiento durable, catálogo transaccional y cola persistente. Los workers escalan independientemente de la API.

Antes de desplegar se fijan: formatos, límites de archivo, tamaño de página de enumeración, umbrales de pausa y reanudación de trabajos pendientes, concurrencia, duración y renovación de concesiones, máximo de intentos, backoff y retención. El lote de ensayo determina la configuración inicial según memoria, CPU, almacenamiento y tiempos por documento.

## Documento individual

El cliente envía el archivo y su metadata a `POST /v1/ingestions`. Conserva la clave de idempotencia y el `job_id`; si pierde la respuesta, repite con la misma clave. Consulta `GET /v1/jobs/{job_id}` hasta alcanzar un estado terminal. Ante `429` respeta `Retry-After`.

## Lote del dataset

1. Preparar los originales y su metadata en una carpeta o prefijo estable del almacenamiento de procesamiento.
2. Registrar la fuente en la configuración con su raíz, permisos y selector de documento principal. Para UNAL se selecciona `documentos/<id>/raw/documento.html` y se asocia `metadata.json`; assets y conversiones auxiliares no se enumeran como documentos adicionales.
3. Solicitar `POST /v1/batches` con `source_id`, `prefix` y una clave de idempotencia. Conservar el `batch_id` devuelto.
4. El enumerador recorre la fuente por páginas, conserva una referencia inmutable de cada entrada y crea o reutiliza su trabajo. Registra el vínculo y el checkpoint durable antes de avanzar.
5. El publicador entrega referencias a la cola y los workers las consumen con concurrencia limitada. El enumerador pausa cuando se alcanza el umbral de pendientes y continúa al liberarse capacidad.
6. Consultar `GET /v1/batches/{batch_id}` y la lista paginada de elementos. El total se fija al terminar el descubrimiento; el lote concluye cuando también se resuelven sus documentos.

La fuente se mantiene estable durante el recorrido; las nuevas incorporaciones se cargan en otro lote. Los archivos ya disponibles en el almacenamiento se procesan por referencia. Una entrada mutable se copia a una ubicación inmutable antes de registrarse; las versiones durables existentes pueden reutilizarse.

Una carga periódica inicia un nuevo lote sobre la fuente registrada. Los trabajos de la misma entrada y versión de pipeline se reutilizan. Cambios de contenido o configuración generan nuevas versiones de procesamiento.

## Recuperación

| Incidente | Comportamiento esperado |
|---|---|
| Cola no disponible | Los trabajos aceptados permanecen en el outbox |
| Enumerador cae | Retoma el checkpoint después del vencimiento de su concesión |
| Página repetida | Los vínculos y trabajos existentes se reutilizan |
| Presión de memoria o cola | Se limita el tamaño de página y se pausa la admisión de documentos |
| Worker cae | Otro intento retoma el trabajo con una concesión vigente |
| Mensaje repetido | Se consulta el estado durable y se evitan efectos duplicados |
| Almacén falla durante el procesamiento | Reintento limitado; permanece la versión activa previa |
| Documento ilegible o registro inválido | Se conserva la incidencia y continúa el resto del lote |
| Recurso textual dependiente de una imagen ausente | Advertencia o revisión según afecte al contenido principal |

Los rechazos de registro conservan su referencia de origen y causa. Los fallos de documentos conservan su `job_id`. El publicador entrega por outbox los avisos de revisión. Si el recorrido agota su recuperación, el lote queda `failed` con checkpoint y resultados parciales identificables.

## Observabilidad y conservación

Logs con `batch_id`, `job_id`, `document_id`, `version_id`, etapa, intento, duración y código de error. Métricas: documentos descubiertos y por estado, progreso del recorrido, profundidad y antigüedad de cola/outbox, reintentos, duración por etapa y bytes procesados. El resumen separa creados, reutilizados, rechazados y los estados de procesamiento; las advertencias se cuentan dentro de los completados.

Respaldar originales, catálogo, fuentes registradas y checkpoints. La restauración recupera vínculos entre lotes, trabajos, versiones y chunks; la cola puede reconstruirse desde trabajos no terminales. La política de retención y borrado se acuerda antes del uso compartido.

## Criterio de entrega

Contrato HTTP verificado, escenarios [Gherkin](features/README.md) automatizados, recuperación del enumerador y del worker ante caídas, exportación compatible y lote de ensayo con conteos reconciliados. Comprobar que el recorrido usa memoria acotada y que una entrada inválida no bloquea las demás.
