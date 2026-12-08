# Especificación de aceptación

Criterios de aceptación en Gherkin, con IDs estables para trazabilidad.

| Archivo | Comportamiento |
|---|---|
| [carga.feature](carga.feature) | Aceptación durable, idempotencia y validación de documentos |
| [procesamiento.feature](procesamiento.feature) | Chunks, recuperación y recursos ausentes |
| [reingesta.feature](reingesta.feature) | Versiones e intentos concurrentes |
| [lotes.feature](lotes.feature) | Lotes desde almacenamiento, checkpoint y control de presión |

Cada escenario se verifica contra el contrato HTTP y la persistencia. Los casos de caída introducen fallos en los límites indicados.

Referencia de sintaxis: [Gherkin · Cucumber](https://cucumber.io/docs/gherkin/reference/).
