# ADR-0005 · Lotes desde fuentes registradas

- Estado: Propuesto
- Fecha: 2026-12-08

## Contexto

El dataset completo ya puede estar disponible en una carpeta o prefijo del almacenamiento de procesamiento. Su carga exige controlar enumeración, presión de trabajo, reanudación y resultados por documento.

## Decisión

La API v1 admite carga individual por archivo e inicio de lotes sobre una fuente registrada. El lote se acepta de forma durable y se enumera en segundo plano por páginas, con concesión, checkpoint y límite de pendientes. Cada entrada conserva una referencia inmutable y usa el mismo registro idempotente de trabajos que la carga individual.

La configuración de la fuente selecciona una representación principal por documento. El lote conserva vínculos a trabajos creados o reutilizados, rechazos de registro y versión del pipeline. Su resultado final reúne el recorrido completo y los estados de sus documentos.

## Consecuencias

Los originales disponibles se procesan por referencia. La memoria del recorrido y la concurrencia de procesamiento se limitan por separado. Se requieren fuentes autorizadas, checkpoints y seguimiento del lote. Un nuevo lote puede reutilizar resultados completos y procesar solo las versiones nuevas.

## Alternativas consideradas

Subir cada archivo mediante el endpoint individual sirve para fuentes externas al almacenamiento y documentos nuevos. Recorrer toda la carpeta dentro de una petición HTTP prolonga la respuesta y acopla su disponibilidad al tamaño del corpus. Cargar el listado completo en memoria impide mantener un uso acotado de recursos.

## Verificación

Escenarios `@BULK01`, `@BULK02`, `@BULK03`, `@BULK06`, `@BULK07` y `@BULK09` de [lotes](../features/lotes.feature).
