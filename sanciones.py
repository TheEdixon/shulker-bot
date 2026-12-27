"""Lee la página pública de sanciones de MineLatino: valida el nick y convierte la tabla en datos."""
import re
from html.parser import HTMLParser

URL = "https://minelatino.net/estadisticas/sanciones"
COLUMNAS = {"Jugador", "Tipo", "Motivo", "Servidor", "Fecha", "Estado"}


def nick_valido(nick: str) -> bool:
    """Nombre de cuenta de Java o de Bedrock (empieza por punto), sin el tag ECRx de /nick."""
    return bool(re.fullmatch(r"\.?[A-Za-z0-9_]{3,16}", nick)) and not nick.lower().startswith("ecrx")


class _Tabla(HTMLParser):
    def __init__(self):
        super().__init__()
        self.columnas, self.filas, self._celda, self._fecha = [], [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.filas.append([])
        elif tag in ("th", "td"):
            self._celda, self._fecha = [], dict(attrs).get("data-time")

    def handle_data(self, data):
        if self._celda is not None:
            self._celda.append(data)

    def handle_endtag(self, tag):
        if tag in ("th", "td") and self._celda is not None:
            texto = self._fecha or " ".join("".join(self._celda).split())
            (self.columnas if tag == "th" else self.filas[-1]).append(texto)
            self._celda = None


def leer_sanciones(pagina: str, nick: str) -> tuple[int, list[dict]]:
    """(total, sanciones de ese nick, la más nueva primero).

    ValueError si la página no tiene el formato esperado: así un cambio en la web no se confunde con «sin sanciones».
    """
    tabla = _Tabla()
    tabla.feed(pagina)
    encontrado = re.search(r"(\d[\d.,]*)\s+resultados?\s+para", pagina)
    if not encontrado or not COLUMNAS <= set(tabla.columnas):
        raise ValueError("la página de sanciones cambió de formato")
    total = int(re.sub(r"\D", "", encontrado[1]))
    filas = [f for f in (dict(zip(tabla.columnas, celdas)) for celdas in tabla.filas)
             if f.get("Jugador", "").lower() == nick.lower()]
    if total and not filas:
        raise ValueError(f"la página dice {total} resultados, pero no hay filas de {nick}")
    return total, [
        {"tipo": f["Tipo"], "motivo": f["Motivo"], "servidor": f["Servidor"],
         "fecha": int(f["Fecha"]) // 1000, "activa": f["Estado"] == "Activa"}
        for f in filas
    ]
