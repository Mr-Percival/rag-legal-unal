# ADR-0004 · Alcance hasta chunks y despliegue portable

- Estado: Propuesto
- Fecha: 2026-12-08

## Contexto

La responsabilidad actual es ingesta y procesamiento. El proveedor cloud y las herramientas de ejecución, persistencia y mensajería todavía no se han elegido. El presupuesto inicial es limitado.

## Decisión

Definir contratos para API, almacenamiento de archivos, catálogo transaccional, cola, publicador y workers sin productos específicos. Permitir un despliegue inicial en una sola máquina con procesos separados y datos durables, conservando la opción de mover cada responsabilidad a un servicio administrado.

La entrega termina en chunks versionados y exportables con metadata. No incorpora embeddings, índice vectorial, búsqueda, generación con LLM ni OCR. Las futuras integraciones consumirán una versión completada mediante un contrato adicional.

## Consecuencias

El equipo puede comparar proveedores con mediciones del lote de ensayo sin rediseñar los flujos. Aún debe elegir herramientas y configurar límites, respaldo, autenticación y observabilidad antes de implementar o desplegar.

## Alternativas consideradas

Fijar servicios de un proveedor ahora anticiparía decisiones de coste y operación sin mediciones. Incorporar todo el RAG ampliaría la propuesta más allá de la responsabilidad acordada.

## Verificación

Los [diagramas C4](../c4.md) mantienen nombres genéricos. `@PROC01` y `@RE04` verifican la salida y el versionado del pipeline, sin pasos de inferencia o indexación.
