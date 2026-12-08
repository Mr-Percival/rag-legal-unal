# language: es
@ADR0001 @ADR0003 @ADR0005
Característica: Procesar lotes desde almacenamiento registrado
  Como operador del corpus
  Quiero iniciar el procesamiento de una carpeta o prefijo registrado
  Para cargar el dataset con seguimiento y recuperación por documento

  @BULK01
  Escenario: Aceptar un lote sin recorrer la fuente en la petición HTTP
    Dado una fuente registrada y autorizada con originales y metadata
    Cuando solicito POST /v1/batches con su source_id, prefix y una clave nueva
    Entonces recibo 202 con un batch_id y su URL de estado
    Y el lote y su evento de inicio quedan confirmados en una transacción
    Y el recorrido queda a cargo del enumerador de fondo

  @BULK02
  Escenario: Retomar el recorrido después de una caída
    Dado un enumerador que cayó después de registrar una página
    Cuando vence su concesión y otro intento retoma el checkpoint durable
    Entonces los registros repetidos reutilizan sus trabajos y vínculos
    Y continúa con las entradas pendientes
    Y no duplica trabajos lógicos ni pierde documentos registrados

  @BULK03
  Escenario: Pausar la enumeración por acumulación de trabajo
    Dado un lote en recorrido que alcanzó el umbral de trabajos pendientes
    Cuando el enumerador evalúa la siguiente página
    Entonces pausa el registro de nuevos documentos conservando el checkpoint
    Y los workers continúan procesando los trabajos existentes
    Cuando los pendientes bajan del umbral de reanudación configurado
    Entonces continúa el recorrido sin cargar el listado completo en memoria

  @BULK04
  Escenario: Cerrar el lote con conteos reconciliados
    Dado que el descubrimiento terminó y cada elemento quedó registrado o rechazado
    Y cada trabajo vinculado alcanzó completed o failed
    Y existe al menos un rechazo de registro
    Cuando consulto el lote
    Entonces created más reused más rejected equivale a discovered
    Y los estados de procesamiento corresponden a los trabajos vinculados
    Y completed_with_warnings es un subconjunto de completed
    Y el lote tiene estado completed_with_errors
    Y cada incidencia conserva su referencia de origen y el job_id cuando existe

  @BULK05
  Escenario: Repetir una solicitud cuya respuesta se perdió
    Dado un lote aceptado cuya respuesta no llegó al cliente
    Cuando repito la solicitud con la misma clave de idempotencia
    Entonces recibo el mismo batch_id y su estado actual
    Y no se inicia otro lote

  @BULK06
  Escenario: Reutilizar documentos ya procesados en otro lote
    Dado una entrada y pipeline_version que ya tienen un trabajo completed
    Cuando un nuevo lote descubre esa misma versión lógica
    Entonces vincula el trabajo existente y cuenta el documento como reused y completed
    Y no vuelve a procesarlo ni duplica sus chunks

  @BULK07
  Esquema del escenario: Restringir el acceso a las fuentes
    Dado una solicitud de lote con <condicion>
    Cuando intento crear el lote
    Entonces recibo <codigo>
    Y no se inicia el recorrido

    Ejemplos:
      | condicion                          | codigo |
      | un source_id inexistente           | 404    |
      | una fuente sin autorización        | 403    |
      | un prefijo que escapa de la raíz    | 400    |

  @BULK08
  Escenario: Continuar cuando una entrada no puede registrarse
    Dado una fuente que contiene un documento sin metadata válida
    Cuando el enumerador llega a esa entrada
    Entonces conserva su referencia y causa como rejected
    Y continúa con las demás entradas
    Y el rechazo permanece visible en los elementos del lote

  @BULK09
  Escenario: Enumerar una sola representación por documento
    Dado un documento del dataset con HTML original, Markdown, metadata y assets
    Cuando se aplica el selector configurado para la fuente UNAL
    Entonces se registra el HTML original con su metadata
    Y los assets y conversiones auxiliares no generan trabajos independientes
