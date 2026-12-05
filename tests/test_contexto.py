"""Pruebas del contexto de los chunks. Correr desde la raíz: python -m unittest discover tests -v"""
import unittest

from rag.buscar_simple_contexto import buscar
from rag.contexto import agregar_contexto, contexto_de
from rag.datos import cargar_chunks
from rag.verificar_cita import verificar_cita

CHUNKS = cargar_chunks()
CON_CONTEXTO = {c["id"]: c for c in agregar_contexto(CHUNKS)}


def ctx(n: int) -> str:
    return CON_CONTEXTO[f"acuerdo-008-2008-csu#art-{n}"]["contexto"]


class SeccionCorrecta(unittest.TestCase):
    """Cada artículo queda bajo su propio título, no bajo el del artículo anterior."""

    def test_primer_articulo(self):
        self.assertIn("Capítulo I: Del proceso de formación > De la calidad de estudiante", ctx(1))

    def test_articulo_antes_de_un_titulo_no_recibe_ese_titulo(self):
        # En los chunks de ejemplo, «DE LA INSCRIPCIÓN» quedó pegado al final del art. 7.
        self.assertIn("De la admisión", ctx(7))
        self.assertNotIn("inscripción", ctx(7))

    def test_primer_articulo_de_una_seccion(self):
        self.assertIn("De la inscripción", ctx(8))
        self.assertIn("De las cancelaciones", ctx(15))

    def test_articulo_en_medio_de_una_seccion(self):
        self.assertIn("De las cancelaciones", ctx(16))

    def test_capitulo_dos(self):
        self.assertIn("Capítulo II: De las distinciones y estímulos académicos", ctx(57))
        self.assertNotIn("Capítulo II", ctx(56))

    def test_lleva_norma_y_articulo(self):
        self.assertTrue(ctx(9).startswith("Acuerdo 008 de 2008 del CSU (Estatuto Estudiantil"))
        self.assertTrue(ctx(9).endswith("> Artículo 9"))

    def test_todos_los_chunks_tienen_capitulo(self):
        sin_capitulo = [id_ for id_, c in CON_CONTEXTO.items() if "Capítulo" not in c["contexto"]]
        self.assertEqual(sin_capitulo, [])


class TextoIntacto(unittest.TestCase):
    def test_texto_no_cambia(self):
        for original in CHUNKS:
            self.assertEqual(CON_CONTEXTO[original["id"]]["texto"], original["texto"])

    def test_no_modifica_los_chunks_originales(self):
        self.assertTrue(all("contexto" not in c for c in CHUNKS))

    def test_el_buscador_devuelve_el_texto_literal(self):
        for r in buscar("¿Cuántos créditos mínimos debo inscribir en posgrado?", 5):
            self.assertEqual(r["texto"], CON_CONTEXTO[r["id"]]["texto"])

    def test_el_contexto_no_sirve_como_cita(self):
        # El verificador mira solo `texto`: citar el encabezado no pasa.
        self.assertFalse(verificar_cita("Del proceso de formación > De la inscripción", ["acuerdo-008-2008-csu#art-9"]))


class CasosBorde(unittest.TestCase):
    def test_norma_sin_archivo_no_falla(self):
        chunk = {"id": "acuerdo-999-2099-csu#art-3", "norma": "Acuerdo 999", "jerarquia": "Artículo 3", "texto": "..."}
        self.assertEqual(contexto_de(chunk), "Acuerdo 999 > Artículo 3")

    def test_paragrafo_hereda_la_seccion_de_su_articulo(self):
        chunk = {"id": "acuerdo-008-2008-csu#art-15-par-1", "norma": "Acuerdo 008 de 2008 del CSU",
                 "jerarquia": "Artículo 15 > Parágrafo 1", "texto": "..."}
        self.assertIn("De las cancelaciones > Artículo 15 > Parágrafo 1", contexto_de(chunk))


if __name__ == "__main__":
    unittest.main()
