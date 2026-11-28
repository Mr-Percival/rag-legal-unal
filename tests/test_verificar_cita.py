"""Pruebas del verificador de citas. Correr desde la raíz: python -m unittest discover tests -v"""
import unittest

from rag.verificar_cita import normalizar, verificar_cita

ART_9 = "acuerdo-008-2008-csu#art-9"
ART_10 = "acuerdo-008-2008-csu#art-10"
ART_15 = "acuerdo-008-2008-csu#art-15"

# Fragmento copiado tal cual del artículo 9.
CITA_ART_9 = "deberán inscribir asignaturas o actividades académicas que sumen tres (3) créditos como mínimo."


class CitasQueDebenPasar(unittest.TestCase):
    def test_cita_exacta(self):
        self.assertTrue(verificar_cita(CITA_ART_9, [ART_9]))

    def test_articulo_completo_desde_el_inicio(self):
        self.assertTrue(verificar_cita("ARTÍCULO 9. En cada período académico", [ART_9]))

    def test_mayusculas_distintas(self):
        self.assertTrue(verificar_cita(CITA_ART_9.upper(), [ART_9]))

    def test_espacios_y_saltos_de_linea_distintos(self):
        cita = "deberán   inscribir\nasignaturas o\tactividades académicas que sumen tres (3)  créditos"
        self.assertTrue(verificar_cita(cita, [ART_9]))

    def test_cita_que_cruza_parrafos(self):
        # En el chunk hay "\n\n" entre el final del artículo y el parágrafo.
        cita = "con un número inferior de créditos, previa solicitud justificada del estudiante. Ver Acuerdo 230"
        self.assertTrue(verificar_cita(cita, [ART_10]))

    def test_espacios_sobrantes_al_borde(self):
        self.assertTrue(verificar_cita("  \n" + CITA_ART_9 + "  ", [ART_9]))

    def test_comillas_tipograficas_en_la_cita(self):
        # Si el LLM envuelve un término entre comillas que el chunk no tiene, ya no es literal...
        self.assertFalse(verificar_cita("sumen “tres (3)” créditos", [ART_9]))
        # ...pero comillas rectas y tipográficas valen lo mismo entre sí.
        self.assertEqual(normalizar("“hola” ‘mundo’ «x»"), normalizar('"hola" \'mundo\' "x"'))

    def test_basta_con_uno_de_los_ids_citados(self):
        self.assertTrue(verificar_cita(CITA_ART_9, [ART_15, "id-que-no-existe", ART_9]))

    def test_tildes_en_forma_descompuesta(self):
        # "é" como "e" + tilde combinable (pasa al copiar de algunos PDF o editores).
        cita = "deberán inscribir".replace("á", "á")
        self.assertTrue(verificar_cita(cita, [ART_9]))


class CitasQueNoDebenPasar(unittest.TestCase):
    def test_numero_cambiado(self):
        cita = CITA_ART_9.replace("tres (3)", "cuatro (4)")
        self.assertFalse(verificar_cita(cita, [ART_9]))

    def test_palabra_agregada(self):
        cita = CITA_ART_9.replace("sumen tres", "sumen al menos tres")
        self.assertFalse(verificar_cita(cita, [ART_9]))

    def test_palabra_quitada(self):
        cita = CITA_ART_9.replace("asignaturas o actividades", "asignaturas actividades")
        self.assertFalse(verificar_cita(cita, [ART_9]))

    def test_palabra_cambiada(self):
        cita = CITA_ART_9.replace("deberán", "podrán")
        self.assertFalse(verificar_cita(cita, [ART_9]))

    def test_parafrasis(self):
        self.assertFalse(verificar_cita("Los de posgrado deben inscribir mínimo 3 créditos.", [ART_9]))

    def test_cita_real_pero_de_otro_articulo(self):
        self.assertFalse(verificar_cita(CITA_ART_9, [ART_10]))

    def test_palabra_cortada_al_final(self):
        # "crédito" está dentro de "créditos", pero la cita corta la palabra.
        self.assertFalse(verificar_cita("sumen tres (3) crédito", [ART_9]))

    def test_palabra_cortada_al_inicio(self):
        self.assertFalse(verificar_cita("ditos como mínimo", [ART_9]))

    def test_cita_con_puntos_suspensivos(self):
        self.assertFalse(verificar_cita("deberán inscribir ... créditos como mínimo", [ART_9]))


class CasosBorde(unittest.TestCase):
    def test_cita_vacia(self):
        self.assertFalse(verificar_cita("", [ART_9]))

    def test_cita_solo_espacios(self):
        self.assertFalse(verificar_cita("   \n\t ", [ART_9]))

    def test_cita_none(self):
        self.assertFalse(verificar_cita(None, [ART_9]))

    def test_id_inexistente(self):
        self.assertFalse(verificar_cita(CITA_ART_9, ["acuerdo-999-2099-csu#art-1"]))

    def test_sin_ids(self):
        self.assertFalse(verificar_cita(CITA_ART_9, []))

    def test_ids_none(self):
        self.assertFalse(verificar_cita(CITA_ART_9, None))


if __name__ == "__main__":
    unittest.main()
