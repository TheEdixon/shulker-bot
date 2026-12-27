"""Pruebas del tag ECRxNick. Ejecutar: python -m unittest test_tag_nick"""
import string
import struct
import unittest
import zlib

import tag_nick as t


def pixeles(png: bytes) -> tuple[int, int, set]:
    """(ancho, alto, colores usados) de un PNG RGB de 8 bits sin filtro."""
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    ancho, alto = struct.unpack(">II", png[16:24])
    largo = struct.unpack(">I", png[33:37])[0]
    datos = zlib.decompress(png[41:41 + largo])
    paso = 1 + ancho * 3
    assert len(datos) == paso * alto
    return ancho, alto, {
        tuple(datos[y * paso + 1 + x * 3:y * paso + 4 + x * 3]) for y in range(alto) for x in range(ancho)
    }


class Codigo(unittest.TestCase):
    def test_estilo_ecr_es_igual_a_la_captura(self):
        self.assertEqual(
            t.codigo("TheEdixon", t.colores_team("TheEdixon"), True),
            "&5&lE&d&lC&f&lR&0x&5&lThe&d&lEdi&f&lxon",
        )

    def test_reparte_facundosms_como_en_el_juego(self):
        self.assertEqual(t.colores_team("FacundoSMS"), list("5555dddfff"))

    def test_letra_por_letra(self):
        self.assertTrue(t.codigo("Rhyko", list("fe6c4"), True).endswith("&0x&f&lR&e&lh&6&ly&c&lk&4&lo"))

    def test_sin_negrita_no_cambia_el_tag(self):
        self.assertEqual(t.codigo("Ana", list("aaa"), False), "&5&lE&d&lC&f&lR&0x&aAna")

    def test_el_peor_caso_cabe_en_el_chat(self):
        self.assertLessEqual(len("/nick " + t.codigo("a" * 16, list("ab" * 8), True)), 256)


class Nick(unittest.TestCase):
    def test_acepta(self):
        for nick in ("Ana", "Sofy_1012", "a" * 16):
            self.assertEqual(t.limpiar_nick(nick), nick)

    def test_quita_el_tag_si_ya_lo_escribio(self):
        self.assertEqual(t.limpiar_nick("ECRxTheEdixon"), "TheEdixon")
        self.assertEqual(t.limpiar_nick(" ecrxAna "), "Ana")

    def test_rechaza(self):
        for nick in ("", "ab", "The Edixon", "Peña", "a" * 17, "a&lb", "Ana\n1", "ECRxab"):
            self.assertIsNone(t.limpiar_nick(nick), nick)


class Imagen(unittest.TestCase):
    def test_todas_las_letras_tienen_dibujo_distinto(self):
        validas = string.ascii_letters + string.digits + "_"
        self.assertEqual(set(t.GLIFOS), set(validas))
        self.assertEqual(len(set(t.GLIFOS.values())), len(validas))
        self.assertTrue(all("#" in "".join(g) for g in t.GLIFOS.values()))

    def test_png_con_los_colores_elegidos(self):
        _, _, colores = pixeles(t.imagen("Ana", list("ac9"), True))
        for c in "5df0ac9":
            self.assertIn(t.rgb(c), colores)

    def test_la_negrita_ensancha(self):
        self.assertGreater(pixeles(t.imagen("Ana", list("aaa"), True))[0], pixeles(t.imagen("Ana", list("aaa"), False))[0])


if __name__ == "__main__":
    unittest.main()
