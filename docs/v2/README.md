# Ingesta y procesamiento · v2

**Estado: propuesta para revisión.**

La API **v1** admite documentos individuales y lotes sobre una carpeta o prefijo registrado. Cada documento genera o reutiliza un trabajo durable. Los workers producen texto estructurado, metadata y chunks mediante una cola con concurrencia limitada.

| Lectura | Contenido |
|---|---|
| [Arquitectura](arquitectura.md) | Alcance, responsabilidades e invariantes |
| [Contratos](contratos.md) | Archivos, API, mensajes y salida |
| [Flujos](flujos.md) | Carga, procesamiento, secuencia y estados |
| [C4](c4.md) | Contexto, contenedores y componentes del worker |
| [Operación](operacion.md) | Carga masiva, recuperación y despliegue inicial |
| [ADR](adr/README.md) | Decisiones propuestas y consecuencias |
| [Features](features/README.md) | Criterios de aceptación en Gherkin |
| [Referencias](referencias.md) | Implementaciones y documentación de parsing y chunking |

## Funcionalidad

- Incluye carga de archivos, validación, conservación del original, extracción, limpieza, chunking, versionado y consulta del estado.
- Entrada individual: archivo original HTML, Markdown o texto plano junto con su metadata.
- Entrada masiva: lote sobre originales ya disponibles en una fuente registrada, con enumeración progresiva y checkpoint.
- La salida son chunks persistidos y exportables con metadata y referencias al original.
- Extracción, limpieza, chunking y persistencia son módulos independientes coordinados por el worker, con resultados intermedios versionados. Los assets permanecen asociados al original en el dataset.
- La metadata identifica tipo de norma, órgano, número, año, fuente y relaciones disponibles: acuerdos, resoluciones, circulares, conceptos y demás documentos del corpus.
