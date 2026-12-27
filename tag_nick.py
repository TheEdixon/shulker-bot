"""Tag ECRxNick de Minecraft: valida el nick, arma el código con & y dibuja la vista previa (PNG)."""
import re
import struct
import zlib

# código -> (nombre, emoji, color)
COLORES = {
    "0": ("Negro", "⚫", 0x000000),
    "1": ("Azul oscuro", "🟦", 0x0000AA),
    "2": ("Verde oscuro", "🟩", 0x00AA00),
    "3": ("Turquesa", "💠", 0x00AAAA),
    "4": ("Rojo oscuro", "🟥", 0xAA0000),
    "5": ("Morado", "🟪", 0xAA00AA),
    "6": ("Dorado", "🟧", 0xFFAA00),
    "7": ("Gris", "🩶", 0xAAAAAA),
    "8": ("Gris oscuro", "◾", 0x555555),
    "9": ("Azul", "🔵", 0x5555FF),
    "a": ("Verde", "🟢", 0x55FF55),
    "b": ("Celeste", "🩵", 0x55FFFF),
    "c": ("Rojo", "🔴", 0xFF5555),
    "d": ("Rosado", "🩷", 0xFF55FF),
    "e": ("Amarillo", "🟡", 0xFFFF55),
    "f": ("Blanco", "⚪", 0xFFFFFF),
}
# (letra, color, negrita): igual para todo el team, no se personaliza.
TAG = (("E", "5", True), ("C", "d", True), ("R", "f", True), ("x", "0", False))

FONDO = (60, 63, 68)  # gris medio: sobre el fondo de Discord la x negra no se vería
MARGEN = 5

# Cada glifo son sus filas de arriba abajo; la octava baja de la línea (g, j, p, q, y, _).
GLIFOS = {letra: tuple(filas.split()) for letra, filas in {
    "A": ".###. #...# ##### #...# #...# #...# #...#",
    "B": "####. #...# ####. #...# #...# #...# ####.",
    "C": ".###. #...# #.... #.... #.... #...# .###.",
    "D": "####. #...# #...# #...# #...# #...# ####.",
    "E": "##### #.... ###.. #.... #.... #.... #####",
    "F": "##### #.... ###.. #.... #.... #.... #....",
    "G": ".#### #.... #..## #...# #...# #...# .###.",
    "H": "#...# #...# ##### #...# #...# #...# #...#",
    "I": "### .#. .#. .#. .#. .#. ###",
    "J": "....# ....# ....# ....# ....# #...# .###.",
    "K": "#...# #..#. ###.. #..#. #...# #...# #...#",
    "L": "#.... #.... #.... #.... #.... #.... #####",
    "M": "#...# ##.## #.#.# #...# #...# #...# #...#",
    "N": "#...# ##..# #.#.# #..## #...# #...# #...#",
    "O": ".###. #...# #...# #...# #...# #...# .###.",
    "P": "####. #...# ####. #.... #.... #.... #....",
    "Q": ".###. #...# #...# #...# #...# #..#. .##.#",
    "R": "####. #...# ####. #...# #...# #...# #...#",
    "S": ".#### #.... .###. ....# ....# #...# .###.",
    "T": "##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..",
    "U": "#...# #...# #...# #...# #...# #...# .###.",
    "V": "#...# #...# #...# #...# .#.#. .#.#. ..#..",
    "W": "#...# #...# #...# #...# #.#.# ##.## #...#",
    "X": "#...# .#.#. ..#.. .#.#. #...# #...# #...#",
    "Y": "#...# .#.#. ..#.. ..#.. ..#.. ..#.. ..#..",
    "Z": "##### ....# ...#. ..#.. .#... #.... #####",
    "a": "..... ..... .###. ....# .#### #...# .####",
    "b": "#.... #.... #.##. ##..# #...# #...# ####.",
    "c": "..... ..... .###. #...# #.... #...# .###.",
    "d": "....# ....# .##.# #..## #...# #...# .####",
    "e": "..... ..... .###. #...# ##### #.... .####",
    "f": "..## .#.. #### .#.. .#.. .#.. .#..",
    "g": "..... ..... .#### #...# #...# .#### ....# ####.",
    "h": "#.... #.... #.##. ##..# #...# #...# #...#",
    "i": "# . # # # # #",
    "j": "....# ..... ....# ....# ....# #...# #...# .###.",
    "k": "#... #... #..# #.#. ##.. #.#. #..#",
    "l": "#. #. #. #. #. #. .#",
    "m": "..... ..... ##.#. #.#.# #.#.# #...# #...#",
    "n": "..... ..... ####. #...# #...# #...# #...#",
    "o": "..... ..... .###. #...# #...# #...# .###.",
    "p": "..... ..... #.##. ##..# #...# ####. #.... #....",
    "q": "..... ..... .##.# #..## #...# .#### ....# ....#",
    "r": "..... ..... #.##. ##..# #.... #.... #....",
    "s": "..... ..... .#### #.... .###. ....# ####.",
    "t": ".#. .#. ### .#. .#. .#. ..#",
    "u": "..... ..... #...# #...# #...# #...# .####",
    "v": "..... ..... #...# #...# #...# .#.#. ..#..",
    "w": "..... ..... #...# #...# #.#.# #.#.# .####",
    "x": "..... ..... #...# .#.#. ..#.. .#.#. #...#",
    "y": "..... ..... #...# #...# #...# .#### ....# ####.",
    "z": "..... ..... ##### ...#. ..#.. .#... #####",
    "0": ".###. #...# #..## #.#.# ##..# #...# .###.",
    "1": "..#.. .##.. ..#.. ..#.. ..#.. ..#.. #####",
    "2": ".###. #...# ....# ..##. .#... #...# #####",
    "3": ".###. #...# ....# ..##. ....# #...# .###.",
    "4": "...## ..#.# .#..# #...# ##### ....# ....#",
    "5": "##### #.... ####. ....# ....# #...# .###.",
    "6": "..##. .#... #.... ####. #...# #...# .###.",
    "7": "##### #...# ....# ...#. ..#.. ..#.. ..#..",
    "8": ".###. #...# #...# .###. #...# #...# .###.",
    "9": ".###. #...# #...# .#### ....# ...#. .##..",
    "_": "..... ..... ..... ..... ..... ..... ..... #####",
}.items()}


