import os
import asyncio
import io
import json
import sqlite3
import discord
import shutil
import unicodedata
import aiohttp
import sanciones
import tag_nick
from zoneinfo import ZoneInfo
from datetime import date, timedelta, datetime
from urllib.parse import quote
from discord.ext import commands, tasks

# ===============================
# CONFIGURACIÓN
# ===============================
FORM_CHANNEL_ID = 1465764092978532547
RANKING_CHANNEL_ID = 1468791225619320894
END_CHANNEL_ID = 1462316362515873947
PROGRESS_CHANNEL_ID = 1478948711995412702
STATS_PANEL_CHANNEL_ID = 1495791333095506035

# ===============================
# NUEVO SISTEMA END APORTADA
# ===============================
END_APORTE_FORM_CHANNEL_ID = 1482278081552187435
END_APORTE_RANKING_CHANNEL_ID = 1482278329871503461
END_APORTE_REVIEW_CHANNEL_ID = 1482278518552530955

# Canal opcional para logs del staff
# Pon 0 si no quieres usarlo
STAFF_LOG_CHANNEL_ID = 1462316363552133202

# ===============================
# CANALES NUEVOS (ISLA SECUNDARIA + EVENTO)
# ===============================
SECUNDARIA_RANKING_CHANNEL_ID = 1531562565287673856
EVENTO_RANKING_CHANNEL_ID = 1531562510040305715

# Canal staff para panel de stock de End en almacén (pon el ID real)
# Si queda en 0, igual funcionan los comandos !stock*
STOCK_CHANNEL_ID = 1534806401606484149

# Canal público de cumpleaños del team (pon el ID real)
BIRTHDAY_CHANNEL_ID = 1534821447141294080

# ===============================
# LABORES DEL TEAM (cada miembro elige hasta 2)
# ===============================
FUNCIONES_CHANNEL_ID = 1535185391727157398  # canal ⛏️・elige-tu-funcion (panel de labores)
ROLE_MINERO_ID = 1535184004721156166        # se reutiliza como "Aportador de End"
ROLE_OBRERO_ID = 1535184284938149888        # se reutiliza como "Colocador de End"
ROLE_CONSTRUCTOR_ID = 1535184214448799864   # se reutiliza como "Expansión"

# Canal público de reglas del team (pon el ID real de #reglas)
RULES_CHANNEL_ID = 1462316362004434978

# ===============================
# ROLES BASE DEL TEAM
# ===============================
ROLE_STAFF_ID = 1482258859635511407     # aprueba revisiones / ECR
ROLE_ECR_ID = 1468591940391014440       # miembro del team: acceso a lo básico
ROLE_INVITADO_ID = 1568095795524407440  # solo ve la sección INVITADOS

# key -> (emoji, nombre, descripción, modo)   modo: auto | reporte | pase
LABORES = {
    "colocador": ("🧱", "Colocador de End", "Coloca End en las islas", "auto"),
    "aportador": ("⛏️", "Aportador de End", "Farmea End y la aporta al almacén", "auto"),
    "pases_mineria": ("🎟️", "Pases · Minería", "Compite en el top de bloques minados del pase", "pase"),
    "pases_mobs": ("⚔️", "Pases · Mobs", "Compite en el top de mobs en mazmorra del pase", "pase"),
    "decoracion": ("🎨", "Decoración", "Decora y le da vida a la isla", "reporte"),
    "expansion": ("🏗️", "Expansión", "Construye y expande la isla", "reporte"),
    "parcelas": ("🗺️", "Parcelas", "Ordena y planifica las parcelas a llenar", "reporte"),
    "eventos": ("🎉", "Eventos", "Planifica eventos para el team", "reporte"),
}
LABORES_ROLES_EXISTENTES = {
    "colocador": ROLE_OBRERO_ID,
    "aportador": ROLE_MINERO_ID,
    "expansion": ROLE_CONSTRUCTOR_ID,
}
MAX_LABORES = 2

# (key, emoji, nombre, PA mínimos, color)
RANGOS = [
    ("recluta", "🌱", "Recluta", 0, 0x95A5A6),
    ("miembro", "🪨", "Miembro", 150, 0x2ECC71),
    ("veterano", "⚒️", "Veterano", 600, 0x3498DB),
    ("elite", "💎", "Élite", 1500, 0x9B59B6),
    ("leyenda", "👑", "Leyenda", 3500, 0xF1C40F),
]

# Valores por defecto de los PA (se cambian con !setpa sin tocar código)
PA_DEFAULTS = {
    "shulkers_por_pa": 2,   # 1 PA cada 2 shulkers (colocados o aportados)
    "pequeno": 10,
    "mediano": 30,
    "grande": 60,
    "evento": 50,
    "padrino": 50,          # bono al padrino cuando su ahijado entra a ECR
    "compromiso": 10,       # bono por cumplir el compromiso semanal
    "racha_pct": 10,        # +10% por cada semana seguida aportando…
    "racha_max_pct": 50,    # …hasta +50%
    "pase_participacion": 20,
    "pase_top1": 250, "pase_top2": 200, "pase_top3": 170, "pase_top4": 140, "pase_top5": 120,
    "pase_top6": 100, "pase_top7": 85, "pase_top8": 70, "pase_top9": 60, "pase_top10": 50,
}

# ===============================
# EMOJIS DEL SERVIDOR
# ===============================
# Nombres exactos de tus emojis custom (el bot resuelve el ID solo).
E_FALLBACK = {
    "check": "✅",
    "verify": "✅",
    "blkverified": "☑️",
    "xmark": "❌",
    "crown": "👑",
    "booster": "💎",
    "admin_tq": "🛡️",
    "admin_purple": "🛡️",
    "headadmin": "🛡️",
    "bugnet": "🗡️",
    "pink": "🩷",
    "sepia": "🟤",
    "black": "⚫",
    "violet": "🟣",
    "sunglow": "🟡",
    "blue": "🔵",
    "red": "🔴",
    "lime": "🟢",
    "orange": "🟠",
    "trophy": "🏆",
    "sword": "⚔️",
    "fire": "🔥",
    "star": "⭐",
    "gem": "💎",
    "box": "📦",
    "chart": "📊",
    "island": "🏝️",
    "leaf": "🌿",
    "rock": "🪨",
    "pickaxe": "⛏️",
    "brick": "🧱",
    "build": "🏗️",
    "warn": "⚠️",
    "lock": "🔒",
    "medal1": "🥇",
    "medal2": "🥈",
    "medal3": "🥉",
    "mvp": "🏅",
    "calendar": "📅",
    "sparkle": "✨",
    "team": "💜",
}

E_SERVER_NAMES = {
    "check": "3004squarecheckmark",
    "verify": "7064verify",
    "blkverified": "1133blkverified",
    "xmark": "8118xmark",
    "crown": "158897crown",
    "booster": "16218booster",
    "admin_tq": "83513adminturquoise",
    "admin_purple": "71188admindarkpurple",
    "headadmin": "257259headadmin",
    "bugnet": "9830_bugnet",
    "pink": "4958rolepinkflamingo",
    "sepia": "645863rolesepia",
    "black": "655252roleblack",
    "violet": "579121roleviolet",
    "sunglow": "516110rolesunglow",
    "blue": "497543roleblue",
    "red": "438088rolered",
    "lime": "206716roleelectriclime",
    "orange": "414787roleorange",
}

E = dict(E_FALLBACK)
_emoji_cache: dict[str, str] = {}


def em(key: str) -> str:
    """Emoji custom del server si existe; si no, fallback unicode."""
    if key in _emoji_cache:
        return _emoji_cache[key]
    fallback = E_FALLBACK.get(key, "•")
    name = E_SERVER_NAMES.get(key)
    if not name:
        _emoji_cache[key] = fallback
        return fallback
    try:
        if bot.is_ready():
            for g in bot.guilds:
                found = discord.utils.get(g.emojis, name=name)
                if found is not None:
                    s = str(found)
                    _emoji_cache[key] = s
                    E[key] = s
                    return s
    except Exception:
        pass
    _emoji_cache[key] = fallback
    return fallback


def refresh_emoji_cache():
    _emoji_cache.clear()
    for k in list(E_FALLBACK.keys()) + list(E_SERVER_NAMES.keys()):
        em(k)
    n = sum(1 for k in E_SERVER_NAMES if _emoji_cache.get(k) != E_FALLBACK.get(k))
    print(f"✅ Emojis custom cargados: {n}/{len(E_SERVER_NAMES)}")

TOKEN = os.getenv("DISCORD_TOKEN")

COOLDOWN_SECONDS = 60
SEGUNDOS_AVISO = 15  # los avisos privados se borran solos para no llenar el canal

TARGET_NEXT_LEVEL = 250_000_000
DAILY_SHULKER_GOAL = 120

# ===============================
# EVENTO ACTUAL (se sincroniza con DB al iniciar)
# ===============================
EVENTO_START_DATE = date(2026, 7, 25)
EVENTO_GOAL_PVS = 40
EVENTO_NOMBRE = "Evento 40 PVs"
EVENTO_STATUS = "none"  # active | ended | none
EVENTO_TIPO = "end"  # end | ranking | custom
EVENTO_RECOMPENSAS = ""
EVENTO_REGLAS = ""
EVENTO_PARTICIPANTES = "Todo el team"
EVENTO_OBJETIVO = "Colocar End hasta completar la meta de PVs"

# ===============================
# ZONA HORARIA
# ===============================
CHILE_TZ = ZoneInfo("America/Santiago")
UTC_TZ = ZoneInfo("UTC")

# ===============================
# CONVERSIÓN EXACTA SEGÚN TU SERVER
# ===============================
LEVELS_PER_BLOCK = 9
LEVELS_PER_STACK = 64 * LEVELS_PER_BLOCK          # 576
LEVELS_PER_SHULKER = 27 * LEVELS_PER_STACK        # 15552
SHULKERS_PER_PV = 27
LEVELS_PER_PV = SHULKERS_PER_PV * LEVELS_PER_SHULKER  # 419904

EVENTO_GOAL_SHULKERS = EVENTO_GOAL_PVS * SHULKERS_PER_PV  # 1080

DEFAULT_BASE_LEVEL = 42127075
DEFAULT_BASE_LEVEL_SECUNDARIA = 0  # Calibrar con !setnivel <nivel> secundaria

# ===============================
# DB PERSISTENTE (RAILWAY)
# ===============================
DATA_DIR = "/data"
DB_PATH = os.path.join(DATA_DIR, "shulker.db")
OLD_DB_PATH = "shulker.db"

os.makedirs(DATA_DIR, exist_ok=True)

if os.path.exists(OLD_DB_PATH) and not os.path.exists(DB_PATH):
    print("⚡ Migrando shulker.db viejo → /data/shulker.db")
    shutil.copy2(OLD_DB_PATH, DB_PATH)
    print("✅ Migración completada")

db = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
db.execute("PRAGMA journal_mode=WAL;")
db.execute("PRAGMA synchronous=NORMAL;")
db.execute("PRAGMA temp_store=MEMORY;")
db.execute("PRAGMA cache_size=-8000;")  # ~8MB de cache
db.execute("PRAGMA mmap_size=268435456;")  # 256MB mmap
db.row_factory = sqlite3.Row
cursor = db.cursor()

# ===============================
# BOT
# ===============================
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

class ShulkerBot(commands.Bot):
    async def setup_hook(self):
        self.add_view(ShulkerButton())
        self.add_view(EndAportadoButton())
        self.add_view(EndReviewView())
        self.add_view(StatsPanelView())
        self.add_view(BirthdayPanelView())
        self.add_view(LaboresPanelView())
        self.add_view(TagPanelView())
        self.add_view(AntecedentesPanelView())
        self.add_view(ReporteLaborPanelView())
        self.add_dynamic_items(ReporteAccion)
        self.add_view(AnuncioView())
        self.add_dynamic_items(PadrinoAccion)
        self.add_view(EncuestaDecisionView())
        print("✅ Vistas persistentes registradas en setup_hook")

bot = ShulkerBot(command_prefix="!", intents=intents)

# ===============================
# FECHAS / TIEMPO
# ===============================
def utc_now() -> datetime:
    return discord.utils.utcnow()

def local_now() -> datetime:
    return utc_now().astimezone(CHILE_TZ)

def today_local() -> date:
    return local_now().date()

def local_date_str() -> str:
    return str(today_local())

def local_datetime_str() -> str:
    return local_now().strftime("%Y-%m-%d %H:%M:%S %Z")

def iso_utc_now() -> str:
    return utc_now().isoformat()

def parse_iso_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except Exception:
        return None


def discord_ts(dt: datetime | date | None = None, style: str = "f") -> str:
    """
    Timestamp de Discord: cada usuario lo ve en SU zona horaria.
    Estilos: t T d D f F R
    """
    if dt is None:
        dt = utc_now()
    if isinstance(dt, date) and not isinstance(dt, datetime):
        dt = datetime(dt.year, dt.month, dt.day, 0, 0, 0, tzinfo=CHILE_TZ)
    if isinstance(dt, datetime) and dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC_TZ)
    return f"<t:{int(dt.timestamp())}:{style}>"


def footer_hora_local() -> str:
    return f"Actualizado {local_now().strftime('%d/%m %H:%M')} (hora Chile)"

# ===============================
# TABLAS
# ===============================
cursor.execute("""
CREATE TABLE IF NOT EXISTS bot_config (
    key TEXT PRIMARY KEY,
    value TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS mensajes_fijos (
    tipo TEXT PRIMARY KEY,
    message_id INTEGER
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS island_progress (
    key TEXT PRIMARY KEY,
    value TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS end_aportado (
    user_id INTEGER,
    username TEXT,
    fecha TEXT,
    total INTEGER,
    PRIMARY KEY (user_id, fecha)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS end_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    username TEXT NOT NULL,
    fecha TEXT NOT NULL,
    cantidad INTEGER NOT NULL,
    image_url TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    rejection_reason TEXT,
    review_message_id INTEGER,
    reviewed_by INTEGER,
    reviewed_at TEXT,
    created_at TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS user_cooldowns (
    feature TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    expires_at TEXT NOT NULL,
    PRIMARY KEY (feature, user_id)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS nicks (
    user_id INTEGER PRIMARY KEY,
    nick TEXT NOT NULL COLLATE NOCASE UNIQUE,
    message_id INTEGER,
    consultado INTEGER NOT NULL DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS anuncios (
    origen_id INTEGER PRIMARY KEY,
    anuncio_id INTEGER NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS staff_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    action TEXT NOT NULL,
    request_id INTEGER,
    target_user_id INTEGER,
    target_username TEXT,
    actor_user_id INTEGER,
    actor_username TEXT,
    amount INTEGER,
    reason TEXT,
    created_at TEXT NOT NULL
)
""")

# Tablas separadas para Isla Secundaria y Evento
cursor.execute("""
CREATE TABLE IF NOT EXISTS shulker_secundaria (
    user_id INTEGER,
    username TEXT,
    fecha TEXT,
    total INTEGER,
    PRIMARY KEY (user_id, fecha)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS shulker_evento (
    user_id INTEGER,
    username TEXT,
    fecha TEXT,
    total INTEGER,
    PRIMARY KEY (user_id, fecha)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS birthdays (
    user_id INTEGER PRIMARY KEY,
    username TEXT NOT NULL,
    day INTEGER NOT NULL,
    month INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS member_functions (
    user_id INTEGER NOT NULL,
    username TEXT NOT NULL,
    funcion TEXT NOT NULL,
    assigned_at TEXT NOT NULL,
    PRIMARY KEY (user_id, funcion)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS function_strikes (
    user_id INTEGER NOT NULL,
    funcion TEXT NOT NULL,
    strikes INTEGER NOT NULL DEFAULT 0,
    last_fail_week TEXT,
    last_ok_week TEXT,
    updated_at TEXT,
    PRIMARY KEY (user_id, funcion)
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS member_status (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    restricted_at TEXT,
    reason TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS contabilidad_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT NOT NULL,
    user_id INTEGER,
    username TEXT,
    destino TEXT,
    cantidad INTEGER NOT NULL,
    stock_antes INTEGER,
    stock_despues INTEGER,
    ref TEXT,
    nota TEXT,
    actor_id INTEGER,
    created_at TEXT NOT NULL
)
""")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_ledger_created ON contabilidad_ledger(created_at)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_ledger_tipo ON contabilidad_ledger(tipo)")

# Índices para consultas rápidas de rankings
for tabla in ("shulker", "shulker_secundaria", "shulker_evento", "end_aportado"):
    cursor.execute(f"CREATE INDEX IF NOT EXISTS idx_{tabla}_fecha ON {tabla}(fecha)")
    cursor.execute(f"CREATE INDEX IF NOT EXISTS idx_{tabla}_user_fecha ON {tabla}(user_id, fecha)")

db.commit()

# ===============================
# START DATE
# ===============================
def get_bot_start_date() -> date:
    cursor.execute("SELECT value FROM bot_config WHERE key='start_date'")
    row = cursor.fetchone()
    if row and row["value"]:
        return date.fromisoformat(row["value"])

    start = today_local().replace(day=1)
    cursor.execute(
        "INSERT OR REPLACE INTO bot_config (key, value) VALUES ('start_date', ?)",
        (str(start),)
    )
    db.commit()
    return start

BOT_START_DATE = get_bot_start_date()

def clamp_start(d: date) -> date:
    return d if d >= BOT_START_DATE else BOT_START_DATE

# ===============================
# MIGRACIÓN TABLA SHULKER
# ===============================
def asegurar_tabla_shulker_con_pk():
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='shulker'")
    existe = cursor.fetchone() is not None

    if not existe:
        cursor.execute("""
        CREATE TABLE shulker (
            user_id INTEGER,
            username TEXT,
            fecha TEXT,
            total INTEGER,
            PRIMARY KEY (user_id, fecha)
        )
        """)
        db.commit()
        print("✅ Tabla shulker creada con PRIMARY KEY")
        return

    cursor.execute("PRAGMA table_info(shulker)")
    cols = cursor.fetchall()
    pk_cols = [c["name"] for c in cols if c["pk"] > 0]

    if set(pk_cols) == {"user_id", "fecha"}:
        print("✅ Tabla shulker ya tiene PRIMARY KEY (user_id, fecha)")
        return

    print("⚠️ Tabla shulker sin PRIMARY KEY correcto. Migrando sin perder datos...")

    cursor.execute("ALTER TABLE shulker RENAME TO shulker_old")

    cursor.execute("""
    CREATE TABLE shulker (
        user_id INTEGER,
        username TEXT,
        fecha TEXT,
        total INTEGER,
        PRIMARY KEY (user_id, fecha)
    )
    """)

    cursor.execute("""
    INSERT INTO shulker (user_id, username, fecha, total)
    SELECT user_id, MAX(username) as username, fecha, SUM(total) as total
    FROM shulker_old
    GROUP BY user_id, fecha
    """)

    cursor.execute("DROP TABLE shulker_old")
    db.commit()
    print("✅ Migración completada: shulker ahora tiene PRIMARY KEY")

asegurar_tabla_shulker_con_pk()

# ===============================
# MIGRACIONES ADICIONALES
# ===============================
def asegurar_columna_si_no_existe(tabla: str, columna: str, definicion: str):
    cursor.execute(f"PRAGMA table_info({tabla})")
    cols = [r["name"] for r in cursor.fetchall()]
    if columna not in cols:
        cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} {definicion}")
        db.commit()
        print(f"✅ Columna agregada: {tabla}.{columna}")

asegurar_columna_si_no_existe("end_requests", "rejection_reason", "TEXT")
asegurar_columna_si_no_existe("end_requests", "ubicacion", "TEXT")
asegurar_columna_si_no_existe("member_functions", "locked_until", "TEXT")

# ===============================
# UTILIDADES
# ===============================
def format_number(num: int) -> str:
    num = int(num or 0)
    if num >= 1_000_000:
        v = num / 1_000_000
        return f"{v:.1f}M" if v < 10 else f"{v:.0f}M"
    if num >= 1_000:
        v = num / 1_000
        return f"{v:.1f}K" if v < 10 else f"{v:.0f}K"
    return str(num)

def cortar_nombre(nombre: str, limite: int = 20) -> str:
    nombre = str(nombre or "")
    return nombre if len(nombre) <= limite else nombre[:limite - 1] + "…"

def barra_progreso(valor: int, maximo: int, largo: int = 12) -> str:
    if maximo <= 0:
        return "▱" * largo
    ratio = max(0.0, min(1.0, valor / maximo))
    llenos = int(round(ratio * largo))
    llenos = max(0, min(largo, llenos))
    return "▰" * llenos + "▱" * (largo - llenos)

def barra_meta(valor: int, meta: int, largo: int = 20) -> str:
    if meta <= 0:
        return "▱" * largo
    ratio = max(0.0, min(1.0, valor / meta))
    llenos = int(round(ratio * largo))
    llenos = max(0, min(largo, llenos))
    return "▰" * llenos + "▱" * (largo - llenos)

def equivalencias(shulkers: int):
    stacks = shulkers * 27
    niveles = shulkers * LEVELS_PER_SHULKER
    pv = shulkers // SHULKERS_PER_PV
    resto = shulkers % SHULKERS_PER_PV
    return stacks, niveles, pv, resto

def shulkers_a_pv_y_shulkers(shulkers: int):
    pv = shulkers // SHULKERS_PER_PV
    resto = shulkers % SHULKERS_PER_PV
    return pv, resto

def get_progress_value(key: str, default: str = "") -> str:
    cursor.execute("SELECT value FROM island_progress WHERE key = ?", (key,))
    row = cursor.fetchone()
    return row["value"] if row and row["value"] is not None else default

def set_progress_value(key: str, value: str):
    cursor.execute(
        "INSERT OR REPLACE INTO island_progress (key, value) VALUES (?, ?)",
        (key, value)
    )
    db.commit()

def total_shulkers_all_time() -> int:
    cursor.execute("SELECT COALESCE(SUM(total), 0) AS total FROM shulker")
    row = cursor.fetchone()
    return int(row["total"] or 0)

def total_shulkers_today() -> int:
    hoy = local_date_str()
    cursor.execute("SELECT COALESCE(SUM(total), 0) AS total FROM shulker WHERE fecha = ?", (hoy,))
    row = cursor.fetchone()
    return int(row["total"] or 0)

def total_evento_shulkers() -> int:
    cursor.execute(
        "SELECT COALESCE(SUM(total), 0) AS total FROM shulker_evento WHERE fecha >= ?",
        (str(EVENTO_START_DATE),)
    )
    row = cursor.fetchone()
    return int(row["total"] or 0)


def get_evento_top(limit: int = 10):
    cursor.execute("""
        SELECT user_id, username, SUM(total) as s
        FROM shulker_evento
        WHERE fecha >= ?
        GROUP BY user_id
        ORDER BY s DESC
        LIMIT ?
    """, (str(EVENTO_START_DATE), limit))
    return cursor.fetchall()


def get_evento_ganador():
    rows = get_evento_top(1)
    if not rows:
        return None
    return rows[0]


def is_evento_activo() -> bool:
    return EVENTO_STATUS == "active"


def evento_usa_registro_shulker() -> bool:
    """Solo eventos tipo 'end' permiten registrar shulkers en el menú."""
    return is_evento_activo() and EVENTO_TIPO == "end"


def _label_tipo_evento(tipo: str | None = None) -> str:
    t = (tipo or EVENTO_TIPO or "custom").lower()
    return {
        "end": "🪨 End / Shulkers (registro en el bot)",
        "ranking": "🎮 Ranking del juego (battle pass, tops, etc.)",
        "custom": "⭐ Evento personalizado",
    }.get(t, t)


def guardar_config_evento():
    pairs = {
        "event_status": EVENTO_STATUS,
        "event_name": EVENTO_NOMBRE,
        "event_type": EVENTO_TIPO,
        "event_goal_pvs": str(EVENTO_GOAL_PVS),
        "event_start_date": str(EVENTO_START_DATE),
        "event_rewards": EVENTO_RECOMPENSAS or "",
        "event_rules": EVENTO_REGLAS or "",
        "event_participants": EVENTO_PARTICIPANTES or "",
        "event_objective": EVENTO_OBJETIVO or "",
    }
    for k, v in pairs.items():
        cursor.execute(
            "INSERT OR REPLACE INTO bot_config (key, value) VALUES (?, ?)",
            (k, v)
        )
    db.commit()


def cargar_config_evento():
    global EVENTO_STATUS, EVENTO_NOMBRE, EVENTO_GOAL_PVS, EVENTO_GOAL_SHULKERS
    global EVENTO_START_DATE, EVENTO_RECOMPENSAS, EVENTO_REGLAS, EVENTO_PARTICIPANTES
    global EVENTO_TIPO, EVENTO_OBJETIVO

    def _get(key, default=""):
        cursor.execute("SELECT value FROM bot_config WHERE key=?", (key,))
        row = cursor.fetchone()
        return row["value"] if row and row["value"] is not None else default

    status = _get("event_status", "")
    if not status:
        guardar_config_evento()
        return

    EVENTO_STATUS = status
    EVENTO_NOMBRE = _get("event_name", EVENTO_NOMBRE) or EVENTO_NOMBRE
    EVENTO_TIPO = (_get("event_type", EVENTO_TIPO) or EVENTO_TIPO).lower()
    if EVENTO_TIPO not in ("end", "ranking", "custom"):
        EVENTO_TIPO = "end"
    try:
        EVENTO_GOAL_PVS = int(_get("event_goal_pvs", str(EVENTO_GOAL_PVS)) or EVENTO_GOAL_PVS)
    except ValueError:
        pass
    EVENTO_GOAL_SHULKERS = EVENTO_GOAL_PVS * SHULKERS_PER_PV
    try:
        sd = _get("event_start_date", str(EVENTO_START_DATE))
        if sd:
            EVENTO_START_DATE = date.fromisoformat(sd)
    except ValueError:
        pass
    EVENTO_RECOMPENSAS = _get("event_rewards", "")
    EVENTO_REGLAS = _get("event_rules", "")
    EVENTO_PARTICIPANTES = _get("event_participants", EVENTO_PARTICIPANTES)
    EVENTO_OBJETIVO = _get("event_objective", EVENTO_OBJETIVO)

def total_secundaria_all_time() -> int:
    cursor.execute("SELECT COALESCE(SUM(total), 0) AS total FROM shulker_secundaria")
    row = cursor.fetchone()
    return int(row["total"] or 0)

def total_secundaria_today() -> int:
    hoy = local_date_str()
    cursor.execute(
        "SELECT COALESCE(SUM(total), 0) AS total FROM shulker_secundaria WHERE fecha = ?",
        (hoy,)
    )
    row = cursor.fetchone()
    return int(row["total"] or 0)

def total_secundaria_periodo(where_sql: str, params: tuple) -> int:
    cursor.execute(f"SELECT COALESCE(SUM(total), 0) AS total FROM shulker_secundaria WHERE {where_sql}", params)
    row = cursor.fetchone()
    return int(row["total"] or 0)


# ===============================
# STOCK DE END EN ALMACÉN
# ===============================
def _stock_key(destino: str) -> str | None:
    d = (destino or "").strip().lower()
    if d in ("principal", "isla", "main"):
        return "stock_principal"
    if d in ("secundaria", "segunda", "sec"):
        return "stock_secundaria"
    return None


def get_stock_shulkers(destino: str) -> int:
    key = _stock_key(destino)
    if not key:
        return 0
    try:
        return max(0, int(get_progress_value(key, "0") or 0))
    except ValueError:
        return 0


def set_stock_shulkers(destino: str, cantidad: int) -> int:
    key = _stock_key(destino)
    if not key:
        raise ValueError("destino inválido")
    cantidad = max(0, int(cantidad))
    set_progress_value(key, str(cantidad))
    return cantidad


