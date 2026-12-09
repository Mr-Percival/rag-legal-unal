# ADR-0003 · Documento original y representación estructurada

- Estado: Propuesto
- Fecha: 2026-12-08

## Contexto

El corpus contiene documentos HTML con metadata y recursos asociados. El procesamiento debe separar el contenido normativo de la navegación y conservar su estructura para decidir los límites de los chunks.

## Decisión

Recibir el archivo original y su metadata en el endpoint de ingesta. Aplicar un parser según el formato, limpiar los bloques extraídos y persistir la extracción y la representación normalizada como artefactos separados antes del chunking. Conservar artículos, parágrafos, tablas, enlaces y marcas normativas con referencias al original.

Seleccionar la estrategia por estructura y configuración: artículos y parágrafos para normas; títulos, párrafos y división recursiva para contenido sin estructura normativa reconocible. El límite de tokens actúa como respaldo para unidades extensas. Los assets permanecen en el archivo del dataset con sus incidencias.

## Consecuencias

Cada documento puede procesarse de forma independiente. La representación normalizada permite inspeccionar la limpieza y ensayar estrategias de chunking sin perder el original. El trabajo registra parser, reglas de normalización y estrategia utilizados. Cada etapa puede ejecutarse por separado y reutilizar un artefacto compatible de la etapa anterior.

## Alternativas consideradas

Aplanar todo el HTML a texto al principio pierde información útil para el chunking. Exigir un contenedor de archivos como entrada añade empaquetado al cliente sin mejorar la extracción textual.

## Verificación

Escenarios `@PROC01`, `@PROC07`, `@PROC08` y `@BULK02` de [procesamiento](../features/procesamiento.feature) y [lotes](../features/lotes.feature). Ejemplos de implementaciones en [referencias](../referencias.md).
