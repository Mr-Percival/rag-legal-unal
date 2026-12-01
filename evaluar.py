"""Mide los buscadores y las respuestas contra el examen.

Uso:
    python evaluar.py                          # todas las piezas que existan en rag/
    python evaluar.py rag.buscar_simple        # un buscador
    python evaluar.py rag.buscar_bm25 --k 5 --fallos
    python evaluar.py --guardar                # además agrega las filas a resultados.md

Un buscador es un módulo rag/buscar_*.py con buscar(pregunta, k).
Las respuestas se miden con rag.responder si existe; si no, con la pieza de
referencia rag.pipeline.responder_simple.
"""
import argparse
import importlib
import pkgutil
import sys
from datetime import date
from pathlib import Path

import rag
from rag.datos import cargar_preguntas

RESULTADOS = Path(__file__).resolve().parent / "resultados.md"


def acierta(id_recuperado: str, ids_correctos: list[str]) -> bool:
    """Acierta si es el artículo correcto o uno de sus parágrafos (art-12 o art-12-par-1)."""
    return any(id_recuperado == c or id_recuperado.startswith(c + "-") for c in ids_correctos)


def evaluar(buscar, k: int = 5) -> dict:
    preguntas = [p for p in cargar_preguntas() if p["tiene_sustento"]]
    aciertos, suma_rr, fallos = 0, 0.0, []
    aciertos_reales = n_reales = 0
    for p in preguntas:
        ids = [r["id"] for r in buscar(p["pregunta"], k)]
        posiciones = [i for i, id_ in enumerate(ids, start=1) if acierta(id_, p["ids_correctos"])]
        real = p.get("origen") == "real"
        n_reales += real
        if posiciones:
            aciertos += 1
            aciertos_reales += real
            suma_rr += 1 / posiciones[0]
        else:
            fallos.append(p)
    n = len(preguntas)
    return {
        "preguntas": n,
        "recall": aciertos / n,
        "mrr": suma_rr / n,
        "reales": f"{aciertos_reales}/{n_reales}",
        "fallos": fallos,
    }


def evaluar_respuestas(responder, buscar) -> dict:
    """Citas verificadas en las preguntas con sustento y abstenciones correctas en las que no lo tienen."""
    try:
        from rag.verificar_cita import verificar_cita
    except ImportError:
        verificar_cita = None
    preguntas = cargar_preguntas()
    con = [p for p in preguntas if p["tiene_sustento"]]
    sin = [p for p in preguntas if not p["tiene_sustento"]]

    citas_ok = cita_correcta = 0
    for p in con:
        r = responder(p["pregunta"], buscar)
        if r["sin_sustento"]:
            continue
        if verificar_cita and verificar_cita(r["cita_literal"], r["ids_citados"]):
            citas_ok += 1
        if any(acierta(i, p["ids_correctos"]) for i in r["ids_citados"]):
            cita_correcta += 1
    abstiene = sum(responder(p["pregunta"], buscar)["sin_sustento"] for p in sin)
    return {
        "cita_verificada": citas_ok / len(con) if verificar_cita else None,
        "cita_correcta": cita_correcta / len(con),
        "abstencion": abstiene / len(sin) if sin else None,
        "n_con": len(con),
        "n_sin": len(sin),
    }


def buscadores() -> list[str]:
    return sorted(
        f"rag.{m.name}" for m in pkgutil.iter_modules(rag.__path__) if m.name.startswith("buscar_")
    )


def pct(x) -> str:
    return "—" if x is None else f"{x:.1%}"


def guardar(filas: list[str]) -> None:
    nuevo = not RESULTADOS.exists()
    with open(RESULTADOS, "a", encoding="utf-8", newline="\n") as f:
        if nuevo:
            f.write("# Resultados\n\nCada fila la escribe `python evaluar.py --guardar`.\n\n")
        f.write(f"\n## {date.today().isoformat()}\n\n")
        f.write("| Pieza | recall@k | MRR | Reales | Cita verificada | Cita correcta | Abstención |\n")
        f.write("|---|---|---|---|---|---|---|\n")
        f.writelines(fila + "\n" for fila in filas)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("modulo", nargs="?", help="por ejemplo rag.buscar_bm25; sin módulo mide todas las piezas")
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--fallos", action="store_true", help="lista las preguntas que no acertó")
    ap.add_argument("--guardar", action="store_true", help="agrega las filas a resultados.md")
    args = ap.parse_args()

    filas = []
    for nombre in [args.modulo] if args.modulo else buscadores():
        try:
            buscar = importlib.import_module(nombre).buscar
        except Exception as e:  # una pieza rota no tumba la medición de las demás
            print(f"{nombre}: no se pudo cargar ({type(e).__name__}: {e})")
            continue
        r = evaluar(buscar, args.k)
        print(f"{nombre}: recall@{args.k} = {r['recall']:.1%} | MRR = {r['mrr']:.3f} "
              f"| reales {r['reales']} | {r['preguntas']} preguntas")
        filas.append(f"| `{nombre}` | {r['recall']:.1%} | {r['mrr']:.3f} | {r['reales']} | | | |")
        if args.fallos:
            for p in r["fallos"]:
                print(f"  {p['id']} {p['ids_correctos']}: {p['pregunta']}")

    if not args.modulo:
        try:
            responder, nombre = importlib.import_module("rag.responder").responder, "rag.responder"
        except ImportError:
            from rag.pipeline import responder_simple as responder
            nombre = "rag.pipeline.responder_simple"
        from rag.buscar_simple import buscar
        r = evaluar_respuestas(responder, buscar)
        print(f"{nombre} (con buscar_simple): cita verificada = {pct(r['cita_verificada'])} "
              f"| cita del artículo correcto = {pct(r['cita_correcta'])} ({r['n_con']} con sustento) "
              f"| abstención correcta = {pct(r['abstencion'])} ({r['n_sin']} sin sustento)")
        filas.append(f"| `{nombre}` | | | | {pct(r['cita_verificada'])} | {pct(r['cita_correcta'])} | {pct(r['abstencion'])} |")

    if args.guardar:
        guardar(filas)
        print(f"Guardado en {RESULTADOS.name}")


if __name__ == "__main__":
    main()
