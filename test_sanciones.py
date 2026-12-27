"""Pruebas del lector de sanciones con una página inventada. Ejecutar: python -m unittest test_sanciones"""
import unittest

import sanciones as s


def fila(nick, tipo="Ban", motivo="Uso de hacks", estado="Activa", fecha=1798347981851):
    return f"""<tr><td><span class="sanction-id">#1</span></td><td><div class="player-name"> {nick} </div></td>
    <td><span class="type-pill"> {tipo} </span></td><td title="{motivo}">{motivo}</td><td>Consola</td><td>kitpvp</td>
    <td class="local-litebans-date" data-time="{fecha}">—</td><td><span> {estado} </span></td><td><a href="/x">Ver</a></td></tr>"""


def pagina(total, *filas, columnas="ID Jugador Tipo Motivo Staff Servidor Fecha Estado"):
    cabecera = "".join(f"<th>{c}</th>" for c in columnas.split()) + "<th></th>"
    cuerpo = "".join(filas) or '<tr><td colspan="9">No se encontraron sanciones.</td></tr>'
    return (
        f"<html><div>\n {total}\n resultados\n para “x”</div>"
        f"<table><thead><tr>{cabecera}</tr></thead><tbody>{cuerpo}</tbody></table></html>"
    )


class Leer(unittest.TestCase):
    def test_lee_cada_sancion(self):
        total, filas = s.leer_sanciones(pagina(2, fila("Ana", motivo="Fly &amp; m&aacute;s"), fila("Ana", "Kick", estado="Ejecutado")), "Ana")
        self.assertEqual(total, 2)
        self.assertEqual(filas[0], {"tipo": "Ban", "motivo": "Fly & más", "servidor": "kitpvp", "fecha": 1798347981, "activa": True})
        self.assertFalse(filas[1]["activa"])

    def test_no_distingue_mayusculas(self):
        self.assertEqual(len(s.leer_sanciones(pagina(1, fila("AnA")), "aNa")[1]), 1)

    def test_sin_sanciones(self):
        self.assertEqual(s.leer_sanciones(pagina(0), "Ana"), (0, []))

    def test_total_con_miles(self):
        self.assertEqual(s.leer_sanciones(pagina("1.024", fila("Ana")), "Ana")[0], 1024)

    def test_nunca_dice_limpio_si_la_pagina_cambio(self):
        for rota in ("<html>Mantenimiento</html>", pagina(3), pagina(1, fila("Otro")),
                     pagina(1, fila("Ana"), columnas="ID Player Tipo Motivo Staff Servidor Fecha Estado")):
            with self.assertRaises(ValueError):
                s.leer_sanciones(rota, "Ana")


class Nick(unittest.TestCase):
    def test_acepta_java_y_bedrock(self):
        for nick in ("Ana", "Sofy_1012", "a" * 16, ".Rotsus"):
            self.assertTrue(s.nick_valido(nick), nick)

    def test_rechaza(self):
        for nick in ("", "ab", "The Edixon", "Peña", "a" * 17, "ECRxAna", "ecrxAna", "..Ana", "Ana\n"):
            self.assertFalse(s.nick_valido(nick), nick)


if __name__ == "__main__":
    unittest.main()
