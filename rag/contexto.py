"""Contexto de cada chunk: norma, capítulo y sección bajo los que está su artículo.

Uso:
    python -m rag.contexto                  # muestra el contexto de algunos chunks

El contexto va en un campo aparte, `contexto`, y no toca `texto`: los buscadores
pueden indexar `contexto + texto`, pero lo que se cita y se verifica sigue siendo
el `texto` literal de la norma.

Los títulos se leen de la norma en Markdown (datos/normas/<norma>.md), no del
chunk, porque en los chunks de ejemplo cada título de sección quedó pegado al
final del artículo anterior.
"""
import re
from functools import cache
from pathlib import Path

from rag.datos import RAIZ, cargar_chunks

NORMAS = RAIZ / "datos" / "normas"

_CAPITULO = re.compile(r"^CAPÍTULO\s+([IVXLC]+)\b")
_ARTICULO = re.compile(r"^ARTÍCULO\s+(\d+)\b")
_ART_DEL_ID = re.compile(r"#art-(\d+)")


def _es_titulo(linea: str) -> bool:
    """Títulos como «DE LA INSCRIPCIÓN» o «DEL GRADO»: una línea corta, toda en mayúsculas."""
    return (
        linea.startswith(("DE ", "DEL "))
        and linea == linea.upper()
        and len(linea) < 80
        and not linea.endswith(".")
    )


def _frase(titulo: str) -> str:
    """«DE LA INSCRIPCIÓN» -> «De la inscripción»."""
    return titulo.capitalize()


def _leer_ficha(lineas: list[str]) -> tuple[dict, list[str]]:
    """Separa la ficha YAML de arriba (entre líneas «---») del cuerpo de la norma."""
    ficha = {}
    if lineas and lineas[0].strip() == "---":
        fin = lineas.index("---", 1) if "---" in lineas[1:] else 0
        for linea in lineas[1:fin]:
            clave, _, valor = linea.partition(":")
            ficha[clave.strip()] = valor.strip()
        lineas = lineas[fin + 1:]
    return ficha, lineas


@cache
def estructura(ruta: Path) -> tuple[dict, dict[int, dict]]:
    """Lee una norma y devuelve (ficha, {número de artículo: {"capitulo": ..., "seccion": ...}})."""
    lineas = [l.strip() for l in ruta.read_text(encoding="utf-8").splitlines()]
    ficha, cuerpo = _leer_ficha(lineas)

    articulos = {}
    capitulo = seccion = ""
    esperando_nombre_capitulo = False
    for linea in cuerpo:
        if not linea:
            continue
        if m := _CAPITULO.match(linea):
            capitulo, seccion = f"Capítulo {m.group(1)}", ""
            esperando_nombre_capitulo = True
        elif _es_titulo(linea) and capitulo:
            if esperando_nombre_capitulo:  # la primera línea en mayúsculas es el nombre del capítulo
                capitulo = f"{capitulo}: {_frase(linea)}"
                esperando_nombre_capitulo = False
            else:
                seccion = _frase(linea)
        elif m := _ARTICULO.match(linea):
            articulos.setdefault(int(m.group(1)), {"capitulo": capitulo, "seccion": seccion})
    return ficha, articulos


def contexto_de(chunk: dict) -> str:
    """«Acuerdo 008 de 2008 del CSU (Estatuto Estudiantil...) > Capítulo I: ... > De la inscripción > Artículo 9»."""
    id_norma = chunk["id"].split("#")[0]
    ruta = NORMAS / f"{id_norma}.md"
    ficha, articulos = estructura(ruta) if ruta.exists() else ({}, {})

    norma = chunk.get("norma", id_norma)
    if ficha.get("tema"):
        norma = f"{norma} ({ficha['tema']})"

    m = _ART_DEL_ID.search(chunk["id"])
    lugar = articulos.get(int(m.group(1)), {}) if m else {}

    partes = [norma, lugar.get("capitulo", ""), lugar.get("seccion", ""), chunk.get("jerarquia", "")]
    return " > ".join(p for p in partes if p)


def agregar_contexto(chunks: list[dict]) -> list[dict]:
    """Copia de los chunks con el campo `contexto`. `texto` queda igual."""
    return [{**c, "contexto": contexto_de(c)} for c in chunks]


if __name__ == "__main__":
    for c in agregar_contexto(cargar_chunks())[::8]:
        print(f"{c['id']}\n    {c['contexto']}\n")
