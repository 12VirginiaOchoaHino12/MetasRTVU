import unittest
from datetime import date

from rtvu.textos import (
    fecha_espanol,
    reemplazar_variables,
    EMOJIS_NUMEROS,
)


class TestFechaEspanol(unittest.TestCase):
    def test_fecha_known_weekday(self):
        # 2026-12-05 es sábado
        fecha = date(2026, 12, 5)
        self.assertEqual(fecha_espanol(fecha), "Sábado, 5 de diciembre de 2026")

    def test_fecha_enero(self):
        fecha = date(2026, 1, 1)
        self.assertEqual(fecha_espanol(fecha), "Jueves, 1 de enero de 2026")


class TestReemplazarVariables(unittest.TestCase):
    def test_solo_fecha(self):
        texto = "Hola {fecha} mundo"
        resultado = reemplazar_variables(texto, fecha=date(2026, 12, 5))
        self.assertEqual(resultado, "Hola Sábado, 5 de diciembre de 2026 mundo")

    def test_solo_enlace(self):
        texto = "Visita {enlace} hoy"
        resultado = reemplazar_variables(texto, enlace="https://rtvu.uto")
        self.assertEqual(resultado, "Visita https://rtvu.uto hoy")

    def test_fecha_y_enlace(self):
        texto = "{fecha} - {enlace}"
        resultado = reemplazar_variables(
            texto, fecha=date(2026, 3, 1), enlace="https://ejemplo.com"
        )
        self.assertEqual(
            resultado, "Domingo, 1 de marzo de 2026 - https://ejemplo.com"
        )

    def test_sin_variables(self):
        texto = "Texto sin placeholders"
        resultado = reemplazar_variables(texto)
        self.assertEqual(resultado, texto)

    def test_no_alterar_resto(self):
        texto = "A {fecha} B {otro} C {enlace} D"
        resultado = reemplazar_variables(
            texto, fecha=date(2026, 12, 5), enlace="http://x"
        )
        self.assertEqual(
            resultado,
            "A Sábado, 5 de diciembre de 2026 B {otro} C http://x D",
        )


class TestEmojisNumeros(unittest.TestCase):
    def test_lista_completa(self):
        esperados = [
            "0️⃣", "1️⃣", "2️⃣", "3️⃣", "4️⃣",
            "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟",
        ]
        self.assertEqual(EMOJIS_NUMEROS, esperados)

    def test_longitud(self):
        self.assertEqual(len(EMOJIS_NUMEROS), 11)


if __name__ == "__main__":
    unittest.main()
