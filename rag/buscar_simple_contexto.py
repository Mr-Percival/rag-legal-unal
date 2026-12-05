"""buscar_simple con contexto: igual que rag/buscar_simple.py, pero indexa `contexto + texto`.

Sirve para medir si el contexto (norma, capítulo, sección) sube recall@5:
    python evaluar.py rag.buscar_simple
    python evaluar.py rag.buscar_simple_contexto

Devuelve el `texto` literal del chunk, no el contexto: lo que se cita no cambia.
"""
import re

from rag.contexto import agregar_contexto
from rag.datos import cargar_chunks

_CHUNKS = agregar_contexto(cargar_chunks())


def _palabras(texto: str) -> set[str]:
    return set(re.findall(r"\w+", texto.lower()))


_INDICE = [(_palabras(c["contexto"] + "\n" + c["texto"]), c) for c in _CHUNKS]


def buscar(pregunta: str, k: int = 5) -> list[dict]:
    consulta = _palabras(pregunta)
    puntuados = sorted(
        ((len(consulta & palabras), c) for palabras, c in _INDICE),
        key=lambda par: par[0],
        reverse=True,
    )
    return [{"id": c["id"], "puntaje": p, "texto": c["texto"]} for p, c in puntuados[:k]]
