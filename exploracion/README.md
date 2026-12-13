# Exploración del corpus

Notebooks para conocer los datos antes de tomar decisiones del pipeline. Leen el dataset extraído en `datos/ramon/` (ver [`docs/DATOS.md`](../docs/DATOS.md)).

| Notebook | Pregunta |
|---|---|
| `tamano_documentos.ipynb` | ¿Qué tan grandes son los documentos y los artículos? ¿Conviene embeber por documento o por artículo? |

## Cómo correrlos

```bash
uv venv .venv
uv pip install --python .venv/bin/python -r exploracion/requirements.txt
.venv/bin/jupyter lab exploracion/
```

Leer los ~32.700 documentos toma alrededor de un minuto.