def rgb(codigo_color: str) -> tuple[int, int, int]:
    return tuple(COLORES[codigo_color][2].to_bytes(3, "big"))


def limpiar_nick(texto: str) -> str | None:
    """El nick sin el tag, o None si no sirve en Minecraft (3-16 letras, números o _; sin espacios)."""
    nick = re.sub(r"^ecrx", "", texto.strip(), flags=re.IGNORECASE)
    return nick if re.fullmatch(r"[A-Za-z0-9_]{3,16}", nick) else None


def colores_team(nick: str) -> list[str]:
    """Estilo ECR: el nick en tres partes con los mismos colores que E, C y R."""
    base, extra = divmod(len(nick), 3)
    return [c for i, c in enumerate("5df") for _ in range(base + (i < extra))]


def codigo(nick: str, colores: list[str], negrita: bool) -> str:
    salida, previo = "", None
    for letra, color, gruesa in (*TAG, *((n, c, negrita) for n, c in zip(nick, colores))):
        if (color, gruesa) != previo:  # en Minecraft cambiar de color también quita la negrita
            salida += f"&{color}" + ("&l" if gruesa else "")
            previo = (color, gruesa)
        salida += letra
    return salida


def imagen(nick: str, colores: list[str], negrita: bool, escala: int = 6) -> bytes:
    frente, sombra, x = {}, {}, MARGEN
    for letra, color, gruesa in (*TAG, *((n, c, negrita) for n, c in zip(nick, colores))):
        filas = GLIFOS[letra]
        for y, fila in enumerate(filas, MARGEN):
            for px, punto in enumerate(fila, x):
                if punto == "#":
                    for bx in range(px, px + 1 + gruesa):
                        frente[bx, y] = rgb(color)
                        sombra[bx + 1, y + 1] = tuple(v // 4 for v in rgb(color))
        x += len(filas[0]) + gruesa + 1
    puntos = sombra | frente
    ancho, alto = x + MARGEN, 2 * MARGEN + 8
    datos = b"".join(
        (b"\0" + b"".join(bytes(puntos.get((px, y), FONDO)) * escala for px in range(ancho))) * escala
        for y in range(alto)
    )

    def trozo(tipo: bytes, cuerpo: bytes) -> bytes:
        return struct.pack(">I", len(cuerpo)) + tipo + cuerpo + struct.pack(">I", zlib.crc32(tipo + cuerpo))

    cabecera = struct.pack(">IIBBBBB", ancho * escala, alto * escala, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", cabecera) + trozo(b"IDAT", zlib.compress(datos)) + trozo(b"IEND", b"")