def log_contabilidad(
    tipo: str,
    cantidad: int,
    *,
    user_id: int | None = None,
    username: str | None = None,
    destino: str | None = None,
    stock_antes: int | None = None,
    stock_despues: int | None = None,
    ref: str | None = None,
    nota: str | None = None,
    actor_id: int | None = None,
):
    """Registro de auditoría contable."""
    try:
        cursor.execute("""
            INSERT INTO contabilidad_ledger
            (tipo, user_id, username, destino, cantidad, stock_antes, stock_despues, ref, nota, actor_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            tipo, user_id, username, destino, int(cantidad),
            stock_antes, stock_despues, ref, nota, actor_id, local_datetime_str(),
        ))
        db.commit()
    except Exception as e:
        print(f"⚠️ ledger ({tipo}): {e}")


def add_stock_shulkers(destino: str, cantidad: int, **log_kw) -> int:
    if cantidad <= 0:
        return get_stock_shulkers(destino)
    antes = get_stock_shulkers(destino)
    nuevo = set_stock_shulkers(destino, antes + int(cantidad))
    log_contabilidad(
        "stock_add", int(cantidad),
        destino=destino, stock_antes=antes, stock_despues=nuevo, **log_kw,
    )
    return nuevo


def remove_stock_shulkers(destino: str, cantidad: int, **log_kw) -> tuple[int, int]:
    """Resta del stock sin bajar de 0. Returns: (restado, stock_restante)"""
    actual = get_stock_shulkers(destino)
    if cantidad <= 0:
        return 0, actual
    restado = min(actual, int(cantidad))
    nuevo = set_stock_shulkers(destino, actual - restado)
    if restado > 0:
        log_contabilidad(
            "stock_remove", restado,
            destino=destino, stock_antes=actual, stock_despues=nuevo, **log_kw,
        )
    return restado, nuevo


def format_stock_line(destino_label: str, shulkers: int) -> str:
    pv, resto = shulkers_a_pv_y_shulkers(shulkers)
    return (
        f"**{destino_label}:** `{shulkers:,}` shulkers "
        f"(`{pv}` PVs + `{resto}` shulkers)"
    )


def parse_cantidad_stock(cantidad: int, unidad: str | None = None) -> int:
    """Convierte a shulkers. unidad: shulker(s) | pv(s)"""
    u = (unidad or "shulker").strip().lower()
    if u in ("pv", "pvs"):
        return int(cantidad) * SHULKERS_PER_PV
    return int(cantidad)


def construir_embed_stock() -> discord.Embed:
    def cantidad(shulkers: int) -> str:
        pv, resto = shulkers_a_pv_y_shulkers(shulkers)
        return f"**{shulkers:,}** shulkers\n`{pv}` PVs + `{resto}`"

    sp, ss = get_stock_shulkers("principal"), get_stock_shulkers("secundaria")
    e = discord.Embed(title="📦 Stock de End", description="End disponible en el almacén del team.", color=0x9B59B6)
    e.add_field(name="🏝️ Isla Principal", value=cantidad(sp), inline=True)
    e.add_field(name="🌿 Isla Secundaria", value=cantidad(ss), inline=True)
    e.add_field(name="📊 Total", value=cantidad(sp + ss), inline=False)
    e.add_field(
        name="🛠️ Comandos",
        value="`!stocksumar` suma · `!stockquitar` resta · `!stockset` fija la cantidad\n*Ej: `!stocksumar principal 20 pv`*",
        inline=False,
    )
    e.set_footer(text=f"ENDCORE TEAM · {footer_hora_local()}")
    return e


async def actualizar_panel_stock():
    try:
        channel = bot.get_channel(STOCK_CHANNEL_ID)
        if not channel:
            print("⚠️ No se encontró STOCK_CHANNEL_ID")
            return
        msg = await obtener_mensaje_fijo(channel, "panel_stock_end")
        await msg.edit(content=None, embed=construir_embed_stock())
        print("✅ Panel de stock actualizado")
    except Exception as e:
        print(f"❌ Error en actualizar_panel_stock: {e}")


async def quitar_paneles_stock_viejos():
    """Borra del canal de stock los paneles del bot que ya no se actualizan y deja solo el registrado."""
    canal = bot.get_channel(STOCK_CHANNEL_ID)
    cursor.execute("SELECT message_id FROM mensajes_fijos WHERE tipo = 'panel_stock_end'")
    actual = cursor.fetchone()
    if not canal or not actual:
        return
    try:
        async for msg in canal.history(limit=200):
            es_panel = msg.content == "Cargando..." or any("stock" in (e.title or "").lower() for e in msg.embeds)
            if msg.author == bot.user and msg.id != actual["message_id"] and es_panel:
                await msg.delete()
    except Exception as e:
        print(f"⚠️ No pude quitar los paneles viejos de stock: {e}")


# ===============================
# CUMPLEAÑOS DEL TEAM
# ===============================
MESES_ES = {
    1: "Enero", 2: "Febrero", 3: "Marzo", 4: "Abril",
    5: "Mayo", 6: "Junio", 7: "Julio", 8: "Agosto",
    9: "Septiembre", 10: "Octubre", 11: "Noviembre", 12: "Diciembre",
}
MESES_EMOJI = {
    1: "❄️", 2: "💝", 3: "🌸", 4: "🌧️",
    5: "🌷", 6: "☀️", 7: "🏖️", 8: "🌟",
    9: "🍂", 10: "🎃", 11: "🍁", 12: "🎄",
}


def parse_cumple_ddmm(texto: str) -> tuple[int, int] | None:
    t = (texto or "").strip().replace(" ", "")
    for sep in ("/", "-", "."):
        if sep in t:
            parts = t.split(sep)
            if len(parts) >= 2:
                try:
                    d, m = int(parts[0]), int(parts[1])
                    if 1 <= m <= 12 and 1 <= d <= 31:
                        date(2024, m, d)  # valida día (29/02 ok en bisiesto)
                        return d, m
                except ValueError:
                    return None
    return None


def next_birthday_date(day: int, month: int, from_date: date | None = None) -> date:
    base = from_date or today_local()
    try:
        este_anio = date(base.year, month, day)
    except ValueError:
        este_anio = date(base.year, month, min(day, 28))
    if este_anio >= base:
        return este_anio
    try:
        return date(base.year + 1, month, day)
    except ValueError:
        return date(base.year + 1, month, min(day, 28))


def days_until_birthday(day: int, month: int) -> int:
    return (next_birthday_date(day, month) - today_local()).days


def set_birthday(user_id: int, username: str, day: int, month: int):
    now = local_datetime_str()
    cursor.execute("""
        INSERT INTO birthdays (user_id, username, day, month, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            username = excluded.username,
            day = excluded.day,
            month = excluded.month,
            updated_at = excluded.updated_at
    """, (user_id, username, day, month, now, now))
    db.commit()


def get_all_birthdays():
    cursor.execute("""
        SELECT user_id, username, day, month
        FROM birthdays
        ORDER BY month, day
    """)
    return cursor.fetchall()


def get_birthday(user_id: int):
    cursor.execute(
        "SELECT user_id, username, day, month FROM birthdays WHERE user_id = ?",
        (user_id,)
    )
    return cursor.fetchone()


def birthdays_sorted_upcoming():
    items = []
    for r in get_all_birthdays():
        d, m = int(r["day"]), int(r["month"])
        items.append({
            "user_id": r["user_id"],
            "username": r["username"],
            "day": d,
            "month": m,
            "days_left": days_until_birthday(d, m),
            "next_date": next_birthday_date(d, m),
        })
    items.sort(key=lambda x: (x["days_left"], x["month"], x["day"]))
    return items


def construir_embed_lista_cumples_ephemeral() -> discord.Embed:
    hoy = today_local()
    items = birthdays_sorted_upcoming()
    embed = discord.Embed(
        title="🎂✨ LISTA DE CUMPLEAÑOS DEL TEAM ✨🎂",
        description=(
            f"📅 Hoy: **{hoy.day} de {MESES_ES[hoy.month]}**\n"
            f"Orden: del **más próximo** al más lejano\n"
            f"━━━━━━━━━━━━━━━━━━━━━━"
        ),
        color=discord.Color.from_rgb(255, 105, 180),
        timestamp=utc_now()
    )
    if not items:
        embed.add_field(
            name="📭 Sin registros",
            value="Aún nadie registró su cumpleaños.\n¡Sé el primero con **Registrar mi cumpleaños**!",
            inline=False
        )
        return embed

    lineas = []
    for i, x in enumerate(items, start=1):
        if x["days_left"] == 0:
            badge = "🎉 **¡HOY!**"
        elif x["days_left"] == 1:
            badge = "⏰ **mañana**"
        elif x["days_left"] <= 7:
            badge = f"🔥 en **{x['days_left']}** días"
        elif x["days_left"] <= 30:
            badge = f"✨ en **{x['days_left']}** días"
        else:
            badge = f"en **{x['days_left']}** días"
        mes_e = MESES_EMOJI.get(x["month"], "📅")
        lineas.append(
            f"`#{i:02d}` {mes_e} **{x['day']:02d}/{x['month']:02d}** · "
            f"<@{x['user_id']}> — {badge}"
        )

    texto = "\n".join(lineas)
    if len(texto) <= 1024:
        embed.add_field(name="📋 Miembros", value=texto, inline=False)
    else:
        mid = len(lineas) // 2
        embed.add_field(name="📋 Miembros (1)", value="\n".join(lineas[:mid])[:1024], inline=False)
        embed.add_field(name="📋 Miembros (2)", value="\n".join(lineas[mid:])[:1024], inline=False)

    embed.set_footer(text=f"💕 {len(items)} registrados · Se borra en ~1 minuto")
    return embed


def construir_embed_panel_cumple_botones() -> discord.Embed:
    total = len(get_all_birthdays())
    hoy = today_local()
    items = birthdays_sorted_upcoming()
    hoy_n = sum(1 for x in items if x["days_left"] == 0)
    prox = next((x for x in items if x["days_left"] > 0), None)

    desc = (
        f"### 🗓️ Celebramos juntos en el team\n"
        f"Hoy es **{hoy.day} de {MESES_ES[hoy.month]} de {hoy.year}**\n\n"
        f"**1️⃣ Registrar mi cumpleaños**\n"
        f"　Solo **día y mes** (sin año). **Una sola vez** — no podrás cambiarlo tú.\n\n"
        f"**2️⃣ Ver calendario**\n"
        f"　Lista del más próximo al más lejano. Solo tú la ves ~1 minuto.\n\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🎂 Registrados: **{total}**"
    )
    if hoy_n:
        desc += f"\n🥳 Cumpleaños hoy: **{hoy_n}**"
    if prox:
        desc += (
            f"\n🔮 Próximo: <@{prox['user_id']}> "
            f"(`{prox['day']:02d}/{prox['month']:02d}` · {prox['days_left']} días)"
        )

    embed = discord.Embed(
        title="🎂✨ CUMPLEAÑOS — ENDCORE TEAM ✨🎂",
        description=desc,
        color=discord.Color.from_rgb(255, 20, 147),
        timestamp=utc_now()
    )
    embed.set_footer(text=f"Staff: !setcumple / !quitarcumple · {footer_hora_local()}")
    return embed


class BirthdayRegisterModal(discord.ui.Modal, title="Registrar mi cumpleaños"):
    fecha = discord.ui.TextInput(
        label="Día y mes (sin año)",
        placeholder="Ej: 15/03",
        max_length=10,
        required=True
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        if get_birthday(interaction.user.id):
            await interaction.followup.send(
                "⚠️ Ya registraste tu cumpleaños y **no puedes cambiarlo** tú mismo.\n"
                "Si hay un error, pide a staff: `!setcumple @tú DD/MM`",
                ephemeral=True
            )
            return

        parsed = parse_cumple_ddmm(str(self.fecha.value))
        if not parsed:
            await interaction.followup.send(
                "❌ Fecha inválida. Usa solo **día/mes**, ejemplo: `15/03`",
                ephemeral=True
            )
            return

        day, month = parsed
        set_birthday(interaction.user.id, interaction.user.display_name, day, month)
        dias = days_until_birthday(day, month)
        if dias == 0:
            extra = "¡**Es hoy**! 🎉🥳"
        elif dias == 1:
            extra = "¡Es **mañana**! ⏰"
        else:
            extra = f"Faltan **{dias}** días ✨"

        await interaction.followup.send(
            f"🎂 ¡Listo! Registrado: **{day:02d} de {MESES_ES[month]}**\n{extra}\n\n"
            f"_No podrás modificarlo tú. Si falló, avisa a staff._",
            ephemeral=True
        )
        await actualizar_panel_cumpleanos()


class BirthdayPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Registrar mi cumpleaños",
        style=discord.ButtonStyle.primary,
        emoji="🎂",
        custom_id="birthday_register_v1"
    )
    async def register_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        if get_birthday(interaction.user.id):
            row = get_birthday(interaction.user.id)
            await interaction.response.send_message(
                f"⚠️ Ya tienes cumpleaños registrado: "
                f"**{int(row['day']):02d}/{int(row['month']):02d}**.\n"
                f"Solo se puede registrar **una vez**. Si está mal, pide a staff "
                f"`!setcumple @tú DD/MM`.",
                ephemeral=True
            )
            return
        await interaction.response.send_modal(BirthdayRegisterModal())

    @discord.ui.button(
        label="Ver calendario",
        style=discord.ButtonStyle.secondary,
        emoji="📅",
        custom_id="birthday_list_v1"
    )
    async def list_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed = construir_embed_lista_cumples_ephemeral()
        await interaction.response.send_message(embed=embed, ephemeral=True)
        try:
            msg = await interaction.original_response()
        except Exception:
            return

        async def _borrar():
            await asyncio.sleep(60)
            try:
                await msg.delete()
            except Exception:
                pass

        asyncio.create_task(_borrar())


async def actualizar_panel_cumpleanos():
    try:
        if not BIRTHDAY_CHANNEL_ID:
            return
        channel = bot.get_channel(BIRTHDAY_CHANNEL_ID)
        if not channel:
            print("⚠️ No se encontró BIRTHDAY_CHANNEL_ID")
            return

        embed = construir_embed_panel_cumple_botones()
        msg = await obtener_mensaje_fijo(channel, "panel_cumple_botones")
        await msg.edit(content=None, embed=embed, view=BirthdayPanelView())
        print("✅ Panel de cumpleaños actualizado")
    except Exception as e:
        print(f"❌ Error en actualizar_panel_cumpleanos: {e}")


async def anunciar_cumpleanos_del_dia():
    try:
        if not BIRTHDAY_CHANNEL_ID:
            return
        channel = bot.get_channel(BIRTHDAY_CHANNEL_ID)
        if not channel:
            return

        hoy = today_local()
        key = f"birthday_announced_{hoy.isoformat()}"
        if get_progress_value(key, ""):
            return

        items = [x for x in birthdays_sorted_upcoming() if x["days_left"] == 0]
        if not items:
            set_progress_value(key, "none")
            return

        menciones = " ".join(f"<@{x['user_id']}>" for x in items)
        nombres = ", ".join(f"**{x['username']}**" for x in items)

        embed = discord.Embed(
            title="🎉🥳 ¡HOY HAY CUMPLEAÑOS EN EL TEAM! 🥳🎉",
            description=(
                f"### Hoy celebramos a {nombres}\n\n"
                f"🎈 Que tengas un día increíble\n"
                f"🎁 Gracias por ser parte de **Endcore Team**\n"
                f"💜 ¡Todos a felicitar en el chat!\n\n"
                f"{menciones}"
            ),
            color=discord.Color.from_rgb(255, 20, 147),
            timestamp=utc_now()
        )
        embed.set_footer(text="🎂 Felicidades del team completo")

        await channel.send(content=f"🎊 ¡Cumpleaños! {menciones}", embed=embed)
        set_progress_value(key, "sent")
        await actualizar_panel_cumpleanos()
        print(f"🎂 Anuncio de cumpleaños enviado: {nombres}")
    except Exception as e:
        print(f"❌ Error en anunciar_cumpleanos_del_dia: {e}")


# ===============================
# LABORES + PUNTOS DE APORTE (PA) + RANGOS
# ===============================
cursor.execute("""
CREATE TABLE IF NOT EXISTS labores_miembro (
    user_id INTEGER NOT NULL,
    labor TEXT NOT NULL,
    desde TEXT NOT NULL,
    PRIMARY KEY (user_id, labor)
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS puntos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    username TEXT,
    cantidad INTEGER NOT NULL,
    fuente TEXT NOT NULL,
    labor TEXT,
    ref TEXT,
    motivo TEXT,
    actor_id INTEGER,
    created_at TEXT NOT NULL
)
""")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_puntos_user ON puntos(user_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_puntos_fecha ON puntos(created_at)")
db.commit()


def pa_valor(clave: str) -> int:
    try:
        return int(get_progress_value(f"pa_{clave}", str(PA_DEFAULTS[clave])))
    except ValueError:
        return PA_DEFAULTS[clave]


def pa_desde() -> str:
    """Fecha de arranque del sistema de PA: lo registrado antes no suma puntos."""
    v = get_progress_value("pa_desde", "")
    if not v:
        v = local_date_str()
        set_progress_value("pa_desde", v)
        db.commit()
    return v


def rol_labor_id(key: str) -> int:
    return int(get_progress_value(f"rol_labor_{key}", "0") or 0) or LABORES_ROLES_EXISTENTES.get(key, 0)


def rol_rango_id(key: str) -> int:
    return int(get_progress_value(f"rol_rango_{key}", "0") or 0)


def get_labores(user_id: int) -> list[str]:
    cursor.execute("SELECT labor FROM labores_miembro WHERE user_id = ? ORDER BY desde", (user_id,))
    return [r["labor"] for r in cursor.fetchall() if r["labor"] in LABORES]


def contar_labor(key: str) -> int:
    cursor.execute("SELECT COUNT(*) AS c FROM labores_miembro WHERE labor = ?", (key,))
    return int(cursor.fetchone()["c"])


def total_pa(user_id: int) -> int:
    cursor.execute("SELECT COALESCE(SUM(cantidad), 0) AS t FROM puntos WHERE user_id = ?", (user_id,))
    return int(cursor.fetchone()["t"])


def sumar_pa(user_id: int, username: str, cantidad: int, fuente: str, *,
             labor: str | None = None, ref: str | None = None,
             motivo: str | None = None, actor_id: int | None = None) -> int:
    """Único punto de entrada para mover PA: todo queda en el historial."""
    if cantidad:
        cursor.execute(
            "INSERT INTO puntos (user_id, username, cantidad, fuente, labor, ref, motivo, actor_id, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, username, int(cantidad), fuente, labor, ref, motivo, actor_id, local_now().isoformat()),
        )
        db.commit()
    return total_pa(user_id)


def sincronizar_pa_end(user_id: int, username: str) -> int:
    """Concilia los PA de End con lo registrado (incluye restos y correcciones). Devuelve PA agregados."""
    desde = pa_desde()
    ratio = max(1, pa_valor("shulkers_por_pa"))
    cursor.execute(
        "SELECT COALESCE(SUM(total), 0) AS t FROM ("
        " SELECT total FROM shulker WHERE user_id = ? AND fecha >= ?"
        " UNION ALL SELECT total FROM shulker_secundaria WHERE user_id = ? AND fecha >= ?)",
        (user_id, desde, user_id, desde),
    )
    colocada = int(cursor.fetchone()["t"])
    cursor.execute(
        "SELECT COALESCE(SUM(total), 0) AS t FROM end_aportado WHERE user_id = ? AND fecha >= ?",
        (user_id, desde),
    )
    aportada = int(cursor.fetchone()["t"])
    agregados = 0
    for fuente, labor, shulkers in (("end_colocada", "colocador", colocada), ("end_aportada", "aportador", aportada)):
        cursor.execute(
            "SELECT COALESCE(SUM(cantidad), 0) AS t FROM puntos WHERE user_id = ? AND fuente = ?",
            (user_id, fuente),
        )
        diferencia = shulkers // ratio - int(cursor.fetchone()["t"])
        if diferencia:
            sumar_pa(user_id, username, diferencia, fuente, labor=labor, motivo=f"{shulkers} shulkers")
            agregados += diferencia
    return agregados


def rango_para(pa: int) -> tuple:
    actual = RANGOS[0]
    for r in RANGOS:
        if pa >= r[3]:
            actual = r
    return actual


def siguiente_rango(pa: int) -> tuple | None:
    return next((r for r in RANGOS if r[3] > pa), None)


async def canal_sistema(guild: discord.Guild, clave: str, nombre: str, categoria_hint: str) -> discord.TextChannel | None:
    """Devuelve (o crea una vez) un canal del sistema dentro de la categoría indicada,
    con los permisos de esa categoría pero solo lectura para miembros."""
    cid = int(get_progress_value(f"canal_{clave}", "0") or 0)
    ch = guild.get_channel(cid) if cid else None
    if isinstance(ch, discord.TextChannel):
        return ch
    cat = next((c for c in guild.categories if categoria_hint in c.name.lower()), None)
    overwrites = dict(cat.overwrites) if cat else {}
    for rid in (ROLE_ECR_ID, ROLE_INVITADO_ID):
        role = guild.get_role(rid)
        if role:
            ow = overwrites.get(role, discord.PermissionOverwrite())
            ow.send_messages = False
            overwrites[role] = ow
    ow = overwrites.get(guild.default_role, discord.PermissionOverwrite())
    ow.send_messages = False
    overwrites[guild.default_role] = ow
    overwrites[guild.me] = discord.PermissionOverwrite(view_channel=True, send_messages=True, embed_links=True)
    try:
        ch = await guild.create_text_channel(nombre, category=cat, overwrites=overwrites, reason="Sistema de puntos ECR")
    except discord.HTTPException as ex:
        print(f"❌ No pude crear el canal {nombre}: {ex}")
        return None
    set_progress_value(f"canal_{clave}", str(ch.id))
    db.commit()
    return ch


async def actualizar_rango(member: discord.Member, anunciar: bool = True) -> tuple | None:
    """Deja al miembro con el rol de rango que le corresponde. Devuelve el rango si subió."""
    if not any(r.id == ROLE_ECR_ID for r in member.roles):
        return None
    pa = total_pa(member.id)
    objetivo = rango_para(pa)
    rol_obj = member.guild.get_role(rol_rango_id(objetivo[0]))
    if not rol_obj:
        return None  # faltan los roles: !crearroles
    ids_rangos = {rol_rango_id(r[0]): r for r in RANGOS}
    previos = [r for r in member.roles if r.id in ids_rangos and r.id != rol_obj.id]
    previo_max = max((ids_rangos[r.id][3] for r in previos), default=-1)
    try:
        if previos:
            await member.remove_roles(*previos, reason="Rango por PA")
        if rol_obj not in member.roles:
            await member.add_roles(rol_obj, reason="Rango por PA")
        else:
            return None
    except discord.HTTPException as ex:
        print(f"⚠️ No pude actualizar el rango de {member}: {ex}")
        return None
    subio = objetivo[3] > previo_max and objetivo[3] > 0
    if subio and anunciar:
        emoji, nombre = objetivo[1], objetivo[2]
        try:
            await member.send(
                f"{emoji} **¡Subiste a {nombre}!** Llevas **{pa:,} PA** en ENDCORE TEAM.\n"
                f"🎁 Desbloqueaste: {BENEFICIOS[objetivo[0]]}\nGracias por empujar la isla, sigue así. ⚡"
            )
        except discord.HTTPException:
            pass
        ch = await canal_sistema(member.guild, "top_puntos", "⭐・top-puntos", "contribuciones")
        if ch:
            e = discord.Embed(
                description=f"{emoji} {member.mention} subió a **{nombre}** con **{pa:,} PA**",
                color=objetivo[4],
            )
            await ch.send(embed=e)
    return objetivo if subio else None


async def otorgar_pa_end(guild: discord.Guild | None, user_id: int, username: str):
    """Se llama después de registrar shulkers o aprobar End aportada."""
    try:
        if sincronizar_pa_end(user_id, username) and guild:
            member = guild.get_member(user_id)
            if member:
                await actualizar_rango(member)
            await actualizar_ranking_puntos()
    except Exception as e:
        print(f"⚠️ No pude otorgar PA de End a {username}: {e}")


def texto_como_gana(modo: str) -> str:
    if modo == "auto":
        return f"1 PA cada {pa_valor('shulkers_por_pa')} shulkers · automático"
    if modo == "pase":
        return f"según tu puesto en el top del pase · hasta {pa_valor('pase_top1')} PA"
    return f"reporte con captura · {pa_valor('pequeno')} / {pa_valor('mediano')} / {pa_valor('grande')} PA"


def construir_embed_panel_labores() -> discord.Embed:
    lineas = []
    for key, (emoji, nombre, desc, modo) in LABORES.items():
        n = contar_labor(key)
        lineas.append(f"{emoji} **{nombre}** · {n} {'miembro' if n == 1 else 'miembros'}\n　{desc} · *{texto_como_gana(modo)}*")
    e = discord.Embed(
        title="🎯 Elige tu labor",
        description=(
            f"Tu labor es tu forma de aportar a la isla. Elige **hasta {MAX_LABORES}** en el menú de abajo "
            "y cámbialas cuando quieras.\n\n" + "\n\n".join(lineas)
        ),
        color=0x9B59B6,
    )
    e.add_field(
        name="⭐ Rangos por PA",
        value=" · ".join(f"{r[1]} {r[2]} `{r[3]:,}`" for r in RANGOS),
        inline=False,
    )
    e.set_footer(text="ENDCORE TEAM · tus PA nunca bajan")
    return e


async def aplicar_labores(interaction: discord.Interaction, keys: list[str]):
    member = interaction.user
    if not isinstance(member, discord.Member) or not (
        any(r.id == ROLE_ECR_ID for r in member.roles) or is_staff_member(member)
    ):
        await interaction.response.send_message("🔒 Las labores son para miembros **ECR**.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True, thinking=True)
    nuevas = [k for k in keys if k in LABORES][:MAX_LABORES]
    faltan = []
    for key in LABORES:
        role = member.guild.get_role(rol_labor_id(key))
        if not role:
            if key in nuevas:
                faltan.append(LABORES[key][1])
            continue
        try:
            if key in nuevas and role not in member.roles:
                await member.add_roles(role, reason="Eligió su labor")
            elif key not in nuevas and role in member.roles:
                await member.remove_roles(role, reason="Cambió de labor")
        except discord.HTTPException as ex:
            print(f"⚠️ No pude cambiar el rol de labor {key} a {member}: {ex}")
    previas = {k: None for k in get_labores(member.id)}
    cursor.execute("SELECT labor, desde FROM labores_miembro WHERE user_id = ?", (member.id,))
    desde_previo = {r["labor"]: r["desde"] for r in cursor.fetchall()}
    cursor.execute("DELETE FROM labores_miembro WHERE user_id = ?", (member.id,))
    for k in nuevas:
        cursor.execute(
            "INSERT INTO labores_miembro (user_id, labor, desde) VALUES (?, ?, ?)",
            (member.id, k, desde_previo.get(k) or local_now().isoformat()),
        )
    db.commit()
    await actualizar_rango(member, anunciar=False)
    if nuevas:
        detalle = "\n".join(f"{LABORES[k][0]} **{LABORES[k][1]}** — {texto_como_gana(LABORES[k][3])}" for k in nuevas)
        texto = f"✅ **Tus labores:**\n{detalle}"
    else:
        texto = "✅ Dejaste tus labores. Puedes elegir otras cuando quieras."
    if faltan:
        texto += f"\n\n⚠️ Falta crear el rol de: {', '.join(faltan)}. Avísale al staff (`!crearroles`)."
    await interaction.followup.send(texto, ephemeral=True)
    if set(previas) != set(nuevas):
        await actualizar_panel_labores()


class LaboresPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.select(
        custom_id="labores_select_v1",
        placeholder=f"🎯 Elige hasta {MAX_LABORES} labores",
        min_values=1,
        max_values=MAX_LABORES,
        options=[
            discord.SelectOption(label=nombre, value=key, emoji=emoji, description=desc[:100])
            for key, (emoji, nombre, desc, _) in LABORES.items()
        ],
    )
    async def elegir(self, interaction: discord.Interaction, select: discord.ui.Select):
        if not await falta_nick(interaction):
            await aplicar_labores(interaction, select.values)

    @discord.ui.button(label="Mis labores y PA", style=discord.ButtonStyle.secondary, emoji="👤", custom_id="labores_mias_v1")
    async def mias(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(embed=construir_embed_perfil(interaction.user), ephemeral=True)

    @discord.ui.button(label="Dejar mis labores", style=discord.ButtonStyle.danger, custom_id="labores_quitar_v1")
    async def quitar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await aplicar_labores(interaction, [])


def construir_embed_perfil(user: discord.abc.User) -> discord.Embed:
    pa = total_pa(user.id)
    rango = rango_para(pa)
    sig = siguiente_rango(pa)
    labores = get_labores(user.id)
    inicio_mes = today_local().replace(day=1).isoformat()
    cursor.execute(
        "SELECT COALESCE(SUM(cantidad), 0) AS t FROM puntos WHERE user_id = ? AND created_at >= ?",
        (user.id, inicio_mes),
    )
    pa_mes = int(cursor.fetchone()["t"])
    e = discord.Embed(title=f"{rango[1]} {user.display_name}", color=rango[4])
    e.set_thumbnail(url=user.display_avatar.url)
    e.add_field(name="Rango", value=f"**{rango[2]}**", inline=True)
    e.add_field(name="PA totales", value=f"`{pa:,}`", inline=True)
    e.add_field(name="PA este mes", value=f"`{pa_mes:,}`", inline=True)
    racha = racha_actual(user.id)
    e.add_field(
        name="🔥 Racha",
        value=(f"**{racha}** {'semana' if racha == 1 else 'semanas'} seguidas · próximo bono **+{pct_racha(racha + 1)}%**"
               if racha else "Aporta esta semana para empezar tu racha"),
        inline=False,
    )
    if sig:
        falta = sig[3] - pa
        avance = pa - rango[3]
        tramo = sig[3] - rango[3]
        e.add_field(
            name=f"Próximo: {sig[1]} {sig[2]}",
            value=f"{barra_progreso(avance, tramo, largo=12)} faltan `{falta:,}` PA\n🎁 {BENEFICIOS[sig[0]]}",
            inline=False,
        )
    else:
        e.add_field(name="👑 Rango máximo", value="Llegaste a lo más alto del team.", inline=False)
    e.add_field(
        name="Labores",
        value="\n".join(f"{LABORES[k][0]} {LABORES[k][1]}" for k in labores) or "*Aún no eliges · ve a 🎯 elige tu labor*",
        inline=False,
    )
    cursor.execute("SELECT padrino_nombre FROM padrinos WHERE ahijado_id = ? AND status IN ('aprobado', 'ecr') ORDER BY id DESC", (user.id,))
    pad = cursor.fetchone()
    if pad:
        e.add_field(name="🤝 Padrino", value=pad["padrino_nombre"], inline=True)
    cursor.execute(
        "SELECT cantidad, fuente, motivo, created_at FROM puntos WHERE user_id = ? ORDER BY id DESC LIMIT 3",
        (user.id,),
    )
    ultimos = cursor.fetchall()
    if ultimos:
        e.add_field(
            name="Últimos movimientos",
            value="\n".join(
                f"`{'+' if r['cantidad'] > 0 else ''}{r['cantidad']}` {r['motivo'] or r['fuente']}" for r in ultimos
            )[:1024],
            inline=False,
        )
    e.set_footer(text="ENDCORE TEAM · tus PA nunca bajan")
    return e


async def actualizar_panel_labores():
    try:
        channel = bot.get_channel(FUNCIONES_CHANNEL_ID)
        if not channel:
            print("⚠️ No se encontró el canal de labores")
            return
        msg = await obtener_mensaje_fijo(channel, "panel_funciones_team")
        await msg.edit(content=None, embed=construir_embed_panel_labores(), view=LaboresPanelView())
        print("✅ Panel de labores actualizado")
    except Exception as e:
        print(f"❌ Error en actualizar_panel_labores: {e}")


def _es_staff_ctx(ctx) -> bool:
    return isinstance(ctx.author, discord.Member) and is_staff_member(ctx.author)


@bot.command(name="crearroles")
@commands.has_permissions(administrator=True)
async def crearroles(ctx):
    """Crea (o renombra) los roles de labores y rangos. No duplica nada."""
    guild = ctx.guild
    hechos = []
    for key, (emoji, nombre, _, _) in LABORES.items():
        deseado = f"{emoji} {nombre}"
        role = guild.get_role(rol_labor_id(key))
        try:
            if role:
                if role.name != deseado:
                    await role.edit(name=deseado, reason="Sistema de labores ECR")
                    hechos.append(f"✏️ {deseado} (renombrado)")
            else:
                role = await guild.create_role(name=deseado, mentionable=False, reason="Sistema de labores ECR")
                hechos.append(f"➕ {deseado}")
            set_progress_value(f"rol_labor_{key}", str(role.id))
        except discord.HTTPException as ex:
            hechos.append(f"❌ {deseado}: {ex}")
    ecr = guild.get_role(ROLE_ECR_ID)
    for key, emoji, nombre, _, color in reversed(RANGOS):  # de mayor a menor: cada uno queda justo sobre ECR
        deseado = f"{emoji} {nombre}"
        role = guild.get_role(rol_rango_id(key))
        try:
            if not role:
                role = await guild.create_role(name=deseado, color=discord.Color(color), reason="Rangos por PA ECR")
                hechos.append(f"➕ {deseado}")
            elif role.name != deseado or role.color.value != color:
                await role.edit(name=deseado, color=discord.Color(color), reason="Rangos por PA ECR")
                hechos.append(f"✏️ {deseado}")
            set_progress_value(f"rol_rango_{key}", str(role.id))
            if ecr and ecr.position + 1 < guild.me.top_role.position:
                await role.edit(position=ecr.position + 1, reason="Rangos sobre ECR para que se vea su color")
                ecr = guild.get_role(ROLE_ECR_ID)
        except discord.HTTPException as ex:
            hechos.append(f"❌ {deseado}: {ex}")
    canal_labores = guild.get_channel(FUNCIONES_CHANNEL_ID)
    if canal_labores and canal_labores.name != "🎯・elige-tu-labor":
        try:
            await canal_labores.edit(name="🎯・elige-tu-labor", reason="Sistema de labores ECR")
            hechos.append("✏️ Canal renombrado a 🎯・elige-tu-labor")
        except discord.HTTPException as ex:
            hechos.append(f"❌ No pude renombrar el canal de labores: {ex}")
    db.commit()
    await ctx.reply("🎭 **Roles listos**\n" + ("\n".join(hechos) or "Todo ya estaba creado.")
                    + "\n\nSigue con `!sincronizarrangos` para darle su rango a todos los ECR.", mention_author=False)
    await actualizar_panel_labores()


@bot.command(name="sincronizarrangos")
@commands.has_permissions(administrator=True)
async def sincronizarrangos(ctx):
    """Da a cada miembro ECR el rango que le corresponde por sus PA (sin anunciar)."""
    if not ctx.guild.chunked:
        await ctx.guild.chunk()
    ecr = ctx.guild.get_role(ROLE_ECR_ID)
    if not ecr:
        await ctx.reply("❌ No encontré el rol ECR.", mention_author=False)
        return
    aviso = await ctx.reply(f"⏳ Revisando {len(ecr.members)} miembros…", mention_author=False)
    for m in ecr.members:
        await actualizar_rango(m, anunciar=False)
        await asyncio.sleep(0.3)
    await aviso.edit(content=f"✅ Rangos sincronizados para **{len(ecr.members)}** miembros ECR.")


@bot.command(name="perfil")
async def perfil(ctx, member: discord.Member | None = None):
    """Tu rango, PA y labores (o los de otro miembro)."""
    await ctx.reply(embed=construir_embed_perfil(member or ctx.author), mention_author=False)


@bot.command(name="darpuntos")
@commands.check(_es_staff_ctx)
async def darpuntos(ctx, member: discord.Member, cantidad: int, *, motivo: str):
    """Staff: !darpuntos @user 50 organizó el evento X"""
    if cantidad <= 0:
        await ctx.reply("La cantidad debe ser positiva. Para restar usa `!quitarpuntos`.", mention_author=False)
        return
    total = sumar_pa(member.id, member.display_name, cantidad, "manual", motivo=motivo, actor_id=ctx.author.id)
    await log_staff_action("pa_otorgados", None, member.id, str(member), ctx.author.id, str(ctx.author), cantidad, motivo)
    await ctx.reply(f"✅ +**{cantidad} PA** para {member.mention} · total `{total:,}` · {motivo}", mention_author=False)
    await actualizar_rango(member)
    await actualizar_ranking_puntos()


@bot.command(name="quitarpuntos")
@commands.check(_es_staff_ctx)
async def quitarpuntos(ctx, member: discord.Member, cantidad: int, *, motivo: str):
    """Staff: !quitarpuntos @user 30 reporte duplicado"""
    cantidad = abs(cantidad)
    total = sumar_pa(member.id, member.display_name, -cantidad, "manual", motivo=motivo, actor_id=ctx.author.id)
    await log_staff_action("pa_quitados", None, member.id, str(member), ctx.author.id, str(ctx.author), -cantidad, motivo)
    await ctx.reply(f"➖ **{cantidad} PA** a {member.mention} · total `{total:,}` · {motivo}", mention_author=False)
    await actualizar_rango(member, anunciar=False)


@bot.command(name="valorespa")
async def valorespa(ctx):
    """Muestra cuántos PA vale cada cosa."""
    lineas = [f"`{k}` = **{pa_valor(k)}**" for k in PA_DEFAULTS]
    await ctx.reply("⚖️ **Valores de PA**\n" + " · ".join(lineas) + "\n\nStaff: `!setpa <clave> <valor>`", mention_author=False)


@bot.command(name="setpa")
@commands.has_permissions(administrator=True)
async def setpa(ctx, clave: str, valor: int):
    """Admin: cambia un valor de PA sin tocar código. Ej: !setpa grande 80"""
    if clave not in PA_DEFAULTS or valor < 0:
        await ctx.reply(f"Clave no válida. Usa una de: {', '.join(PA_DEFAULTS)}", mention_author=False)
        return
    set_progress_value(f"pa_{clave}", str(valor))
    db.commit()
    await ctx.reply(f"✅ `{clave}` ahora vale **{valor}**.", mention_author=False)
    await actualizar_panel_labores()
    await publicar_boton_shulker()
    await publicar_boton_end_aportada()


# ===============================
# REPORTES DE LABOR (captura + revisión del staff)
# ===============================
cursor.execute("""
CREATE TABLE IF NOT EXISTS reportes_labor (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    username TEXT,
    labor TEXT NOT NULL,
    descripcion TEXT,
    puesto INTEGER,
    status TEXT NOT NULL DEFAULT 'pending',
    tamano TEXT,
    puntos INTEGER,
    review_message_id INTEGER,
    reviewed_by INTEGER,
    reviewed_at TEXT,
    created_at TEXT NOT NULL
)
""")
db.commit()

LABORES_REPORTABLES = [k for k, v in LABORES.items() if v[3] in ("reporte", "pase")]
TAMANOS = {"pequeno": "Pequeño", "mediano": "Mediano", "grande": "Grande"}


def pa_por_puesto(puesto: int | None) -> int:
    if puesto and 1 <= puesto <= 10:
        return pa_valor(f"pase_top{puesto}")
    return pa_valor("pase_participacion")


def construir_embed_reporte(row, estado: str | None = None) -> discord.Embed:
    emoji, nombre, _, modo = LABORES[row["labor"]]
    colores = {"pending": 0xF1C40F, "approved": 0x2ECC71, "rejected": 0xE74C3C}
    e = discord.Embed(
        title=f"{emoji} Reporte #{row['id']} · {nombre}",
        description=row["descripcion"] or "—",
        color=colores.get(row["status"], 0xF1C40F),
    )
    e.add_field(name="Miembro", value=f"<@{row['user_id']}>", inline=True)
    if modo == "pase":
        puesto = row["puesto"]
        e.add_field(name="Puesto en el top", value=f"Top {puesto}" if puesto else "Fuera del top 10", inline=True)
        e.add_field(name="PA si se aprueba", value=f"`{pa_por_puesto(puesto)}`", inline=True)
    e.add_field(name="Estado", value=estado or "🟡 Pendiente de revisión", inline=False)
    e.set_footer(text=f"ENDCORE TEAM · reporte de labor #{row['id']}")
    return e


class ReporteLaborModal(discord.ui.Modal, title="📸 Reportar labor"):
    def __init__(self, labores_usuario: list[str]):
        super().__init__()
        opciones = [
            discord.SelectOption(label=LABORES[k][1], value=k, emoji=LABORES[k][0])
            for k in labores_usuario
        ]
        self.labor = discord.ui.Select(options=opciones, min_values=1, max_values=1, placeholder="Elige la labor")
        self.descripcion = discord.ui.TextInput(
            style=discord.TextStyle.paragraph, max_length=600,
            placeholder="Ej: decoré la entrada norte con faroles y vegetación",
        )
        self.puesto = discord.ui.TextInput(
            required=False, max_length=2, placeholder="Solo pases: 1 a 10. Vacío si no entraste al top",
        )
        self.captura = discord.ui.FileUpload(min_values=1, max_values=3)
        self.add_item(discord.ui.Label(text="Labor", component=self.labor))
        self.add_item(discord.ui.Label(text="¿Qué hiciste?", component=self.descripcion))
        self.add_item(discord.ui.Label(text="Puesto en el top del pase", component=self.puesto))
        self.add_item(discord.ui.Label(text="Captura de evidencia", description="Hasta 3 imágenes", component=self.captura))

    async def on_submit(self, interaction: discord.Interaction):
        labor = self.labor.values[0]
        puesto = None
        if LABORES[labor][3] == "pase" and self.puesto.value.strip():
            try:
                puesto = int(self.puesto.value.strip())
            except ValueError:
                await interaction.response.send_message("❌ El puesto debe ser un número del 1 al 10.", ephemeral=True)
                return
            if not 1 <= puesto <= 10:
                puesto = None
        imagenes = [a for a in self.captura.values if (a.content_type or "").startswith("image/")]
        if not imagenes:
            await interaction.response.send_message("❌ La evidencia debe ser una imagen.", ephemeral=True)
            return
        review = bot.get_channel(END_APORTE_REVIEW_CHANNEL_ID)
        if not review:
            await interaction.response.send_message("❌ No encontré el canal de revisiones. Avisa al staff.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        cursor.execute(
            "INSERT INTO reportes_labor (user_id, username, labor, descripcion, puesto, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (interaction.user.id, interaction.user.display_name, labor, self.descripcion.value, puesto, local_now().isoformat()),
        )
        rid = cursor.lastrowid
        db.commit()
        cursor.execute("SELECT * FROM reportes_labor WHERE id = ?", (rid,))
        row = cursor.fetchone()
        archivos = [await a.to_file() for a in imagenes]
        embed = construir_embed_reporte(row)
        embed.set_image(url=f"attachment://{archivos[0].filename}")
        msg = await review.send(embed=embed, files=archivos, view=vista_revision_reporte(rid, LABORES[labor][3]))
        cursor.execute("UPDATE reportes_labor SET review_message_id = ? WHERE id = ?", (msg.id, rid))
        db.commit()
        await interaction.followup.send(
            f"✅ **Reporte #{rid} enviado.** El staff lo revisará y te llegará un aviso con tus PA.", ephemeral=True
        )


class ReporteAccion(discord.ui.DynamicItem[discord.ui.Button], template=r"rl:(?P<rid>\d+):(?P<acc>[a-z]+)"):
    """Botones de revisión que siguen funcionando aunque el bot se reinicie."""

    ETIQUETAS = {
        "pequeno": ("Pequeño", discord.ButtonStyle.secondary),
        "mediano": ("Mediano", discord.ButtonStyle.primary),
        "grande": ("Grande", discord.ButtonStyle.success),
        "aprobar": ("Aprobar", discord.ButtonStyle.success),
        "rechazar": ("Rechazar", discord.ButtonStyle.danger),
    }

    def __init__(self, rid: int, acc: str):
        label, style = self.ETIQUETAS[acc]
        if acc in TAMANOS:
            label = f"{label} · {pa_valor(acc)} PA"
        super().__init__(discord.ui.Button(label=label, style=style, custom_id=f"rl:{rid}:{acc}"))
        self.rid, self.acc = rid, acc

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["rid"]), match["acc"])

    async def callback(self, interaction: discord.Interaction):
        cursor.execute("SELECT * FROM reportes_labor WHERE id = ?", (self.rid,))
        row = cursor.fetchone()
        u = interaction.user
        es_staff = isinstance(u, discord.Member) and is_staff_member(u)
        if not es_staff and not (row and es_lider(u.id, row["labor"]) and row["user_id"] != u.id):
            await interaction.response.send_message("🔒 Solo el staff o el líder de esta labor pueden revisarlo.", ephemeral=True)
            return
        if not row or row["status"] != "pending":
            await interaction.response.send_message("ℹ️ Este reporte ya fue revisado.", ephemeral=True)
            return
        if self.acc == "rechazar":
            await interaction.response.send_modal(RechazoReporteModal(self.rid))
            return
        puntos = pa_por_puesto(row["puesto"]) if self.acc == "aprobar" else pa_valor(self.acc)
        await resolver_reporte(interaction, row, "approved", puntos, self.acc, None)


class RechazoReporteModal(discord.ui.Modal, title="Rechazar reporte"):
    motivo = discord.ui.TextInput(label="Motivo (lo verá el miembro)", style=discord.TextStyle.paragraph, max_length=300)

    def __init__(self, rid: int):
        super().__init__()
        self.rid = rid

    async def on_submit(self, interaction: discord.Interaction):
        cursor.execute("SELECT * FROM reportes_labor WHERE id = ?", (self.rid,))
        row = cursor.fetchone()
        if not row or row["status"] != "pending":
            await interaction.response.send_message("ℹ️ Este reporte ya fue revisado.", ephemeral=True)
            return
        await resolver_reporte(interaction, row, "rejected", 0, None, self.motivo.value)


async def resolver_reporte(interaction: discord.Interaction, row, status: str, puntos: int, tamano: str | None, motivo: str | None):
    cursor.execute(
        "UPDATE reportes_labor SET status = ?, puntos = ?, tamano = ?, reviewed_by = ?, reviewed_at = ? "
        "WHERE id = ? AND status = 'pending'",
        (status, puntos, tamano, interaction.user.id, local_now().isoformat(), row["id"]),
    )
    if cursor.rowcount == 0:
        db.commit()
        await interaction.response.send_message("ℹ️ Otro miembro del staff ya lo revisó.", ephemeral=True)
        return
    db.commit()
    emoji, nombre, _, _ = LABORES[row["labor"]]
    if status == "approved":
        detalle = TAMANOS.get(tamano) or (f"Top {row['puesto']}" if row["puesto"] else "participación")
        sumar_pa(row["user_id"], row["username"], puntos, "reporte", labor=row["labor"],
                 ref=f"reporte#{row['id']}", motivo=f"{nombre} · {detalle}", actor_id=interaction.user.id)
        estado = f"✅ Aprobado por {interaction.user.mention} · **+{puntos} PA** ({detalle})"
        aviso = f"{emoji} **+{puntos} PA** por tu reporte de **{nombre}** ({detalle}). ¡Gracias por aportar!"
    else:
        estado = f"❌ Rechazado por {interaction.user.mention} · {motivo}"
        aviso = f"❌ Tu reporte #{row['id']} de **{nombre}** fue rechazado: {motivo}"
    cursor.execute("SELECT * FROM reportes_labor WHERE id = ?", (row["id"],))
    nuevo = cursor.fetchone()
    embed = construir_embed_reporte(nuevo, estado)
    if interaction.message and interaction.message.embeds and interaction.message.embeds[0].image:
        embed.set_image(url=interaction.message.embeds[0].image.url)
    await interaction.response.edit_message(embed=embed, view=None)
    await log_staff_action(f"reporte_{status}", row["id"], row["user_id"], row["username"],
                           interaction.user.id, str(interaction.user), puntos, motivo)
    member = interaction.guild.get_member(row["user_id"]) if interaction.guild else None
    if member:
        try:
            await member.send(aviso)
        except discord.HTTPException:
            pass
        if status == "approved":
            await actualizar_rango(member)
    if status == "approved":
        asyncio.create_task(actualizar_ranking_puntos())


def vista_revision_reporte(rid: int, modo: str) -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    acciones = ["aprobar", "rechazar"] if modo == "pase" else ["pequeno", "mediano", "grande", "rechazar"]
    for acc in acciones:
        v.add_item(ReporteAccion(rid, acc))
    return v


class ReporteLaborPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Reportar labor", style=discord.ButtonStyle.primary, emoji="📸", custom_id="reporte_labor_btn_v1")
    async def reportar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await falta_nick(interaction):
            return
        mias = [k for k in get_labores(interaction.user.id) if k in LABORES_REPORTABLES]
        if not mias:
            await interaction.response.send_message(
                "ℹ️ Primero elige una labor que se reporte (pases, decoración, expansión, parcelas o eventos) "
                "en el panel 🎯 de labores. La End se cuenta sola, no hace falta reportarla.",
                ephemeral=True,
            )
            return
        await interaction.response.send_modal(ReporteLaborModal(mias))


def construir_embed_panel_reportes() -> discord.Embed:
    e = discord.Embed(
        title="📸 Reportar labor",
        description=(
            "¿Hiciste algo por la isla? Repórtalo y gana PA.\n\n"
            "**1.** Pulsa **Reportar labor**\n"
            "**2.** Elige la labor, cuenta qué hiciste y sube la captura\n"
            "**3.** El staff lo revisa y te llega un aviso con tus PA"
        ),
        color=0x9B59B6,
    )
    e.add_field(
        name="🎨 Decoración · 🏗️ Expansión · 🗺️ Parcelas · 🎉 Eventos",
        value=f"Pequeño `{pa_valor('pequeno')}` · Mediano `{pa_valor('mediano')}` · Grande `{pa_valor('grande')}` PA",
        inline=False,
    )
    e.add_field(
        name="🎟️ Pases · ⛏️ minería y ⚔️ mobs",
        value=(
            f"Top 1 `{pa_valor('pase_top1')}` · Top 2 `{pa_valor('pase_top2')}` · Top 3 `{pa_valor('pase_top3')}` · "
            f"Top 10 `{pa_valor('pase_top10')}` · participación `{pa_valor('pase_participacion')}` PA\n"
            "*Repórtalo al terminar el pase con la captura del top.*"
        ),
        inline=False,
    )
    e.add_field(name="🧱 La End no se reporta aquí", value="Se cuenta sola al registrar shulkers o End aportada.", inline=False)
    e.set_footer(text="ENDCORE TEAM · reportar algo falso quita tus PA")
    return e


async def actualizar_panel_reportes():
    try:
        guild = bot.guilds[0] if bot.guilds else None
        if not guild:
            return
        channel = await canal_sistema(guild, "reportar_labor", "📸・reportar-labor", "registros")
        if not channel:
            return
        msg = await obtener_mensaje_fijo(channel, "panel_reporte_labor")
        await msg.edit(content=None, embed=construir_embed_panel_reportes(), view=ReporteLaborPanelView())
        print("✅ Panel de reportes de labor actualizado")
    except Exception as e:
        print(f"❌ Error en actualizar_panel_reportes: {e}")


# ===============================
# TOP DE PUNTOS + RACHAS + COMPROMISO SEMANAL
# ===============================
cursor.execute("""
CREATE TABLE IF NOT EXISTS rachas (
    user_id INTEGER PRIMARY KEY,
    semanas INTEGER NOT NULL DEFAULT 0,
    ultima_semana TEXT
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS compromisos (
    user_id INTEGER NOT NULL,
    semana TEXT NOT NULL,
    meta INTEGER NOT NULL,
    PRIMARY KEY (user_id, semana)
)
""")
db.commit()

FUENTES_BONUS = ("bonus_racha", "bonus_compromiso")


def semana_id(d: date) -> str:
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def semana_rango(sid: str) -> tuple[str, str]:
    y, w = sid.split("-W")
    lunes = date.fromisocalendar(int(y), int(w), 1)
    return lunes.isoformat(), (lunes + timedelta(days=7)).isoformat()


def pa_ganados_en(user_id: int, desde: str, hasta: str) -> int:
    """PA ganados por aportes (sin contar bonos) en [desde, hasta)."""
    cursor.execute(
        f"SELECT COALESCE(SUM(cantidad), 0) AS t FROM puntos WHERE user_id = ? AND created_at >= ? AND created_at < ? "
        f"AND cantidad > 0 AND fuente NOT IN ({','.join('?' * len(FUENTES_BONUS))})",
        (user_id, desde, hasta, *FUENTES_BONUS),
    )
    return int(cursor.fetchone()["t"])


def racha_actual(user_id: int) -> int:
    """Semanas seguidas aportando, contando hasta la semana pasada."""
    cursor.execute("SELECT semanas, ultima_semana FROM rachas WHERE user_id = ?", (user_id,))
    r = cursor.fetchone()
    if not r or r["ultima_semana"] != semana_id(today_local() - timedelta(days=7)):
        return 0
    return int(r["semanas"])


def pct_racha(semanas: int) -> int:
    """Bono para la semana número `semanas` seguida: la 1ª no tiene bono, cada una suma hasta el máximo."""
    return min(pa_valor("racha_pct") * max(semanas - 1, 0), pa_valor("racha_max_pct"))


async def cerrar_semana(sid: str) -> int:
    """Da bonos de racha y compromiso de la semana `sid`. Idempotente. Devuelve cuántos miembros recibieron bono."""
    flag = f"semana_cerrada_{sid}"
    if get_progress_value(flag, ""):
        return 0
    desde, hasta = semana_rango(sid)
    anterior = semana_id(date.fromisoformat(desde) - timedelta(days=7))
    cursor.execute(
        f"SELECT user_id, MAX(username) AS username FROM puntos WHERE created_at >= ? AND created_at < ? "
        f"AND cantidad > 0 AND fuente NOT IN ({','.join('?' * len(FUENTES_BONUS))}) GROUP BY user_id",
        (desde, hasta, *FUENTES_BONUS),
    )
    aportaron = cursor.fetchall()
    premiados = []
    for r in aportaron:
        uid, nombre = int(r["user_id"]), r["username"]
        ganados = pa_ganados_en(uid, desde, hasta)
        cursor.execute("SELECT semanas, ultima_semana FROM rachas WHERE user_id = ?", (uid,))
        prev = cursor.fetchone()
        semanas = int(prev["semanas"]) + 1 if prev and prev["ultima_semana"] == anterior else 1
        cursor.execute(
            "INSERT OR REPLACE INTO rachas (user_id, semanas, ultima_semana) VALUES (?, ?, ?)", (uid, semanas, sid)
        )
        partes = []
        bono = ganados * pct_racha(semanas) // 100
        if bono:
            sumar_pa(uid, nombre, bono, "bonus_racha", ref=sid, motivo=f"racha de {semanas} semanas (+{pct_racha(semanas)}%)")
            partes.append(f"🔥 racha de **{semanas} semanas**: +{bono} PA")
        cursor.execute("SELECT meta FROM compromisos WHERE user_id = ? AND semana = ?", (uid, sid))
        c = cursor.fetchone()
        if c and ganados >= int(c["meta"]):
            sumar_pa(uid, nombre, pa_valor("compromiso"), "bonus_compromiso", ref=sid, motivo=f"compromiso de {c['meta']} PA cumplido")
            partes.append(f"🎯 compromiso cumplido: +{pa_valor('compromiso')} PA")
        if partes:
            premiados.append((uid, partes))
    set_progress_value(flag, local_now().isoformat())
    db.commit()
    guild = bot.guilds[0] if bot.guilds else None
    for uid, partes in premiados:
        member = guild.get_member(uid) if guild else None
        if not member:
            continue
        try:
            await member.send("**Cierre de semana ECR**\n" + "\n".join(partes))
        except discord.HTTPException:
            pass
        await actualizar_rango(member)
    print(f"✅ Semana {sid} cerrada: {len(aportaron)} aportaron, {len(premiados)} con bono")
    return len(premiados)


async def actualizar_ranking_puntos():
    try:
        guild = bot.guilds[0] if bot.guilds else None
        if not guild:
            return
        channel = await canal_sistema(guild, "top_puntos", "⭐・top-puntos", "contribuciones")
        if not channel:
            return
        hoy = today_local()
        inicio_mes = hoy.replace(day=1).isoformat()
        cursor.execute(
            "SELECT user_id, MAX(username) AS username, SUM(cantidad) AS s FROM puntos WHERE created_at >= ? "
            "GROUP BY user_id HAVING s > 0 ORDER BY s DESC LIMIT 5",
            (inicio_mes,),
        )
        mes = cursor.fetchall()
        cursor.execute(
            "SELECT user_id, MAX(username) AS username, SUM(cantidad) AS s FROM puntos "
            "GROUP BY user_id HAVING s > 0 ORDER BY s DESC LIMIT 5"
        )
        total = cursor.fetchall()
        e = discord.Embed(
            title="⭐  Puntos de Aporte · Ranking",
            description=f"**{MESES_ES[hoy.month]} {hoy.year}** · todas las labores suman",
            color=0xF1C40F,
            timestamp=utc_now(),
        )
        if guild.icon:
            e.set_thumbnail(url=guild.icon.url)
        e.add_field(name="🏆 Este mes", value=_top_compacto(mes), inline=True)
        e.add_field(name="👑 Histórico", value=_top_compacto(total), inline=True)
        e.add_field(
            name="Rangos",
            value=" · ".join(f"{r[1]} {r[2]} `{r[3]:,}`" for r in RANGOS),
            inline=False,
        )
        e.set_footer(text="ENDCORE TEAM · !perfil para ver tus PA")
        msg = await obtener_mensaje_fijo(channel, "ranking_puntos")
        await msg.edit(content=None, embed=e)
    except Exception as ex:
        print(f"❌ Error en actualizar_ranking_puntos: {ex}")


async def tareas_puntos_periodicas():
    """Cada hora: cierra la semana pasada (una sola vez) y refresca el top de puntos."""
    await cerrar_semana(semana_id(today_local() - timedelta(days=7)))
    await actualizar_ranking_puntos()
    await recordar_ahijados()


@bot.command(name="compromiso")
async def compromiso(ctx, meta: int | None = None):
    """!compromiso 80 → te comprometes a ganar 80 PA esta semana (bono si lo cumples). Sin número: tu progreso."""
    sid = semana_id(today_local())
    desde, hasta = semana_rango(sid)
    if meta is None:
        cursor.execute("SELECT meta FROM compromisos WHERE user_id = ? AND semana = ?", (ctx.author.id, sid))
        c = cursor.fetchone()
        ganados = pa_ganados_en(ctx.author.id, desde, hasta)
        if not c:
            await ctx.reply(
                f"Aún no tienes compromiso esta semana. Llevas **{ganados} PA**.\n"
                f"Usa `!compromiso <PA>` y si lo cumples ganas **+{pa_valor('compromiso')} PA** extra el lunes.",
                mention_author=False,
            )
            return
        meta_c = int(c["meta"])
        await ctx.reply(
            f"🎯 Compromiso: **{meta_c} PA** · llevas **{ganados}**\n{barra_progreso(ganados, meta_c, largo=12)}",
            mention_author=False,
        )
        return
    if meta < 10:
        await ctx.reply("El compromiso mínimo es de 10 PA.", mention_author=False)
        return
    cursor.execute(
        "INSERT OR REPLACE INTO compromisos (user_id, semana, meta) VALUES (?, ?, ?)", (ctx.author.id, sid, meta)
    )
    db.commit()
    await ctx.reply(
        f"🎯 Te comprometiste a ganar **{meta} PA** esta semana. Si lo cumples, el lunes recibes **+{pa_valor('compromiso')} PA**.",
        mention_author=False,
    )


@bot.command(name="cerrarsemana")
@commands.has_permissions(administrator=True)
async def cerrarsemana(ctx):
    """Admin: fuerza el cierre de la semana pasada (normalmente es automático)."""
    n = await cerrar_semana(semana_id(today_local() - timedelta(days=7)))
    await ctx.reply(f"✅ Semana pasada cerrada · {n} miembros con bono.", mention_author=False)


# ===============================
# TAG DEL TEAM (ECRxNick)
# ===============================
PERMISOS_PANEL = {
    "manage_roles": "Gestionar permisos",
    "manage_messages": "Gestionar mensajes",
    "pin_messages": "Fijar mensajes",
    "embed_links": "Insertar enlaces",
    "attach_files": "Adjuntar archivos",
}


async def canal_listo_para_panel(ctx, palabra: str) -> bool:
    """True si se escribió en el canal correcto y al bot no le falta ningún permiso; si no, avisa."""
    canal = ctx.channel
    if not isinstance(canal, discord.TextChannel) or palabra not in canal.name:
        # Estos comandos cierran el canal donde se usan: así no se bloquea otro por error.
        await ctx.reply(f"❌ Escribe este comando dentro del canal que tenga «{palabra}» en el nombre.", mention_author=False)
        return False
    permisos = canal.permissions_for(ctx.guild.me)
    faltan = [nombre for clave, nombre in PERMISOS_PANEL.items() if not getattr(permisos, clave)]
    if faltan:
        await ctx.reply(f"❌ Al bot le falta en este canal: **{', '.join(faltan)}**.", mention_author=False)
    return not faltan


async def dejar_solo_lectura(canal: discord.TextChannel):
    """Nadie escribe en el canal salvo el bot (los administradores siempre pueden)."""
    yo = canal.guild.me
    overwrites = dict(canal.overwrites)
    for quien in {canal.guild.default_role, *canal.overwrites}:
        if quien == yo or (isinstance(quien, discord.Role) and quien.is_bot_managed()):
            continue
        overwrites[quien] = canal.overwrites_for(quien)
        overwrites[quien].update(
            send_messages=False, add_reactions=False, send_messages_in_threads=False,
            create_public_threads=False, create_private_threads=False,
        )
    overwrites[yo] = canal.overwrites_for(yo)
    overwrites[yo].update(view_channel=True, read_message_history=True, send_messages=True, embed_links=True, attach_files=True)
    await canal.edit(overwrites=overwrites, reason="Panel del bot: solo lectura")


async def fijar_panel(msg: discord.Message, canal: discord.TextChannel):
    if msg.pinned:
        return
    await msg.pin(reason="Panel del bot")
    async for aviso in canal.history(limit=5):  # quita el "fijó un mensaje" que deja Discord
        if aviso.type is discord.MessageType.pins_add and aviso.author == bot.user:
            await aviso.delete()


def archivo_tag(nick: str, colores: list[str], negrita: bool) -> discord.File:
    return discord.File(io.BytesIO(tag_nick.imagen(nick, colores, negrita)), "tag.png")


class TagNickView(discord.ui.View):
    """Simulador privado: se marcan letras, se elige color, y la imagen y el código se rehacen."""

    def __init__(self, nick: str):
        super().__init__(timeout=840)  # Discord deja de permitir editar la respuesta privada a los 15 min
        self.nick = nick
        self.colores = tag_nick.colores_team(nick)
        self.negrita = True
        self.marcadas: list[int] = []
        self.letras.max_values = len(nick)

    def contenido(self) -> dict:
        self.letras.options = [
            discord.SelectOption(
                label=f"{i + 1} · {letra}", value=str(i), emoji=tag_nick.COLORES[c][1],
                description=tag_nick.COLORES[c][0], default=i in self.marcadas,
            )
            for i, (letra, c) in enumerate(zip(self.nick, self.colores))
        ]
        # Con un custom_id nuevo el menú vuelve a quedar libre y se puede repetir el mismo color.
        self.letras.custom_id, self.color.custom_id = os.urandom(8).hex(), os.urandom(8).hex()
        self.grosor.label = f"Negrita: {'sí' if self.negrita else 'no'}"
        embed = discord.Embed(
            title="🎨 Pinta tu nick",
            description=(
                "**1.** Marca las letras que quieras cambiar.\n"
                "**2.** Elige su color. Repite hasta que te guste.\n"
                "**3.** Copia el código de arriba y pégalo en el chat de MineLatino."
            ),
            color=0xAA00AA,
        )
        embed.set_image(url="attachment://tag.png")
        embed.set_footer(text="ECRx es igual para todo el team · caduca tras 14 min sin usarlo")
        codigo = tag_nick.codigo(self.nick, self.colores, self.negrita)
        return {"content": f"```\n/nick {codigo}\n```", "embed": embed, "view": self}

    async def _redibujar(self, interaction: discord.Interaction):
        await interaction.response.edit_message(
            **self.contenido(), attachments=[archivo_tag(self.nick, self.colores, self.negrita)]
        )

    @discord.ui.select(placeholder="1️⃣ Marca las letras a pintar", min_values=0, row=0)
    async def letras(self, interaction: discord.Interaction, select: discord.ui.Select):
        self.marcadas = [int(v) for v in select.values]
        await interaction.response.defer()

    @discord.ui.select(
        placeholder="2️⃣ Elige el color (sin letras marcadas: todo el nick)",
        options=[
            discord.SelectOption(label=nombre, value=c, emoji=emoji, description=f"&{c}")
            for c, (nombre, emoji, _) in tag_nick.COLORES.items()
        ],
        row=1,
    )
    async def color(self, interaction: discord.Interaction, select: discord.ui.Select):
        for i in self.marcadas or range(len(self.nick)):
            self.colores[i] = select.values[0]
        self.marcadas = []
        await self._redibujar(interaction)

    @discord.ui.button(label="Negrita: sí", emoji="🅱️", style=discord.ButtonStyle.primary, row=2)
    async def grosor(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.negrita = not self.negrita
        await self._redibujar(interaction)

    @discord.ui.button(label="Volver a empezar", emoji="↩️", style=discord.ButtonStyle.secondary, row=2)
    async def reiniciar(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.colores, self.negrita, self.marcadas = tag_nick.colores_team(self.nick), True, []
        await self._redibujar(interaction)


class TagNickModal(discord.ui.Modal, title="Crear mi ECRxNick"):
    nick = discord.ui.TextInput(
        label="Tu nick, sin ECRx y sin espacios",
        placeholder="Ej: TuNick",
        min_length=3,
        max_length=20,  # 16 del nick + ECRx, por si alguien lo escribe completo
    )

    async def on_submit(self, interaction: discord.Interaction):
        nick = tag_nick.limpiar_nick(self.nick.value)
        if not nick:
            await interaction.response.send_message(
                "❌ Ese nick no sirve en Minecraft. Usa de **3 a 16** letras sin tilde, números o `_`, **sin espacios**.",
                ephemeral=True,
            )
            return
        vista = TagNickView(nick)
        await interaction.response.send_message(
            **vista.contenido(), file=archivo_tag(nick, vista.colores, vista.negrita), ephemeral=True
        )


class TagPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Crear mi ECRxNick", emoji="🎨", style=discord.ButtonStyle.primary, custom_id="tag_nick_v1")
    async def crear(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TagNickModal())


async def publicar_panel_tag(canal: discord.TextChannel):
    embed = discord.Embed(
        title="🏷️ TAG OFICIAL · ENDCORE TEAM",
        description=(
            "Todos llevamos **ECRx** delante del nick, siempre con los mismos colores.\n"
            "**Tu nick lo pintas tú, como más te guste.**\n\n"
            "**1.** Pulsa el botón y escribe tu nick.\n"
            "**2.** Pinta cada letra y mira cómo queda al momento.\n"
            "**3.** Copia el código y pégalo en el chat de MineLatino."
        ),
        color=0xAA00AA,
    )
    embed.set_image(url="attachment://tag.png")
    embed.set_footer(text="El simulador es privado: solo lo ves tú")
    msg = await obtener_mensaje_fijo(canal, "panel_tag_team")
    await msg.edit(
        content=None, embed=embed, view=TagPanelView(),
        attachments=[archivo_tag("TuNick", tag_nick.colores_team("TuNick"), True)],
    )
    await fijar_panel(msg, canal)


async def actualizar_panel_tag():
    canal = bot.get_channel(int(get_progress_value("canal_tag_team", "0") or 0))
    if not canal:
        return  # todavía no se usó !paneltag
    try:
        await publicar_panel_tag(canal)
        print("✅ Panel del tag actualizado")
    except Exception as e:
        print(f"❌ Error en actualizar_panel_tag: {e}")


@bot.command(name="paneltag")
@commands.has_permissions(administrator=True)
async def paneltag(ctx):
    """Escríbelo en #tag-del-team: bloquea ese canal, publica el panel del tag y lo fija."""
    canal = ctx.channel
    if not await canal_listo_para_panel(ctx, "tag"):
        return
    await dejar_solo_lectura(canal)
    set_progress_value("canal_tag_team", str(canal.id))
    await publicar_panel_tag(canal)
    await ctx.message.delete()


# ===============================
# ANUNCIO DE LA NUEVA ETAPA (#importante)
# ===============================
IMPORTANTE_CHANNEL_ID = 1465000507528712484


def _link_canal(guild: discord.Guild, cid: int) -> str | None:
    return f"https://discord.com/channels/{guild.id}/{cid}" if cid and guild.get_channel(cid) else None


def construir_embeds_anuncio(guild: discord.Guild) -> list[discord.Embed]:
    labores_txt = " · ".join(f"{v[0]} {v[1]}" for v in LABORES.values())
    cid_rep = int(get_progress_value("canal_reportar_labor", "0") or 0)
    cid_top = int(get_progress_value("canal_top_puntos", "0") or 0)
    rep = f"<#{cid_rep}>" if cid_rep else "📸・reportar-labor"
    top = f"<#{cid_top}>" if cid_top else "⭐・top-puntos"

    portada = discord.Embed(
        title="⚡ ENDCORE TEAM · Empieza la nueva etapa",
        description=(
            "Gracias a cada uno de los que respondió la encuesta. **Leímos todas las respuestas**, "
            "y con ellas armamos esto. Sin metas forzadas, sin strikes: **aquí se premia lo que haces.**"
        ),
        color=0x9B59B6,
    )
    if guild.icon:
        portada.set_thumbnail(url=guild.icon.url)

    como = discord.Embed(color=0x9B59B6)
    como.add_field(
        name="🎯 1 · Elige tu labor",
        value=f"En <#{FUNCIONES_CHANNEL_ID}> eliges **hasta {MAX_LABORES}** y las cambias cuando quieras.\n{labores_txt}",
        inline=False,
    )
    como.add_field(
        name="⭐ 2 · Aporta y gana PA",
        value=(
            f"🧱 **End:** se cuenta sola · 1 PA cada {pa_valor('shulkers_por_pa')} shulkers\n"
            f"🎨 **Decoración, expansión, parcelas, eventos:** captura en {rep} · "
            f"`{pa_valor('pequeno')}` / `{pa_valor('mediano')}` / `{pa_valor('grande')}` PA\n"
            f"🎟️ **Pases:** según tu puesto en el top · hasta `{pa_valor('pase_top1')}` PA"
        ),
        inline=False,
    )
    como.add_field(
        name="🏅 3 · Sube de rango",
        value=" · ".join(f"{r[1]} {r[2]} `{r[3]:,}`" for r in RANGOS) + "\n*Tus PA nunca bajan. Cada rango desbloquea beneficios: toca 🎁 abajo.*",
        inline=False,
    )
    como.add_field(
        name="🔥 La constancia paga",
        value=(
            f"Cada semana seguida aportando suma **+{pa_valor('racha_pct')}%** de bono (hasta +{pa_valor('racha_max_pct')}%).\n"
            f"Con `!compromiso <PA>` te pones una meta semanal: si la cumples, **+{pa_valor('compromiso')} PA**."
        ),
        inline=False,
    )
    como.add_field(
        name="🏆 Tops renovados",
        value=f"Rankings más limpios en las islas y en la End, y el nuevo ranking de puntos en {top}.",
        inline=False,
    )
    como.set_footer(text="ENDCORE TEAM · usa los botones de abajo 👇")
    return [portada, como]


class AnuncioView(discord.ui.View):
    """Botones persistentes del anuncio: explicaciones privadas + accesos directos."""

    def __init__(self, guild: discord.Guild | None = None):
        super().__init__(timeout=None)
        if guild:
            for emoji, label, cid in (
                ("🎯", "Elegir labor", FUNCIONES_CHANNEL_ID),
                ("📸", "Reportar labor", int(get_progress_value("canal_reportar_labor", "0") or 0)),
                ("⭐", "Top de puntos", int(get_progress_value("canal_top_puntos", "0") or 0)),
            ):
                url = _link_canal(guild, cid)
                if url:
                    self.add_item(discord.ui.Button(label=label, emoji=emoji, url=url, row=1))

    @discord.ui.button(label="Mi perfil", emoji="👤", style=discord.ButtonStyle.primary, custom_id="anuncio_perfil_v1", row=0)
    async def perfil_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(embed=construir_embed_perfil(interaction.user), ephemeral=True)

    @discord.ui.button(label="¿Cuánto vale cada cosa?", emoji="⚖️", style=discord.ButtonStyle.secondary, custom_id="anuncio_valores_v1", row=0)
    async def valores_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        tops = " · ".join(f"Top {i} `{pa_valor(f'pase_top{i}')}`" for i in range(1, 11))
        await interaction.response.send_message(
            "⚖️ **Valores de PA**\n"
            f"🧱 End colocada o aportada: 1 PA cada `{pa_valor('shulkers_por_pa')}` shulkers\n"
            f"🎨 Reportes: Pequeño `{pa_valor('pequeno')}` · Mediano `{pa_valor('mediano')}` · Grande `{pa_valor('grande')}`\n"
            f"🎉 Organizar un evento: `{pa_valor('evento')}`\n"
            f"🎟️ Pases: {tops} · participación `{pa_valor('pase_participacion')}`\n"
            f"🔥 Racha: +{pa_valor('racha_pct')}% por semana (máx. +{pa_valor('racha_max_pct')}%) · 🎯 Compromiso cumplido: +{pa_valor('compromiso')}",
            ephemeral=True,
        )

    @discord.ui.button(label="Beneficios por rango", emoji="🎁", style=discord.ButtonStyle.success, custom_id="anuncio_beneficios_v1", row=0)
    async def beneficios_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "🎁 **Beneficios por rango** (cada rango incluye los anteriores)\n\n"
            + "\n".join(f"{r[1]} **{r[2]}** · `{r[3]:,}` PA\n　{BENEFICIOS[r[0]]}" for r in RANGOS)
            + "\n\n🤝 **Padrinos:** desde ⚒️ Veterano puedes invitar a alguien de confianza con `!apadrinar @persona motivo`. "
            "El staff lo aprueba, entra como invitado y, si aporta, pasa a ECR y tú ganas PA. Si causa problemas, pierdes el derecho a apadrinar por un tiempo.",
            ephemeral=True,
        )

    @discord.ui.button(label="Preguntas frecuentes", emoji="❓", style=discord.ButtonStyle.secondary, custom_id="anuncio_faq_v1", row=0)
    async def faq_btn(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "❓ **Preguntas frecuentes**\n\n"
            "**¿Pierdo puntos si una semana no puedo jugar?** No. Tus PA nunca bajan; solo se corta la racha.\n"
            "**¿Tengo que reportar la End?** No, se cuenta sola al registrar shulkers o End aportada.\n"
            f"**¿Puedo cambiar de labor?** Sí, cuando quieras, hasta {MAX_LABORES} a la vez.\n"
            "**¿Quién aprueba los reportes?** El staff, con la captura que subes.\n"
            "**¿Y si reporto algo falso?** Se quitan los PA y puede haber sanción.\n"
            "**¿Dónde veo cómo voy?** `!perfil` o el botón 👤 Mi perfil.",
            ephemeral=True,
        )


class AnuncioConfirmarView(discord.ui.View):
    def __init__(self, autor_id: int):
        super().__init__(timeout=300)
        self.autor_id = autor_id

    async def _publicar(self, interaction: discord.Interaction, mencionar: bool):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("Solo quien lanzó el comando puede publicar.", ephemeral=True)
            return
        canal = interaction.guild.get_channel(IMPORTANTE_CHANNEL_ID)
        if not canal:
            await interaction.response.send_message("❌ No encontré el canal de importante.", ephemeral=True)
            return
        self.stop()
        # Reemplaza el anuncio anterior (si lo hay) para que nunca queden dos.
        await eliminar_mensaje_fijo_si_existe(canal, "anuncio_nueva_etapa")
        msg = await canal.send(
            content="@everyone" if mencionar else None,
            embeds=construir_embeds_anuncio(interaction.guild),
            view=AnuncioView(interaction.guild),
            allowed_mentions=discord.AllowedMentions(everyone=mencionar),
        )
        # Registrarlo como mensaje fijo también lo protege de !limpiarservidor.
        cursor.execute("INSERT OR REPLACE INTO mensajes_fijos (tipo, message_id) VALUES (?, ?)", ("anuncio_nueva_etapa", msg.id))
        db.commit()
        await interaction.response.edit_message(content=f"✅ Anuncio publicado: {msg.jump_url}", embeds=[], view=None)

    @discord.ui.button(label="Publicar con @everyone", style=discord.ButtonStyle.success, emoji="📢")
    async def con_ping(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._publicar(interaction, True)

    @discord.ui.button(label="Publicar sin mención", style=discord.ButtonStyle.primary)
    async def sin_ping(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._publicar(interaction, False)

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.autor_id:
            return
        self.stop()
        await interaction.response.edit_message(content="Cancelado. No se publicó nada.", embeds=[], view=None)


@bot.command(name="actualizaranuncio")
@commands.has_permissions(administrator=True)
async def actualizaranuncio(ctx, mensaje_id: int):
    """Edita un anuncio ya publicado en #importante (sin borrarlo ni volver a mencionar a nadie)."""
    canal = ctx.guild.get_channel(IMPORTANTE_CHANNEL_ID)
    try:
        msg = await canal.fetch_message(mensaje_id)
    except (discord.NotFound, discord.HTTPException, AttributeError):
        await ctx.reply("❌ No encontré ese mensaje en #importante. Copia su ID (clic derecho → Copiar ID del mensaje).", mention_author=False)
        return
    if msg.author.id != bot.user.id:
        await ctx.reply("❌ Ese mensaje no es del bot.", mention_author=False)
        return
    await msg.edit(embeds=construir_embeds_anuncio(ctx.guild), view=AnuncioView(ctx.guild))
    cursor.execute("INSERT OR REPLACE INTO mensajes_fijos (tipo, message_id) VALUES (?, ?)", ("anuncio_nueva_etapa", msg.id))
    db.commit()
    await ctx.reply(f"✅ Anuncio actualizado: {msg.jump_url}", mention_author=False)


@bot.command(name="anunciarnuevaetapa")
@commands.has_permissions(administrator=True)
async def anunciarnuevaetapa(ctx):
    """Muestra la vista previa del anuncio y lo publica en #importante al confirmar."""
    await ctx.reply(
        "👀 **Vista previa** (así se verá en #importante). Elige cómo publicarlo:",
        embeds=construir_embeds_anuncio(ctx.guild),
        view=AnuncioConfirmarView(ctx.author.id),
        mention_author=False,
    )


# ===============================
# BENEFICIOS POR RANGO
# ===============================
cursor.execute("""
CREATE TABLE IF NOT EXISTS padrinos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    padrino_id INTEGER NOT NULL,
    padrino_nombre TEXT,
    ahijado_id INTEGER NOT NULL,
    ahijado_nombre TEXT,
    motivo TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    review_message_id INTEGER,
    created_at TEXT NOT NULL,
    decided_at TEXT,
    recordado INTEGER NOT NULL DEFAULT 0
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS lideres_labor (
    user_id INTEGER NOT NULL,
    labor TEXT NOT NULL,
    PRIMARY KEY (user_id, labor)
)
""")
db.commit()

NIVEL_RANGO = {r[0]: i for i, r in enumerate(RANGOS)}
BENEFICIOS = {
    "recluta": "Elegir labores y ganar PA",
    "miembro": "Color de rango y subir imágenes y links en el chat general",
    "veterano": "🍺 Taberna privada · crear encuestas (`!encuesta`) · apadrinar a 1 persona",
    "elite": "🗳️ Votaciones del team · salas de voz propias · apadrinar hasta 3",
    "leyenda": "Rol personalizado (`!mirol`) · líder de labor · apadrinar sin límite",
}
CUPO_PADRINO = {"veterano": 1, "elite": 3, "leyenda": 999}
DIAS_PRUEBA_AHIJADO = 28
DIAS_BLOQUEO_PADRINO = 30
PREFIJO_SALA = "🔊 Sala de "
PALABRAS_PROHIBIDAS_ROL = ("admin", "staff", "owner", "ceo", "mod", "everyone", "here", "discord.gg", "http")


def nivel_de(member: discord.Member) -> int:
    """Nivel de rango del miembro (0 = Recluta … 4 = Leyenda). El staff cuenta como máximo."""
    if is_staff_member(member):
        return len(RANGOS) - 1
    ids = {rol_rango_id(r[0]): i for i, r in enumerate(RANGOS)}
    return max((ids[r.id] for r in member.roles if r.id in ids), default=-1)


def tiene_rango(member: discord.Member, key: str) -> bool:
    return nivel_de(member) >= NIVEL_RANGO[key]


def roles_desde(guild: discord.Guild, key: str) -> list[discord.Role]:
    return [r for r in (guild.get_role(rol_rango_id(k[0])) for k in RANGOS[NIVEL_RANGO[key]:]) if r]


def _rango_minimo(key: str):
    async def predicate(ctx):
        if not isinstance(ctx.author, discord.Member) or not tiene_rango(ctx.author, key):
            r = RANGOS[NIVEL_RANGO[key]]
            await ctx.reply(f"🔒 Esto se desbloquea con el rango **{r[1]} {r[2]}** (`{r[3]:,}` PA).", mention_author=False)
            return False
        return True
    return commands.check(predicate)


async def canal_por_rango(guild: discord.Guild, clave: str, nombre: str, hint: str, min_key: str | None,
                          voz: bool = False) -> discord.abc.GuildChannel | None:
    """Canal privado: lo ven los rangos >= min_key (o solo el staff si min_key es None)."""
    cid = int(get_progress_value(f"canal_{clave}", "0") or 0)
    ch = guild.get_channel(cid) if cid else None
    if ch:
        return ch
    cat = next((c for c in guild.categories if hint in c.name.lower()), None)
    ocultar = discord.PermissionOverwrite(view_channel=False)
    overwrites = {guild.default_role: ocultar, guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, connect=True, manage_channels=True, move_members=True)}
    for rid in (ROLE_ECR_ID, ROLE_INVITADO_ID):
        role = guild.get_role(rid)
        if role:
            overwrites[role] = ocultar
    permitir = discord.PermissionOverwrite(view_channel=True, send_messages=True, connect=True, speak=True)
    staff = guild.get_role(ROLE_STAFF_ID)
    if staff:
        overwrites[staff] = permitir
    if min_key:
        for role in roles_desde(guild, min_key):
            overwrites[role] = permitir
    try:
        crear = guild.create_voice_channel if voz else guild.create_text_channel
        ch = await crear(nombre, category=cat, overwrites=overwrites, reason="Beneficios por rango ECR")
    except discord.HTTPException as ex:
        print(f"❌ No pude crear {nombre}: {ex}")
        return None
    set_progress_value(f"canal_{clave}", str(ch.id))
    db.commit()
    return ch


@bot.command(name="prepararbeneficios")
@commands.has_permissions(administrator=True)
async def prepararbeneficios(ctx):
    """Crea los canales de beneficios y da los permisos por rango. Se puede repetir sin duplicar."""
    g = ctx.guild
    if not all(g.get_role(rol_rango_id(r[0])) for r in RANGOS):
        await ctx.reply("❌ Primero ejecuta `!crearroles`.", mention_author=False)
        return
    hechos = []
    for clave, nombre, hint, min_key, voz in (
        ("taberna", "🍺・taberna", "community", "veterano", False),
        ("votaciones", "🗳️・votaciones", "community", "elite", False),
        ("crear_sala", "➕・crear-sala", "voice", "elite", True),
        ("padrinos", "🤝・padrinos", "staff", None, False),
    ):
        ch = await canal_por_rango(g, clave, nombre, hint, min_key, voz)
        hechos.append(f"{'✅' if ch else '❌'} {nombre}")
    general = next((c for c in g.text_channels if "chat-general" in c.name), None)
    if general:
        try:
            for role in roles_desde(g, "miembro"):
                await general.set_permissions(role, attach_files=True, embed_links=True, reason="Beneficio de rango Miembro")
            hechos.append(f"✅ {general.mention}: imágenes y links para 🪨 Miembro o más")
        except discord.HTTPException as ex:
            hechos.append(f"❌ chat-general: {ex}")
    await ctx.reply("🎁 **Beneficios listos**\n" + "\n".join(hechos), mention_author=False)


# —— Encuestas (Veterano+) ——
@bot.command(name="encuesta")
@_rango_minimo("veterano")
async def encuesta(ctx, *, texto: str):
    """!encuesta ¿Qué construimos primero? | Granja | Puerto | Castillo"""
    partes = [p.strip() for p in texto.split("|") if p.strip()]
    if len(partes) < 3 or len(partes) > 11:
        await ctx.reply("Uso: `!encuesta Pregunta | opción 1 | opción 2` (de 2 a 10 opciones).", mention_author=False)
        return
    poll = discord.Poll(question=partes[0][:300], duration=timedelta(hours=24))
    for op in partes[1:]:
        poll.add_answer(text=op[:55])
    await ctx.send(poll=poll)
    try:
        await ctx.message.delete()
    except discord.HTTPException:
        pass


# —— Salas de voz temporales (Élite+) ——
@bot.listen("on_voice_state_update")
async def salas_temporales(member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
    hub_id = int(get_progress_value("canal_crear_sala", "0") or 0)
    if after.channel and after.channel.id == hub_id:
        try:
            cat = after.channel.category
            overwrites = dict(cat.overwrites) if cat else {}
            overwrites[member] = discord.PermissionOverwrite(manage_channels=True, connect=True)
            sala = await member.guild.create_voice_channel(
                f"{PREFIJO_SALA}{member.display_name}"[:90], category=cat, overwrites=overwrites,
                reason="Sala temporal de rango Élite",
            )
            await member.move_to(sala)
        except discord.HTTPException as ex:
            print(f"⚠️ No pude crear la sala de {member}: {ex}")
    ch = before.channel
    if ch and ch.id != hub_id and ch.name.startswith(PREFIJO_SALA) and not ch.members:
        try:
            await ch.delete(reason="Sala temporal vacía")
        except discord.HTTPException:
            pass


# —— Rol personalizado (Leyenda) ——
@bot.command(name="mirol")
@_rango_minimo("leyenda")
async def mirol(ctx, color: str, *, nombre: str):
    """!mirol #ff8800 Señor del End"""
    nombre = nombre.strip()[:30]
    if any(p in nombre.lower() for p in PALABRAS_PROHIBIDAS_ROL):
        await ctx.reply("❌ Ese nombre no está permitido.", mention_author=False)
        return
    try:
        col = discord.Color(int(color.lstrip("#"), 16))
    except ValueError:
        await ctx.reply("❌ Color inválido. Usa formato `#ff8800`.", mention_author=False)
        return
    g = ctx.guild
    role = g.get_role(int(get_progress_value(f"rol_personal_{ctx.author.id}", "0") or 0))
    leyenda = g.get_role(rol_rango_id("leyenda"))
    try:
        if role:
            await role.edit(name=nombre, color=col, reason="Rol personalizado Leyenda")
        else:
            role = await g.create_role(name=nombre, color=col, reason="Rol personalizado Leyenda")
            set_progress_value(f"rol_personal_{ctx.author.id}", str(role.id))
            db.commit()
            if leyenda and leyenda.position + 1 < g.me.top_role.position:
                await role.edit(position=leyenda.position + 1)
        if role not in ctx.author.roles:
            await ctx.author.add_roles(role, reason="Rol personalizado Leyenda")
    except discord.HTTPException as ex:
        await ctx.reply(f"❌ No pude crear tu rol: {ex}", mention_author=False)
        return
    await ctx.reply(f"👑 Tu rol **{role.name}** está listo.", mention_author=False)


@bot.command(name="quitarmirol")
@commands.check(_es_staff_ctx)
async def quitarmirol(ctx, member: discord.Member):
    role = ctx.guild.get_role(int(get_progress_value(f"rol_personal_{member.id}", "0") or 0))
    if not role:
        await ctx.reply("Ese miembro no tiene rol personalizado.", mention_author=False)
        return
    await role.delete(reason=f"Quitado por {ctx.author}")
    set_progress_value(f"rol_personal_{member.id}", "0")
    db.commit()
    await ctx.reply(f"✅ Rol personalizado de {member.mention} eliminado.", mention_author=False)


# —— Líderes de labor (Élite+) ——
def es_lider(user_id: int, labor: str) -> bool:
    cursor.execute("SELECT 1 FROM lideres_labor WHERE user_id = ? AND labor = ?", (user_id, labor))
    return cursor.fetchone() is not None


@bot.command(name="lider")
@commands.has_permissions(administrator=True)
async def lider(ctx, member: discord.Member, labor: str):
    """!lider @user decoracion → puede aprobar reportes de esa labor (requiere Élite o más)."""
    if labor not in LABORES_REPORTABLES:
        await ctx.reply(f"Labor no válida. Opciones: {', '.join(LABORES_REPORTABLES)}", mention_author=False)
        return
    if not tiene_rango(member, "elite"):
        await ctx.reply("🔒 Un líder de labor necesita rango 💎 Élite o más.", mention_author=False)
        return
    cursor.execute("INSERT OR IGNORE INTO lideres_labor (user_id, labor) VALUES (?, ?)", (member.id, labor))
    db.commit()
    review = ctx.guild.get_channel(END_APORTE_REVIEW_CHANNEL_ID)
    if review:  # el líder necesita ver el canal donde llegan los reportes
        await review.set_permissions(member, view_channel=True, read_message_history=True, reason="Líder de labor")
    await ctx.reply(f"✅ {member.mention} es líder de **{LABORES[labor][0]} {LABORES[labor][1]}**.", mention_author=False)


@bot.command(name="quitarlider")
@commands.has_permissions(administrator=True)
async def quitarlider(ctx, member: discord.Member, labor: str):
    cursor.execute("DELETE FROM lideres_labor WHERE user_id = ? AND labor = ?", (member.id, labor))
    db.commit()
    cursor.execute("SELECT 1 FROM lideres_labor WHERE user_id = ?", (member.id,))
    review = ctx.guild.get_channel(END_APORTE_REVIEW_CHANNEL_ID)
    if review and not cursor.fetchone():
        await review.set_permissions(member, overwrite=None, reason="Ya no es líder de labor")
    await ctx.reply(f"✅ {member.mention} ya no es líder de `{labor}`.", mention_author=False)


# —— Padrinos (Veterano+): invitar a alguien de confianza ——
def padrino_bloqueado_hasta(user_id: int) -> str:
    return get_progress_value(f"padrino_bloqueo_{user_id}", "")


def ahijados_activos(user_id: int) -> int:
    cursor.execute("SELECT COUNT(*) AS c FROM padrinos WHERE padrino_id = ? AND status IN ('pending', 'aprobado')", (user_id,))
    return int(cursor.fetchone()["c"])


def cupo_padrino(member: discord.Member) -> int:
    nivel = nivel_de(member)
    return max((v for k, v in CUPO_PADRINO.items() if nivel >= NIVEL_RANGO[k]), default=0)


def construir_embed_padrino(row, estado: str) -> discord.Embed:
    colores = {"pending": 0xF1C40F, "aprobado": 0x3498DB, "ecr": 0x2ECC71}
    e = discord.Embed(title=f"🤝 Apadrinamiento #{row['id']}", color=colores.get(row["status"], 0xE74C3C))
    e.add_field(name="Padrino", value=f"<@{row['padrino_id']}>", inline=True)
    e.add_field(name="Ahijado", value=f"<@{row['ahijado_id']}>", inline=True)
    e.add_field(name="Por qué es de confianza", value=(row["motivo"] or "—")[:1024], inline=False)
    e.add_field(name="Estado", value=estado, inline=False)
    e.set_footer(text="ENDCORE TEAM · el padrino responde por su ahijado")
    return e


def vista_padrino(pid: int, status: str) -> discord.ui.View:
    v = discord.ui.View(timeout=None)
    acciones = {"pending": ["aprobar", "rechazar"], "aprobado": ["ecr", "retirar", "problemas"]}.get(status, [])
    for acc in acciones:
        v.add_item(PadrinoAccion(pid, acc))
    return v


class PadrinoAccion(discord.ui.DynamicItem[discord.ui.Button], template=r"pd:(?P<pid>\d+):(?P<acc>[a-z]+)"):
    ETIQUETAS = {
        "aprobar": ("Aprobar como invitado", discord.ButtonStyle.success),
        "rechazar": ("Rechazar", discord.ButtonStyle.danger),
        "ecr": ("Hacer ECR", discord.ButtonStyle.success),
        "retirar": ("Retirar", discord.ButtonStyle.secondary),
        "problemas": ("Retirar por problemas", discord.ButtonStyle.danger),
    }

    def __init__(self, pid: int, acc: str):
        label, style = self.ETIQUETAS[acc]
        super().__init__(discord.ui.Button(label=label, style=style, custom_id=f"pd:{pid}:{acc}"))
        self.pid, self.acc = pid, acc

    @classmethod
    async def from_custom_id(cls, interaction, item, match):
        return cls(int(match["pid"]), match["acc"])

    async def callback(self, interaction: discord.Interaction):
        if not isinstance(interaction.user, discord.Member) or not is_staff_member(interaction.user):
            await interaction.response.send_message("🔒 Solo el staff decide apadrinamientos.", ephemeral=True)
            return
        cursor.execute("SELECT * FROM padrinos WHERE id = ?", (self.pid,))
        row = cursor.fetchone()
        esperado = "pending" if self.acc in ("aprobar", "rechazar") else "aprobado"
        if not row or row["status"] != esperado:
            await interaction.response.send_message("ℹ️ Este apadrinamiento ya cambió de estado.", ephemeral=True)
            return
        g = interaction.guild
        ahijado = g.get_member(row["ahijado_id"])
        padrino = g.get_member(row["padrino_id"])
        nuevo, estado, aviso_a, aviso_p = row["status"], "", None, None
        try:
            if self.acc == "aprobar":
                inv = g.get_role(ROLE_INVITADO_ID)
                if ahijado and inv and inv not in ahijado.roles:
                    await ahijado.add_roles(inv, reason=f"Apadrinado por {row['padrino_nombre']}")
                nuevo = "aprobado"
                estado = f"🔵 En prueba como invitado · aprobado por {interaction.user.mention}"
                aviso_a = (f"🤝 **Bienvenido a ENDCORE TEAM como invitado.** Te apadrina **{row['padrino_nombre']}**. "
                           f"En unas {DIAS_PRUEBA_AHIJADO // 7} semanas el staff evaluará tu ingreso al team.")
                aviso_p = f"✅ Tu apadrinamiento de **{row['ahijado_nombre']}** fue aprobado. Ahora respondes por él/ella."
            elif self.acc == "rechazar":
                nuevo, estado = "rechazado", f"❌ Rechazado por {interaction.user.mention}"
                aviso_p = f"❌ Tu apadrinamiento de **{row['ahijado_nombre']}** no fue aprobado esta vez."
            elif self.acc == "ecr":
                ecr, inv = g.get_role(ROLE_ECR_ID), g.get_role(ROLE_INVITADO_ID)
                if ahijado:
                    if inv and inv in ahijado.roles:
                        await ahijado.remove_roles(inv, reason="Pasa a ECR")
                    if ecr:
                        await ahijado.add_roles(ecr, reason=f"Ingreso aprobado (padrino {row['padrino_nombre']})")
                    await actualizar_rango(ahijado, anunciar=False)
                bono = pa_valor("padrino")
                sumar_pa(row["padrino_id"], row["padrino_nombre"], bono, "padrino", ref=f"padrino#{row['id']}",
                         motivo=f"ahijado {row['ahijado_nombre']} entró a ECR", actor_id=interaction.user.id)
                nuevo, estado = "ecr", f"✅ Ya es ECR · padrino +{bono} PA · por {interaction.user.mention}"
                aviso_a = "🎉 **¡Ya eres miembro ECR!** Elige tu labor en el panel de labores y empieza a sumar PA."
                aviso_p = f"🎉 **{row['ahijado_nombre']}** entró a ECR. Ganaste **+{bono} PA** como padrino."
            else:
                nuevo = "retirado"
                estado = f"⚪ Retirado por {interaction.user.mention}"
                if self.acc == "problemas":
                    hasta = (today_local() + timedelta(days=DIAS_BLOQUEO_PADRINO)).isoformat()
                    set_progress_value(f"padrino_bloqueo_{row['padrino_id']}", hasta)
                    estado += f" · padrino sin poder apadrinar hasta {hasta}"
                    aviso_p = (f"⚠️ Se retiró el apadrinamiento de **{row['ahijado_nombre']}** por problemas. "
                               f"No podrás apadrinar hasta el {hasta}.")
        except discord.HTTPException as ex:
            await interaction.response.send_message(f"❌ Discord rechazó el cambio de roles: {ex}", ephemeral=True)
            return
        cursor.execute("UPDATE padrinos SET status = ?, decided_at = ? WHERE id = ?", (nuevo, local_now().isoformat(), self.pid))
        db.commit()
        cursor.execute("SELECT * FROM padrinos WHERE id = ?", (self.pid,))
        row = cursor.fetchone()
        await interaction.response.edit_message(embed=construir_embed_padrino(row, estado), view=vista_padrino(self.pid, nuevo))
        await log_staff_action(f"padrino_{self.acc}", self.pid, row["ahijado_id"], row["ahijado_nombre"],
                               interaction.user.id, str(interaction.user), None, None)
        for m, txt in ((ahijado, aviso_a), (padrino, aviso_p)):
            if m and txt:
                try:
                    await m.send(txt)
                except discord.HTTPException:
                    pass
        if self.acc == "ecr" and padrino:
            await actualizar_rango(padrino)


@bot.command(name="apadrinar")
@_rango_minimo("veterano")
async def apadrinar(ctx, persona: discord.Member, *, motivo: str):
    """!apadrinar @persona es mi amigo de hace años y farmea mucho"""
    if persona.bot or persona.id == ctx.author.id or any(r.id == ROLE_ECR_ID for r in persona.roles):
        await ctx.reply("❌ Solo puedes apadrinar a alguien que todavía no es ECR.", mention_author=False)
        return
    hasta = padrino_bloqueado_hasta(ctx.author.id)
    if hasta and hasta >= today_local().isoformat():
        await ctx.reply(f"🔒 No puedes apadrinar hasta el {hasta}.", mention_author=False)
        return
    cupo = cupo_padrino(ctx.author)
    if ahijados_activos(ctx.author.id) >= cupo:
        await ctx.reply(f"🔒 Ya tienes {cupo} ahijado(s) en curso. Sube de rango para apadrinar a más.", mention_author=False)
        return
    canal = await canal_por_rango(ctx.guild, "padrinos", "🤝・padrinos", "staff", None)
    if not canal:
        await ctx.reply("❌ No encontré el canal de padrinos. Avisa al staff.", mention_author=False)
        return
    cursor.execute(
        "INSERT INTO padrinos (padrino_id, padrino_nombre, ahijado_id, ahijado_nombre, motivo, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        (ctx.author.id, ctx.author.display_name, persona.id, persona.display_name, motivo[:500], local_now().isoformat()),
    )
    pid = cursor.lastrowid
    db.commit()
    cursor.execute("SELECT * FROM padrinos WHERE id = ?", (pid,))
    row = cursor.fetchone()
    staff = ctx.guild.get_role(ROLE_STAFF_ID)
    msg = await canal.send(content=staff.mention if staff else None,
                           embed=construir_embed_padrino(row, "🟡 Esperando decisión del staff"),
                           view=vista_padrino(pid, "pending"))
    cursor.execute("UPDATE padrinos SET review_message_id = ? WHERE id = ?", (msg.id, pid))
    db.commit()
    await ctx.reply(f"🤝 Solicitud enviada. El staff decidirá si **{persona.display_name}** entra como invitado.", mention_author=False)


async def recordar_ahijados():
    """Avisa al staff cuando un ahijado cumple su periodo de prueba."""
    limite = (local_now() - timedelta(days=DIAS_PRUEBA_AHIJADO)).isoformat()
    cursor.execute("SELECT * FROM padrinos WHERE status = 'aprobado' AND recordado = 0 AND decided_at <= ?", (limite,))
    filas = cursor.fetchall()
    if not filas or not bot.guilds:
        return
    canal = await canal_por_rango(bot.guilds[0], "padrinos", "🤝・padrinos", "staff", None)
    if not canal:
        return
    for row in filas:
        await canal.send(
            f"📅 <@{row['ahijado_id']}> cumplió **{DIAS_PRUEBA_AHIJADO // 7} semanas** de prueba (padrino <@{row['padrino_id']}>). "
            f"¿Pasa a ECR? Usa los botones del apadrinamiento #{row['id']}.",
            allowed_mentions=discord.AllowedMentions.none(),
        )
        cursor.execute("UPDATE padrinos SET recordado = 1 WHERE id = ?", (row["id"],))
    db.commit()


# on_ready y la tarea de cada hora actualizan los paneles a la vez: sin turno, cada una publicaba el suyo.
_turno_mensajes_fijos = asyncio.Lock()


async def obtener_mensaje_fijo(channel: discord.TextChannel, tipo: str):
    async with _turno_mensajes_fijos:
        cursor.execute("SELECT message_id FROM mensajes_fijos WHERE tipo = ?", (tipo,))
        row = cursor.fetchone()
        if row:
            try:
                return await channel.fetch_message(row["message_id"])
            except discord.NotFound:  # solo si lo borraron; un fallo de red no debe publicar otro panel
                print(f"⚠️ El mensaje fijo {tipo} ya no existe: publico otro")
        msg = await channel.send("Cargando...")
        cursor.execute("INSERT OR REPLACE INTO mensajes_fijos (tipo, message_id) VALUES (?, ?)", (tipo, msg.id))
        db.commit()
        return msg

async def eliminar_mensaje_fijo_si_existe(channel: discord.TextChannel, tipo: str):
    cursor.execute("SELECT message_id FROM mensajes_fijos WHERE tipo = ?", (tipo,))
    row = cursor.fetchone()

    if row and row["message_id"]:
        try:
            msg = await channel.fetch_message(row["message_id"])
            await msg.delete()
            print(f"🗑️ Mensaje fijo eliminado: {tipo}")
        except Exception as e:
            print(f"⚠️ No se pudo eliminar mensaje fijo {tipo}: {e}")

    cursor.execute("DELETE FROM mensajes_fijos WHERE tipo = ?", (tipo,))
    db.commit()


async def recrear_mensajes_fijos_ordenados(channel: discord.TextChannel, tipos: list[str]):
    async with _turno_mensajes_fijos:
        existentes = []

        for tipo in tipos:
            cursor.execute("SELECT message_id FROM mensajes_fijos WHERE tipo = ?", (tipo,))
            row = cursor.fetchone()
            msg = None
            if row:
                try:
                    msg = await channel.fetch_message(row["message_id"])
                except discord.NotFound:
                    msg = None
            existentes.append((tipo, msg))

        ids_existentes = [msg.id for _, msg in existentes if msg is not None]
        orden_correcto = len(ids_existentes) == len(tipos) and ids_existentes == sorted(ids_existentes)

        if orden_correcto:
            return {tipo: msg for tipo, msg in existentes if msg is not None}

        print(f"🔁 Reordenando mensajes fijos en {channel.name}: {', '.join(tipos)}")

        for tipo, msg in existentes:
            if msg is not None:
                try:
                    await msg.delete()
                except Exception:
                    pass
            cursor.execute("DELETE FROM mensajes_fijos WHERE tipo = ?", (tipo,))

        db.commit()

        nuevos = {}
        for tipo in tipos:
            nuevo = await channel.send("Cargando...")
            cursor.execute(
                "INSERT OR REPLACE INTO mensajes_fijos (tipo, message_id) VALUES (?, ?)",
                (tipo, nuevo.id)
            )
            nuevos[tipo] = nuevo

        db.commit()
        return nuevos

async def limpiar_mensajes_duplicados_por_titulo(
    channel: discord.TextChannel,
    titulos_objetivo: list[str],
    keep_message_ids: list[int] | None = None,
    limite: int = 100
):
    titulos_normalizados = {t.strip().lower() for t in titulos_objetivo if t}
    keep_ids = set(keep_message_ids or [])

    candidatos = []
    async for msg in channel.history(limit=limite):
        if msg.author != bot.user or not msg.embeds:
            continue

        titulo = (msg.embeds[0].title or '').strip()
        if titulo.lower() in titulos_normalizados:
            candidatos.append(msg)

    grupos = {}
    for msg in candidatos:
        titulo = (msg.embeds[0].title or '').strip().lower()
        grupos.setdefault(titulo, []).append(msg)

    for _, mensajes in grupos.items():
        if len(mensajes) <= 1:
            continue

        mensajes.sort(key=lambda m: m.created_at)

        mensaje_a_conservar = None
        for msg in mensajes:
            if msg.id in keep_ids:
                mensaje_a_conservar = msg
                break

        if mensaje_a_conservar is None:
            mensaje_a_conservar = mensajes[-1]

        for msg in mensajes:
            if msg.id == mensaje_a_conservar.id:
                continue
            try:
                await msg.delete()
                print(f"🧹 Duplicado eliminado en {channel.name}: {msg.id}")
            except Exception as e:
                print(f"⚠️ No se pudo eliminar duplicado {msg.id}: {e}")

def is_staff_member(member: discord.Member) -> bool:
    return (
        any(r.id == ROLE_STAFF_ID for r in member.roles)
        or member.guild_permissions.administrator
    )

def get_staff_action_info(action: str) -> tuple[str, str]:
    mapping = {
        "end_request_created": (
            "📥 Nueva solicitud de End aportada",
            "El usuario envió cantidad + evidencia y quedó pendiente de revisión del staff."
        ),
        "end_request_approved": (
            "✅ Solicitud aprobada",
            "La evidencia fue aceptada y la cantidad ya fue sumada al ranking público de End aportada."
        ),
        "end_request_rejected": (
            "❌ Solicitud rechazada",
            "La evidencia fue revisada y rechazada por el staff. No se sumó al ranking público."
        ),
    }
    return mapping.get(
        action,
        ("🛡 Acción de staff", "Se registró una acción administrativa.")
    )

# ===============================
# COOLDOWNS PERSISTENTES
# ===============================
def cleanup_expired_cooldowns():
    cursor.execute(
        "DELETE FROM user_cooldowns WHERE expires_at <= ?",
        (iso_utc_now(),)
    )
    db.commit()

def set_cooldown(feature: str, user_id: int, seconds: int):
    expires_at = (utc_now().timestamp() + seconds)
    expires_iso = datetime.fromtimestamp(expires_at, tz=UTC_TZ).isoformat()
    cursor.execute("""
        INSERT OR REPLACE INTO user_cooldowns (feature, user_id, expires_at)
        VALUES (?, ?, ?)
    """, (feature, user_id, expires_iso))
    db.commit()

def get_cooldown_remaining(feature: str, user_id: int) -> int:
    cleanup_expired_cooldowns()
    cursor.execute("""
        SELECT expires_at
        FROM user_cooldowns
        WHERE feature = ? AND user_id = ?
    """, (feature, user_id))
    row = cursor.fetchone()
    if not row:
        return 0

    expires_dt = parse_iso_datetime(row["expires_at"])
    if not expires_dt:
        cursor.execute("DELETE FROM user_cooldowns WHERE feature = ? AND user_id = ?", (feature, user_id))
        db.commit()
        return 0

    restante = int((expires_dt - utc_now()).total_seconds())
    if restante <= 0:
        cursor.execute("DELETE FROM user_cooldowns WHERE feature = ? AND user_id = ?", (feature, user_id))
        db.commit()
        return 0

    return restante

# ===============================
# REQUESTS / LOGS
# ===============================
def get_request_by_review_message_id(message_id: int):
    cursor.execute("""
        SELECT id, user_id, username, fecha, cantidad, image_url, status,
               rejection_reason, review_message_id, reviewed_by, reviewed_at, created_at,
               ubicacion
        FROM end_requests
        WHERE review_message_id = ?
    """, (message_id,))
    return cursor.fetchone()

def get_request_by_id(request_id: int):
    cursor.execute("""
        SELECT id, user_id, username, fecha, cantidad, image_url, status,
               rejection_reason, review_message_id, reviewed_by, reviewed_at, created_at,
               ubicacion
        FROM end_requests
        WHERE id = ?
    """, (request_id,))
    return cursor.fetchone()

async def log_staff_action(
    action: str,
    request_id: int | None,
    target_user_id: int | None,
    target_username: str | None,
    actor_user_id: int | None,
    actor_username: str | None,
    amount: int | None,
    reason: str | None = None
):
    created_at = iso_utc_now()

    cursor.execute("""
        INSERT INTO staff_logs (
            action, request_id, target_user_id, target_username,
            actor_user_id, actor_username, amount, reason, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        action,
        request_id,
        target_user_id,
        target_username,
        actor_user_id,
        actor_username,
        amount,
        reason,
        created_at
    ))
    db.commit()

    if STAFF_LOG_CHANNEL_ID:
        try:
            ch = bot.get_channel(STAFF_LOG_CHANNEL_ID)
            if ch:
                color = discord.Color.blurple()
                if action == "end_request_approved":
                    color = discord.Color.green()
                elif action == "end_request_rejected":
                    color = discord.Color.red()
                elif action == "end_request_created":
                    color = discord.Color.orange()

                action_title, action_desc = get_staff_action_info(action)

                embed = discord.Embed(
                    title="🛡 Staff Log",
                    description=action_desc,
                    color=color,
                    timestamp=utc_now()
                )

                embed.add_field(name="Acción", value=action_title, inline=False)

                if request_id:
                    embed.add_field(name="Solicitud", value=f"`#{request_id}`", inline=True)
                if target_user_id:
                    embed.add_field(name="Usuario", value=f"<@{target_user_id}>", inline=True)
                if amount is not None:
                    embed.add_field(name="Cantidad", value=f"`{amount}` end aportada", inline=True)
                if actor_user_id:
                    embed.add_field(name="Realizado por", value=f"<@{actor_user_id}>", inline=True)
                if reason:
                    embed.add_field(name="Motivo", value=reason[:1024], inline=False)

                await ch.send(embed=embed)
        except Exception as e:
            print(f"⚠️ No se pudo enviar log al canal staff: {e}")

def construir_embed_revision(row) -> discord.Embed:
    color, estado = {
        "approved": (0x2ECC71, f"✅ Aprobada por <@{row['reviewed_by']}>"),
        "rejected": (0xE74C3C, f"❌ Rechazada por <@{row['reviewed_by']}> · {row['rejection_reason']}"),
    }.get(row["status"], (0xF1C40F, "🟡 Pendiente de revisión"))
    e = discord.Embed(title=f"🪨 End aportada #{row['id']}", color=color)
    e.add_field(name="Miembro", value=f"<@{row['user_id']}>", inline=True)
    e.add_field(name="Cantidad", value=f"**{row['cantidad']}** shulkers", inline=True)
    e.add_field(name="Fecha", value=row["fecha"], inline=True)
    if row["ubicacion"]:
        e.add_field(name="📍 Dónde la dejó", value=row["ubicacion"], inline=False)
    e.add_field(name="Estado", value=estado, inline=False)
    e.set_image(url=row["image_url"])
    e.set_footer(text=f"ENDCORE TEAM · solicitud de End #{row['id']}")
    return e

# ===============================
# PANEL PROGRESO (ISLA PRINCIPAL + SECUNDARIA)
# ===============================
def asegurar_base_progreso_si_falta():
    if not get_progress_value("base_level", ""):
        set_progress_value("base_level", str(DEFAULT_BASE_LEVEL))
        set_progress_value("base_shulkers", str(total_shulkers_all_time()))
        set_progress_value("base_date", local_date_str())
        print(f"✅ Base progreso Principal creada: {DEFAULT_BASE_LEVEL:,}")

    if not get_progress_value("base_level_secundaria", ""):
        set_progress_value("base_level_secundaria", str(DEFAULT_BASE_LEVEL_SECUNDARIA))
        set_progress_value("base_shulkers_secundaria", str(total_secundaria_all_time()))
        set_progress_value("base_date_secundaria", local_date_str())
        print(f"✅ Base progreso Secundaria creada: {DEFAULT_BASE_LEVEL_SECUNDARIA:,}")


def _calcular_progreso_isla(base_level: int, base_shulkers: int, total_sh: int, hoy_sh: int):
    nuevos_sh = max(0, total_sh - base_shulkers)
    niveles_ganados = nuevos_sh * LEVELS_PER_SHULKER
    nivel_estimado = base_level + niveles_ganados
    faltan_meta = max(0, TARGET_NEXT_LEVEL - nivel_estimado)
    shulkers_meta = (faltan_meta + LEVELS_PER_SHULKER - 1) // LEVELS_PER_SHULKER if LEVELS_PER_SHULKER > 0 else 0
    pv_meta, sh_meta = shulkers_a_pv_y_shulkers(shulkers_meta)
    faltan_diario = max(0, DAILY_SHULKER_GOAL - hoy_sh)
    pct_meta = (nivel_estimado / TARGET_NEXT_LEVEL) * 100 if TARGET_NEXT_LEVEL else 0
    pct_dia = (hoy_sh / DAILY_SHULKER_GOAL) * 100 if DAILY_SHULKER_GOAL else 0
    return {
        "nuevos_sh": nuevos_sh,
        "niveles_ganados": niveles_ganados,
        "nivel_estimado": nivel_estimado,
        "pv_meta": pv_meta,
        "sh_meta": sh_meta,
        "faltan_diario": faltan_diario,
        "pct_meta": pct_meta,
        "pct_dia": pct_dia,
        "bar_meta": barra_meta(nivel_estimado, TARGET_NEXT_LEVEL, largo=20),
        "bar_dia": barra_meta(hoy_sh, DAILY_SHULKER_GOAL, largo=20),
        "hoy_sh": hoy_sh,
    }


def _embed_progreso_isla(
    titulo: str,
    color: discord.Color,
    base_level: int,
    base_date: str,
    datos: dict,
):
    embed = discord.Embed(
        title=titulo,
        color=color,
        timestamp=utc_now()
    )
    embed.add_field(
        name="🔹 NIVEL ACTUAL",
        value=f"**{datos['nivel_estimado']:,}**",
        inline=False
    )
    embed.add_field(
        name="📦 META DIARIA",
        value=(
            f"`{datos['hoy_sh']:,} / {DAILY_SHULKER_GOAL:,} shulkers`\n"
            f"`{datos['bar_dia']}` `{datos['pct_dia']:.1f}%`\n"
            f"Faltan: `{datos['faltan_diario']:,}`"
        ),
        inline=False
    )
    embed.add_field(
        name="🏆 PRÓXIMA META GLOBAL",
        value=(
            f"`{datos['nivel_estimado']:,} / {TARGET_NEXT_LEVEL:,}`\n"
            f"`{datos['bar_meta']}` `{datos['pct_meta']:.1f}%`\n"
            f"Faltan: `{datos['pv_meta']}` PVS + `{datos['sh_meta']}` SHULKERS"
        ),
        inline=False
    )
    embed.set_footer(
        text=f"Base exacta: {base_level:,} | Desde: {base_date or 'sin calibrar'} | {footer_hora_local()}"
    )
    return embed


async def actualizar_panel_progreso():
    try:
        if not PROGRESS_CHANNEL_ID:
            return

        channel = bot.get_channel(PROGRESS_CHANNEL_ID)
        if not channel:
            print("⚠️ No se encontró PROGRESS_CHANNEL_ID")
            return

        # —— Isla Principal ——
        base_level_p = int(get_progress_value("base_level", "0") or 0)
        base_shulkers_p = int(get_progress_value("base_shulkers", "0") or 0)
        base_date_p = get_progress_value("base_date", "")
        datos_p = _calcular_progreso_isla(
            base_level_p,
            base_shulkers_p,
            total_shulkers_all_time(),
            total_shulkers_today(),
        )
        embed_p = _embed_progreso_isla(
            "🏝️ ISLA PRINCIPAL — PROGRESO",
            discord.Color.dark_teal(),
            base_level_p,
            base_date_p,
            datos_p,
        )

        # —— Isla Secundaria ——
        base_level_s = int(get_progress_value("base_level_secundaria", "0") or 0)
        base_shulkers_s = int(get_progress_value("base_shulkers_secundaria", "0") or 0)
        base_date_s = get_progress_value("base_date_secundaria", "")
        datos_s = _calcular_progreso_isla(
            base_level_s,
            base_shulkers_s,
            total_secundaria_all_time(),
            total_secundaria_today(),
        )
        embed_s = _embed_progreso_isla(
            "🌿 ISLA SECUNDARIA — PROGRESO",
            discord.Color.teal(),
            base_level_s,
            base_date_s,
            datos_s,
        )

        mensajes = await recrear_mensajes_fijos_ordenados(channel, [
            "panel_progreso_principal",
            "panel_progreso_secundaria",
        ])
        await mensajes["panel_progreso_principal"].edit(content=None, embed=embed_p)
        await mensajes["panel_progreso_secundaria"].edit(content=None, embed=embed_s)

        # Limpia el panel viejo de una sola isla si existía
        await eliminar_mensaje_fijo_si_existe(channel, "panel_progreso")

        await limpiar_mensajes_duplicados_por_titulo(
            channel,
            [embed_p.title, embed_s.title],
            keep_message_ids=[
                mensajes["panel_progreso_principal"].id,
                mensajes["panel_progreso_secundaria"].id,
            ],
        )
        print("✅ Paneles de progreso (Principal + Secundaria) actualizados")
    except Exception as e:
        print(f"❌ Error en actualizar_panel_progreso: {e}")

# ===============================
# RANKINGS
# ===============================
def _top_compacto(datos, limite: int = 5) -> str:
    """Una línea por persona: medalla, nombre y total."""
    if not datos:
        return "*Aún sin registros*"
    medallas = ["🥇", "🥈", "🥉"]
    lineas = []
    for i, row in enumerate(datos[:limite], start=1):
        icono = medallas[i - 1] if i <= 3 else f"`{i}.`"
        lineas.append(f"{icono} **{cortar_nombre(row['username'], 14)}** · `{format_number(int(row['s'] or 0))}`")
    return "\n".join(lineas)


async def crear_embed_ranking_completo(
    titulo: str,
    color: discord.Color,
    mensual,
    semanal,
    mes_pasado,
    total_mensual: int,
    total_semanal: int,
    total_mes_pasado: int,
    inicio_semana: date,
    inicio_mes_pasado: date,
    fin_mes_pasado: date,
    *,
    mostrar_equivalencias: bool = True,
    unidad: str = "shulkers",
):
    """Ranking minimalista: mes y semana en dos columnas, totales y MVP del mes pasado."""
    hoy = today_local()
    embed = discord.Embed(
        title=titulo,
        description=f"**{MESES_ES[hoy.month].capitalize()} {hoy.year}** · semana desde el {inicio_semana.day} de {MESES_ES[inicio_semana.month].lower()}",
        color=color,
        timestamp=utc_now(),
    )
    guild = bot.guilds[0] if bot.guilds else None
    if guild and guild.icon:
        embed.set_thumbnail(url=guild.icon.url)

    embed.add_field(name="🏆 Este mes", value=_top_compacto(mensual), inline=True)
    embed.add_field(name="⚔️ Esta semana", value=_top_compacto(semanal), inline=True)

    if mostrar_equivalencias:
        _, niv_m, pv_m, rest_m = equivalencias(total_mensual)
        _, _, pv_s, rest_s = equivalencias(total_semanal)
        totales = (
            f"**Mes** · `{format_number(total_mensual)}` {unidad} · `{pv_m}` PV + `{rest_m}` · `{format_number(niv_m)}` niveles\n"
            f"**Semana** · `{format_number(total_semanal)}` {unidad} · `{pv_s}` PV + `{rest_s}`"
        )
    else:
        totales = (
            f"**Mes** · `{format_number(total_mensual)}` {unidad}\n"
            f"**Semana** · `{format_number(total_semanal)}` {unidad}"
        )
    embed.add_field(name="📊 Totales del team", value=totales, inline=False)

    # El mes pasado solo se muestra si de verdad hubo registros (evita rangos falsos tras reiniciar la DB).
    if mes_pasado and fin_mes_pasado < hoy.replace(day=1):
        mvp = mes_pasado[0]
        embed.add_field(
            name=f"👑 MVP de {MESES_ES[fin_mes_pasado.month].lower()}",
            value=(
                f"**{cortar_nombre(mvp['username'], 18)}** · `{format_number(int(mvp['s'] or 0))}` {unidad}"
                f" · total del team `{format_number(total_mes_pasado)}`"
            ),
            inline=False,
        )

    embed.set_footer(text="ENDCORE TEAM · se actualiza solo")
    return embed


async def total_periodo(where_sql: str, params: tuple) -> int:
    cursor.execute(f"SELECT COALESCE(SUM(total), 0) AS total FROM shulker WHERE {where_sql}", params)
    row = cursor.fetchone()
    return int(row["total"] or 0)

async def total_periodo_rango(tabla: str, desde: str, hasta: str) -> int:
    cursor.execute(
        f"SELECT COALESCE(SUM(total), 0) AS total FROM {tabla} WHERE fecha >= ? AND fecha < ?",
        (desde, hasta)
    )
    row = cursor.fetchone()
    return int(row["total"] or 0)

def obtener_rango_mes_pasado() -> tuple[date, date, date]:
    hoy = today_local()
    inicio_mes_actual = hoy.replace(day=1)
    fin_mes_pasado = inicio_mes_actual - timedelta(days=1)
    inicio_mes_pasado = fin_mes_pasado.replace(day=1)

    if inicio_mes_actual < BOT_START_DATE:
        inicio_mes_actual = BOT_START_DATE
    if inicio_mes_pasado < BOT_START_DATE:
        inicio_mes_pasado = BOT_START_DATE
    if fin_mes_pasado < BOT_START_DATE:
        fin_mes_pasado = BOT_START_DATE

    return inicio_mes_pasado, inicio_mes_actual, fin_mes_pasado

async def actualizar_todos_los_ranking():
    try:
        channel = bot.get_channel(RANKING_CHANNEL_ID)
        if not channel:
            print("⚠️ No se encontró RANKING_CHANNEL_ID")
            return

        hoy = today_local()
        inicio_mes = clamp_start(hoy.replace(day=1))
        inicio_semana_natural = clamp_start(hoy - timedelta(days=hoy.weekday()))
        inicio_semana = max(inicio_semana_natural, inicio_mes)
        inicio_mes_pasado, inicio_mes_actual, fin_mes_pasado = obtener_rango_mes_pasado()

        cursor.execute("""
            SELECT username, SUM(total) as s
            FROM shulker
            WHERE fecha >= ?
            GROUP BY user_id
            ORDER BY s DESC
            LIMIT 5
        """, (str(inicio_mes),))
        mensual = cursor.fetchall()
        total_mensual = await total_periodo("fecha >= ?", (str(inicio_mes),))

        cursor.execute("""
            SELECT username, SUM(total) as s
            FROM shulker
            WHERE fecha >= ?
            GROUP BY user_id
            ORDER BY s DESC
            LIMIT 5
        """, (str(inicio_semana),))
        semanal = cursor.fetchall()
        total_semanal = await total_periodo("fecha >= ?", (str(inicio_semana),))

        cursor.execute("""
            SELECT username, SUM(total) as s
            FROM shulker
            WHERE fecha >= ? AND fecha < ?
            GROUP BY user_id
            ORDER BY s DESC
            LIMIT 5
        """, (str(inicio_mes_pasado), str(inicio_mes_actual)))
        mensual_pasado = cursor.fetchall()
        total_mensual_pasado = await total_periodo_rango(
            "shulker",
            str(inicio_mes_pasado),
            str(inicio_mes_actual)
        )

        embed = await crear_embed_ranking_completo(
            "🏝️  Isla Principal · Ranking",
            discord.Color(0x3498DB),
            mensual,
            semanal,
            mensual_pasado,
            total_mensual,
            total_semanal,
            total_mensual_pasado,
            inicio_semana,
            inicio_mes_pasado,
            fin_mes_pasado,
            mostrar_equivalencias=True,
            unidad="shulkers",
        )

        for tipo_old in (
            "ranking_diario",
            "ranking_mes_pasado",
            "ranking_mensual",
            "ranking_semanal",
        ):
            await eliminar_mensaje_fijo_si_existe(channel, tipo_old)

        msg = await obtener_mensaje_fijo(channel, "ranking_principal_unificado")
        await msg.edit(content=None, embed=embed)
        await limpiar_mensajes_duplicados_por_titulo(
            channel,
            [embed.title],
            keep_message_ids=[msg.id],
        )
        print("✅ Ranking Principal unificado actualizado")
    except Exception as e:
        print(f"❌ Error en actualizar_todos_los_ranking: {e}")

# ===============================
# RANKINGS ISLA SECUNDARIA
# ===============================
async def actualizar_rankings_secundaria():
    try:
        channel = bot.get_channel(SECUNDARIA_RANKING_CHANNEL_ID)
        if not channel:
            print("⚠️ No se encontró SECUNDARIA_RANKING_CHANNEL_ID")
            return

        hoy = today_local()
        inicio_mes = clamp_start(hoy.replace(day=1))
        inicio_semana_natural = clamp_start(hoy - timedelta(days=hoy.weekday()))
        inicio_semana = max(inicio_semana_natural, inicio_mes)
        inicio_mes_pasado, inicio_mes_actual, fin_mes_pasado = obtener_rango_mes_pasado()

        cursor.execute("""
            SELECT username, SUM(total) as s
            FROM shulker_secundaria
            WHERE fecha >= ?
            GROUP BY user_id
            ORDER BY s DESC
            LIMIT 5
        """, (str(inicio_mes),))
        mensual = cursor.fetchall()
        total_mensual = total_secundaria_periodo("fecha >= ?", (str(inicio_mes),))

        cursor.execute("""
            SELECT username, SUM(total) as s
            FROM shulker_secundaria
            WHERE fecha >= ?
            GROUP BY user_id
            ORDER BY s DESC
            LIMIT 5
        """, (str(inicio_semana),))
        semanal = cursor.fetchall()
        total_semanal = total_secundaria_periodo("fecha >= ?", (str(inicio_semana),))

        cursor.execute("""
            SELECT username, SUM(total) as s
            FROM shulker_secundaria
            WHERE fecha >= ? AND fecha < ?
            GROUP BY user_id
            ORDER BY s DESC
            LIMIT 5
        """, (str(inicio_mes_pasado), str(inicio_mes_actual)))
        mensual_pasado = cursor.fetchall()
        total_mensual_pasado = await total_periodo_rango(
            "shulker_secundaria",
            str(inicio_mes_pasado),
            str(inicio_mes_actual)
        )

        embed = await crear_embed_ranking_completo(
            "🌿  Isla Secundaria · Ranking",
            discord.Color(0x2ECC71),
            mensual,
            semanal,
            mensual_pasado,
            total_mensual,
            total_semanal,
            total_mensual_pasado,
            inicio_semana,
            inicio_mes_pasado,
            fin_mes_pasado,
            mostrar_equivalencias=True,
            unidad="shulkers",
        )

        for tipo_old in (
            "ranking_secundaria_mes_pasado",
            "ranking_secundaria_mensual",
            "ranking_secundaria_semanal",
        ):
            await eliminar_mensaje_fijo_si_existe(channel, tipo_old)

        msg = await obtener_mensaje_fijo(channel, "ranking_secundaria_unificado")
        await msg.edit(content=None, embed=embed)
        await limpiar_mensajes_duplicados_por_titulo(
            channel,
            [embed.title],
            keep_message_ids=[msg.id],
        )
        print("✅ Ranking Secundaria unificado actualizado")
    except Exception as e:
        print(f"❌ Error en actualizar_rankings_secundaria: {e}")

# ===============================
# ESTADO ACTUAL DEL EVENTO
# ===============================
def _texto_top_evento(top) -> str:
    if not top:
        return "_Nadie registró en este evento_"
    maximo = int(top[0]["s"] or 0)
    lines = []
    for i, row in enumerate(top, start=1):
        user = cortar_nombre(row["username"], 20)
        t = int(row["s"] or 0)
        medalla = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"`#{i}`"
        porcentaje = int(round((t / maximo) * 100)) if maximo > 0 else 0
        bar_user = barra_progreso(t, maximo, largo=10)
        lines.append(f"{medalla} **{user}** — `{t}` shulkers ({porcentaje}%)\n{bar_user}")
    return "\n\n".join(lines)


def construir_embed_evento_activo():
    if EVENTO_TIPO == "end":
        desc = (
            f"**Estado:** 🟢 EN CURSO\n"
            f"**Tipo:** {_label_tipo_evento()}\n"
            f"Puedes registrar shulkers eligiendo **Evento** en el menú de registro."
        )
    else:
        desc = (
            f"**Estado:** 🟢 EN CURSO\n"
            f"**Tipo:** {_label_tipo_evento()}\n"
            f"Este evento **no** usa registro de shulkers en el bot.\n"
            f"El progreso se mide en el juego / según las reglas del staff."
        )

    embed = discord.Embed(
        title=f"🎉 {EVENTO_NOMBRE}",
        description=desc,
        color=discord.Color.gold(),
        timestamp=utc_now()
    )

    if EVENTO_OBJETIVO:
        embed.add_field(name="🎯 Objetivo", value=EVENTO_OBJETIVO[:1024], inline=False)

    if EVENTO_TIPO == "end":
        total = total_evento_shulkers()
        faltan = max(0, EVENTO_GOAL_SHULKERS - total)
        pv_actual, sh_actual = shulkers_a_pv_y_shulkers(total)
        pv_faltan, sh_faltan = shulkers_a_pv_y_shulkers(faltan)
        pct = (total / EVENTO_GOAL_SHULKERS) * 100 if EVENTO_GOAL_SHULKERS else 0
        bar = barra_meta(total, EVENTO_GOAL_SHULKERS, largo=20)
        top = get_evento_top(10)
        embed.add_field(
            name="📦 Meta (End / PVs)",
            value=(
                f"**{EVENTO_GOAL_PVS} PVs** (`{EVENTO_GOAL_SHULKERS}` shulkers)\n"
                f"`{bar}` `{pct:.1f}%`\n"
                f"**Registrado:** `{total}` shulkers (`{pv_actual}` PVs + `{sh_actual}`)\n"
                f"**Faltan:** `{faltan}` shulkers (`{pv_faltan}` PVs + `{sh_faltan}`)"
            ),
            inline=False
        )
        embed.add_field(name="🏆 Top del Evento", value=_texto_top_evento(top), inline=False)

    if EVENTO_PARTICIPANTES:
        embed.add_field(name="👥 Participantes", value=EVENTO_PARTICIPANTES[:1024], inline=False)
    if EVENTO_RECOMPENSAS:
        embed.add_field(name="🎁 Recompensas", value=EVENTO_RECOMPENSAS[:1024], inline=False)
    if EVENTO_REGLAS:
        embed.add_field(name="📜 Reglas", value=EVENTO_REGLAS[:1024], inline=False)

    embed.set_footer(text=f"Desde {EVENTO_START_DATE} | {footer_hora_local()}")
    return embed


def construir_embed_evento_terminado():
    if EVENTO_TIPO == "end":
        total = total_evento_shulkers()
        pv_actual, sh_actual = shulkers_a_pv_y_shulkers(total)
        top = get_evento_top(10)
        ganador = top[0] if top else None
        if ganador:
            g_name = ganador["username"]
            g_total = int(ganador["s"] or 0)
            g_pv, g_sh = shulkers_a_pv_y_shulkers(g_total)
            desc = (
                f"## 🏆 ¡Felicitaciones a **{g_name}**!\n"
                f"Ganador con **`{g_total}`** shulkers (`{g_pv}` PVs + `{g_sh}`)\n\n"
                f"El evento **{EVENTO_NOMBRE}** ha terminado.\n"
                f"Ya **no se pueden registrar** más shulkers de evento."
            )
        else:
            desc = (
                f"El evento **{EVENTO_NOMBRE}** ha terminado.\n"
                f"No hubo registros válidos de End en el bot."
            )
    else:
        desc = (
            f"El evento **{EVENTO_NOMBRE}** ha terminado.\n"
            f"**Tipo:** {_label_tipo_evento()}\n"
            f"Los ganadores se definen según el ranking/reglas del juego o del staff."
        )
        top = None
        total = 0
        pv_actual = sh_actual = 0

    embed = discord.Embed(
        title=f"🏁 {EVENTO_NOMBRE} — TERMINADO",
        description=desc,
        color=discord.Color.dark_gold(),
        timestamp=utc_now()
    )

    if EVENTO_OBJETIVO:
        embed.add_field(name="🎯 Objetivo", value=EVENTO_OBJETIVO[:1024], inline=False)

    if EVENTO_TIPO == "end":
        embed.add_field(
            name="📦 Resumen final",
            value=(
                f"**Meta:** `{EVENTO_GOAL_PVS}` PVs (`{EVENTO_GOAL_SHULKERS}` shulkers)\n"
                f"**Total team:** `{total}` shulkers (`{pv_actual}` PVs + `{sh_actual}`)\n"
                f"**Periodo:** `{EVENTO_START_DATE}` → fin"
            ),
            inline=False
        )
        embed.add_field(name="🏅 Clasificación final", value=_texto_top_evento(top), inline=False)

    if EVENTO_RECOMPENSAS:
        embed.add_field(name="🎁 Recompensas", value=EVENTO_RECOMPENSAS[:1024], inline=False)
    embed.set_footer(text=f"Panel permanente del evento cerrado | {footer_hora_local()}")
    return embed


async def actualizar_estado_evento():
    try:
        channel = bot.get_channel(EVENTO_RANKING_CHANNEL_ID)
        if not channel:
            print("⚠️ No se encontró EVENTO_RANKING_CHANNEL_ID")
            return

        if EVENTO_STATUS == "ended":
            embed = construir_embed_evento_terminado()
        elif EVENTO_STATUS == "active":
            embed = construir_embed_evento_activo()
        else:
            embed = discord.Embed(
                title="🎉 Eventos",
                description=(
                    "No hay un evento activo en este momento.\n"
                    "Cuando el staff cree uno nuevo, aparecerá aquí."
                ),
                color=discord.Color.dark_grey(),
                timestamp=utc_now()
            )

        msg = await obtener_mensaje_fijo(channel, "estado_evento")
        await msg.edit(content=None, embed=embed)
        print("✅ Estado del Evento actualizado")
    except Exception as e:
        print(f"❌ Error en actualizar_estado_evento: {e}")

# ===============================
# RANKINGS END APORTADA
# ===============================
async def total_periodo_end(where_sql: str, params: tuple) -> int:
    cursor.execute(f"SELECT COALESCE(SUM(total), 0) AS total FROM end_aportado WHERE {where_sql}", params)
    row = cursor.fetchone()
    return int(row["total"] or 0)

async def actualizar_rankings_end():
    try:
        channel = bot.get_channel(END_APORTE_RANKING_CHANNEL_ID)
        if not channel:
            print("⚠️ No se encontró END_APORTE_RANKING_CHANNEL_ID")
            return

        hoy = today_local()
        inicio_mes = clamp_start(hoy.replace(day=1))
        inicio_semana_natural = clamp_start(hoy - timedelta(days=hoy.weekday()))
        inicio_semana = max(inicio_semana_natural, inicio_mes)
        inicio_mes_pasado, inicio_mes_actual, fin_mes_pasado = obtener_rango_mes_pasado()

        cursor.execute("""
            SELECT username, SUM(total) as s
            FROM end_aportado
            WHERE fecha >= ?
            GROUP BY user_id
            ORDER BY s DESC
            LIMIT 5
        """, (str(inicio_mes),))
        mensual = cursor.fetchall()
        total_mensual = await total_periodo_end("fecha >= ?", (str(inicio_mes),))

        cursor.execute("""
            SELECT username, SUM(total) as s
            FROM end_aportado
            WHERE fecha >= ?
            GROUP BY user_id
            ORDER BY s DESC
            LIMIT 5
        """, (str(inicio_semana),))
        semanal = cursor.fetchall()
        total_semanal = await total_periodo_end("fecha >= ?", (str(inicio_semana),))

        cursor.execute("""
            SELECT username, SUM(total) as s
            FROM end_aportado
            WHERE fecha >= ? AND fecha < ?
            GROUP BY user_id
            ORDER BY s DESC
            LIMIT 5
        """, (str(inicio_mes_pasado), str(inicio_mes_actual)))
        mensual_pasado = cursor.fetchall()
        total_mensual_pasado = await total_periodo_rango(
            "end_aportado",
            str(inicio_mes_pasado),
            str(inicio_mes_actual)
        )

        embed = await crear_embed_ranking_completo(
            "🔮  End Aportada · Ranking",
            discord.Color(0x9B59B6),
            mensual,
            semanal,
            mensual_pasado,
            total_mensual,
            total_semanal,
            total_mensual_pasado,
            inicio_semana,
            inicio_mes_pasado,
            fin_mes_pasado,
            mostrar_equivalencias=False,
            unidad="end",
        )

        for tipo_old in (
            "ranking_end_aportada_diario",
            "ranking_end_aportada_mes_pasado",
            "ranking_end_aportada_mensual",
            "ranking_end_aportada_semanal",
        ):
            await eliminar_mensaje_fijo_si_existe(channel, tipo_old)

        msg = await obtener_mensaje_fijo(channel, "ranking_end_unificado")
        await msg.edit(content=None, embed=embed)
        await limpiar_mensajes_duplicados_por_titulo(
            channel,
            [embed.title],
            keep_message_ids=[msg.id],
        )
        print("✅ Ranking END APORTADA unificado actualizado")
    except Exception as e:
        print(f"❌ Error en actualizar_rankings_end: {e}")

# ===============================
# ESTADÍSTICAS PERSONALES
# ===============================
def start_of_week_local(ref: date | None = None) -> date:
    ref = ref or today_local()
    return clamp_start(ref - timedelta(days=ref.weekday()))


def start_of_month_local(ref: date | None = None) -> date:
    ref = ref or today_local()
    return clamp_start(ref.replace(day=1))


def date_range_sum(tabla: str, user_id: int, desde: str, hasta: str) -> int:
    cursor.execute(
        f"SELECT COALESCE(SUM(total), 0) AS total FROM {tabla} WHERE user_id = ? AND fecha >= ? AND fecha < ?",
        (user_id, desde, hasta)
    )
    row = cursor.fetchone()
    return int(row["total"] or 0)


def all_time_sum(tabla: str, user_id: int) -> int:
    cursor.execute(
        f"SELECT COALESCE(SUM(total), 0) AS total FROM {tabla} WHERE user_id = ?",
        (user_id,)
    )
    row = cursor.fetchone()
    return int(row["total"] or 0)


def best_day_sum(tabla: str, user_id: int) -> tuple[str, int]:
    cursor.execute(
        f"""
        SELECT fecha, total
        FROM {tabla}
        WHERE user_id = ?
        ORDER BY total DESC, fecha DESC
        LIMIT 1
        """,
        (user_id,)
    )
    row = cursor.fetchone()
    if not row:
        return "Sin registros", 0
    return str(row["fecha"]), int(row["total"] or 0)


def pending_end_requests_count(user_id: int) -> int:
    cursor.execute(
        "SELECT COUNT(*) AS c FROM end_requests WHERE user_id = ? AND status = 'pending'",
        (user_id,)
    )
    row = cursor.fetchone()
    return int(row["c"] or 0)


def latest_approved_end_date(user_id: int) -> str:
    cursor.execute(
        "SELECT MAX(fecha) AS ultima FROM end_aportado WHERE user_id = ?",
        (user_id,)
    )
    row = cursor.fetchone()
    return str(row["ultima"] or "Sin aprobaciones")


def get_position_in_period(tabla: str, user_id: int, desde: str, hasta: str | None = None) -> tuple[int | None, int]:
    if hasta is None:
        cursor.execute(
            f"""
            SELECT user_id, SUM(total) AS s
            FROM {tabla}
            WHERE fecha >= ?
            GROUP BY user_id
            ORDER BY s DESC
            """,
            (desde,)
        )
    else:
        cursor.execute(
            f"""
            SELECT user_id, SUM(total) AS s
            FROM {tabla}
            WHERE fecha >= ? AND fecha < ?
            GROUP BY user_id
            ORDER BY s DESC
            """,
            (desde, hasta)
        )
    rows = cursor.fetchall()
    for idx, row in enumerate(rows, start=1):
        if int(row["user_id"]) == user_id:
            return idx, int(row["s"] or 0)
    return None, 0


def points_to_top5(tabla: str, user_id: int, desde: str) -> tuple[int | None, int | None]:
    cursor.execute(
        f"""
        SELECT user_id, SUM(total) AS s
        FROM {tabla}
        WHERE fecha >= ?
        GROUP BY user_id
        ORDER BY s DESC
        """,
        (desde,)
    )
    rows = cursor.fetchall()
    if not rows:
        return None, 1

    top5_cut = int(rows[4]["s"] or 0) if len(rows) >= 5 else int(rows[-1]["s"] or 0)
    my_total = 0
    my_pos = None
    for idx, row in enumerate(rows, start=1):
        if int(row["user_id"]) == user_id:
            my_total = int(row["s"] or 0)
            my_pos = idx
            break

    if my_pos is not None and my_pos <= 5:
        return 0, my_pos

    needed = max(0, top5_cut - my_total + 1)
    return needed, my_pos


def build_personal_stats_embed(member: discord.abc.User) -> discord.Embed:
    user_id = member.id
    hoy = today_local()

    inicio_semana = str(start_of_week_local(hoy))
    inicio_mes = str(start_of_month_local(hoy))
    inicio_semana_pasada_date = start_of_week_local(hoy) - timedelta(days=7)
    fin_semana_pasada_date = start_of_week_local(hoy)
    inicio_mes_pasado_date = (hoy.replace(day=1) - timedelta(days=1)).replace(day=1)
    fin_mes_pasado_date = hoy.replace(day=1)
    manana = str(hoy + timedelta(days=1))

    sh_semana = date_range_sum("shulker", user_id, inicio_semana, manana)
    sh_mes = date_range_sum("shulker", user_id, inicio_mes, manana)
    sh_total = all_time_sum("shulker", user_id)
    sh_best_day_date, sh_best_day_total = best_day_sum("shulker", user_id)

    end_semana = date_range_sum("end_aportado", user_id, inicio_semana, manana)
    end_mes = date_range_sum("end_aportado", user_id, inicio_mes, manana)
    end_total = all_time_sum("end_aportado", user_id)
    end_best_day_date, end_best_day_total = best_day_sum("end_aportado", user_id)
    end_pending = pending_end_requests_count(user_id)
    end_latest = latest_approved_end_date(user_id)

    sh_prev_week = date_range_sum("shulker", user_id, str(inicio_semana_pasada_date), str(fin_semana_pasada_date))
    sh_prev_month = date_range_sum("shulker", user_id, str(inicio_mes_pasado_date), str(fin_mes_pasado_date))
    end_prev_week = date_range_sum("end_aportado", user_id, str(inicio_semana_pasada_date), str(fin_semana_pasada_date))
    end_prev_month = date_range_sum("end_aportado", user_id, str(inicio_mes_pasado_date), str(fin_mes_pasado_date))

    sh_week_pos, _ = get_position_in_period("shulker", user_id, inicio_semana)
    sh_month_pos, _ = get_position_in_period("shulker", user_id, inicio_mes)
    end_week_pos, _ = get_position_in_period("end_aportado", user_id, inicio_semana)
    end_month_pos, _ = get_position_in_period("end_aportado", user_id, inicio_mes)

    sh_to_top5_week, _ = points_to_top5("shulker", user_id, inicio_semana)
    end_to_top5_week, _ = points_to_top5("end_aportado", user_id, inicio_semana)

    def pos_text(pos: int | None) -> str:
        return f"#{pos}" if pos else "Fuera del ranking"

    def trend(current: int, previous: int) -> str:
        diff = current - previous
        if diff > 0:
            return f"+{diff} vs periodo anterior"
        if diff < 0:
            return f"{diff} vs periodo anterior"
        return "Sin cambio vs periodo anterior"

    def top5_text(value: int | None, unidad: str) -> str:
        if value == 0:
            return "Ya estás dentro del Top 5"
        if value is None:
            return "Aún no hay referencia suficiente"
        return f"Te faltan {value} {unidad} para Top 5 semanal"

    embed = discord.Embed(
        title="📊 Mi progreso",
        color=0x9B59B6,
    )

    embed.add_field(
        name="📦 Mis Shulkers",
        value=(
            f"**Semanal:** `{sh_semana:,}`\n"
            f"**Mensual:** `{sh_mes:,}`\n"
            f"**Histórico:** `{sh_total:,}`\n"
            f"**Mejor día:** `{sh_best_day_total:,}` ({sh_best_day_date})"
        ),
        inline=False
    )

    embed.add_field(
        name="🪨 Mi End Aportada",
        value=(
            f"**Semanal:** `{end_semana:,}`\n"
            f"**Mensual:** `{end_mes:,}`\n"
            f"**Aprobada histórica:** `{end_total:,}`\n"
            f"**Pendiente de revisión:** `{end_pending}`\n"
            f"**Última aprobada:** `{end_latest}`"
        ),
        inline=False
    )

    embed.add_field(
        name="🎯 Mi Progreso",
        value=(
            f"**Posición semanal Shulker:** `{pos_text(sh_week_pos)}`\n"
            f"**Posición mensual Shulker:** `{pos_text(sh_month_pos)}`\n"
            f"**Posición semanal End:** `{pos_text(end_week_pos)}`\n"
            f"**Posición mensual End:** `{pos_text(end_month_pos)}`\n"
            f"**Shulker:** {top5_text(sh_to_top5_week, 'shulkers')}\n"
            f"**End:** {top5_text(end_to_top5_week, 'end aportada')}"
        ),
        inline=False
    )

    embed.add_field(
        name="🔥 Mi Rendimiento",
        value=(
            f"**Shulker semanal:** `{trend(sh_semana, sh_prev_week)}`\n"
            f"**Shulker mensual:** `{trend(sh_mes, sh_prev_month)}`\n"
            f"**End semanal:** `{trend(end_semana, end_prev_week)}`\n"
            f"**End mensual:** `{trend(end_mes, end_prev_month)}`\n"
            f"**Mejor día End:** `{end_best_day_total:,}` ({end_best_day_date})"
        ),
        inline=False
    )

    embed.set_footer(text=f"ENDCORE TEAM · {member.display_name} · {footer_hora_local()}")
    return embed

# ===============================
# PUBLICACIÓN / REPARACIÓN
# ===============================
def construir_embed_panel_shulker() -> discord.Embed:
    e = discord.Embed(
        title="📦 Registrar shulkers",
        description=(
            "¿Colocaste End en la isla? Súmala aquí y gana PA.\n\n"
            "**1.** Pulsa **Registrar Shulker**\n"
            "**2.** Elige la isla, de dónde salió la End y cuántas shulkers\n"
            "**3.** Listo: tu total y el top se actualizan solos"
        ),
        color=0x9B59B6,
    )
    e.add_field(
        name="⭐ Cuánto vale",
        value=f"1 PA cada `{pa_valor('shulkers_por_pa')}` shulkers en las islas · los eventos cuentan aparte",
        inline=False,
    )
    e.add_field(name="🎒 ¿Almacén o tuya?", value="Si salió del almacén del team, se resta del stock. Si es tuya, no.", inline=False)
    e.set_footer(text="ENDCORE TEAM · registra solo lo que colocaste")
    return e


def construir_embed_panel_end() -> discord.Embed:
    e = discord.Embed(
        title="🪨 Registrar End aportada",
        description=(
            "¿Llevaste End al almacén del team? Repórtala y gana PA.\n\n"
            "**1.** Pulsa **Registrar End Aportada**\n"
            "**2.** Pon la cantidad, dónde la dejaste y sube la captura, todo en el mismo formulario\n"
            "**3.** El staff la revisa y te llega un aviso por privado"
        ),
        color=0x9B59B6,
    )
    e.add_field(
        name="⭐ Cuánto vale",
        value=f"1 PA cada `{pa_valor('shulkers_por_pa')}` shulkers, cuando el staff la aprueba",
        inline=False,
    )
    e.set_footer(text="ENDCORE TEAM · solo lo aprobado entra al top")
    return e


def construir_embed_panel_progreso() -> discord.Embed:
    e = discord.Embed(
        title="📊 Mi progreso",
        description=(
            "Mira tus shulkers, tu End aportada, tu puesto en los tops y cómo vas frente a la semana pasada.\n\n"
            "🔒 Solo lo ves tú."
        ),
        color=0x9B59B6,
    )
    e.set_footer(text="ENDCORE TEAM · datos al momento")
    return e


async def publicar_boton_shulker():
    canal = bot.get_channel(FORM_CHANNEL_ID)
    if not canal:
        return
    try:
        msg = await obtener_mensaje_fijo(canal, "form_boton")
        await msg.edit(content=None, embed=construir_embed_panel_shulker(), view=ShulkerButton())
        print("✅ Botón fijo shulker actualizado")
    except Exception as e:
        print(f"❌ Error en publicar_boton_shulker: {e}")


async def publicar_boton_end_aportada():
    canal = bot.get_channel(END_APORTE_FORM_CHANNEL_ID)
    if not canal:
        return
    try:
        msg = await obtener_mensaje_fijo(canal, "form_boton_end_aportada")
        await msg.edit(content=None, embed=construir_embed_panel_end(), view=EndAportadoButton())
        print("✅ Botón fijo END aportada actualizado")
    except Exception as e:
        print(f"❌ Error en publicar_boton_end_aportada: {e}")


async def publicar_panel_estadisticas():
    try:
        canal = bot.get_channel(STATS_PANEL_CHANNEL_ID)
        if not canal:
            print("⚠️ No se encontró STATS_PANEL_CHANNEL_ID")
            return
        msg = await obtener_mensaje_fijo(canal, "panel_estadisticas_personales")
        await msg.edit(content=None, embed=construir_embed_panel_progreso(), view=StatsPanelView())
        print("✅ Panel de estadísticas personales actualizado")
    except Exception as e:
        print(f"❌ Error en publicar_panel_estadisticas: {e}")


async def sincronizar_mensajes_revision():
    """Al arrancar, repasa solo las solicitudes pendientes: las revisadas ya no cambian."""
    canal = bot.get_channel(END_APORTE_REVIEW_CHANNEL_ID)
    if not canal:
        print("⚠️ No se encontró canal de revisión para sincronizar")
        return
    cursor.execute("SELECT * FROM end_requests WHERE review_message_id IS NOT NULL AND status = 'pending'")
    for row in cursor.fetchall():
        try:
            msg = await canal.fetch_message(row["review_message_id"])
            await msg.edit(embed=construir_embed_revision(row), view=EndReviewView())
        except Exception as e:
            print(f"⚠️ No se pudo sincronizar revisión #{row['id']}: {e}")

# ===============================
# TASK
# ===============================
# ===============================
# DEBOUNCE DE RANKINGS (más rápido al registrar)
# ===============================
_ranking_debounce_tasks: dict[str, asyncio.Task] = {}
RANKING_DEBOUNCE_SECONDS = 2.5  # espera breve y agrupa actualizaciones

async def _ejecutar_update_ranking(destino: str):
    try:
        if destino == "principal":
            await actualizar_todos_los_ranking()
            await actualizar_panel_progreso()
        elif destino == "secundaria":
            await actualizar_rankings_secundaria()
            await actualizar_panel_progreso()
        elif destino == "evento":
            await actualizar_estado_evento()
        elif destino == "end":
            await actualizar_rankings_end()
    except Exception as e:
        print(f"❌ Error actualizando ranking ({destino}): {e}")

async def schedule_ranking_update(destino: str):
    """Agrupa actualizaciones: si hay varios registros seguidos, solo actualiza una vez."""
    prev = _ranking_debounce_tasks.get(destino)
    if prev and not prev.done():
        prev.cancel()

    async def _debounced():
        try:
            await asyncio.sleep(RANKING_DEBOUNCE_SECONDS)
            await _ejecutar_update_ranking(destino)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            print(f"❌ Error en debounce ranking ({destino}): {e}")

    _ranking_debounce_tasks[destino] = asyncio.create_task(_debounced())

@tasks.loop(hours=1)
async def ranking_automatico():
    cleanup_expired_cooldowns()
    await actualizar_todos_los_ranking()
    await actualizar_panel_progreso()
    await actualizar_rankings_end()
    await actualizar_rankings_secundaria()
    await actualizar_estado_evento()
    await actualizar_panel_stock()
    await actualizar_panel_cumpleanos()
    await anunciar_cumpleanos_del_dia()
    await tareas_puntos_periodicas()
    await actualizar_panel_labores()
    await actualizar_panel_tag()
    await reintentar_antecedentes()
    try:
        key = f"backup_done_{local_date_str()}"
        if not get_progress_value(key, ""):
            path = crear_backup_db("diario")
            if path:
                set_progress_value(key, path)
    except Exception as e:
        print(f"⚠️ backup auto: {e}")

async def actualizar_shulker_post_registro(interaction: discord.Interaction, cantidad: int, total: int, destino: str):
    try:
        emoji, nombre, _ = DESTINOS_SHULKER[destino]
        canal = bot.get_channel(END_CHANNEL_ID)
        if canal:
            await canal.send(embed=discord.Embed(
                description=(
                    f"{emoji} {interaction.user.mention} registró **{cantidad}** shulkers en **{nombre}** "
                    f"· hoy lleva **{total}**"
                ),
                color=0x9B59B6,
            ))
        await schedule_ranking_update(destino)
    except Exception as e:
        print(f"❌ Error en actualizar_shulker_post_registro: {e}")

# ===============================
# FORMULARIOS DE REGISTRO (SHULKERS Y END APORTADA)
# ===============================
# destino -> (emoji, nombre, tabla)
DESTINOS_SHULKER = {
    "principal": ("🏝️", "Isla Principal", "shulker"),
    "secundaria": ("🌿", "Isla Secundaria", "shulker_secundaria"),
    "evento": ("🎉", "Evento", "shulker_evento"),
}
PIE_AVISO = f"\n-# Este aviso se borra solo en {SEGUNDOS_AVISO} segundos"
CANTIDAD_INVALIDA = "❌ Escribe la cantidad solo con números, sin puntos ni letras. Ej: `27`"


async def aviso_breve(interaction: discord.Interaction, texto: str):
    """Respuesta privada que se borra sola."""
    await interaction.response.send_message(texto + PIE_AVISO, ephemeral=True, delete_after=SEGUNDOS_AVISO)


def leer_cantidad(texto: str) -> int | None:
    """Entero mayor que 0, o None si no se entiende."""
    texto = texto.strip()
    return (int(texto) or None) if texto.isdecimal() else None


class FormularioRegistro(discord.ui.Modal):
    async def on_error(self, interaction: discord.Interaction, error: Exception):
        print(f"❌ Error en {type(self).__name__}: {type(error).__name__}: {error}")
        enviar = interaction.followup.send if interaction.response.is_done() else interaction.response.send_message
        await enviar("❌ Algo falló. Mira **Mi progreso** antes de repetir, por si ya se guardó.", ephemeral=True)


class ShulkerModal(FormularioRegistro, title="Registrar shulkers"):
    def __init__(self):
        super().__init__()
        destinos = [
            discord.SelectOption(label=nombre, value=key, emoji=emoji)
            for key, (emoji, nombre, _) in DESTINOS_SHULKER.items() if key != "evento"
        ]
        if evento_usa_registro_shulker():
            destinos.append(discord.SelectOption(
                label=f"Evento: {EVENTO_NOMBRE[:60]}", value="evento", emoji="🎉", description=f"Meta {EVENTO_GOAL_PVS} PVs"
            ))
        self.destino = discord.ui.Select(options=destinos, placeholder="Elige dónde")
        self.origen = discord.ui.Select(placeholder="Elige el origen", options=[
            discord.SelectOption(label="Del almacén del team", value="almacen", emoji="📦", description="Se resta del stock"),
            discord.SelectOption(label="Mía / otra fuente", value="propia", emoji="🎒", description="No resta stock"),
        ])
        self.cantidad = discord.ui.TextInput(max_length=5, placeholder="Ej: 27")
        self.add_item(discord.ui.Label(text="¿Dónde las colocaste?", component=self.destino))
        self.add_item(discord.ui.Label(text="¿De dónde salió la End?", component=self.origen))
        self.add_item(discord.ui.Label(text="¿Cuántas shulkers?", component=self.cantidad))

    async def on_submit(self, interaction: discord.Interaction):
        user_id, username = interaction.user.id, interaction.user.display_name
        destino, cantidad = self.destino.values[0], leer_cantidad(self.cantidad.value)
        restante = get_cooldown_remaining("shulker_normal", user_id)
        if restante:
            await aviso_breve(interaction, f"⏳ Espera `{restante}` segundos antes de registrar otra vez.")
            return
        if not cantidad:
            await aviso_breve(interaction, CANTIDAD_INVALIDA)
            return
        if destino == "evento" and not evento_usa_registro_shulker():
            await aviso_breve(interaction, "🏁 Ese evento ya terminó.")
            return

        emoji, nombre, tabla = DESTINOS_SHULKER[destino]
        origen = None if destino == "evento" else self.origen.values[0]
        hoy = local_date_str()
        cursor.execute(f"""
            INSERT INTO {tabla} (user_id, username, fecha, total)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, fecha)
            DO UPDATE SET
                total = total + excluded.total,
                username = excluded.username
        """, (user_id, username, hoy, cantidad))
        db.commit()
        set_cooldown("shulker_normal", user_id, COOLDOWN_SECONDS)
        cursor.execute(f"SELECT total FROM {tabla} WHERE user_id = ? AND fecha = ?", (user_id, hoy))
        total = int(cursor.fetchone()["total"])
        log_contabilidad(
            "shulker_puesta", cantidad, user_id=user_id, username=username, destino=destino,
            ref=f"origen={origen}", nota=f"tabla={tabla} total_dia={total}", actor_id=user_id,
        )

        texto = f"✅ **+{cantidad} shulkers** en {emoji} {nombre} · hoy llevas **{total}**"
        if origen == "almacen":
            restado, queda = remove_stock_shulkers(
                destino, cantidad, user_id=user_id, username=username,
                ref="registro_puesta", nota="origen=almacen", actor_id=user_id,
            )
            texto += f"\n📦 Se restaron **{restado}** del almacén · quedan **{queda}**"
            if restado < cantidad:
                texto += f"\n⚠️ No había más en stock: las otras **{cantidad - restado}** no se restaron."
            asyncio.create_task(actualizar_panel_stock())
        if destino != "evento":
            asyncio.create_task(otorgar_pa_end(interaction.guild, user_id, username))
        asyncio.create_task(actualizar_shulker_post_registro(interaction, cantidad, total, destino))
        print(f"✅ Registro {nombre} para {username}: +{cantidad} (origen={origen})")
        await aviso_breve(interaction, texto)


class EndAportadoModal(FormularioRegistro, title="Registrar End aportada"):
    def __init__(self):
        super().__init__()
        self.cantidad = discord.ui.TextInput(max_length=5, placeholder="Ej: 27")
        self.ubicacion = discord.ui.TextInput(
            style=discord.TextStyle.paragraph, min_length=3, max_length=500,
            placeholder="Ej: cofre del spawn de la isla principal, fila 3",
        )
        self.captura = discord.ui.FileUpload(min_values=1, max_values=1)
        self.add_item(discord.ui.Label(text="¿Cuántas shulkers de End aportaste?", component=self.cantidad))
        self.add_item(discord.ui.Label(text="¿Dónde las dejaste?", component=self.ubicacion))
        self.add_item(discord.ui.Label(text="Captura de evidencia", description="Una imagen", component=self.captura))

    async def on_submit(self, interaction: discord.Interaction):
        user_id, username = interaction.user.id, interaction.user.display_name
        cantidad, ubicacion = leer_cantidad(self.cantidad.value), self.ubicacion.value.strip()
        imagen = self.captura.values[0]
        restante = get_cooldown_remaining("end_aportada", user_id)
        if restante:
            await aviso_breve(interaction, f"⏳ Espera `{restante}` segundos antes de registrar otra aportación.")
            return
        if not cantidad:
            await aviso_breve(interaction, CANTIDAD_INVALIDA)
            return
        if len(ubicacion) < 3:
            await aviso_breve(interaction, "❌ Indica dónde dejaste la End, para que el staff la encuentre.")
            return
        if not (imagen.content_type or "").startswith("image/"):
            await aviso_breve(interaction, "❌ La evidencia debe ser una imagen.")
            return
        review = bot.get_channel(END_APORTE_REVIEW_CHANNEL_ID)
        if not review:
            await aviso_breve(interaction, "❌ No encontré el canal de revisiones. Avisa al staff.")
            return

        # La espera empieza antes de subir la imagen: así un doble envío no crea dos solicitudes.
        set_cooldown("end_aportada", user_id, COOLDOWN_SECONDS)
        await interaction.response.defer(ephemeral=True, thinking=True)
        archivo = "evidencia" + os.path.splitext(imagen.filename)[1].lower()
        cursor.execute(
            "INSERT INTO end_requests (user_id, username, fecha, cantidad, image_url, status, created_at, ubicacion) "
            "VALUES (?, ?, ?, ?, ?, 'pending', ?, ?)",
            # attachment:// apunta a la imagen del propio mensaje y no caduca como los enlaces de Discord.
            (user_id, username, local_date_str(), cantidad, f"attachment://{archivo}", local_datetime_str(), ubicacion),
        )
        rid = cursor.lastrowid
        db.commit()
        try:
            msg = await review.send(
                embed=construir_embed_revision(get_request_by_id(rid)),
                file=await imagen.to_file(filename=archivo),
                view=EndReviewView(),
            )
        except Exception as e:
            print(f"❌ No se pudo enviar la solicitud END #{rid} al staff: {e}")
            cursor.execute("DELETE FROM end_requests WHERE id = ?", (rid,))
            set_cooldown("end_aportada", user_id, 0)
            texto = "❌ No pude enviar tu captura al staff y no se registró nada. Inténtalo otra vez."
        else:
            cursor.execute("UPDATE end_requests SET review_message_id = ? WHERE id = ?", (msg.id, rid))
            db.commit()
            texto = f"✅ **Solicitud #{rid} enviada** · {cantidad} shulkers. El staff la revisará y te llegará un aviso por privado."
            await log_staff_action("end_request_created", rid, user_id, username, user_id, username, cantidad)
            print(f"✅ Solicitud END #{rid} creada por {username}")
        aviso = await interaction.followup.send(texto + PIE_AVISO, ephemeral=True)
        await aviso.delete(delay=SEGUNDOS_AVISO)


# ===============================
# REVISIÓN DEL STAFF
# ===============================
async def solicitud_revisable(interaction: discord.Interaction, message_id: int):
    """La solicitud pendiente de ese mensaje, o None después de avisar por qué no se puede revisar."""
    row = get_request_by_review_message_id(message_id)
    if not isinstance(interaction.user, discord.Member) or not is_staff_member(interaction.user):
        await aviso_breve(interaction, "🔒 Solo el staff puede revisar solicitudes.")
    elif not row:
        await aviso_breve(interaction, "❌ No encontré la solicitud de este mensaje.")
    elif row["status"] != "pending":
        await aviso_breve(interaction, "ℹ️ Esta solicitud ya fue revisada.")
    else:
        return row
    return None


async def cerrar_solicitud(interaction: discord.Interaction, row, status: str, aviso: str, motivo: str | None = None) -> bool:
    """Marca la solicitud (y si se aprueba la suma, en la misma transacción), actualiza el mensaje y avisa al miembro."""
    cursor.execute(
        "UPDATE end_requests SET status = ?, rejection_reason = ?, reviewed_by = ?, reviewed_at = ? "
        "WHERE id = ? AND status = 'pending'",
        (status, motivo, interaction.user.id, local_datetime_str(), row["id"]),
    )
    cerrada = cursor.rowcount > 0
    if cerrada and status == "approved":
        cursor.execute("""
            INSERT INTO end_aportado (user_id, username, fecha, total)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, fecha)
            DO UPDATE SET
                total = total + excluded.total,
                username = excluded.username
        """, (row["user_id"], row["username"], row["fecha"], row["cantidad"]))
    db.commit()
    if not cerrada:
        await aviso_breve(interaction, "ℹ️ Esta solicitud ya fue revisada.")
        return False
    await interaction.response.edit_message(embed=construir_embed_revision(get_request_by_id(row["id"])), view=None)
    try:
        usuario = await bot.fetch_user(row["user_id"])
        await usuario.send(aviso)
    except Exception as e:  # casi siempre: tiene los mensajes privados cerrados
        print(f"⚠️ No pude avisar por privado a {row['username']}: {e}")
    await log_staff_action(
        f"end_request_{status}", row["id"], row["user_id"], row["username"],
        interaction.user.id, interaction.user.display_name, row["cantidad"], motivo,
    )
    print(f"✅ Solicitud END #{row['id']} {status} por {interaction.user}")
    return True


class RejectReasonModal(discord.ui.Modal, title="Rechazar solicitud"):
    reason = discord.ui.TextInput(
        label="Motivo (lo verá el miembro)",
        style=discord.TextStyle.paragraph,
        max_length=500,
        placeholder="Ej: en la captura no se ve la cantidad",
    )

    def __init__(self, review_message_id: int):
        super().__init__()
        self.review_message_id = review_message_id

    async def on_submit(self, interaction: discord.Interaction):
        row = await solicitud_revisable(interaction, self.review_message_id)
        if row:
            motivo = self.reason.value.strip()
            await cerrar_solicitud(
                interaction, row, "rejected",
                f"❌ Tu solicitud #{row['id']} de **{row['cantidad']}** shulkers de End fue rechazada: {motivo}", motivo,
            )


# ===============================
# BOTONES DE REGISTRO
# ===============================
class ShulkerButton(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Registrar Shulker", style=discord.ButtonStyle.primary, emoji="📦", custom_id="registrar_shulker_btn_v2")
    async def registrar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await falta_nick(interaction):
            await interaction.response.send_modal(ShulkerModal())


class EndAportadoButton(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Registrar End Aportada", style=discord.ButtonStyle.primary, emoji="🪨", custom_id="registrar_end_aportada_btn_v2")
    async def registrar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await falta_nick(interaction):
            await interaction.response.send_modal(EndAportadoModal())

# ===============================
# PANEL DE ESTADÍSTICAS PERSONALES
# ===============================
class StatsPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Ver mi progreso",
        emoji="📊",
        style=discord.ButtonStyle.primary,
        custom_id="panel_estadisticas_personales_v1"
    )
    async def mostrar_estadisticas(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            embed = build_personal_stats_embed(interaction.user)
            await interaction.response.send_message(embed=embed, ephemeral=True)
        except Exception as e:
            print(f"❌ Error al mostrar estadísticas personales: {e}")
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "❌ No se pudieron cargar tus estadísticas en este momento.",
                    ephemeral=True
                )

class EndReviewView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Aprobar", style=discord.ButtonStyle.green, emoji="✅", custom_id="end_review_approve_v2")
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button):
        row = await solicitud_revisable(interaction, interaction.message.id)
        if not row:
            return
        cantidad = int(row["cantidad"])
        if not await cerrar_solicitud(
            interaction, row, "approved",
            f"✅ Tu solicitud #{row['id']} de **{cantidad}** shulkers de End fue aprobada. ¡Gracias por aportar!",
        ):
            return
        log_contabilidad(
            "end_aportada_aprobada", cantidad, user_id=row["user_id"], username=row["username"],
            ref=f"request#{row['id']}", nota=f"fecha={row['fecha']}", actor_id=interaction.user.id,
        )
        await interaction.followup.send(
            f"📦 ¿Sumar estas **{cantidad}** shulkers (solicitud #{row['id']}) al **stock del almacén**?",
            view=StockAsignarView(cantidad=cantidad, request_id=row["id"]), ephemeral=True,
        )
        await otorgar_pa_end(interaction.guild, row["user_id"], row["username"])
        await actualizar_rankings_end()

    @discord.ui.button(label="Rechazar", style=discord.ButtonStyle.red, emoji="❌", custom_id="end_review_reject_v2")
    async def reject(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await solicitud_revisable(interaction, interaction.message.id):
            await interaction.response.send_modal(RejectReasonModal(interaction.message.id))


class StockAsignarView(discord.ui.View):
    """Tras aprobar End aportada: sumar al stock de una isla o no sumar."""

    def __init__(self, cantidad: int, request_id: int):
        super().__init__(timeout=300)
        self.cantidad = cantidad
        self.request_id = request_id

    async def _asignar(self, interaction: discord.Interaction, destino: str | None):
        if not isinstance(interaction.user, discord.Member) or not is_staff_member(interaction.user):
            await aviso_breve(interaction, "🔒 Solo el staff puede asignar stock.")
            return
        if self.is_finished():  # doble clic: ya se sumó
            await interaction.response.defer()
            return
        self.stop()
        if destino is None:
            texto = f"ℹ️ La solicitud #{self.request_id} no se sumó al almacén."
        else:
            nuevo = add_stock_shulkers(
                destino, self.cantidad, user_id=interaction.user.id, username=interaction.user.display_name,
                ref=f"request#{self.request_id}", nota="staff_asigno_stock_post_aprobacion", actor_id=interaction.user.id,
            )
            pv, resto = shulkers_a_pv_y_shulkers(nuevo)
            texto = (
                f"✅ **+{self.cantidad}** shulkers al stock de **{DESTINOS_SHULKER[destino][1]}** (solicitud #{self.request_id})\n"
                f"📦 Ahora hay **{nuevo}** shulkers (`{pv}` PVs + `{resto}`)"
            )
        await interaction.response.edit_message(content=texto + PIE_AVISO, view=None, delete_after=SEGUNDOS_AVISO)
        if destino:
            await actualizar_panel_stock()

    @discord.ui.button(label="→ Principal", style=discord.ButtonStyle.success, emoji="🏝️")
    async def a_principal(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._asignar(interaction, "principal")

    @discord.ui.button(label="→ Secundaria", style=discord.ButtonStyle.success, emoji="🌿")
    async def a_secundaria(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._asignar(interaction, "secundaria")

    @discord.ui.button(label="No sumar", style=discord.ButtonStyle.secondary, emoji="✖️")
    async def no_sumar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self._asignar(interaction, None)

# ===============================
# ANTECEDENTES (NICK DEL JUEGO + SANCIONES DE MINELATINO)
# ===============================
TIPOS_SANCION = {"Ban": "🔨 **Baneo**", "Mute": "🔇 **Silencio**", "Warn": "⚠️ **Advertencia**", "Kick": "👢 **Expulsión**"}
MAX_SANCIONES = 15  # con motivos de 100 caracteres, la ficha cabe en un mensaje


async def buscar_sanciones(nick: str) -> tuple[int, list[dict]]:
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=15), raise_for_status=True) as web:
        async with web.get(sanciones.URL, params={"q": nick}) as respuesta:
            return sanciones.leer_sanciones(await respuesta.text(), nick)


def construir_embed_antecedentes(user_id: int, nick: str, resultado: tuple[int, list[dict]] | None) -> discord.Embed:
    if resultado is None:
        color, texto = 0x95A5A6, "⏳ No pude consultar MineLatino. Lo intento otra vez en la próxima hora."
    elif not resultado[0]:
        color, texto = 0x2ECC71, "✅ **Sin sanciones** con este nick."
    else:
        total, lista = resultado
        grave = any(x["activa"] and x["tipo"] in ("Ban", "Mute") for x in lista)
        color = 0xE74C3C if grave else 0xF1C40F
        texto = f"📋 **{total}** en total\n\n" + "\n".join(
            f"{TIPOS_SANCION.get(x['tipo'], x['tipo'])} · {discord.utils.escape_markdown(cortar_nombre(x['motivo'], 100))} "
            f"· {x['servidor']} · <t:{x['fecha']}:d>{' · 🔴 **Activa**' if x['activa'] else ''}"
            for x in lista[:MAX_SANCIONES]
        )
        if total > MAX_SANCIONES:
            texto += f"\n\n*Se ven las últimas {min(len(lista), MAX_SANCIONES)}. Toca el nombre para ver todas.*"
    e = discord.Embed(title=f"🎮 {nick}", url=f"{sanciones.URL}?q={quote(nick)}", description=f"<@{user_id}>\n{texto}", color=color)
    e.set_footer(text=f"ENDCORE TEAM · fuente: minelatino.net · {local_now().strftime('%d/%m/%Y')}")
    return e


async def publicar_antecedentes(user_id: int):
    """Consulta las sanciones y publica la ficha del miembro, o edita la que ya tenía."""
    canal = bot.get_channel(int(get_progress_value("canal_antecedentes", "0") or 0))
    cursor.execute("SELECT nick FROM nicks WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    if not canal or not row:
        return
    try:
        resultado = await buscar_sanciones(row["nick"])
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as e:
        print(f"⚠️ No pude consultar las sanciones de {row['nick']}: {type(e).__name__}: {e}")
        resultado = None
    embed, msg = construir_embed_antecedentes(user_id, row["nick"], resultado), None
    # Se lee después de la consulta: la revisión de cada hora pudo publicar la ficha mientras tanto.
    cursor.execute("SELECT message_id FROM nicks WHERE user_id = ?", (user_id,))
    message_id = cursor.fetchone()["message_id"]
    if message_id:
        try:
            msg = await canal.fetch_message(message_id)
            await msg.edit(embed=embed)
        except discord.NotFound:
            msg = None
    if not msg:
        msg = await canal.send(embed=embed)
    cursor.execute(
        "UPDATE nicks SET message_id = ?, consultado = ? WHERE user_id = ?", (msg.id, resultado is not None, user_id)
    )
    db.commit()


async def reintentar_antecedentes():
    """Publica las fichas que faltan (la página falló o se vació el canal), sin saturar la web."""
    cursor.execute("SELECT user_id FROM nicks WHERE consultado = 0")
    for row in cursor.fetchall():
        try:
            await publicar_antecedentes(row["user_id"])
        except discord.HTTPException as e:
            print(f"⚠️ No pude publicar los antecedentes de {row['user_id']}: {e}")
        await asyncio.sleep(2)


def tiene_nick(user_id: int) -> bool:
    cursor.execute("SELECT 1 FROM nicks WHERE user_id = ?", (user_id,))
    return cursor.fetchone() is not None


async def falta_nick(interaction: discord.Interaction) -> bool:
    """Si aún no dio su nick, abre ese formulario en lugar de lo que pidió y devuelve True."""
    if not get_progress_value("canal_antecedentes") or tiene_nick(interaction.user.id):
        return False
    await interaction.response.send_modal(NickModal())
    return True


class NickModal(FormularioRegistro, title="Primero, tu nombre de Minecraft"):
    def __init__(self):
        super().__init__()
        self.nick = discord.ui.TextInput(min_length=3, max_length=20, placeholder="Ej: Steve_123")
        self.add_item(discord.ui.Label(
            text="Tu nombre EXACTO del juego",
            description="Letra por letra, como sale en tu cuenta. No el de /nick: va sin ECRx. Solo se da una vez.",
            component=self.nick,
        ))

    async def on_submit(self, interaction: discord.Interaction):
        nick, user_id = self.nick.value.strip(), interaction.user.id
        if not sanciones.nick_valido(nick):
            await aviso_breve(interaction, "❌ Escribe el nombre exacto de tu cuenta: sin ECRx, sin espacios y sin tildes.")
            return
        try:
            cursor.execute("INSERT INTO nicks (user_id, nick) VALUES (?, ?)", (user_id, nick))
            db.commit()
        except sqlite3.IntegrityError:
            quien = "Ya diste tu nick" if tiene_nick(user_id) else "Ese nick ya lo registró otra persona"
            await aviso_breve(interaction, f"❌ {quien}. Si hay un error, avisa al staff para que lo corrija.")
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        await publicar_antecedentes(user_id)
        aviso = await interaction.followup.send(
            f"✅ **{nick}** guardado. El staff ya puede ver tu historial público de MineLatino. "
            "Pulsa otra vez el botón que querías usar.\n¿Lo escribiste mal? Avisa al staff para que lo corrija." + PIE_AVISO,
            ephemeral=True,
        )
        await aviso.delete(delay=SEGUNDOS_AVISO)


class AntecedentesPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Dar mi nick", emoji="🎮", style=discord.ButtonStyle.primary, custom_id="antecedentes_nick_v1")
    async def dar_nick(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await falta_nick(interaction):
            await aviso_breve(interaction, "✅ Ya diste tu nick. Si está mal, avisa al staff para que lo corrija.")


async def publicar_panel_antecedentes(canal: discord.TextChannel):
    e = discord.Embed(
        title="📋 Antecedentes del team",
        description=(
            "Para estar en ENDCORE hay que dar el **nombre exacto de tu cuenta de Minecraft**.\n\n"
            "**1.** Pulsa **Dar mi nick** y escríbelo, solo una vez\n"
            "**2.** El bot busca tus sanciones en la web pública de MineLatino\n"
            "**3.** Tu ficha aparece aquí abajo"
        ),
        color=0x9B59B6,
    )
    e.add_field(
        name="🔒 Es obligatorio",
        value="Sin tu nick no podrás registrar shulkers ni End, elegir labor o reportarla.",
        inline=False,
    )
    e.set_footer(text="ENDCORE TEAM · dar el nick de otra persona puede costarte el puesto")
    msg = await obtener_mensaje_fijo(canal, "panel_antecedentes")
    await msg.edit(content=None, embed=e, view=AntecedentesPanelView())
    await fijar_panel(msg, canal)


class VaciarAntecedentesView(discord.ui.View):
    def __init__(self, autor_id: int):
        super().__init__(timeout=180)
        self.autor_id = autor_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.autor_id

    @discord.ui.button(label="Borrar todo y empezar de cero", style=discord.ButtonStyle.danger, emoji="🧹")
    async def borrar(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.stop()
        canal = interaction.channel
        await interaction.response.edit_message(content="🧹 Vaciando el canal. Los mensajes de más de 14 días tardan más…", view=None)
        try:
            await dejar_solo_lectura(canal)
            await canal.purge(limit=None, reason="Antecedentes: empezar de cero")
            cursor.execute("UPDATE nicks SET message_id = NULL, consultado = 0")
            set_progress_value("canal_antecedentes", str(canal.id))
            await publicar_panel_antecedentes(canal)
        except discord.HTTPException as e:
            print(f"❌ Error al vaciar antecedentes: {e}")
            await canal.send(f"❌ No pude terminar: `{e}`. Repite `!prepararantecedentes` para seguir.", delete_after=60)
            return
        await reintentar_antecedentes()

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.stop()
        await interaction.response.edit_message(content="Cancelado. No se borró nada.", view=None)


@bot.command(name="prepararantecedentes")
@commands.has_permissions(administrator=True)
async def prepararantecedentes(ctx):
    """Escríbelo en #antecedentes: vacía el canal (pide confirmación) y publica el panel para dar el nick."""
    if not await canal_listo_para_panel(ctx, "antecedente"):
        return
    n = sum([1 async for _ in ctx.channel.history(limit=None)])
    await ctx.reply(
        f"⚠️ Voy a borrar **los {n} mensajes** de {ctx.channel.mention}, sean de quien sean, y a cerrarlo para que solo "
        "escriba el bot.\n**No se puede deshacer.** Si algo de aquí te sirve, guárdalo antes.",
        view=VaciarAntecedentesView(ctx.author.id), mention_author=False,
    )


@bot.command(name="setnick")
@commands.check(_es_staff_ctx)
async def setnick(ctx, member: discord.Member, nick: str):
    """Staff: !setnick @miembro Steve_123 → corrige su nick, o repite la consulta si es el mismo."""
    if not get_progress_value("canal_antecedentes"):
        await ctx.reply("❌ Primero usa `!prepararantecedentes` en el canal de antecedentes.", mention_author=False)
        return
    try:
        cursor.execute(
            "INSERT INTO nicks (user_id, nick) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET nick = excluded.nick, consultado = 0", (member.id, nick),
        )
        db.commit()
    except sqlite3.IntegrityError:
        await ctx.reply(f"❌ **{nick}** ya está registrado por otra persona.", mention_author=False)
        return
    await publicar_antecedentes(member.id)
    await ctx.reply(f"✅ {member.mention} → **{nick}**. Ficha actualizada.", mention_author=False)


@bot.command(name="faltannick")
@commands.check(_es_staff_ctx)
async def faltannick(ctx):
    """Staff: miembros ECR que todavía no han dado su nick."""
    faltan = [m.mention for m in ctx.guild.get_role(ROLE_ECR_ID).members if not m.bot and not tiene_nick(m.id)]
    texto = f"🎮 Faltan **{len(faltan)}** por dar su nick:\n{' '.join(faltan)}" if faltan else "✅ Todos los ECR dieron su nick."
    await ctx.reply(texto[:1990], mention_author=False, allowed_mentions=discord.AllowedMentions.none())


# ===============================
# ANUNCIOS DEL STAFF (#actualizaciones → #importante)
# ===============================
def construir_embed_anuncio_staff(message: discord.Message) -> discord.Embed:
    # La mención ya va fuera del recuadro: si la escribieron también, sobra.
    texto = message.content.replace("@everyone", "").replace("@here", "").strip()
    e = discord.Embed(description=texto, color=0x9B59B6)
    imagen = next((a for a in message.attachments if (a.content_type or "").startswith("image/")), None)
    if imagen:
        e.set_image(url=f"attachment://{imagen.filename}")
    e.set_footer(text="ENDCORE TEAM")
    return e


async def manejar_anuncio(message: discord.Message) -> bool:
    """Publica en #importante lo que el staff escribe en el canal de anuncios. True si era un anuncio."""
    if (
        str(message.channel.id) != get_progress_value("canal_anuncios")
        or message.type not in (discord.MessageType.default, discord.MessageType.reply)
        or message.content.startswith("!")
        or not (message.content or message.attachments)
        or not isinstance(message.author, discord.Member) or not is_staff_member(message.author)
    ):
        return False
    try:
        msg = await bot.get_channel(IMPORTANTE_CHANNEL_ID).send(
            f"@everyone\n📢 **Anuncio** · Por {message.author.mention}",
            embed=construir_embed_anuncio_staff(message),
            files=[await a.to_file() for a in message.attachments],
            allowed_mentions=discord.AllowedMentions(everyone=True, users=False, roles=False),
        )
    except Exception as e:
        print(f"❌ No se pudo publicar el anuncio: {e}")
        await message.reply("❌ No se publicó en #importante. Si llevaba un archivo grande, prueba sin él.", mention_author=False)
        return True
    cursor.execute("INSERT INTO anuncios (origen_id, anuncio_id) VALUES (?, ?)", (message.id, msg.id))
    db.commit()
    await message.reply(
        f"✅ Publicado: {msg.jump_url}\n-# ¿Un error? Edita tu mensaje y el anuncio se corrige solo, sin volver a avisar.",
        mention_author=False,
    )
    return True


@bot.event
async def on_raw_message_edit(payload: discord.RawMessageUpdateEvent):
    cursor.execute("SELECT anuncio_id FROM anuncios WHERE origen_id = ?", (payload.message_id,))
    row = cursor.fetchone()
    if not row:
        return
    try:
        msg = await bot.get_channel(IMPORTANTE_CHANNEL_ID).fetch_message(row["anuncio_id"])
        await msg.edit(embed=construir_embed_anuncio_staff(payload.message))
    except discord.HTTPException as e:
        print(f"⚠️ No pude corregir el anuncio {row['anuncio_id']}: {e}")


@bot.command(name="canalanuncios")
@commands.has_permissions(administrator=True)
async def canalanuncios(ctx):
    """Escríbelo en el canal de actualizaciones: lo que el staff ponga ahí saldrá en #importante con @everyone."""
    importante = ctx.guild.get_channel(IMPORTANTE_CHANNEL_ID)
    if not importante or ctx.channel.id == importante.id:
        await ctx.reply("❌ Escríbelo en el canal del staff donde van a redactar, no en #importante.", mention_author=False)
        return
    permisos = importante.permissions_for(ctx.guild.me)
    if not (permisos.send_messages and permisos.embed_links and permisos.attach_files and permisos.mention_everyone):
        await ctx.reply(
            f"❌ En {importante.mention} al bot le falta enviar mensajes, insertar enlaces, adjuntar archivos o mencionar a @everyone.",
            mention_author=False,
        )
        return
    set_progress_value("canal_anuncios", str(ctx.channel.id))
    await ctx.reply(
        f"✅ Listo. **Cada mensaje** que el staff escriba aquí se publica al momento en {importante.mention} con @everyone "
        "y el nombre de quien lo escribió. Usen este canal solo para anunciar.",
        mention_author=False, allowed_mentions=discord.AllowedMentions.none(),
    )


# ===============================
# ORDEN DE LOS ROLES DEL SERVIDOR
# ===============================
ROLES_CHANNEL_ID = 1468990253292327085  # canal 🎭・roles (explica cada rol)

_PERMISOS_MODERADOR = dict(
    manage_messages=True, manage_threads=True, pin_messages=True, moderate_members=True,
    mute_members=True, deafen_members=True, move_members=True, change_nickname=True,
)
_PERMISOS_COADMIN = dict(
    _PERMISOS_MODERADOR, kick_members=True, manage_nicknames=True, view_audit_log=True, create_events=True, manage_events=True,
)
_PERMISOS_ADMIN = dict(
    _PERMISOS_COADMIN, ban_members=True, manage_channels=True, manage_roles=True, create_instant_invite=True,
)
# De mayor a menor. clave -> (nombre, etiqueta en el apodo, permisos además de los de @everyone, qué hace)
CARGOS = {
    "founder": ("👑 Founder", "CEO", None, "Máxima autoridad: define las normas y toma las decisiones finales."),
    "admin": ("🛡️ Admin", "ADM", _PERMISOS_ADMIN, "Apoya al Founder, aplica las reglas y resuelve los conflictos importantes."),
    "coadmin": ("🔱 Co-Admin", "MNG", _PERMISOS_COADMIN, "Organiza el team y sigue la actividad."),
    "moderador": ("⚔️ Moderador", "MOD", _PERMISOS_MODERADOR, "Mantiene el orden en los chats y en la voz."),
}
ROLES_SOBRANTES = {
    "isla primaria", "isla secundaria", "isla neutral", "primer teniente", "teniente", "capitan", "élite", "old", "kid", "restringido",
}
PERMISOS_ES = {
    "manage_messages": "borrar mensajes", "manage_threads": "gestionar hilos", "pin_messages": "fijar mensajes",
    "moderate_members": "aislar", "mute_members": "silenciar", "deafen_members": "ensordecer", "move_members": "mover",
    "change_nickname": "cambiar su apodo", "kick_members": "expulsar", "manage_nicknames": "cambiar apodos",
    "view_audit_log": "ver el registro", "create_events": "crear eventos", "manage_events": "gestionar eventos",
    "ban_members": "banear", "manage_channels": "gestionar canales", "manage_roles": "gestionar roles",
    "create_instant_invite": "invitar", "manage_guild": "gestionar servidor", "mention_everyone": "mencionar a @everyone",
}


def clave_rol(nombre: str) -> str:
    """Solo las letras, sin adornos ni tipografías raras: '🎖️【𝑻𝒆𝒏𝒊𝒆𝒏𝒕𝒆】✮' → 'teniente'."""
    texto = unicodedata.normalize("NFKC", nombre).lower()
    return " ".join("".join(c for c in texto if c.isalpha() or c == " ").split())


def planear_roles(guild: discord.Guild) -> dict:
    """Qué hay que cambiar para dejar los roles en orden. No toca nada. ValueError si algo no se reconoce."""
    ids_bot = {ROLE_STAFF_ID, ROLE_ECR_ID, ROLE_INVITADO_ID, *map(rol_labor_id, LABORES), *(rol_rango_id(r[0]) for r in RANGOS)}
    if not all(guild.get_role(i) for i in ids_bot):
        raise ValueError("Falta algún rol de los que usa el bot. Ejecuta antes `!crearroles`.")
    libres = [r for r in guild.roles if not (r.is_default() or r.managed or r.id in ids_bot)]
    cargos = {}
    for clave, (nombre, *_) in CARGOS.items():
        iguales = [r for r in libres if clave_rol(r.name) == clave]
        if len(iguales) != 1:
            raise ValueError(f"Esperaba un solo rol {nombre} y encontré {len(iguales)}.")
        cargos[clave] = iguales[0]
    borrar = [r for r in libres if clave_rol(r.name) in ROLES_SOBRANTES]
    staff, ecr, invitado = (guild.get_role(i) for i in (ROLE_STAFF_ID, ROLE_ECR_ID, ROLE_INVITADO_ID))

    quitar = []
    for m in guild.members:
        suyos = [c for c in CARGOS if cargos[c] in m.roles]
        if m.bot or (invitado in m.roles and ecr not in m.roles):
            sobran = [cargos[c] for c in suyos] + ([staff] if staff in m.roles else [])
        else:
            queda = "founder" if "founder" in suyos else next((c for c in suyos if f"【{CARGOS[c][1]}】" in m.display_name), suyos[0] if suyos else None)
            sobran = [cargos[c] for c in suyos if c != queda]
        if sobran:
            quitar.append((m, sobran))

    deseado = {cargos[c]: (nombre, extra) for c, (nombre, _, extra, _) in CARGOS.items()}
    deseado[staff] = ("🧰 STAFF", {})  # identifica al equipo ante el bot; los permisos los da el cargo
    deseado[ecr] = ("👾 ECR", None)
    if guild.premium_subscriber_role:
        deseado[guild.premium_subscriber_role] = ("☄️ Booster", None)
    comunes, editar = guild.default_role.permissions.value, []
    for rol, (nombre, extra) in deseado.items():
        permisos = rol.permissions if extra is None else discord.Permissions((rol.permissions.value & comunes) | discord.Permissions(**extra).value)
        if (rol.name, rol.permissions) != (nombre, permisos):
            editar.append((rol, nombre, permisos))

    actuales = sorted((r for r in guild.roles if not r.is_default() and r not in borrar), key=lambda r: r.position, reverse=True)
    arriba = [r for r in actuales if r.position > cargos["founder"].position]
    fijos = [*cargos.values(), staff, *([guild.premium_subscriber_role] if guild.premium_subscriber_role else [])]
    propios = [*(guild.get_role(rol_rango_id(r[0])) for r in reversed(RANGOS)), ecr, *(guild.get_role(rol_labor_id(k)) for k in LABORES), invitado]
    otros = [r for r in actuales if r not in arriba and r not in fijos and r not in propios]
    orden = [
        *(r for r in arriba if r not in fijos and r not in propios), *fijos,
        *(r for r in otros if not r.managed),  # los de !mirol van sobre Leyenda para que se vea su color
        *propios, *(r for r in otros if r.managed),
    ]
    return {"borrar": borrar, "cargos": quitar, "editar": editar, "orden": orden, "mover": orden != actuales}


def canales_que_pierde(member: discord.Member, sobran: list[discord.Role]) -> list:
    """Canales que el miembro ve hoy y dejaría de ver sin esos roles."""
    def ve(canal, roles) -> bool:
        if any(r.permissions.administrator for r in roles):
            return True
        base = canal.overwrites_for(member.guild.default_role).view_channel
        visible = any(r.permissions.view_channel for r in roles) if base is None else base
        por_rol = [canal.overwrites_for(r).view_channel for r in roles if not r.is_default()]
        visible = True if True in por_rol else False if False in por_rol else visible
        propio = canal.overwrites_for(member).view_channel
        return visible if propio is None else propio

    quedan = [r for r in member.roles if r not in sobran]
    return [c for c in member.guild.channels if ve(c, member.roles) and not ve(c, quedan)]


def construir_embed_plan_roles(guild: discord.Guild, plan: dict) -> discord.Embed:
    def recortar(lineas: list[str]) -> str:
        texto = "\n".join(lineas)
        return texto if len(texto) <= 1000 else texto[:1000] + "…"

    def cambios(rol, nuevos) -> str:
        antes, despues = dict(rol.permissions), dict(nuevos)
        lista = [(signo, PERMISOS_ES.get(n, n)) for signo, gana in (("+", True), ("−", False)) for n in despues if antes[n] != despues[n] and despues[n] == gana]
        return " · ".join(f"{signo}{n}" for signo, n in lista)

    e = discord.Embed(title="🎭 Orden de roles · vista previa", description="Todavía no se ha cambiado nada.", color=0x9B59B6)
    if plan["borrar"]:
        e.add_field(name=f"🗑️ Se borran {len(plan['borrar'])}", value=recortar([
            f"{r.name} · {len(r.members)}" + (f" · se usa en {', '.join(usan[:3])}" if (usan := [c.mention for c in guild.channels if r in c.overwrites]) else "")
            for r in plan["borrar"]
        ]), inline=False)
    if plan["cargos"]:
        e.add_field(name="👮 Un solo cargo por persona", value=recortar([
            f"**{m.display_name}** pierde {', '.join(r.name for r in sobran)}"
            + (f" · dejará de ver {', '.join(c.mention for c in ocultos[:4])}{f' y {len(ocultos) - 4} más' if len(ocultos) > 4 else ''}"
               if (ocultos := [] if m == guild.owner else canales_que_pierde(m, sobran)) else "")
            for m, sobran in plan["cargos"]
        ]), inline=False)
    if permisos := [f"**{nombre}**: {texto}" for r, nombre, p in plan["editar"] if (texto := cambios(r, p))]:
        e.add_field(name="🔑 Permisos", value=recortar(permisos), inline=False)
    if nombres := [f"{r.name} → {nombre}" for r, nombre, _ in plan["editar"] if r.name != nombre]:
        e.add_field(name="✏️ Nombres", value=recortar(nombres), inline=False)
    if plan["mover"]:
        e.add_field(name="↕️ Orden, de arriba abajo", value=recortar([" › ".join(r.name for r in plan["orden"])]), inline=False)
    e.add_field(
        name="⚠️ Antes de aplicar",
        value="Borrar un rol **no se puede deshacer**. Si quieres salvar alguno, cancela, cámbiale el nombre y repite el comando.\n"
              "Al aplicar, primero te llega por privado una copia de todos los roles, sus permisos y quién los tiene.",
        inline=False,
    )
    return e


def copia_de_roles(guild: discord.Guild) -> discord.File:
    datos = [{
        "id": r.id, "nombre": r.name, "color": str(r.color), "permisos": r.permissions.value, "posicion": r.position,
        "separado": r.hoist, "mencionable": r.mentionable,
        "miembros": [] if r.is_default() else [{"id": m.id, "nombre": m.display_name} for m in r.members],
        "canales": [{"canal": c.name, "permite": par[0].value, "niega": par[1].value}
                    for c in guild.channels if r in c.overwrites and (par := c.overwrites_for(r).pair())],
    } for r in guild.roles]
    contenido = json.dumps(datos, ensure_ascii=False, indent=1).encode()
    return discord.File(io.BytesIO(contenido), f"roles_{local_now().strftime('%Y%m%d_%H%M')}.json")


async def aplicar_plan_roles(guild: discord.Guild, plan: dict) -> list[str]:
    """Aplica el plan y devuelve lo que no se pudo hacer. Un fallo no frena el resto."""
    fallos, motivo = [], "Orden de roles (!ordenarroles)"

    async def intentar(que: str, tarea):
        try:
            await tarea
        except discord.HTTPException as e:
            print(f"❌ Orden de roles · {que}: {e}")
            fallos.append(que)

    for m, sobran in plan["cargos"]:
        await intentar(f"cargos de {m.display_name}", m.remove_roles(*sobran, reason=motivo))
    for rol, nombre, permisos in plan["editar"]:
        await intentar(f"editar {rol.name}", rol.edit(name=nombre, permissions=permisos, reason=motivo))
    for rol in plan["borrar"]:
        await intentar(f"borrar {rol.name}", rol.delete(reason=motivo))
    if plan["mover"]:
        movibles = [r for r in reversed(plan["orden"]) if r.position < guild.me.top_role.position]
        await intentar("ordenar la lista", guild.edit_role_positions({r: i for i, r in enumerate(movibles, 1)}, reason=motivo))
    await intentar("actualizar #roles", publicar_explicacion_roles(guild))
    return fallos


async def publicar_explicacion_roles(guild: discord.Guild):
    """Reescribe el mensaje de #roles que explica para qué sirve cada rol."""
    canal = bot.get_channel(ROLES_CHANNEL_ID)
    if not canal:
        return
    cursor.execute("SELECT 1 FROM mensajes_fijos WHERE tipo = 'explicacion_roles'")
    if not cursor.fetchone():  # la primera vez aprovecha el mensaje que ya estaba publicado
        async for m in canal.history(limit=50):
            if m.author == bot.user and any("ROLES DE ENDCORE" in str(e.to_dict()).upper() for e in m.embeds):
                cursor.execute("INSERT INTO mensajes_fijos (tipo, message_id) VALUES ('explicacion_roles', ?)", (m.id,))
                db.commit()
                break
    por_clave = {clave_rol(r.name): r.mention for r in guild.roles if not r.managed}
    menciones = {r.id: r.mention for r in guild.roles}
    e = discord.Embed(title="🎭 Roles de ENDCORE TEAM", color=0x9B59B6)
    e.add_field(name="👮 Staff", value="\n".join(
        [f"{por_clave.get(clave, nombre)} — {que}" for clave, (nombre, _, _, que) in CARGOS.items()]
        + [f"{menciones.get(ROLE_STAFF_ID, 'STAFF')} — Todo el equipo de staff."]
    ), inline=False)
    e.add_field(name="🏅 Rangos por PA", value="\n".join(
        f"{menciones.get(rol_rango_id(key), nombre)} · `{pa:,}` PA" for key, _, nombre, pa, _ in reversed(RANGOS)
    ), inline=False)
    e.add_field(
        name="🎯 Labores", value=f"Eliges hasta {MAX_LABORES} en <#{FUNCIONES_CHANNEL_ID}>\n"
        + " ".join(menciones.get(rol_labor_id(k), v[1]) for k, v in LABORES.items()), inline=False,
    )
    e.add_field(name="💜 Team", value=(
        f"{menciones.get(ROLE_ECR_ID, 'ECR')} — Miembro oficial del team.\n"
        f"{menciones.get(ROLE_INVITADO_ID, 'Invitado')} — Solo ve la zona de invitados."
        + (f"\n{guild.premium_subscriber_role.mention} — Mejora el servidor con Nitro. ¡Gracias!" if guild.premium_subscriber_role else "")
    ), inline=False)
    e.set_footer(text="ENDCORE TEAM · ¿dudas sobre tu rol? Pregunta al staff")
    msg = await obtener_mensaje_fijo(canal, "explicacion_roles")
    await msg.edit(content=None, embed=e)


class OrdenarRolesView(discord.ui.View):
    def __init__(self, autor_id: int, plan: dict):
        super().__init__(timeout=600)
        self.autor_id, self.plan = autor_id, plan

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        return interaction.user.id == self.autor_id

    @discord.ui.button(label="Guardar copia y aplicar", style=discord.ButtonStyle.danger, emoji="🎭")
    async def aplicar(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.stop()
        await interaction.response.edit_message(content="💾 Guardando la copia…", view=None)
        try:
            await interaction.user.send("💾 Copia de los roles **antes** de ordenarlos. Guárdala.", file=copia_de_roles(interaction.guild))
        except discord.HTTPException:
            await interaction.edit_original_response(
                content="❌ No pude enviarte la copia por privado, así que **no cambié nada**. Abre tus mensajes privados y repite el comando."
            )
            return
        await interaction.edit_original_response(content="🎭 Ordenando los roles… tarda alrededor de un minuto.")
        fallos = await aplicar_plan_roles(interaction.guild, self.plan)
        texto = "✅ **Roles ordenados.** Tienes la copia anterior en tus mensajes privados."
        if fallos:
            texto = "⚠️ Terminé, pero esto no se pudo hacer (puedes repetir el comando):\n• " + "\n• ".join(fallos)
        await interaction.edit_original_response(content=texto[:1990])

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.stop()
        await interaction.response.edit_message(content="Cancelado. No se cambió nada.", embed=None, view=None)


@bot.command(name="ordenarroles")
@commands.has_permissions(administrator=True)
async def ordenarroles(ctx):
    """Muestra cómo quedarían los roles del servidor y los ordena si lo confirmas (antes te envía una copia)."""
    if not ctx.guild.chunked:
        await ctx.guild.chunk()
    try:
        plan = planear_roles(ctx.guild)
    except ValueError as e:
        await ctx.reply(f"❌ No sigo, para no equivocarme: {e}", mention_author=False)
        return
    if not (plan["borrar"] or plan["cargos"] or plan["editar"] or plan["mover"]):
        await ctx.reply("✨ Los roles ya están en orden.", mention_author=False)
        return
    await ctx.reply(
        embed=construir_embed_plan_roles(ctx.guild, plan), view=OrdenarRolesView(ctx.author.id, plan), mention_author=False
    )


# ===============================
# RESTRICCIÓN DEL CANAL END APORTADA
# ===============================
async def manejar_restriccion_canal_end_aportada(message: discord.Message) -> bool:
    """En #aportar-end todo va por el formulario: borra lo que se escriba. True si consumió el mensaje."""
    if message.channel.id != END_APORTE_FORM_CHANNEL_ID:
        return False
    if message.content.startswith("!") and isinstance(message.author, discord.Member) and is_staff_member(message.author):
        return False
    try:
        await message.delete()
        await message.channel.send(
            f"{message.author.mention} Pulsa **Registrar End Aportada**: la captura se sube dentro del formulario.",
            delete_after=10,
        )
    except discord.HTTPException as e:
        print(f"⚠️ No pude limpiar #aportar-end: {e}")
    return True


@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return

    if await manejar_restriccion_canal_end_aportada(message) or await manejar_anuncio(message):
        return

    await bot.process_commands(message)

# ===============================
# COMANDOS
# ===============================
def _tabla_por_destino(destino: str) -> str | None:
    d = (destino or "").strip().lower()
    if d in ("principal", "isla", "main"):
        return "shulker"
    if d in ("secundaria", "segunda", "sec"):
        return "shulker_secundaria"
    if d in ("evento", "event"):
        return "shulker_evento"
    return None


@bot.command(name="vershulker")
@commands.has_permissions(administrator=True)
async def vershulker(ctx, member: discord.Member, destino: str = "principal"):
    """Ver totales de shulkers de un usuario. Uso: !vershulker @user [principal|secundaria|evento]"""
    tabla = _tabla_por_destino(destino)
    if not tabla:
        await ctx.reply(
            "❌ Destino inválido. Usa: `principal`, `secundaria` o `evento`.",
            mention_author=False
        )
        return

    cursor.execute(
        f"""
        SELECT fecha, total
        FROM {tabla}
        WHERE user_id = ?
        ORDER BY fecha DESC
        LIMIT 15
        """,
        (member.id,)
    )
    rows = cursor.fetchall()

    cursor.execute(
        f"SELECT COALESCE(SUM(total), 0) AS s FROM {tabla} WHERE user_id = ?",
        (member.id,)
    )
    total = int(cursor.fetchone()["s"] or 0)

    if not rows:
        await ctx.reply(
            f"ℹ️ {member.mention} no tiene registros en **{destino}**.",
            mention_author=False
        )
        return

    lineas = [f"`{r['fecha']}` → **{int(r['total'])}** shulkers" for r in rows]
    embed = discord.Embed(
        title=f"📦 Shulkers de {member.display_name}",
        description="\n".join(lineas),
        color=discord.Color.blue(),
        timestamp=utc_now()
    )
    embed.add_field(name="Destino", value=f"`{destino}`", inline=True)
    embed.add_field(name="Total histórico", value=f"`{total}`", inline=True)
    await ctx.reply(embed=embed, mention_author=False)


@bot.command(name="quitarshulker")
@commands.has_permissions(administrator=True)
async def quitarshulker(
    ctx,
    member: discord.Member,
    cantidad: int,
    destino: str = "principal",
    fecha: str | None = None
):
    """
    Quita shulkers reportados de más.
    Uso: !quitarshulker @user cantidad [principal|secundaria|evento] [YYYY-MM-DD]
    Si no pones fecha, usa el día de hoy (hora Chile).
    """
    if cantidad <= 0:
        await ctx.reply("❌ La cantidad debe ser mayor que 0.", mention_author=False)
        return

    tabla = _tabla_por_destino(destino)
    if not tabla:
        await ctx.reply(
            "❌ Destino inválido. Usa: `principal`, `secundaria` o `evento`.\n"
            "Ejemplo: `!quitarshulker @user 10 principal`",
            mention_author=False
        )
        return

    fecha_uso = fecha or local_date_str()
    try:
        date.fromisoformat(fecha_uso)
    except ValueError:
        await ctx.reply(
            "❌ Fecha inválida. Usa formato `YYYY-MM-DD` (ejemplo: `2026-07-30`).",
            mention_author=False
        )
        return

    cursor.execute(
        f"SELECT total FROM {tabla} WHERE user_id = ? AND fecha = ?",
        (member.id, fecha_uso)
    )
    row = cursor.fetchone()

    if not row:
        await ctx.reply(
            f"ℹ️ {member.mention} no tiene registro en **{destino}** el día `{fecha_uso}`.",
            mention_author=False
        )
        return

    actual = int(row["total"] or 0)
    if cantidad > actual:
        await ctx.reply(
            f"⚠️ Solo tiene `{actual}` ese día. No se puede quitar `{cantidad}`.\n"
            f"Usa `!vershulker @{member.display_name} {destino}` para ver sus registros.",
            mention_author=False
        )
        return

    nuevo = actual - cantidad

    if nuevo == 0:
        cursor.execute(
            f"DELETE FROM {tabla} WHERE user_id = ? AND fecha = ?",
            (member.id, fecha_uso)
        )
    else:
        cursor.execute(
            f"UPDATE {tabla} SET total = ? WHERE user_id = ? AND fecha = ?",
            (nuevo, member.id, fecha_uso)
        )
    db.commit()
    log_contabilidad(
        "shulker_quitada", cantidad, user_id=member.id, username=member.display_name,
        destino=destino, ref=f"fecha={fecha_uso}", actor_id=ctx.author.id,
    )

    if tabla != "shulker_evento":
        # Lo anterior a !setnivel ya está dentro del nivel base: si esa cifra no baja también,
        # las próximas shulkers registradas no sumarían niveles hasta compensarlo.
        sufijo, total = ("", total_shulkers_all_time()) if tabla == "shulker" else ("_secundaria", total_secundaria_all_time())
        base = int(get_progress_value(f"base_shulkers{sufijo}", "0") or 0)
        if fecha_uso < get_progress_value(f"base_date{sufijo}", ""):
            base -= cantidad
        set_progress_value(f"base_shulkers{sufijo}", str(max(0, min(base, total))))
        await otorgar_pa_end(ctx.guild, member.id, member.display_name)

    await ctx.reply(
        f"✅ Corregido **{destino}** de {member.mention}\n"
        f"📅 Fecha: `{fecha_uso}`\n"
        f"➖ Quitado: `{cantidad}`\n"
        f"📊 Antes: `{actual}` → Ahora: `{nuevo}`"
        + ("" if tabla == "shulker_evento" else "\n📦 Si había salido del almacén, devuélvela con `!stocksumar`."),
        mention_author=False
    )

    # Refrescar rankings del destino
    if tabla == "shulker":
        await actualizar_todos_los_ranking()
        await actualizar_panel_progreso()
    elif tabla == "shulker_secundaria":
        await actualizar_rankings_secundaria()
        await actualizar_panel_progreso()
    else:
        await actualizar_estado_evento()


@bot.command(name="setnivel")
@commands.has_permissions(administrator=True)
async def setnivel(ctx, nivel: int, destino: str = "principal"):
    """
    Fija el nivel base de una isla y recalibra el progreso.
    Uso: !setnivel 17753228
         !setnivel 500000 secundaria
    """
    d = (destino or "principal").strip().lower()
    if d in ("principal", "isla", "main"):
        set_progress_value("base_level", str(nivel))
        set_progress_value("base_shulkers", str(total_shulkers_all_time()))
        set_progress_value("base_date", local_date_str())
        nombre = "Isla Principal"
    elif d in ("secundaria", "segunda", "sec"):
        set_progress_value("base_level_secundaria", str(nivel))
        set_progress_value("base_shulkers_secundaria", str(total_secundaria_all_time()))
        set_progress_value("base_date_secundaria", local_date_str())
        nombre = "Isla Secundaria"
    else:
        await ctx.reply(
            "❌ Destino inválido. Usa `principal` o `secundaria`.\n"
            "Ejemplo: `!setnivel 500000 secundaria`",
            mention_author=False
        )
        return

    await ctx.reply(
        f"✅ Nivel base de **{nombre}** fijado en `{nivel:,}` y progreso recalibrado.",
        mention_author=False
    )
    await actualizar_panel_progreso()


@bot.command(name="estadoisla")
@commands.has_permissions(administrator=True)
async def estadoisla(ctx, destino: str = "principal"):
    """Muestra el estado de una isla. Uso: !estadoisla [principal|secundaria]"""
    d = (destino or "principal").strip().lower()
    if d in ("principal", "isla", "main"):
        base_level = int(get_progress_value("base_level", "0") or 0)
        base_shulkers = int(get_progress_value("base_shulkers", "0") or 0)
        base_date = get_progress_value("base_date", "sin fecha")
        total_sh = total_shulkers_all_time()
        nombre = "Isla Principal"
        color = discord.Color.dark_teal()
    elif d in ("secundaria", "segunda", "sec"):
        base_level = int(get_progress_value("base_level_secundaria", "0") or 0)
        base_shulkers = int(get_progress_value("base_shulkers_secundaria", "0") or 0)
        base_date = get_progress_value("base_date_secundaria", "sin fecha")
        total_sh = total_secundaria_all_time()
        nombre = "Isla Secundaria"
        color = discord.Color.teal()
    else:
        await ctx.reply(
            "❌ Destino inválido. Usa `principal` o `secundaria`.",
            mention_author=False
        )
        return

    nuevos_sh = max(0, total_sh - base_shulkers)
    niveles_ganados = nuevos_sh * LEVELS_PER_SHULKER
    nivel_estimado = base_level + niveles_ganados

    embed = discord.Embed(
        title=f"📊 Estado actual — {nombre}",
        color=color,
        timestamp=utc_now()
    )
    embed.add_field(name="Base nivel", value=f"`{base_level:,}`", inline=False)
    embed.add_field(name="Base shulkers", value=f"`{base_shulkers:,}`", inline=True)
    embed.add_field(name="Shulkers totales", value=f"`{total_sh:,}`", inline=True)
    embed.add_field(name="Shulkers desde base", value=f"`{nuevos_sh:,}`", inline=True)
    embed.add_field(name="Niveles ganados", value=f"`{niveles_ganados:,}`", inline=True)
    embed.add_field(name="Nivel estimado", value=f"`{nivel_estimado:,}`", inline=True)
    embed.set_footer(text=f"Base tomada desde: {base_date} | {footer_hora_local()}")
    await ctx.reply(embed=embed, mention_author=False)

@bot.command(name="publicarbotones")
@commands.has_permissions(administrator=True)
async def publicarbotones(ctx):
    await publicar_boton_shulker()
    await publicar_boton_end_aportada()
    await publicar_panel_estadisticas()
    await ctx.reply("✅ Botones/paneles republicados correctamente.", mention_author=False)

@bot.command(name="publicarrankings")
@commands.has_permissions(administrator=True)
async def publicarrankings(ctx):
    await actualizar_todos_los_ranking()
    await actualizar_rankings_end()
    await actualizar_rankings_secundaria()
    await actualizar_estado_evento()
    await ctx.reply("✅ Rankings republicados/actualizados correctamente.", mention_author=False)

@bot.command(name="publicarpanel")
@commands.has_permissions(administrator=True)
async def publicarpanel(ctx):
    await actualizar_panel_progreso()
    await ctx.reply("✅ Panel republicado/actualizado correctamente.", mention_author=False)

@bot.command(name="publicarestadisticas")
@commands.has_permissions(administrator=True)
async def publicarestadisticas(ctx):
    await publicar_panel_estadisticas()
    await ctx.reply("✅ Panel de estadísticas republicado correctamente.", mention_author=False)

@bot.command(name="sincronizarrevision")
@commands.has_permissions(administrator=True)
async def sincronizarrevision(ctx):
    await sincronizar_mensajes_revision()
    await ctx.reply("✅ Mensajes de revisión sincronizados.", mention_author=False)

@bot.command(name="stafflogs")
@commands.has_permissions(administrator=True)
async def stafflogs(ctx, limite: int = 10):
    limite = max(1, min(limite, 20))

    cursor.execute("""
        SELECT action, request_id, target_username, actor_username, amount, reason, created_at
        FROM staff_logs
        ORDER BY id DESC
        LIMIT ?
    """, (limite,))
    rows = cursor.fetchall()

    if not rows:
        await ctx.reply("ℹ️ No hay logs de staff aún.", mention_author=False)
        return

    lines = []
    for r in rows:
        action_title, _ = get_staff_action_info(r["action"])
        texto = (
            f"• `{r['created_at']}` | **{action_title}**"
            f" | req `#{r['request_id'] or '-'}'"
            f" | usuario `{r['target_username'] or '-'}'"
            f" | staff `{r['actor_username'] or '-'}'"
            f" | cant `{r['amount'] if r['amount'] is not None else '-'}'"
        )
        if r["reason"]:
            texto += f"\n  motivo: {r['reason'][:120]}"
        lines.append(texto)

    embed = discord.Embed(
        title="🛡 Últimos logs de staff",
        description="\n".join(lines),
        color=discord.Color.dark_gold(),
        timestamp=utc_now()
    )
    await ctx.reply(embed=embed, mention_author=False)

@bot.command(name="migrarevento")
@commands.has_permissions(administrator=True)
async def migrarevento(ctx):
    """Mueve al evento activo lo registrado en Isla Principal desde que empezó, y lo borra de Principal."""
    if not evento_usa_registro_shulker():
        # Sin evento activo usaría la fecha del último y vaciaría meses de Isla Principal.
        await ctx.reply("❌ No hay un evento de End activo: no se movió nada.", mention_author=False)
        return
    start = str(EVENTO_START_DATE)

    cursor.execute("""
        SELECT user_id, username, fecha, total
        FROM shulker
        WHERE fecha >= ?
    """, (start,))
    rows = cursor.fetchall()

    if not rows:
        await ctx.reply("ℹ️ No hay registros desde que empezó el evento para migrar.", mention_author=False)
        return

    movidos = 0
    for r in rows:
        cursor.execute("""
            INSERT INTO shulker_evento (user_id, username, fecha, total)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, fecha)
            DO UPDATE SET
                total = total + excluded.total,
                username = excluded.username
        """, (r["user_id"], r["username"], r["fecha"], r["total"]))
        movidos += 1

    cursor.execute("DELETE FROM shulker WHERE fecha >= ?", (start,))
    db.commit()

    await actualizar_estado_evento()
    await actualizar_todos_los_ranking()

    await ctx.reply(
        f"✅ Migración completada.\n"
        f"Se movieron `{movidos}` registros (desde {start}) a **Evento**.\n"
        f"También se eliminaron de Isla Principal.",
        mention_author=False
    )

@bot.command(name="publicarrankingsnuevos")
@commands.has_permissions(administrator=True)
async def publicarrankingsnuevos(ctx):
    await actualizar_rankings_secundaria()
    await actualizar_estado_evento()
    await ctx.reply("✅ Rankings de Secundaria y Evento actualizados.", mention_author=False)

@bot.command(name="setmetaevento")
@commands.has_permissions(administrator=True)
async def setmetaevento(ctx, pvs: int):
    """Cambia la meta del evento en PVs (ejemplo: !setmetaevento 40)."""
    global EVENTO_GOAL_PVS, EVENTO_GOAL_SHULKERS
    if pvs <= 0:
        await ctx.reply("❌ La meta debe ser un número positivo.", mention_author=False)
        return
    EVENTO_GOAL_PVS = pvs
    EVENTO_GOAL_SHULKERS = pvs * SHULKERS_PER_PV
    guardar_config_evento()
    await actualizar_estado_evento()
    await ctx.reply(
        f"✅ Meta del evento actualizada a **{pvs} PVs** (`{EVENTO_GOAL_SHULKERS}` shulkers).",
        mention_author=False
    )


@bot.command(name="terminarevento")
@commands.has_permissions(administrator=True)
async def terminarevento(ctx):
    """Cierra el evento actual, bloquea registros (si aplica) y deja el panel final."""
    global EVENTO_STATUS

    if EVENTO_STATUS == "ended":
        await ctx.reply("ℹ️ El evento ya estaba terminado.", mention_author=False)
        await actualizar_estado_evento()
        return

    if EVENTO_STATUS != "active":
        await ctx.reply("ℹ️ No hay un evento activo para terminar.", mention_author=False)
        return

    ganador = get_evento_ganador() if EVENTO_TIPO == "end" else None
    EVENTO_STATUS = "ended"
    guardar_config_evento()
    await actualizar_estado_evento()

    embed = construir_embed_evento_terminado()
    await ctx.reply(
        content="🏁 **¡Evento cerrado!**",
        embed=embed,
        mention_author=False
    )

    try:
        ch = bot.get_channel(EVENTO_RANKING_CHANNEL_ID)
        if not ch:
            return
        if EVENTO_TIPO == "end" and ganador:
            g_name = ganador["username"]
            g_total = int(ganador["s"] or 0)
            await ch.send(
                f"🎉🎊 **¡EL EVENTO HA TERMINADO!** 🎊🎉\n"
                f"🏆 Felicitamos a **{g_name}** por ganar **{EVENTO_NOMBRE}** "
                f"con `{g_total}` shulkers.\n"
                f"👏 Gracias a todos los que aportaron."
            )
        else:
            await ch.send(
                f"🎉🎊 **¡EL EVENTO HA TERMINADO!** 🎊🎉\n"
                f"🏁 **{EVENTO_NOMBRE}**\n"
                f"Tipo: {_label_tipo_evento()}\n"
                f"Los ganadores se definen según el ranking del juego / staff.\n"
                f"👏 Gracias a todos por participar."
            )
    except Exception as e:
        print(f"⚠️ No se pudo enviar anuncio de fin de evento: {e}")


async def _activar_evento_desde_modal(
    interaction: discord.Interaction,
    *,
    tipo: str,
    nombre: str,
    fecha_inicio: str,
    objetivo: str,
    recompensas: str,
    reglas: str,
    meta_pvs: int | None = None,
):
    global EVENTO_STATUS, EVENTO_NOMBRE, EVENTO_GOAL_PVS, EVENTO_GOAL_SHULKERS
    global EVENTO_START_DATE, EVENTO_RECOMPENSAS, EVENTO_REGLAS, EVENTO_PARTICIPANTES
    global EVENTO_TIPO, EVENTO_OBJETIVO

    try:
        inicio = date.fromisoformat(fecha_inicio.strip())
    except ValueError:
        await interaction.followup.send(
            "❌ Fecha inválida. Usa `YYYY-MM-DD` (ejemplo: `2026-08-05`).",
            ephemeral=True
        )
        return

    EVENTO_TIPO = tipo
    EVENTO_NOMBRE = nombre.strip()
    EVENTO_START_DATE = inicio
    EVENTO_OBJETIVO = (objetivo or "").strip()
    EVENTO_RECOMPENSAS = (recompensas or "").strip()
    EVENTO_REGLAS = (reglas or "").strip()
    EVENTO_PARTICIPANTES = EVENTO_REGLAS[:200] if EVENTO_REGLAS else "Todo el team"

    if tipo == "end":
        if not meta_pvs or meta_pvs <= 0:
            await interaction.followup.send("❌ Meta de PVs inválida.", ephemeral=True)
            return
        EVENTO_GOAL_PVS = meta_pvs
        EVENTO_GOAL_SHULKERS = meta_pvs * SHULKERS_PER_PV
        if not EVENTO_OBJETIVO:
            EVENTO_OBJETIVO = f"Colocar End hasta completar {meta_pvs} PVs"
    else:
        # No aplica meta de End
        EVENTO_GOAL_PVS = 0
        EVENTO_GOAL_SHULKERS = 0

    EVENTO_STATUS = "active"
    guardar_config_evento()
    await actualizar_estado_evento()

    extra = (
        f"📅 Desde `{EVENTO_START_DATE}` | Meta: `{EVENTO_GOAL_PVS}` PVs\n"
        f"Opción **Evento** habilitada en el menú de registro."
        if tipo == "end"
        else f"📅 Desde `{EVENTO_START_DATE}`\nSin registro de shulkers (se mide en el juego / staff)."
    )
    await interaction.followup.send(
        f"✅ Evento **{EVENTO_NOMBRE}** creado y **activado**.\n"
        f"Tipo: {_label_tipo_evento(tipo)}\n{extra}",
        ephemeral=True
    )

    try:
        ch = bot.get_channel(EVENTO_RANKING_CHANNEL_ID)
        if ch:
            hint = (
                "Usa el botón de registrar shulker → opción **Evento**."
                if tipo == "end"
                else "Sigue las reglas del evento; el progreso se mide en el juego."
            )
            await ch.send(
                content=f"📢 **¡NUEVO EVENTO!**\n🎉 **{EVENTO_NOMBRE}**\n{hint}",
                embed=construir_embed_evento_activo()
            )
    except Exception as e:
        print(f"⚠️ No se pudo anunciar el nuevo evento: {e}")


class CrearEventoEndModal(discord.ui.Modal, title="Evento: End / Shulkers"):
    nombre = discord.ui.TextInput(
        label="Nombre del evento",
        placeholder="Ej: Evento 50 PVs de End",
        max_length=80,
        required=True
    )
    meta_pvs = discord.ui.TextInput(
        label="Meta en PVs (número)",
        placeholder="Ej: 50",
        max_length=6,
        required=True
    )
    fecha_inicio = discord.ui.TextInput(
        label="Fecha de inicio (YYYY-MM-DD)",
        placeholder="Ej: 2026-08-05",
        max_length=10,
        required=True
    )
    recompensas = discord.ui.TextInput(
        label="Recompensas / premios",
        style=discord.TextStyle.paragraph,
        placeholder="Top 1: Tag custom | Top 2-3: kit...",
        max_length=500,
        required=False
    )
    reglas = discord.ui.TextInput(
        label="Reglas y quién puede participar",
        style=discord.TextStyle.paragraph,
        placeholder="Todo el team. Solo End del evento...",
        max_length=500,
        required=False
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        try:
            pvs = int(str(self.meta_pvs.value).strip())
        except ValueError:
            await interaction.followup.send("❌ Meta de PVs inválida.", ephemeral=True)
            return
        await _activar_evento_desde_modal(
            interaction,
            tipo="end",
            nombre=str(self.nombre.value),
            fecha_inicio=str(self.fecha_inicio.value),
            objetivo=f"Colocar End hasta completar {pvs} PVs",
            recompensas=str(self.recompensas.value or ""),
            reglas=str(self.reglas.value or ""),
            meta_pvs=pvs,
        )


class CrearEventoRankingModal(discord.ui.Modal, title="Evento: Ranking del juego"):
    nombre = discord.ui.TextInput(
        label="Nombre del evento",
        placeholder="Ej: Battle Pass — Top matar mobs",
        max_length=80,
        required=True
    )
    objetivo = discord.ui.TextInput(
        label="Qué se compite / cómo se gana",
        style=discord.TextStyle.paragraph,
        placeholder="Top 10 matar mobs / minar bloques del battle pass...",
        max_length=400,
        required=True
    )
    fecha_inicio = discord.ui.TextInput(
        label="Fecha de inicio (YYYY-MM-DD)",
        placeholder="Ej: 2026-08-05",
        max_length=10,
        required=True
    )
    recompensas = discord.ui.TextInput(
        label="Recompensas según puesto",
        style=discord.TextStyle.paragraph,
        placeholder="Top 1: X | Top 2-3: Y | Top 4-10: Z",
        max_length=500,
        required=False
    )
    reglas = discord.ui.TextInput(
        label="Reglas y quién puede participar",
        style=discord.TextStyle.paragraph,
        placeholder="Todo el team. Solo cuenta el top del pase...",
        max_length=500,
        required=False
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        await _activar_evento_desde_modal(
            interaction,
            tipo="ranking",
            nombre=str(self.nombre.value),
            fecha_inicio=str(self.fecha_inicio.value),
            objetivo=str(self.objetivo.value),
            recompensas=str(self.recompensas.value or ""),
            reglas=str(self.reglas.value or ""),
        )


class CrearEventoCustomModal(discord.ui.Modal, title="Evento personalizado"):
    nombre = discord.ui.TextInput(
        label="Nombre del evento",
        placeholder="Ej: Concurso de builds",
        max_length=80,
        required=True
    )
    objetivo = discord.ui.TextInput(
        label="Objetivo del evento",
        style=discord.TextStyle.paragraph,
        placeholder="Qué hay que hacer para ganar...",
        max_length=400,
        required=True
    )
    fecha_inicio = discord.ui.TextInput(
        label="Fecha de inicio (YYYY-MM-DD)",
        placeholder="Ej: 2026-08-05",
        max_length=10,
        required=True
    )
    recompensas = discord.ui.TextInput(
        label="Recompensas",
        style=discord.TextStyle.paragraph,
        placeholder="Premios del evento...",
        max_length=500,
        required=False
    )
    reglas = discord.ui.TextInput(
        label="Reglas y participantes",
        style=discord.TextStyle.paragraph,
        placeholder="Quién puede unirse y reglas...",
        max_length=500,
        required=False
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        await _activar_evento_desde_modal(
            interaction,
            tipo="custom",
            nombre=str(self.nombre.value),
            fecha_inicio=str(self.fecha_inicio.value),
            objetivo=str(self.objetivo.value),
            recompensas=str(self.recompensas.value or ""),
            reglas=str(self.reglas.value or ""),
        )


class TipoEventoSelect(discord.ui.Select):
    def __init__(self, author_id: int):
        self.author_id = author_id
        options = [
            discord.SelectOption(
                label="End / Shulkers",
                value="end",
                emoji="🪨",
                description="Meta en PVs + registro en el bot"
            ),
            discord.SelectOption(
                label="Ranking del juego",
                value="ranking",
                emoji="🎮",
                description="Battle pass, tops mobs/minería, etc."
            ),
            discord.SelectOption(
                label="Personalizado",
                value="custom",
                emoji="⭐",
                description="Cualquier otro tipo de evento del team"
            ),
        ]
        super().__init__(
            placeholder="¿Qué tipo de evento quieres crear?",
            options=options,
            min_values=1,
            max_values=1
        )

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.author_id:
            await interaction.response.send_message(
                "❌ Solo quien ejecutó el comando puede usar esto.",
                ephemeral=True
            )
            return
        tipo = self.values[0]
        if tipo == "end":
            await interaction.response.send_modal(CrearEventoEndModal())
        elif tipo == "ranking":
            await interaction.response.send_modal(CrearEventoRankingModal())
        else:
            await interaction.response.send_modal(CrearEventoCustomModal())


class CrearEventoView(discord.ui.View):
    def __init__(self, author_id: int):
        super().__init__(timeout=180)
        self.add_item(TipoEventoSelect(author_id))


@bot.command(name="crearevento")
@commands.has_permissions(administrator=True)
async def crearevento(ctx):
    """Elige el tipo de evento y completa el formulario."""
    await ctx.send(
        "📋 **Crear evento** — elige el tipo:",
        view=CrearEventoView(ctx.author.id),
        delete_after=180
    )


# ===============================
# COMANDOS STOCK ALMACÉN
# ===============================
@bot.command(name="stock")
@commands.has_permissions(administrator=True)
async def stock_cmd(ctx):
    """Muestra el stock actual de End en almacén."""
    await ctx.reply(embed=construir_embed_stock(), mention_author=False)


@bot.command(name="stocksumar")
@commands.has_permissions(administrator=True)
async def stocksumar(ctx, destino: str, cantidad: int, unidad: str = "shulker"):
    """
    Suma End al almacén.
    Uso: !stocksumar principal 540
         !stocksumar secundaria 20 pv
    """
    if _stock_key(destino) is None:
        await ctx.reply("❌ Destino: `principal` o `secundaria`.", mention_author=False)
        return
    if cantidad <= 0:
        await ctx.reply("❌ La cantidad debe ser > 0.", mention_author=False)
        return
    try:
        sh = parse_cantidad_stock(cantidad, unidad)
    except ValueError:
        await ctx.reply("❌ Unidad inválida. Usa `shulker` o `pv`.", mention_author=False)
        return
    nuevo = add_stock_shulkers(destino, sh)
    await ctx.reply(
        f"✅ `+{sh}` shulkers a **{destino}**.\n"
        f"📦 Stock actual: {format_stock_line(destino, nuevo)}",
        mention_author=False
    )
    await actualizar_panel_stock()


@bot.command(name="stockquitar")
@commands.has_permissions(administrator=True)
async def stockquitar(ctx, destino: str, cantidad: int, unidad: str = "shulker"):
    """
    Quita End del almacén (no baja de 0).
    Uso: !stockquitar principal 27
         !stockquitar secundaria 1 pv
    """
    if _stock_key(destino) is None:
        await ctx.reply("❌ Destino: `principal` o `secundaria`.", mention_author=False)
        return
    if cantidad <= 0:
        await ctx.reply("❌ La cantidad debe ser > 0.", mention_author=False)
        return
    try:
        sh = parse_cantidad_stock(cantidad, unidad)
    except ValueError:
        await ctx.reply("❌ Unidad inválida. Usa `shulker` o `pv`.", mention_author=False)
        return
    restado, nuevo = remove_stock_shulkers(destino, sh)
    await ctx.reply(
        f"✅ `-{restado}` shulkers de **{destino}** "
        f"(pediste quitar `{sh}`).\n"
        f"📦 Stock actual: {format_stock_line(destino, nuevo)}",
        mention_author=False
    )
    await actualizar_panel_stock()


@bot.command(name="stockset")
@commands.has_permissions(administrator=True)
async def stockset(ctx, destino: str, cantidad: int, unidad: str = "shulker"):
    """
    Fija el stock exacto de una isla.
    Uso: !stockset principal 1080
         !stockset secundaria 20 pv
    """
    if _stock_key(destino) is None:
        await ctx.reply("❌ Destino: `principal` o `secundaria`.", mention_author=False)
        return
    if cantidad < 0:
        await ctx.reply("❌ La cantidad no puede ser negativa.", mention_author=False)
        return
    try:
        sh = parse_cantidad_stock(cantidad, unidad)
    except ValueError:
        await ctx.reply("❌ Unidad inválida. Usa `shulker` o `pv`.", mention_author=False)
        return
    nuevo = set_stock_shulkers(destino, sh)
    await ctx.reply(
        f"✅ Stock de **{destino}** fijado.\n"
        f"📦 {format_stock_line(destino, nuevo)}",
        mention_author=False
    )
    await actualizar_panel_stock()


@bot.command(name="publicarstock")
@commands.has_permissions(administrator=True)
async def publicarstock(ctx):
    """Actualiza el panel de stock en el canal configurado (STOCK_CHANNEL_ID)."""
    if not STOCK_CHANNEL_ID:
        await ctx.reply(
            "⚠️ `STOCK_CHANNEL_ID` está en `0`. Pon el ID del canal staff en el código y reinicia.\n"
            "Mientras tanto puedes usar `!stock`.",
            mention_author=False
        )
        return
    await actualizar_panel_stock()
    await quitar_paneles_stock_viejos()
    await ctx.reply("✅ Panel de stock actualizado.", mention_author=False)


# ===============================
# COMANDOS CUMPLEAÑOS
# ===============================
@bot.command(name="micumple")
async def micumple(ctx, fecha: str):
    """Registra tu cumpleaños (solo una vez). Mejor usa el botón del canal. Uso: !micumple 15/03"""
    if get_birthday(ctx.author.id):
        row = get_birthday(ctx.author.id)
        await ctx.reply(
            f"⚠️ Ya registraste tu cumpleaños "
            f"(**{int(row['day']):02d}/{int(row['month']):02d}**).\n"
            f"No puedes cambiarlo tú. Si está mal: staff `!setcumple @tú DD/MM`.",
            mention_author=False
        )
        return
    parsed = parse_cumple_ddmm(fecha)
    if not parsed:
        await ctx.reply("❌ Fecha inválida. Usa `DD/MM` (ej: `!micumple 15/03`).", mention_author=False)
        return
    day, month = parsed
    set_birthday(ctx.author.id, ctx.author.display_name, day, month)
    dias = days_until_birthday(day, month)
    extra = "¡**Es hoy**! 🎉" if dias == 0 else ("¡Es **mañana**!" if dias == 1 else f"Faltan **{dias}** días.")
    await ctx.reply(
        f"🎂 Guardado: **{day:02d} de {MESES_ES[month]}**.\n{extra}",
        mention_author=False
    )
    await actualizar_panel_cumpleanos()


@bot.command(name="setcumple")
@commands.has_permissions(administrator=True)
async def setcumple(ctx, member: discord.Member, fecha: str):
    """Staff: !setcumple @user 15/03"""
    parsed = parse_cumple_ddmm(fecha)
    if not parsed:
        await ctx.reply("❌ Fecha inválida. Usa `DD/MM`.", mention_author=False)
        return
    day, month = parsed
    set_birthday(member.id, member.display_name, day, month)
    await ctx.reply(
        f"✅ Cumpleaños de {member.mention}: **{day:02d}/{month:02d}** ({day} de {MESES_ES[month]}).",
        mention_author=False
    )
    await actualizar_panel_cumpleanos()


@bot.command(name="quitarcumple")
@commands.has_permissions(administrator=True)
async def quitarcumple(ctx, member: discord.Member):
    """Staff: elimina el cumpleaños de un miembro."""
    cursor.execute("DELETE FROM birthdays WHERE user_id = ?", (member.id,))
    db.commit()
    await ctx.reply(f"🗑️ Cumpleaños de {member.mention} eliminado.", mention_author=False)
    await actualizar_panel_cumpleanos()


@bot.command(name="cumples")
async def cumples(ctx):
    """Muestra la lista de cumpleaños (próximos primero)."""
    await ctx.reply(embed=construir_embed_lista_cumples_ephemeral(), mention_author=False)


@bot.command(name="publicarcumples")
@commands.has_permissions(administrator=True)
async def publicarcumples(ctx):
    """Publica/actualiza el panel con botones en el canal de cumpleaños."""
    if not BIRTHDAY_CHANNEL_ID:
        await ctx.reply(
            "⚠️ `BIRTHDAY_CHANNEL_ID` está en `0`. Pon el ID del canal y reinicia.\n"
            "Preview de la lista:",
            mention_author=False
        )
        await ctx.send(embed=construir_embed_lista_cumples_ephemeral())
        return
    await actualizar_panel_cumpleanos()
    await anunciar_cumpleanos_del_dia()
    await ctx.reply("✅ Panel de cumpleaños actualizado.", mention_author=False)


# ===============================
# REGLAS DEL TEAM ECR
# Basadas en normas y políticas de MineLatino Network
# (sin modificar las reglas oficiales del server)
# Fuentes: minelatino.com/normas-generales · minelatino.com/politicas
#          minelatino.com/skyblock-custom-normas · minelatino.com/politica-sobre-el-acoso
# ===============================

def construir_embeds_reglas_team() -> list[discord.Embed]:
    """Reglas del team ECR adaptadas del espíritu de MineLatino (no las reemplazan)."""
    embeds: list[discord.Embed] = []

    # —— 0. Portada ——
    e0 = discord.Embed(
        title="📜 REGLAS DEL TEAM ECR",
        description=(
            "Estas son las **normas internas del team ECR**.\n"
            "Se inspiran en el espíritu de las normas y políticas de "
            "**MineLatino Network**, **sin modificar ni reemplazar** las reglas oficiales del servidor.\n\n"
            "Al unirte al team aceptas estas reglas **y** las de MineLatino.\n\n"
            "📖 **Normas oficiales del server (obligatorias siempre):**\n"
            "• [Normas generales](https://minelatino.com/normas-generales/)\n"
            "• [Políticas](https://minelatino.com/politicas/)\n"
            "• [Normas Skyblock Custom](https://minelatino.com/skyblock-custom-normas/)\n"
            "• [Política sobre el acoso](https://minelatino.com/politica-sobre-el-acoso/)\n"
            "• [Tienda / términos](https://minelatino.shop/politicas/)"
        ),
        color=discord.Color.dark_purple(),
        timestamp=utc_now(),
    )
    e0.set_footer(text="ECR Team · Basado en MineLatino · sin modificar normas del server")
    embeds.append(e0)

    # —— 1. Aceptación ——
    e1 = discord.Embed(
        title="1️⃣ Aceptación de normas",
        color=discord.Color.blurple(),
    )
    e1.description = (
        "**Dentro del team**\n"
        "• Al entrar al clan / Discord del team aceptás estas reglas.\n"
        "• Desconocerlas **no** exime de cumplirlas.\n"
        "• El staff del team puede advertir, restringir roles o expulsar del clan según la gravedad.\n\n"
        "**Respecto a MineLatino**\n"
        "• Seguir siempre las [normas generales](https://minelatino.com/normas-generales/) "
        "y [políticas](https://minelatino.com/politicas/) del server.\n"
        "• Una sanción de MineLatino puede implicar revisión de tu lugar en el team.\n"
        "• El team **no** modifica ni anula las reglas de MineLatino."
    )
    embeds.append(e1)

    # —— 2. Conducta / respeto ——
    e2 = discord.Embed(
        title="2️⃣ Conducta, respeto y acoso",
        color=discord.Color.red(),
    )
    e2.description = (
        "Siguiendo el espíritu de las normas de chat y la "
        "[política de acoso](https://minelatino.com/politica-sobre-el-acoso/) de MineLatino:\n\n"
        "• **Respeto** entre miembros en Discord, voz e in-game.\n"
        "• Prohibido el **acoso** por orientación, género, rango, nacionalidad o gustos.\n"
        "• Prohibidos **chantajes**, presión por contenido personal, nudes o datos privados.\n"
        "• No difundir redes, WhatsApp, Telegram, etc. de alguien **sin su consentimiento**.\n"
        "• Insultos graves, amenazas o toxicidad reiterada → sanción en el team "
        "(warn → restricción → expulsión).\n"
        "• Casos graves se reportan también al staff de **MineLatino**."
    )
    embeds.append(e2)

    # —— 3. Chat Discord ——
    e3 = discord.Embed(
        title="3️⃣ Chat y Discord del team",
        color=discord.Color.orange(),
    )
    e3.description = (
        "Adaptado del apartado de **normas del chat** de MineLatino:\n\n"
        "• Sin **spam**, flood ni mayúsculas abusivas.\n"
        "• Sin enlaces externos sospechosos; solo lo útil del team o links oficiales de MineLatino.\n"
        "• **No** pasar IP de otros servers ni invitar a otras networks.\n"
        "• No dar información falsa sobre normas, eventos o anuncios del team/server.\n"
        "• Usá los canales para lo que son (general, canjes, logs, etc.).\n"
        "• El staff puede borrar mensajes y aplicar mute/warn interno."
    )
    embeds.append(e3)

    # —— 4. Juego limpio ——
    e4 = discord.Embed(
        title="4️⃣ Juego limpio (hacks, bugs, AFK)",
        color=discord.Color.dark_red(),
    )
    e4.description = (
        "En línea con las normas de MineLatino sobre hacks, bugs y AFK:\n\n"
        "• **Prohibido** cualquier hack, cliente ilegal o ventaja desleal.\n"
        "• **Prohibido** aprovechar bugs/exploits; si encontrás uno, **reportalo** "
        "(ticket MineLatino y avisá al staff del team).\n"
        "• **Prohibida** la duplicación de ítems.\n"
        "• AFK farming con programas ilegales está prohibido (como en el server).\n"
        "• Si MineLatino te sanciona por esto, el team puede expulsarte.\n\n"
        "Más info clientes ilegales: "
        "[minelatino.com](https://minelatino.com/knowledge/todo-sobre-los-clientes/)"
    )
    embeds.append(e4)

    # —— 5. Recursos del clan / islas ——
    e5 = discord.Embed(
        title="5️⃣ Islas, End y recursos del team",
        color=discord.Color.green(),
    )
    e5.description = (
        "Inspirado en «la isla es tu responsabilidad» y protecciones de MineLatino:\n\n"
        "• Los recursos del clan (End, shulkers, almacén, builds) son del **team**, no personales.\n"
        "• **Prohibido** robar, grifear o sacar material del team sin permiso del staff.\n"
        "• Registrá aportes y colocaciones con el bot (End aportada / End colocada).\n"
        "• No reportes cantidades falsas: es como falsificar evidencia (muy grave).\n"
        "• El staff del team no se hace responsable de pérdidas por descuido entre miembros, "
        "pero sí puede sancionar robo/grifeo reiterado.\n"
        "• Respetá almacenes, islas principal/secundaria y zonas de construcción."
    )
    embeds.append(e5)

    # —— 6. Labores y puntos ——
    e6 = discord.Embed(
        title="6️⃣ Labores, puntos y rangos",
        color=discord.Color.gold(),
    )
    e6.description = (
        "Normas **propias del team** (complementan, no tocan, las de MineLatino):\n\n"
        f"• Cada miembro elige **hasta {MAX_LABORES} labores** en el panel de labores y puede cambiarlas cuando quiera.\n"
        "• Cada aporte suma **PA (puntos de aporte)**: la End se cuenta sola; el resto se reporta con captura y lo aprueba el staff.\n"
        "• Los PA **nunca bajan** y te suben de rango: "
        + " · ".join(f"{r[1]} {r[2]}" for r in RANGOS) + ".\n"
        "• **No hay mínimos ni strikes.** Pero reportar algo falso es muy grave: se quitan los PA y puede haber sanción.\n"
        "• Comandos: `!perfil` · `!valorespa`"
    )
    embeds.append(e6)

    # —— 7. Reportes y evidencia ——
    e7 = discord.Embed(
        title="7️⃣ Reportes y evidencia",
        color=discord.Color.teal(),
    )
    e7.description = (
        "Como en MineLatino: **sin evidencia no se actúa**.\n\n"
        "• Para reportar a un miembro del team: capturas / clips claros al staff.\n"
        "• **Falsificar evidencia** o hacer reportes falsos es grave (sanción fuerte / expulsión).\n"
        "• Problemas del **server** (hacks, estafas AH, etc.) → ticket en Discord de MineLatino.\n"
        "• Problemas **internos del clan** → staff del team ECR."
    )
    embeds.append(e7)

    # —— 8. Privacidad y seguridad ——
    e8 = discord.Embed(
        title="8️⃣ Privacidad y seguridad",
        color=discord.Color.dark_grey(),
    )
    e8.description = (
        "En la línea de las políticas de privacidad y seguridad de MineLatino:\n\n"
        "• No compartas contraseñas ni datos de cuenta (ni con “staff” falso).\n"
        "• Ningún staff del team ni de MineLatino te pedirá la contraseña.\n"
        "• No difundas datos personales de otros miembros.\n"
        "• Cuidá tus ítems de paga y el material del team; cada uno es responsable de lo prestado."
    )
    embeds.append(e8)

    # —— 9. Sanciones del team ——
    e9 = discord.Embed(
        title="9️⃣ Sanciones dentro del team",
        color=discord.Color.dark_orange(),
    )
    e9.description = (
        "El staff del team puede aplicar, según gravedad (criterio interno, "
        "sin sustituir sanciones de MineLatino):\n\n"
        "1. Advertencia / warn\n"
        "2. Mute temporal en Discord del team\n"
        "3. Quita de roles / funciones\n"
        "4. Pérdida de PA o de rango (evidencia o reportes falsos)\n"
        "5. Expulsión del clan\n\n"
        "• Reincidencia o casos graves (robo, acoso, hacks, evidencia falsa) → expulsión directa.\n"
        "• Una sanción de **MineLatino** puede motivar la misma medida en el team.\n"
        "• El staff se reserva el criterio final en casos dudosos (siempre con evidencia)."
    )
    embeds.append(e9)

    # —— 10. Cierre ——
    e10 = discord.Embed(
        title="✅ Resumen",
        color=discord.Color.dark_purple(),
    )
    e10.description = (
        "1. Cumplí las **reglas de MineLatino** siempre.\n"
        "2. Cumplí estas **reglas del team ECR**.\n"
        "3. Respetá, aportá y no abuses de la confianza del clan.\n"
        "4. Ante duda: preguntá al staff del team.\n\n"
        "🔗 Normas server: https://minelatino.com/normas-generales/\n"
        "🔗 Políticas: https://minelatino.com/politicas/\n"
        "🔗 Acoso: https://minelatino.com/politica-sobre-el-acoso/"
    )
    e10.set_footer(text=footer_hora_local())
    embeds.append(e10)

    return embeds


async def publicar_reglas_team(channel: discord.TextChannel | None = None) -> int:
    """Publica (o republica) todas las embeds de reglas. Devuelve cuántos mensajes envió."""
    ch = channel
    if ch is None:
        if not RULES_CHANNEL_ID:
            return 0
        ch = bot.get_channel(RULES_CHANNEL_ID)
    if ch is None:
        return 0

    embeds = construir_embeds_reglas_team()
    enviados = 0
    # Discord permite hasta 10 embeds por mensaje; mandamos de a 1 para legibilidad
    for emb in embeds:
        await ch.send(embed=emb)
        enviados += 1
        await asyncio.sleep(0.35)
    return enviados


@bot.command(name="publicarreglas")
@commands.has_permissions(administrator=True)
async def publicarreglas(ctx):
    """
    Publica las reglas del team ECR en el canal de reglas.
    Uso: !publicarreglas
    (Si RULES_CHANNEL_ID está en 0, publica en el canal donde escribís el comando.)
    """
    destino = None
    if RULES_CHANNEL_ID:
        destino = bot.get_channel(RULES_CHANNEL_ID)
        if destino is None:
            await ctx.reply(
                f"⚠️ No encuentro el canal `RULES_CHANNEL_ID={RULES_CHANNEL_ID}`. "
                "Publico aquí.",
                mention_author=False,
            )
            destino = ctx.channel
    else:
        destino = ctx.channel
        await ctx.reply(
            "ℹ️ `RULES_CHANNEL_ID` está en `0`. Publicando **en este canal**. "
            "Pon el ID de #reglas en el código y reinicia para fijarlo.",
            mention_author=False,
        )

    n = await publicar_reglas_team(destino)
    await ctx.reply(
        f"✅ Reglas del team publicadas: **{n}** mensajes en {destino.mention}.",
        mention_author=False,
    )


# ===============================
# RESPALDO + REPARACIÓN CONTABLE
# ===============================
BACKUP_DIR = os.path.join(DATA_DIR, "backups")
os.makedirs(BACKUP_DIR, exist_ok=True)
MAX_BACKUPS = 14


def crear_backup_db(motivo: str = "manual") -> str | None:
    """Copia en caliente de la DB SQLite."""
    try:
        ts = local_now().strftime("%Y%m%d_%H%M%S")
        dest = os.path.join(BACKUP_DIR, f"shulker_{ts}_{motivo}.db")
        bck = sqlite3.connect(dest)
        with bck:
            db.backup(bck)
        bck.close()
        files = sorted(
            [os.path.join(BACKUP_DIR, f) for f in os.listdir(BACKUP_DIR) if f.endswith(".db")],
            key=os.path.getmtime,
            reverse=True,
        )
        for old in files[MAX_BACKUPS:]:
            try:
                os.remove(old)
            except Exception:
                pass
        print(f"✅ Backup creado: {dest}")
        return dest
    except Exception as e:
        print(f"❌ Backup falló: {e}")
        return None


# ===============================
# ENCUESTA NUEVA ETAPA (DM a todos los miembros)
# ===============================
cursor.execute("""
CREATE TABLE IF NOT EXISTS encuesta_envios (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    status TEXT NOT NULL,
    sent_at TEXT NOT NULL
)
""")
cursor.execute("""
CREATE TABLE IF NOT EXISTS encuesta_respuestas (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    decision TEXT NOT NULL,
    respuestas TEXT,
    created_at TEXT NOT NULL
)
""")
db.commit()

ENCUESTA_CANAL_NOMBRE = "📥・respuestas-encuesta"
ENCUESTA_DECISIONES = {
    "sigo": ("✅ Se compromete", 0x2ECC71),
    "dudas": ("🤔 Tiene dudas", 0xF1C40F),
    "nosigo": ("❌ No sigue", 0xE74C3C),
    "invitado": ("🧳 Se queda como invitado", 0x3498DB),
}


def embed_encuesta(nombre: str) -> discord.Embed:
    e = discord.Embed(
        title="⚡ ENDCORE TEAM · Empieza una nueva etapa",
        color=0x9B59B6,
        description=(
            f"Hola **{nombre}**, vamos directo al punto:\n\n"
            "**ECR empieza de cero.** Se acabaron las metas forzadas, los mínimos y los strikes. "
            "Reiniciamos todo, menos lo que ya construimos juntos: **nuestras islas y nuestras reglas.**"
        ),
    )
    e.add_field(
        name="🎯 Tú eliges cómo aportar",
        value=(
            "Poner End · aportar End · farmear pases (minería o mobs) · decoración · "
            "expansión de la isla · orden de parcelas · organizar eventos del team.\n"
            "Haces lo que te gusta y en lo que eres bueno. **Nadie te lo impone.**"
        ),
        inline=False,
    )
    e.add_field(
        name="⭐ Todo aporte cuenta",
        value="Cada cosa que hagas por la isla se registra y te da **puntos**. Sin trampas y sin favoritos.",
        inline=False,
    )
    e.add_field(
        name="🏅 Los puntos te suben de rango",
        value=(
            "Más rango, más acceso: **color propio, canales privados, voz en las decisiones del team** "
            "y la confianza para **invitar a alguien al clan**."
        ),
        inline=False,
    )
    e.add_field(
        name="🤝 Por qué te escribimos a ti",
        value=(
            "No buscamos números, buscamos **un equipo firme**. Antes de arrancar queremos saber "
            "quién está de verdad. Son **2 minutos**.\n\n"
            "Tu respuesta llega **directo al dueño del clan**, nadie más la ve. "
            "Se lee, se toma en cuenta y **será aceptada sea cual sea**, también si decides no seguir."
        ),
        inline=False,
    )
    e.set_footer(text="ENDCORE TEAM · Elige una opción aquí abajo 👇")
    return e


def guardar_respuesta_encuesta(user: discord.abc.User, decision: str, respuestas: dict) -> bool:
    """Guarda (o reemplaza) la respuesta. Devuelve True si ya había respondido antes."""
    cursor.execute("SELECT 1 FROM encuesta_respuestas WHERE user_id = ?", (user.id,))
    ya = cursor.fetchone() is not None
    cursor.execute(
        "INSERT OR REPLACE INTO encuesta_respuestas (user_id, username, decision, respuestas, created_at) VALUES (?, ?, ?, ?, ?)",
        (user.id, str(user), decision, json.dumps(respuestas, ensure_ascii=False), local_now().isoformat()),
    )
    db.commit()
    return ya


def guild_encuesta() -> discord.Guild | None:
    gid = int(get_progress_value("encuesta_guild_id", "0") or 0)
    return bot.get_guild(gid) if gid else (bot.guilds[0] if bot.guilds else None)


async def obtener_canal_respuestas(guild: discord.Guild) -> discord.TextChannel:
    """Canal que solo ve el dueño (y el bot). Se crea una vez y se recuerda su ID."""
    cid = int(get_progress_value("encuesta_canal_id", "0") or 0)
    ch = guild.get_channel(cid) if cid else None
    if isinstance(ch, discord.TextChannel):
        return ch
    owner = guild.owner or await guild.fetch_member(guild.owner_id)
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        owner: discord.PermissionOverwrite(view_channel=True, read_message_history=True),
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, embed_links=True),
    }
    for rid in (ROLE_STAFF_ID, ROLE_ECR_ID, ROLE_INVITADO_ID):
        role = guild.get_role(rid)
        if role:
            overwrites[role] = discord.PermissionOverwrite(view_channel=False)
    cat = next((c for c in guild.categories if "staff" in c.name.lower()), None)
    ch = await guild.create_text_channel(
        ENCUESTA_CANAL_NOMBRE, category=cat, overwrites=overwrites,
        reason="Respuestas privadas de la encuesta (solo dueño)",
    )
    set_progress_value("encuesta_canal_id", str(ch.id))
    db.commit()
    return ch


async def enviar_respuesta_al_dueno(user: discord.abc.User, decision: str, respuestas: dict, actualizada: bool):
    guild = guild_encuesta()
    if not guild:
        print("⚠️ Encuesta: no encontré el servidor para publicar la respuesta")
        return
    label, color = ENCUESTA_DECISIONES[decision]
    e = discord.Embed(title=f"{label}{' · (actualizó su respuesta)' if actualizada else ''}", color=color)
    member = guild.get_member(user.id)
    roles = []
    if member:
        roles = [r.name for r in member.roles if r.id in (ROLE_STAFF_ID, ROLE_ECR_ID, ROLE_INVITADO_ID)]
    e.set_author(name=str(user), icon_url=user.display_avatar.url)
    e.description = f"{user.mention} · `{user.id}`" + (f"\nRoles: {', '.join(roles)}" if roles else "")
    for pregunta, resp in respuestas.items():
        e.add_field(name=pregunta, value=(resp or "—")[:1024], inline=False)
    e.set_footer(text=f"Encuesta nueva etapa · {local_now().strftime('%d/%m/%Y %H:%M')}")
    try:
        ch = await obtener_canal_respuestas(guild)
        await ch.send(embed=e)
    except Exception as ex:
        print(f"❌ Encuesta: no pude publicar la respuesta de {user}: {ex}")


async def _cerrar_encuesta(interaction: discord.Interaction, decision: str, respuestas: dict, gracias: str):
    actualizada = guardar_respuesta_encuesta(interaction.user, decision, respuestas)
    await interaction.response.send_message(gracias)
    await enviar_respuesta_al_dueno(interaction.user, decision, respuestas, actualizada)


class EncuestaSigoModal(discord.ui.Modal, title="Me comprometo con ECR"):
    labor = discord.ui.TextInput(
        label="¿Qué labor quieres asumir? (máx. 2)",
        placeholder="Ej: poner End y decoración",
        max_length=200,
    )
    tiempo = discord.ui.TextInput(
        label="¿Cuánto tiempo REAL puedes dar por semana?",
        placeholder="Ej: 5 horas, sobre todo fines de semana",
        max_length=100,
    )
    motivacion = discord.ui.TextInput(
        label="¿Qué te haría dar lo mejor de ti en el team?",
        style=discord.TextStyle.paragraph,
        max_length=500,
    )
    mejora = discord.ui.TextInput(
        label="¿Qué cambiarías o mejorarías del clan?",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=500,
    )
    nick = discord.ui.TextInput(label="Tu nick en Minecraft", max_length=32)

    async def on_submit(self, interaction: discord.Interaction):
        await _cerrar_encuesta(interaction, "sigo", {
            "🎯 Labor": self.labor.value,
            "⏱️ Tiempo por semana": self.tiempo.value,
            "🔥 Qué lo motiva": self.motivacion.value,
            "🛠️ Qué mejoraría": self.mejora.value,
            "🎮 Nick": self.nick.value,
        }, (
            "✅ **Respuesta recibida y aceptada.**\n"
            "Gracias por dar el paso. Ya estás en la lista de quienes arrancan esta nueva etapa: "
            "muy pronto vas a poder elegir tu labor en el Discord. Nos vemos en la isla. ⚡"
        ))


class EncuestaDudasModal(discord.ui.Modal, title="Tengo dudas"):
    dudas = discord.ui.TextInput(
        label="¿Qué dudas tienes o qué te frena?",
        style=discord.TextStyle.paragraph,
        max_length=800,
    )
    condicion = discord.ui.TextInput(
        label="¿Qué tendría que pasar para que te sumes?",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=500,
    )

    async def on_submit(self, interaction: discord.Interaction):
        await _cerrar_encuesta(interaction, "dudas", {
            "❓ Dudas": self.dudas.value,
            "🔑 Qué necesita para sumarse": self.condicion.value,
        }, (
            "✅ **Respuesta recibida y aceptada.**\n"
            "Las dudas son bienvenidas: el dueño del clan las va a leer personalmente. "
            "Si quieres, puedes volver a este mensaje y elegir otra opción cuando lo tengas claro."
        ))


class EncuestaNoSigoModal(discord.ui.Modal, title="No voy a seguir"):
    motivo = discord.ui.TextInput(
        label="¿Algo que quieras decirnos? (opcional)",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=800,
    )

    async def on_submit(self, interaction: discord.Interaction):
        await _cerrar_encuesta(interaction, "nosigo", {
            "💬 Motivo": self.motivo.value,
        }, (
            "✅ **Respuesta recibida y aceptada.**\n"
            "Gracias por ser sincero y por el tiempo que le diste a ECR. "
            "Las puertas quedan abiertas si algún día quieres volver."
        ))


async def pasar_a_invitado(user: discord.abc.User) -> tuple[list[str], list[str], str | None]:
    """Quita todos los roles que el bot puede quitar y deja solo Invitado.
    Devuelve (quitados, no_quitados, error)."""
    guild = guild_encuesta()
    if not guild:
        return [], [], "no encontré el servidor"
    invitado = guild.get_role(ROLE_INVITADO_ID)
    if not invitado:
        return [], [], "no existe el rol Invitado"
    try:
        member = guild.get_member(user.id) or await guild.fetch_member(user.id)
    except discord.NotFound:
        return [], [], "ya no está en el servidor"
    tope = guild.me.top_role
    candidatos = [r for r in member.roles if r != guild.default_role and r.id != ROLE_INVITADO_ID]
    quitar = [r for r in candidatos if not r.managed and r < tope]
    no_quitar = [r.name for r in candidatos if r not in quitar]  # roles de boost/bots o por encima del bot
    try:
        if quitar:
            await member.remove_roles(*quitar, reason="Encuesta: eligió quedarse como invitado")
        if invitado not in member.roles:
            await member.add_roles(invitado, reason="Encuesta: eligió quedarse como invitado")
    except discord.HTTPException as ex:
        return [], no_quitar, f"Discord rechazó el cambio de roles: {ex}"
    return [r.name for r in quitar], no_quitar, None


class EncuestaInvitadoModal(discord.ui.Modal, title="Quedarme como invitado"):
    motivo = discord.ui.TextInput(
        label="¿Por qué prefieres quedarte como invitado?",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=800,
        placeholder="Opcional",
    )

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        quitados, no_quitados, error = await pasar_a_invitado(interaction.user)
        respuestas = {
            "💬 Motivo": self.motivo.value,
            "🧹 Roles quitados": ", ".join(quitados) or "ninguno",
        }
        if no_quitados:
            respuestas["⚠️ Roles que el bot no pudo quitar"] = ", ".join(no_quitados)
        if error:
            respuestas["❌ Error"] = error
        actualizada = guardar_respuesta_encuesta(interaction.user, "invitado", respuestas)
        if error:
            texto = (
                "✅ **Respuesta recibida y aceptada.**\n"
                "No pude cambiar tus roles automáticamente, pero el dueño del clan ya fue avisado y lo hará a mano."
            )
        else:
            texto = (
                "✅ **Respuesta recibida y aceptada.**\n"
                "Desde ahora quedas como **Invitado** en ENDCORE TEAM. Sigues siendo bienvenido en la sección de invitados, "
                "y si algún día quieres volver al team, solo habla con el staff."
            )
        await interaction.followup.send(texto)
        await enviar_respuesta_al_dueno(interaction.user, "invitado", respuestas, actualizada)


class EncuestaInvitadoConfirmarView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)

    @discord.ui.button(label="Sí, quedarme como invitado", style=discord.ButtonStyle.primary, emoji="🧳")
    async def confirmar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(EncuestaInvitadoModal())

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.stop()
        await interaction.response.edit_message(content="Listo, no se cambió nada. Puedes elegir otra opción arriba.", view=None)


class EncuestaDecisionView(discord.ui.View):
    """Botones persistentes del DM (siguen funcionando tras reiniciar el bot)."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Me comprometo", style=discord.ButtonStyle.success, emoji="✅", custom_id="encuesta_sigo_v1")
    async def sigo(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(EncuestaSigoModal())

    @discord.ui.button(label="Tengo dudas", style=discord.ButtonStyle.secondary, emoji="🤔", custom_id="encuesta_dudas_v1")
    async def dudas(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(EncuestaDudasModal())

    @discord.ui.button(label="No voy a seguir", style=discord.ButtonStyle.danger, emoji="❌", custom_id="encuesta_nosigo_v1")
    async def nosigo(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(EncuestaNoSigoModal())

    @discord.ui.button(label="Quedarme como invitado", style=discord.ButtonStyle.primary, emoji="🧳", custom_id="encuesta_invitado_v1")
    async def invitado(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "⚠️ **Antes de confirmar:** se te quitarán **todos tus roles** del team y quedarás solo con el rol **Invitado** "
            "(solo verás la sección de invitados). ¿Seguro?",
            view=EncuestaInvitadoConfirmarView(),
        )


def destinatarios_encuesta(guild: discord.Guild) -> list[discord.Member]:
    """Todos los miembros humanos que aún no la recibieron (los fallidos se reintentan)."""
    cursor.execute("SELECT user_id FROM encuesta_envios WHERE status = 'sent'")
    ya = {int(r["user_id"]) for r in cursor.fetchall()}
    return [m for m in guild.members if not m.bot and m.id not in ya]


async def _enviar_encuesta_masiva(aviso: discord.Message, miembros: list[discord.Member]):
    ok = fallo = 0
    for i, m in enumerate(miembros, 1):
        try:
            await m.send(embed=embed_encuesta(m.display_name), view=EncuestaDecisionView())
            status = "sent"
            ok += 1
        except (discord.Forbidden, discord.HTTPException):
            status = "failed"  # DMs cerrados
            fallo += 1
        cursor.execute(
            "INSERT OR REPLACE INTO encuesta_envios (user_id, username, status, sent_at) VALUES (?, ?, ?, ?)",
            (m.id, str(m), status, local_now().isoformat()),
        )
        db.commit()
        if i % 10 == 0:
            try:
                await aviso.edit(content=f"📨 Enviando… {i}/{len(miembros)} (✅ {ok} · ❌ {fallo})")
            except discord.HTTPException:
                pass
        await asyncio.sleep(1.5)  # ritmo suave para que Discord no lo tome como spam
    await aviso.edit(content=(
        f"✅ **Encuesta enviada.** Recibieron: **{ok}** · DMs cerrados: **{fallo}**\n"
        f"Usa `!encuestaclan estado` para ver quién respondió."
    ))


class EncuestaConfirmarView(discord.ui.View):
    def __init__(self, autor_id: int, miembros: list[discord.Member]):
        super().__init__(timeout=120)
        self.autor_id = autor_id
        self.miembros = miembros

    @discord.ui.button(label="Enviar ahora", style=discord.ButtonStyle.success, emoji="📨")
    async def enviar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("Solo quien lanzó el comando puede confirmar.", ephemeral=True)
            return
        self.stop()
        await interaction.response.edit_message(content=f"📨 Enviando a {len(self.miembros)} miembros…", view=None)
        aviso = await interaction.original_response()
        asyncio.create_task(_enviar_encuesta_masiva(aviso, self.miembros))

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("Solo quien lanzó el comando puede cancelar.", ephemeral=True)
            return
        self.stop()
        await interaction.response.edit_message(content="Cancelado. No se envió nada.", view=None)


@bot.command(name="encuestaclan")
@commands.has_permissions(administrator=True)
async def encuestaclan(ctx, modo: str = "prueba"):
    """
    !encuestaclan          → te la manda SOLO a ti para probarla
    !encuestaclan enviar   → confirmación y envío a todos
    !encuestaclan estado   → quién la recibió y quién respondió
    """
    guild = ctx.guild
    set_progress_value("encuesta_guild_id", str(guild.id))
    db.commit()
    await obtener_canal_respuestas(guild)
    modo = modo.lower()

    if modo == "prueba":
        try:
            await ctx.author.send(embed=embed_encuesta(ctx.author.display_name), view=EncuestaDecisionView())
            await ctx.reply("📬 Te la mandé por privado. Respóndela para ver cómo llega al canal de respuestas.", mention_author=False)
        except discord.Forbidden:
            await ctx.reply("❌ Tienes los DMs cerrados para este servidor.", mention_author=False)
        return

    if modo == "enviar":
        if not guild.chunked:
            await guild.chunk()
        miembros = destinatarios_encuesta(guild)
        if not miembros:
            await ctx.reply("ℹ️ Todos los miembros ya la recibieron.", mention_author=False)
            return
        await ctx.reply(
            f"📨 Se enviará por privado a **{len(miembros)}** miembros (sin bots). "
            f"Tardará unos {len(miembros) * 2 // 60 + 1} min. ¿Confirmas?",
            view=EncuestaConfirmarView(ctx.author.id, miembros),
            mention_author=False,
        )
        return

    if modo == "estado":
        cursor.execute("SELECT status, COUNT(*) AS n FROM encuesta_envios GROUP BY status")
        envios = {r["status"]: r["n"] for r in cursor.fetchall()}
        cursor.execute("SELECT decision, COUNT(*) AS n FROM encuesta_respuestas GROUP BY decision")
        resp = {r["decision"]: r["n"] for r in cursor.fetchall()}
        cursor.execute("""
            SELECT e.username FROM encuesta_envios e
            LEFT JOIN encuesta_respuestas r ON r.user_id = e.user_id
            WHERE e.status = 'sent' AND r.user_id IS NULL
        """)
        sin = [r["username"] for r in cursor.fetchall()]
        cursor.execute("SELECT username FROM encuesta_envios WHERE status = 'failed'")
        cerrados = [r["username"] for r in cursor.fetchall()]
        txt = (
            f"📊 **Encuesta nueva etapa**\n"
            f"Enviadas: **{envios.get('sent', 0)}** · DMs cerrados: **{envios.get('failed', 0)}**\n"
            f"✅ Se comprometen: **{resp.get('sigo', 0)}** · 🤔 Dudas: **{resp.get('dudas', 0)}** · ❌ No siguen: **{resp.get('nosigo', 0)}** · 🧳 Invitados: **{resp.get('invitado', 0)}**\n"
            f"⏳ Sin responder ({len(sin)}): {', '.join(sin[:40]) or '—'}\n"
            f"🔒 DMs cerrados ({len(cerrados)}): {', '.join(cerrados[:40]) or '—'}"
        )
        await ctx.reply(txt[:1990], mention_author=False)
        return

    await ctx.reply("Uso: `!encuestaclan` (prueba) · `!encuestaclan enviar` · `!encuestaclan estado`", mention_author=False)


# ===============================
# LIMPIEZA DE MENSAJES REPETIDOS DEL BOT
# ===============================
def _firma_mensaje(msg: discord.Message) -> str:
    if msg.embeds:
        e = msg.embeds[0]
        campos = "|".join(f"{f.name}:{f.value}" for f in e.fields)
        return f"E|{e.title}|{e.description}|{campos}"
    return f"T|{msg.content}"


async def analizar_repetidos(guild: discord.Guild, limite: int = 300) -> dict[discord.TextChannel, list[discord.Message]]:
    """Solo mensajes DEL BOT. Conserva los paneles registrados y las revisiones de staff;
    marca para borrar paneles viejos sin registrar y copias exactas (deja la más nueva)."""
    cursor.execute("SELECT message_id FROM mensajes_fijos")
    proteger = {int(r["message_id"]) for r in cursor.fetchall() if r["message_id"]}
    cursor.execute("SELECT review_message_id FROM end_requests WHERE review_message_id IS NOT NULL")
    proteger |= {int(r["review_message_id"]) for r in cursor.fetchall()}
    canal_encuesta = int(get_progress_value("encuesta_canal_id", "0") or 0)

    resultado = {}
    for ch in guild.text_channels:
        if ch.id == canal_encuesta or (ch.category and "ticket" in ch.category.name.lower()):
            continue
        perms = ch.permissions_for(guild.me)
        if not (perms.view_channel and perms.read_message_history and perms.manage_messages):
            continue
        vistos, borrar = set(), []
        try:
            async for msg in ch.history(limit=limite):  # de más nuevo a más viejo
                if msg.author.id != bot.user.id or msg.id in proteger or msg.pinned:
                    continue
                if msg.components or msg.content == "Cargando...":
                    borrar.append(msg)  # panel viejo que el bot ya no usa
                    continue
                if msg.attachments:
                    continue  # el texto puede repetirse, la captura no (evidencias de End)
                firma = _firma_mensaje(msg)
                if firma in vistos:
                    borrar.append(msg)  # copia exacta de uno más nuevo
                else:
                    vistos.add(firma)
        except discord.HTTPException as ex:
            print(f"⚠️ Limpieza: no pude leer {ch.name}: {ex}")
            continue
        if borrar:
            resultado[ch] = borrar
    return resultado


class LimpiezaConfirmarView(discord.ui.View):
    def __init__(self, autor_id: int, plan: dict):
        super().__init__(timeout=180)
        self.autor_id = autor_id
        self.plan = plan

    @discord.ui.button(label="Borrar repetidos", style=discord.ButtonStyle.danger, emoji="🧹")
    async def borrar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("Solo quien lanzó el comando puede confirmar.", ephemeral=True)
            return
        self.stop()
        await interaction.response.edit_message(content="🧹 Limpiando…", view=None)
        ok = fallo = 0
        for msgs in self.plan.values():
            for msg in msgs:
                try:
                    await msg.delete()
                    ok += 1
                except discord.HTTPException:
                    fallo += 1
                await asyncio.sleep(0.5)
        await interaction.edit_original_response(content=f"✅ Limpieza terminada. Borrados: **{ok}**" + (f" · no se pudieron borrar: {fallo}" if fallo else ""))

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.autor_id:
            await interaction.response.send_message("Solo quien lanzó el comando puede cancelar.", ephemeral=True)
            return
        self.stop()
        await interaction.response.edit_message(content="Cancelado. No se borró nada.", view=None)


@bot.command(name="limpiarservidor")
@commands.has_permissions(administrator=True)
async def limpiarservidor(ctx):
    """Busca mensajes repetidos del bot en todo el servidor y pide confirmación antes de borrar."""
    aviso = await ctx.reply("🔎 Revisando todos los canales…", mention_author=False)
    plan = await analizar_repetidos(ctx.guild)
    total = sum(len(v) for v in plan.values())
    if not total:
        await aviso.edit(content="✨ No hay mensajes repetidos del bot. Todo limpio.")
        return
    lineas = [f"• {ch.mention}: **{len(msgs)}**" for ch, msgs in sorted(plan.items(), key=lambda x: x[0].position)]
    texto = (
        f"🧹 Encontré **{total}** mensajes del bot repetidos o viejos:\n" + "\n".join(lineas)
        + "\n\nSolo toco mensajes del bot: los paneles actuales, las revisiones de staff, los fijados, "
        "los tickets y las respuestas de la encuesta se conservan. ¿Borro?"
    )
    await aviso.edit(content=texto[:1990], view=LimpiezaConfirmarView(ctx.author.id, plan))


def _quien_ve(channel, grupos) -> list[str]:
    return [label for label, role in grupos if role and channel.permissions_for(role).view_channel]


@bot.command(name="auditarpermisos")
@commands.has_permissions(administrator=True)
async def auditarpermisos(ctx):
    """Solo lectura: muestra quién puede VER cada canal. No cambia nada."""
    g = ctx.guild
    grupos = [
        ("Todos", g.default_role),
        ("Invitados", g.get_role(ROLE_INVITADO_ID)),
        ("ECR", g.get_role(ROLE_ECR_ID)),
        ("Staff", g.get_role(ROLE_STAFF_ID)),
    ]
    faltan = [label for label, role in grupos if role is None]
    lineas, alertas = [], 0
    for cat, canales in g.by_category():
        cat_nombre = cat.name if cat else "(sin categoría)"
        lineas.append(f"\n**{cat_nombre}**")
        es_staff = "staff" in cat_nombre.lower()
        es_invitados = "invitad" in cat_nombre.lower()
        for ch in canales:
            ven = _quien_ve(ch, grupos)
            avisos = []
            if es_staff and any(x in ven for x in ("Todos", "Invitados", "ECR")):
                avisos.append("⚠️ canal de staff visible fuera del staff")
            if not es_invitados and ("Todos" in ven or "Invitados" in ven):
                avisos.append("⚠️ visible para invitados")
            if cat and not ch.permissions_synced:
                avisos.append("🔧 no sincronizado con la categoría")
            alertas += sum(a.startswith("⚠️") for a in avisos)
            lineas.append(f"`{ch.name}` → {' · '.join(ven) or 'solo admins'}" + (f"  {' · '.join(avisos)}" if avisos else ""))
    cabecera = f"🔍 **Auditoría de permisos** (solo lectura) · alertas: **{alertas}**"
    if faltan:
        cabecera += f"\n⚠️ Roles no encontrados: {', '.join(faltan)}"
    bloque = cabecera
    for linea in lineas:
        if len(bloque) + len(linea) + 1 > 1900:
            await ctx.send(bloque)
            bloque = ""
        bloque += "\n" + linea
    if bloque:
        await ctx.send(bloque)


@bot.command(name="backup")
@commands.has_permissions(administrator=True)
async def backup_cmd(ctx):
    """Crea un respaldo inmediato de la base de datos."""
    path = await asyncio.to_thread(crear_backup_db, "manual")
    if not path:
        await ctx.reply("❌ No se pudo crear el backup. Revisa logs.", mention_author=False)
        return
    size = os.path.getsize(path)
    await ctx.reply(
        f"✅ Backup creado.\n`{os.path.basename(path)}` ({size:,} bytes)\n"
        f"Carpeta: `{BACKUP_DIR}`",
        mention_author=False,
    )


@bot.command(name="repararendaportada")
@commands.has_permissions(administrator=True)
async def repararendaportada(ctx):
    """Reconstruye end_aportado desde solicitudes APROBADAS (completa faltantes)."""
    cursor.execute("""
        SELECT user_id, username, fecha, SUM(cantidad) AS s
        FROM end_requests
        WHERE status = 'approved'
        GROUP BY user_id, fecha
    """)
    rows = cursor.fetchall()
    if not rows:
        await ctx.reply("ℹ️ No hay solicitudes aprobadas.", mention_author=False)
        return

    corregidos = 0
    total_added = 0
    for r in rows:
        uid = int(r["user_id"])
        fecha = r["fecha"]
        debe = int(r["s"] or 0)
        cursor.execute(
            "SELECT COALESCE(total, 0) AS t FROM end_aportado WHERE user_id = ? AND fecha = ?",
            (uid, fecha),
        )
        row = cursor.fetchone()
        tiene = int(row["t"] or 0) if row else 0
        if debe > tiene:
            faltan = debe - tiene
            cursor.execute("""
                INSERT INTO end_aportado (user_id, username, fecha, total)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, fecha)
                DO UPDATE SET
                    total = excluded.total,
                    username = excluded.username
            """, (uid, r["username"], fecha, debe))
            log_contabilidad(
                "repair_end_aportada",
                faltan,
                user_id=uid,
                username=r["username"],
                ref=f"fecha={fecha}",
                nota=f"tenia={tiene} debe={debe}",
                actor_id=ctx.author.id,
            )
            corregidos += 1
            total_added += faltan
    db.commit()
    await actualizar_rankings_end()
    await ctx.reply(
        f"✅ Reparación End aportada terminada.\n"
        f"Días/usuario corregidos: `{corregidos}`\n"
        f"Shulkers agregadas al ranking: `{total_added}`",
        mention_author=False,
    )


@bot.command(name="auditarcontabilidad")
@commands.has_permissions(administrator=True)
async def auditarcontabilidad(ctx):
    """Compara solicitudes aprobadas vs end_aportado y muestra stock."""
    cursor.execute(
        "SELECT COALESCE(SUM(cantidad),0) AS s FROM end_requests WHERE status='approved'"
    )
    aprob = int(cursor.fetchone()["s"] or 0)
    cursor.execute("SELECT COALESCE(SUM(total),0) AS s FROM end_aportado")
    aport = int(cursor.fetchone()["s"] or 0)
    cursor.execute("SELECT COALESCE(SUM(total),0) AS s FROM shulker")
    pr = int(cursor.fetchone()["s"] or 0)
    cursor.execute("SELECT COALESCE(SUM(total),0) AS s FROM shulker_secundaria")
    sec = int(cursor.fetchone()["s"] or 0)
    sp = get_stock_shulkers("principal")
    ss = get_stock_shulkers("secundaria")
    diff = aprob - aport
    embed = discord.Embed(
        title="🔎 Auditoría contable",
        color=discord.Color.orange() if diff != 0 else discord.Color.green(),
        timestamp=utc_now(),
    )
    embed.add_field(
        name="End aportada",
        value=(
            f"Solicitudes aprobadas: `{aprob}`\n"
            f"En ranking end_aportado: `{aport}`\n"
            f"Diferencia: `{diff}` "
            f"{'⚠️ usa !repararendaportada' if diff > 0 else '✅'}"
        ),
        inline=False,
    )
    embed.add_field(
        name="End colocada (tops)",
        value=f"Principal: `{pr}`\nSecundaria: `{sec}`",
        inline=False,
    )
    embed.add_field(
        name="Stock almacén",
        value=f"Principal: `{sp}`\nSecundaria: `{ss}`",
        inline=False,
    )
    embed.set_footer(text="Stock: !stocksumar / !stockset con evidencia del juego")
    await ctx.reply(embed=embed, mention_author=False)


@bot.command(name="ledger")
@commands.has_permissions(administrator=True)
async def ledger_cmd(ctx, limite: int = 15):
    """Últimos movimientos del libro contable."""
    limite = max(1, min(30, limite))
    cursor.execute("""
        SELECT tipo, user_id, username, destino, cantidad, stock_antes, stock_despues, ref, created_at
        FROM contabilidad_ledger
        ORDER BY id DESC
        LIMIT ?
    """, (limite,))
    rows = cursor.fetchall()
    if not rows:
        await ctx.reply("ℹ️ Ledger vacío (aún no hay movimientos nuevos).", mention_author=False)
        return
    lines = []
    for r in rows:
        lines.append(
            f"`{r['created_at']}` **{r['tipo']}** `{r['cantidad']}` "
            f"{r['destino'] or '-'} · {r['username'] or r['user_id'] or '-'} "
            f"stock {r['stock_antes']}→{r['stock_despues']} · {r['ref'] or ''}"
        )
    await ctx.reply("\n".join(lines)[:1900], mention_author=False)


# ===============================
# READY
# ===============================
@bot.event
async def on_ready():
    refresh_emoji_cache()
    print(f"✅ Bot conectado como {bot.user}")
    print(f"📂 DB: {DB_PATH}")
    print(f"📌 Start date: {BOT_START_DATE}")
    print(f"🕒 Hora Chile: {local_datetime_str()}")
    print(f"✅ LEVELS_PER_SHULKER: {LEVELS_PER_SHULKER} | LEVELS_PER_PV: {LEVELS_PER_PV}")

    cargar_config_evento()
    print(
        f"🎉 Evento: [{EVENTO_STATUS}] {EVENTO_NOMBRE} | "
        f"meta {EVENTO_GOAL_PVS} PVs ({EVENTO_GOAL_SHULKERS} shulkers) desde {EVENTO_START_DATE}"
    )
    print("✅ BOT VERSION CON EVENTOS + 2 ISLAS CARGADA")

    cleanup_expired_cooldowns()
    asegurar_base_progreso_si_falta()

    if not ranking_automatico.is_running():
        ranking_automatico.start()

    await publicar_boton_shulker()
    await publicar_boton_end_aportada()
    await actualizar_ranking_puntos()
    await actualizar_panel_reportes()
    await publicar_panel_estadisticas()
    await actualizar_todos_los_ranking()
    await actualizar_panel_progreso()
    await actualizar_rankings_end()
    await actualizar_rankings_secundaria()
    await actualizar_estado_evento()
    await sincronizar_mensajes_revision()
    await actualizar_panel_stock()
    await quitar_paneles_stock_viejos()
    await actualizar_panel_cumpleanos()
    await anunciar_cumpleanos_del_dia()
    await actualizar_panel_labores()
    await actualizar_panel_tag()

# ===============================
# ERROR GLOBAL
# ===============================
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.reply("❌ No tienes permisos para usar este comando.", mention_author=False)
        return

    if isinstance(error, commands.MissingRequiredArgument):
        await ctx.reply("❌ Faltan argumentos para ese comando.", mention_author=False)
        return

    if isinstance(error, commands.BadArgument):
        await ctx.reply("❌ Argumento inválido.", mention_author=False)
        return

    print(f"❌ Error de comando: {error}")
    try:
        await ctx.reply(f"❌ Ocurrió un error al ejecutar el comando: `{error}`", mention_author=False)
    except Exception:
        pass

# ===============================
# RUN
# ===============================
if not TOKEN:
    raise ValueError("Falta la variable de entorno DISCORD_TOKEN")

bot.run(TOKEN)
