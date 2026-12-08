# language: es
@ADR0002 @ADR0004
Característica: Reingestar sin perder versiones completas
  Como operador del corpus
  Quiero actualizar entradas o reglas de procesamiento
  Para regenerar chunks conservando trazabilidad

  @RE01
  Escenario: Reutilizar una versión lógica existente
    Dado un documento con el mismo fingerprint de entrada y pipeline_version
    Cuando solicito de nuevo su procesamiento con otra clave de idempotencia
    Entonces se reutiliza el trabajo lógico existente
    Y no se duplican sus versiones ni sus chunks

  @RE02
  Escenario: Activar el contenido actualizado
    Dado un documento con una versión completa activa
    Cuando se completa una entrada con contenido diferente
    Entonces la nueva versión pasa a ser la activa mediante una transacción
    Y la versión anterior y su original permanecen identificables

  @RE03
  Escenario: Mantener la versión anterior si la actualización falla
    Dado un documento con una versión completa activa
    Cuando el procesamiento de su nueva entrada termina failed
    Entonces la versión anterior sigue activa
    Y los resultados parciales de la nueva entrada no se exportan como completos

  @RE04
  Escenario: Cambiar la configuración del pipeline
    Dado una entrada conservada y una versión nueva del pipeline
    Cuando solicito reprocesar el documento
    Entonces el trabajo usa la nueva pipeline_version y su configuración registrada
    Y conserva la procedencia y los resultados de la versión anterior

  @RE05
  Escenario: Impedir el commit de un intento vencido
    Dado un intento cuyo token de concesión venció
    Y otro intento obtuvo una concesión vigente
    Cuando el intento vencido trata de activar resultados
    Entonces el catálogo rechaza ese commit
    Y solo el intento con token vigente puede completar el trabajo
