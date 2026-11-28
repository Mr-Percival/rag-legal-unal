"""Verificador de citas: comprueba por código que la cita literal del LLM existe en los chunks citados.

Uso:
    from rag.verificar_cita import verificar_cita
    verificar_cita("sumen tres (3) créditos como mínimo", ["acuerdo-008-2008-csu#art-9"])  # True

Regla: la cita debe aparecer como fragmento continuo del texto de alguno de los chunks
citados. Antes de comparar se normalizan los dos lados, de modo que se toleran diferencias
que no cambian el texto (espacios, saltos de línea, mayúsculas, comillas rectas o
tipográficas), pero no palabras ni números cambiados, agregados o quitados.
"""
import re
import unicodedata

from rag.datos import cargar_chunks

# Comillas tipográficas y angulares -> comillas rectas.
_COMILLAS = str.maketrans({
    "“": '"', "”": '"', "„": '"', "‟": '"', "«": '"', "»": '"', "″": '"',
    "‘": "'", "’": "'", "‚": "'", "‛": "'", "′": "'",
})
_ESPACIOS = re.compile(r"\s+")


def normalizar(texto: str) -> str:
    """Unifica la forma del texto sin cambiar sus palabras."""
    texto = unicodedata.normalize("NFC", texto)  # «é» como un solo carácter, venga como venga
    texto = texto.translate(_COMILLAS)
    texto = _ESPACIOS.sub(" ", texto)  # espacios, tabs, saltos de línea y espacios duros -> un espacio
    return texto.casefold().strip()


# Se carga una sola vez al importar, como buscar_simple.py.
_TEXTOS = {c["id"]: normalizar(c["texto"]) for c in cargar_chunks()}


def _en_limite_de_palabra(texto: str, inicio: int, fin: int) -> bool:
    """El fragmento texto[inicio:fin] no corta una palabra por la mitad."""
    antes_ok = inicio == 0 or not (texto[inicio - 1].isalnum() and texto[inicio].isalnum())
    despues_ok = fin == len(texto) or not (texto[fin - 1].isalnum() and texto[fin].isalnum())
    return antes_ok and despues_ok


def _aparece(cita: str, texto: str) -> bool:
    """La cita está en el texto como fragmento continuo y con palabras completas."""
    inicio = texto.find(cita)
    while inicio != -1:
        if _en_limite_de_palabra(texto, inicio, inicio + len(cita)):
            return True
        inicio = texto.find(cita, inicio + 1)
    return False


def verificar_cita(cita: str, ids_citados: list[str]) -> bool:
    """True si la cita literal aparece en alguno de los chunks citados."""
    if not isinstance(cita, str) or not ids_citados:
        return False
    cita_norm = normalizar(cita)
    if not cita_norm:
        return False
    return any(
        _aparece(cita_norm, _TEXTOS[id_])
        for id_ in ids_citados
        if isinstance(id_, str) and id_ in _TEXTOS
    )
