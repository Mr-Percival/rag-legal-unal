# Flujos

## Entradas individuales y por lote

```mermaid
flowchart TD
    O["Operador"] -->|Archivo y metadata| A["API v1 de ingesta"]
    O -->|source_id y prefix| B["API v1 de lotes"]
    A -->|Guardar original| S[("Almacén de archivos")]
    A --> R["Registro idempotente de documentos"]
    B --> L[("Lote durable y evento de inicio")]
    L --> E["Enumerador por páginas"]
    S -->|Originales y metadata| E
    E -->|Referencia inmutable| R
    E --> CP[("Vínculos y checkpoint del lote")]
    R --> T[("Trabajo y outbox")]
    T --> P["Publicador"]
    P --> Q["Cola por documento"]
    Q --> W["Workers con concurrencia limitada"]
    W --> N[("Documento limpio y estructurado")]
    N --> CH["Estrategia de chunking"]
    CH --> RES[("Chunks y resultado del trabajo")]
    RES --> ST["Progreso del lote y de cada documento"]
```

Los originales disponibles en una fuente registrada se procesan por referencia. La carga individual y el enumerador comparten las mismas reglas de idempotencia y procesamiento. El checkpoint y los vínculos se conservan en el catálogo; el enumerador pausa al alcanzar el límite de pendientes.

## Secuencia de un lote

```mermaid
sequenceDiagram
    actor O as Operador
    participant A as API v1
    participant C as Catálogo
    participant P as Publicador
    participant E as Enumerador
    participant S as Almacén de archivos
    participant Q as Cola
    participant W as Workers

    O->>A: POST /v1/batches + source_id + prefix + clave
    A->>A: Validar fuente y autorización
    A->>C: Transacción: lote + idempotencia + outbox
    C-->>A: Commit
    A-->>O: 202 + batch_id + Location
    P->>C: Leer evento de inicio
    P->>E: Entregar aviso del lote
    E->>C: Adquirir concesión y leer checkpoint
    par Enumeración progresiva
        loop Páginas mientras haya capacidad
            E->>S: Enumerar documentos principales y metadata
            S-->>E: Página de referencias
            E->>S: Conservar entradas inmutables y hashes
            E->>C: Transacción: trabajos, vínculos y outbox
            E->>C: Avanzar checkpoint con token vigente
        end
        E->>C: Cerrar descubrimiento y fijar total
    and Publicación y procesamiento
        loop Trabajos pendientes del lote
            P->>C: Leer eventos de documentos
            P->>Q: Publicar trabajos nuevos
            Q->>W: Entregar según capacidad disponible
            W->>W: Parsear, limpiar y crear chunks
            W->>S: Guardar artefactos completos
            W->>C: Confirmar versión y resultado
            W->>Q: Confirmar mensaje
        end
    end
    O->>A: GET /v1/batches/{batch_id}
    A->>C: Consultar recorrido y trabajos vinculados
    C-->>A: Estado y conteos
    A-->>O: 200 + progreso del lote
```

Los workers y la enumeración avanzan en paralelo; cada documento reutilizado conserva su trabajo existente. El lote termina cuando `discovery_complete` es verdadero y todos los elementos están resueltos. Un rechazo o fallo documental produce `completed_with_errors`; las advertencias se contabilizan por separado.

## Secuencia de aceptación y procesamiento

```mermaid
sequenceDiagram
    actor O as Cliente de carga
    participant A as API de ingesta
    participant F as Almacén de archivos
    participant C as Catálogo
    participant P as Publicador
    participant Q as Cola
    participant W as Worker

    O->>A: POST archivo + Idempotency-Key
    A->>A: Validar archivo y metadata
    A->>F: Guardar documento original
    F-->>A: Referencia durable y hash
    A->>C: Transacción: trabajo + idempotencia + outbox
    C-->>A: Commit
    A-->>O: 202 + job_id + Location

    P->>C: Leer eventos pendientes
    P->>Q: Publicar referencia del trabajo
    Q-->>P: Confirmar publicación
    P->>C: Marcar evento publicado

    Q->>W: Entregar mensaje
    W->>C: Adquirir concesión con token
    W->>F: Leer y verificar documento
    W->>W: Seleccionar parser y extraer bloques
    W->>F: Guardar bloques extraídos
    W->>W: Limpiar conservando estructura
    W->>F: Guardar documento normalizado
    W->>W: Seleccionar estrategia y crear chunks
    W->>F: Guardar artefactos de versión
    W->>C: Transacción: manifiesto + activar versión + completed
    C-->>W: Commit con token vigente
    W->>Q: Confirmar mensaje

    O->>A: GET estado del trabajo
    A->>C: Consultar trabajo
    C-->>A: Estado, versión y advertencias
    A-->>O: 200 + resultado
```

Si el publicador cae después de publicar y antes de registrar la confirmación, puede repetir el mensaje. Si el worker cae después del commit y antes del ACK, la siguiente entrega verifica `completed` y confirma sin repetir los efectos.

## Procesamiento y recuperación

```mermaid
flowchart TD
    T["Tomar mensaje y adquirir concesión"] --> V{"¿Trabajo completado?"}
    V -->|Sí| ACK["Confirmar mensaje"]
    V -->|No| I["Verificar integridad y estructura"]
    I --> E["Extraer contenido principal"]
    E --> TXT{"¿Hay texto extraíble?"}
    TXT -->|No| F["Fallo permanente y evidencia"]
    TXT -->|Sí| EX["Guardar bloques extraídos"]
    EX --> N["Limpiar preservando estructura normativa"]
    N --> NORMAL["Guardar bloques normalizados"]
    NORMAL --> STR["Elegir estrategia por estructura"]
    STR --> CH["Crear chunks con límite de tokens"]
    CH --> G["Guardar artefactos inmutables"]
    G --> COM["Commit de versión y estado"]
    COM --> ACK
    I -. Error .-> CL{"¿Es transitorio y quedan intentos?"}
    G -. Error .-> CL
    COM -. Error .-> CL
    CL -->|Sí| RE["Programar reintento con espera"]
    RE --> T
    CL -->|No| F
    F --> R["Registrar failed y enviar a revisión"]
```

Una imagen ausente permite completar **con advertencia** si el texto principal es suficiente y el recurso no es obligatorio. Falta de contenido principal, hash incorrecto o archivo ilegible son fallos permanentes. Los errores de extracción/chunking se registran con su etapa y no se repiten indefinidamente.

## Estados del trabajo

```mermaid
stateDiagram-v2
    [*] --> accepted: Archivo durable y commit del outbox
    accepted --> processing: Worker adquiere concesión
    processing --> completed: Commit de resultados
    processing --> retry_wait: Error transitorio con intentos disponibles
    retry_wait --> processing: Nueva entrega y concesión
    processing --> failed: Error permanente o intentos agotados
    completed --> [*]
    failed --> [*]
```

La pérdida de una concesión permite otro intento tras su vencimiento; el intento anterior no puede activar resultados. Un trabajo fallido no vuelve a `accepted`: una reingesta explícita crea o reutiliza el trabajo de la versión solicitada y mantiene la historia.
