# language: es
@ADR0001 @ADR0003 @ADR0004
Característica: Procesar documentos mediante workers
  Como operador del corpus
  Quiero obtener chunks trazables al original
  Para entregar datos verificables a los siguientes componentes

  @PROC01
  Escenario: Completar un documento con texto extraíble
    Dado un trabajo aceptado con un HTML íntegro que contiene artículos y parágrafos
    Cuando un worker obtiene la concesión y procesa el documento
    Entonces conserva el original y su hash
    Y genera chunks deterministas con texto, jerarquía y referencia de origen
    Y activa una versión solo después de guardar todos sus artefactos
    Y marca el trabajo completed antes de confirmar el mensaje
    Y la salida exportable conserva el contrato de chunks del repositorio

  @PROC02
  Escenario: Recibir otra vez un mensaje ya completado
    Dado un trabajo completed cuyo mensaje volvió a entregarse
    Cuando un worker comprueba el estado durable
    Entonces confirma el mensaje sin crear otra versión ni duplicar chunks

  @PROC03
  Escenario: Recuperar un worker caído antes del commit
    Dado un worker que guardó parte de los artefactos y cayó antes del commit
    Cuando vence su concesión y otro worker obtiene un nuevo token
    Entonces el nuevo intento puede completar el mismo trabajo lógico
    Y los artefactos parciales no aparecen como versión activa
    Y los resultados se publican una sola vez

  @PROC04
  Escenario: Conservar una advertencia por imagen opcional ausente
    Dado un documento con texto principal suficiente y una imagen opcional declarada ausente
    Cuando se procesa el documento
    Entonces el trabajo puede terminar completed con advertencias
    Y el informe de procesamiento identifica la imagen y la causa de ausencia
    Y no se presenta esa imagen como descargada

  @PROC05
  Esquema del escenario: Separar errores permanentes
    Dado un trabajo cuya entrada presenta <error>
    Cuando el worker valida o extrae el contenido
    Entonces marca el trabajo failed con etapa y código de error
    Y no genera chunks ficticios ni activa una versión parcial
    Y conserva evidencia para revisión sin repetir indefinidamente el intento

    Ejemplos:
      | error                              |
      | un hash de archivo incorrecto      |
      | contenido principal sin texto      |
      | una respuesta de verificación web  |

  @PROC06
  Escenario: Agotar reintentos de un error transitorio
    Dado un fallo temporal de almacenamiento que persiste hasta el máximo de intentos
    Cuando se agota la política de reintentos con espera
    Entonces el trabajo termina failed y queda registrado para revisión
    Y los demás documentos pueden seguir procesándose

  @PROC07
  Escenario: Dividir una norma según su estructura
    Dado un HTML con capítulos, artículos, parágrafos y una tabla
    Cuando el parser extrae y limpia su contenido
    Entonces guarda esos elementos como bloques estructurados con su procedencia
    Cuando se aplica la estrategia normativa
    Entonces los chunks conservan el artículo y la jerarquía de sus bloques
    Y las unidades extensas se subdividen respetando el límite configurado

  @PROC08
  Escenario: Aplicar una estrategia de respaldo
    Dado un documento sin artículos ni parágrafos reconocibles
    Cuando se selecciona la estrategia de chunking
    Entonces se usan sus títulos y párrafos como límites preferidos
    Y se aplica división recursiva a las unidades que exceden el límite
    Y el resultado registra la estrategia utilizada

  @PROC09
  Esquema del escenario: Conservar la identidad de distintos tipos de norma
    Dado un documento de tipo <tipo> con órgano, número, año y URL de origen
    Cuando el worker genera sus chunks
    Entonces conserva la identidad y procedencia del documento en la metadata
    Y selecciona los límites de chunking según la estructura reconocida

    Ejemplos:
      | tipo       |
      | Acuerdo    |
      | Resolución |
      | Circular   |
      | Concepto   |

  @PROC10
  Escenario: Cambiar el chunking reutilizando la normalización
    Dado un documento normalizado cuyo hash y versión de limpieza siguen vigentes
    Cuando se ejecuta otra estrategia o versión del módulo de chunking
    Entonces reutiliza ese documento normalizado
    Y genera una nueva versión de chunks sin repetir la extracción ni la limpieza

  @PROC11
  Escenario: Cambiar la limpieza reutilizando la extracción
    Dado bloques extraídos cuyo hash y versión del parser siguen vigentes
    Cuando se ejecuta una nueva versión del módulo de limpieza
    Entonces reutiliza los bloques extraídos
    Y conserva los resultados de la nueva limpieza con su versión y procedencia
