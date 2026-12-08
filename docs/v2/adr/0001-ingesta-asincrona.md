# ADR-0001 · Ingesta asíncrona con aceptación durable

- Estado: Propuesto
- Fecha: 2026-12-08

## Contexto

La carga masiva tiene tiempos de procesamiento variables. Mantener abierta la petición hasta terminar acopla la API a CPU, memoria y fallos de cada documento. Registrar un trabajo y publicarlo directamente en la cola son dos escrituras que pueden fallar por separado.

## Decisión

Para documentos individuales, la API stateless conserva el archivo y registra trabajo, idempotencia y outbox en una transacción antes de devolver `202`. Para lotes, confirma la solicitud y su evento de inicio; el enumerador registra los documentos en segundo plano. Un publicador entrega las referencias a una cola durable. Workers con concurrencia limitada procesan un documento por trabajo, con entrega al menos una vez, concesiones y reintentos acotados.

## Consecuencias

La aceptación sobrevive a caídas de la cola y el trabajo pesado escala por separado. Se requieren outbox, publicador, seguimiento de trabajos y limpieza de archivos huérfanos. Los mensajes pueden repetirse; los efectos deben ser idempotentes. No se promete semántica de ejecución exactamente una vez.

## Alternativas consideradas

Procesar en la petición HTTP limita el rendimiento y complica los timeouts. Una tarea en memoria después del `202` se pierde al reiniciar. Publicar sin outbox deja una ventana de pérdida entre catálogo y cola.

## Verificación

Escenarios `@ING01`, `@ING03`, `@PROC02` y `@PROC03` de [carga](../features/carga.feature) y [procesamiento](../features/procesamiento.feature).
