# language: es
@ADR0001 @ADR0002 @ADR0003
Característica: Aceptar un archivo por documento
  Como operador autorizado
  Quiero entregar documentos y su metadata
  Para procesarlos sin esperar el resultado dentro de la petición HTTP

  Antecedentes:
    Dado un operador autorizado para cargar documentos

  @ING01
  Escenario: Aceptación durable de un documento válido
    Dado un archivo HTML válido y su metadata de procedencia
    Cuando envío el archivo con una clave de idempotencia nueva
    Entonces recibo 202 con un job_id y su URL de estado
    Y el archivo está en almacenamiento durable
    Y el trabajo y su evento de outbox están confirmados en una misma transacción
    Y todavía no es necesario que el procesamiento haya comenzado

  @ING02
  Escenario: Repetir una petición cuya respuesta se perdió
    Dado que una petición fue aceptada pero el cliente no recibió su respuesta
    Cuando repito el mismo contenido con la misma clave de idempotencia
    Entonces recibo el mismo job_id y su estado actual
    Y no se crea otro trabajo lógico

  @ING05
  Escenario: Reutilizar una clave con contenido distinto
    Dado una clave ya asociada a una entrada aceptada
    Cuando envío otra entrada con esa clave
    Entonces recibo 409
    Y el trabajo original no cambia

  @ING03
  Escenario: Aceptar mientras la cola no está disponible
    Dado que el almacén y el catálogo están disponibles
    Y la cola no está disponible
    Cuando envío un documento válido con una clave nueva
    Entonces recibo 202 después del commit del trabajo y del outbox
    Y el publicador conserva el evento para entregarlo cuando la cola se recupere

  @ING04
  Esquema del escenario: Rechazar una entrada insegura o fuera del contrato
    Dado una solicitud con <defecto>
    Cuando intento cargarlo
    Entonces recibo <codigo>
    Y no se registra un trabajo aceptado ni un evento de procesamiento

    Ejemplos:
      | defecto                             | codigo |
      | el campo file ausente               | 400    |
      | metadata JSON inválida              | 400    |
      | metadata sin document_id            | 400    |
      | tamaño de archivo superior al límite| 413    |
      | un formato no admitido              | 415    |

  @ING06
  Escenario: Fallar antes de registrar la aceptación
    Dado que el documento se guardó pero falló la transacción del catálogo
    Cuando termina la petición
    Entonces recibo 503 y no 202
    Y no existe un trabajo aceptado para esa petición
    Y el archivo huérfano queda elegible para limpieza tras el período de gracia
