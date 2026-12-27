"""Pruebas del panel de stock, los antecedentes y los anuncios, sin red ni datos reales.

Ejecutar (necesita discord.py instalado): python -m unittest test_canales
"""
import asyncio
import unittest
from datetime import date
from unittest import mock
from unittest.mock import AsyncMock, MagicMock

import discord

from test_registros import Base, b, interaccion, persona, uno

ERROR_RED = discord.HTTPException(MagicMock(status=500), "x")
NO_EXISTE = discord.NotFound(MagicMock(status=404), "x")
SANCION = {"tipo": "Ban", "motivo": "Uso de *hacks*", "servidor": "kitpvp", "fecha": 1798347981, "activa": True}


def canal_falso(cid, nombre="canal"):
    c = MagicMock(spec=discord.TextChannel)
    c.id, c.name, c.mention, c.overwrites = cid, nombre, f"<#{cid}>", {}
    c.overwrites_for = lambda q: discord.PermissionOverwrite()
    c.permissions_for.return_value = discord.Permissions.all()
    c.enviados = []

    async def enviar(*a, **k):
        await asyncio.sleep(0)
        m = MagicMock(id=cid % 1000 * 100 + len(c.enviados), edit=AsyncMock(), pin=AsyncMock(), pinned=False)
        c.enviados.append(m)
        return m

    c.send.side_effect = enviar
    c.fetch_message.side_effect = lambda mid: next(m for m in c.enviados if m.id == mid)
    return c


class Canales(Base):
    def setUp(self):
        super().setUp()
        for t in ("mensajes_fijos", "nicks", "anuncios"):
            b.cursor.execute(f"DELETE FROM {t}")
        b.cursor.execute("DELETE FROM island_progress WHERE key IN ('canal_antecedentes', 'canal_anuncios')")
        b.db.commit()
        self.usuario_bot = MagicMock(id=7)
        self.parche(mock.patch.object(type(b.bot), "user", self.usuario_bot))

    def contexto(self, canal):
        ctx = MagicMock(channel=canal, author=persona(1, staff=True), reply=AsyncMock())
        ctx.message.delete = AsyncMock()
        ctx.guild.get_channel = self.canales.get
        return ctx


class PanelesUnicos(Canales):
    async def test_dos_actualizaciones_a_la_vez_crean_un_solo_panel(self):
        c = canal_falso(5)
        x, y = await asyncio.gather(b.obtener_mensaje_fijo(c, "p"), b.obtener_mensaje_fijo(c, "p"))
        self.assertEqual((len(c.enviados), x.id), (1, y.id))

    async def test_un_fallo_de_red_no_publica_otro_panel(self):
        c = canal_falso(5)
        await b.obtener_mensaje_fijo(c, "p")
        c.fetch_message.side_effect = ERROR_RED
        with self.assertRaises(discord.HTTPException):
            await b.obtener_mensaje_fijo(c, "p")
        self.assertEqual(len(c.enviados), 1)

    async def test_si_lo_borraron_publica_otro(self):
        c = canal_falso(5)
        await b.obtener_mensaje_fijo(c, "p")
        c.fetch_message.side_effect = NO_EXISTE
        await b.obtener_mensaje_fijo(c, "p")
        self.assertEqual(len(c.enviados), 2)

    async def test_un_fallo_de_red_no_frena_el_arranque(self):
        for cid, tipo, publicar in (
            (b.FORM_CHANNEL_ID, "form_boton", b.publicar_boton_shulker),
            (b.END_APORTE_FORM_CHANNEL_ID, "form_boton_end_aportada", b.publicar_boton_end_aportada),
        ):
            c = self.canales[cid] = canal_falso(cid)
            await b.obtener_mensaje_fijo(c, tipo)
            c.fetch_message.side_effect = ERROR_RED
            await publicar()


class Stock(Canales):
    def test_panel_ordenado(self):
        b.set_stock_shulkers("principal", 1085)
        b.set_stock_shulkers("secundaria", 27)
        e = b.construir_embed_stock()
        self.assertEqual(e.color.value, 0x9B59B6)
        self.assertIn("1,085", e.fields[0].value)
        self.assertIn("40", e.fields[0].value)
        self.assertIn("1,112", e.fields[2].value)
        self.assertEqual([f.inline for f in e.fields[:3]], [True, True, False])

    async def test_deja_solo_el_panel_nuevo(self):
        def m(mid, titulo=None, autor=self.usuario_bot, texto=""):
            return MagicMock(id=mid, author=autor, content=texto, delete=AsyncMock(), embeds=[discord.Embed(title=titulo)] if titulo else [])

        viejos = [m(1, "📦 STOCK DE END — ALMACÉN"), m(2, "📦 Stock de End — Almacén"), m(3, texto="Cargando...")]
        quedan = [m(9, "📦 Stock de End"), m(4, "Otra cosa"), m(5, "stock", autor=persona()), m(6, texto="hola")]
        b.cursor.execute("INSERT INTO mensajes_fijos VALUES ('panel_stock_end', 9)")

        async def historial(limit):
            for x in viejos + quedan:
                yield x

        c = self.canales[b.STOCK_CHANNEL_ID] = canal_falso(b.STOCK_CHANNEL_ID)
        c.history = historial
        await b.quitar_paneles_stock_viejos()
        self.assertEqual([x.delete.await_count for x in viejos + quedan], [1, 1, 1, 0, 0, 0, 0])


class NivelesDeIslas(Canales):
    """Con los números de la captura del panel del 27/12/2026."""

    def setUp(self):
        super().setUp()
        self.parche(mock.patch.object(b, "today_local", return_value=date(2026, 12, 27)))
        self.parche(mock.patch.object(b, "local_date_str", return_value="2026-12-27"))
        self.registrar("shulker", "2026-12-27", 47)
        self.calibrar("", 178543849, 47)
        self.calibrar("_secundaria", 0, 0)

    def registrar(self, tabla, fecha, total):
        b.cursor.execute(f"INSERT INTO {tabla} VALUES (1, 'P1', ?, ?)", (fecha, total))

    def calibrar(self, sufijo, nivel, shulkers):
        for clave, valor in (("level", nivel), ("shulkers", shulkers), ("date", "2026-12-27")):
            b.set_progress_value(f"base_{clave}{sufijo}", str(valor))

    def texto(self, destino):
        e = b.construir_embed_isla(destino)
        return "\n".join([e.title, e.description, *(f"{f.name}\n{f.value}" for f in e.fields)])

    def test_mismos_numeros_que_el_panel_anterior(self):
        t = self.texto("principal")
        for esperado in ("178,543,849", "**47** de 120", "39%", "71.4%", "**170** PVs + **5**"):
            self.assertIn(esperado, t)

    def test_lo_ganado_hoy_y_el_proximo_hito(self):
        t = self.texto("principal")
        self.assertIn("+730,944", t)  # 47 × 15 552
        self.assertIn("180M", t)
        self.assertIn("**94** shulkers", t)

    def test_calcula_cuando_llegan_al_ritmo_de_los_ultimos_siete_dias(self):
        self.assertNotIn("ritmo", self.texto("principal"))  # sin días anteriores no se inventa una fecha
        self.registrar("shulker", "2026-12-26", 300)
        self.registrar("shulker", "2026-12-20", 120)
        self.registrar("shulker", "2026-12-19", 5000)  # hace 8 días: no cuenta
        self.calibrar("", 178543849, 5467)
        t = self.texto("principal")
        self.assertIn("**60** al día", t)
        self.assertIn("**77** días", t)  # 4595 ÷ 60

    def test_sin_calibrar_lo_dice_en_vez_de_mostrar_un_cero_por_ciento(self):
        t = self.texto("secundaria")
        self.assertIn("calibrar", t)
        self.assertNotIn("250M", t)
        self.assertIn("**0** de 120", t)

    def test_metas_cumplidas(self):
        self.registrar("shulker", "2026-12-26", 100)
        self.calibrar("", 250000001, 147)
        b.cursor.execute("UPDATE shulker SET total = 130 WHERE fecha = '2026-12-27'")
        t = self.texto("principal")
        self.assertIn("✅", t)
        self.assertIn("alcanzada", t)
        self.assertNotIn("ritmo", t)

    def test_sin_fecha_de_calibracion_no_falla(self):
        b.set_progress_value("base_date", "")
        self.assertIn("ENDCORE TEAM", b.construir_embed_isla("principal").footer.text)

    async def test_un_solo_mensaje_y_quita_los_dos_viejos(self):
        c = self.canales[b.PROGRESS_CHANNEL_ID] = canal_falso(b.PROGRESS_CHANNEL_ID)
        viejos = {}
        for tipo in ("panel_progreso_principal", "panel_progreso_secundaria"):
            viejos[tipo] = await b.obtener_mensaje_fijo(c, tipo)
            viejos[tipo].delete = AsyncMock()
        await b.actualizar_panel_progreso()
        await b.actualizar_panel_progreso()
        self.assertEqual(len(c.enviados), 3)
        self.assertEqual([e.title for e in c.enviados[2].edit.await_args.kwargs["embeds"]], ["🏝️ Isla Principal", "🌿 Isla Secundaria"])
        for m in viejos.values():
            m.delete.assert_awaited_once()


class Antecedentes(Canales):
    def setUp(self):
        super().setUp()
        self.canal = self.canales[50] = canal_falso(50, "📋・antecedentes")
        b.set_progress_value("canal_antecedentes", "50")
        self.buscar = AsyncMock(return_value=(1, [SANCION]))
        self.parche(mock.patch.object(b, "buscar_sanciones", self.buscar))

    async def dar_nick(self, nick, quien=None):
        m, i = b.NickModal(), interaccion(quien)
        m.nick._value = nick
        await m.on_submit(i)
        return i

    async def test_guarda_el_nick_y_publica_sus_sanciones(self):
        i = await self.dar_nick("Ana_1")
        self.assertEqual(uno("SELECT nick FROM nicks WHERE user_id = 100"), "Ana_1")
        e = self.canal.send.await_args.kwargs["embed"]
        self.assertIn("Ana_1", e.title)
        for esperado in ("<@100>", "Baneo", "kitpvp", "Activa", r"\*hacks\*"):
            self.assertIn(esperado, e.description)
        self.assertEqual(e.color.value, 0xE74C3C)
        self.assertNotIn("<#", i.followup.send.await_args.args[0])  # el canal solo lo ve el staff
        i.followup.send.return_value.delete.assert_awaited_once()

    async def test_sin_sanciones(self):
        self.buscar.return_value = (0, [])
        await self.dar_nick("Ana")
        e = self.canal.send.await_args.kwargs["embed"]
        self.assertIn("Sin sanciones", e.description)
        self.assertEqual(e.color.value, 0x2ECC71)

    async def test_muchas_sanciones_caben(self):
        self.buscar.return_value = (80, [dict(SANCION, motivo="x" * 400)] * 50)
        await self.dar_nick("Ana")
        e = self.canal.send.await_args.kwargs["embed"]
        self.assertLessEqual(len(e.description), 4096)
        self.assertIn("80", e.description)

    async def test_si_la_pagina_falla_no_dice_que_esta_limpio_y_reintenta(self):
        self.buscar.side_effect = ValueError("cambió")
        await self.dar_nick("Ana")
        e = self.canal.send.await_args.kwargs["embed"]
        self.assertNotIn("Sin sanciones", e.description)
        self.buscar.side_effect = None
        with mock.patch.object(b.asyncio, "sleep", AsyncMock()):
            await b.reintentar_antecedentes()
            self.assertEqual(len(self.canal.enviados), 1)
            self.assertIn("Baneo", self.canal.enviados[0].edit.await_args.kwargs["embed"].description)
            self.buscar.reset_mock()
            await b.reintentar_antecedentes()
        self.buscar.assert_not_awaited()

    async def test_la_revision_de_cada_hora_no_duplica_la_ficha(self):
        async def lenta(nick):  # mientras esta consulta espera, la otra ya publicó
            if self.buscar.await_count == 1:
                await b.publicar_antecedentes(100)
            return 1, [SANCION]

        self.buscar.side_effect = lenta
        await self.dar_nick("Ana")
        self.assertEqual(len(self.canal.enviados), 1)

    async def test_no_se_puede_cambiar_ni_repetir_el_de_otro(self):
        await self.dar_nick("Ana")
        self.assertIn("staff", self.aviso(await self.dar_nick("Otro")))
        self.assertIn("staff", self.aviso(await self.dar_nick("aNA", persona(101))))
        self.assertEqual(uno("SELECT COUNT(*) FROM nicks"), 1)

    async def test_el_formulario_pide_el_nombre_exacto_y_cabe_en_discord(self):
        d = b.NickModal().to_dict()
        campo = d["components"][0]
        self.assertIn("exacto", campo["label"].lower())
        self.assertLessEqual(len(d["title"]), 45)
        self.assertLessEqual(len(campo["label"]), 45)
        self.assertLessEqual(len(campo["description"]), 100)

    async def test_rechaza_nick_invalido(self):
        self.assertIn("ECRx", self.aviso(await self.dar_nick("ECRxAna")))
        self.assertEqual(uno("SELECT COUNT(*) FROM nicks"), 0)

    async def botones(self):
        for accion, valores in (
            (b.ShulkerButton().registrar, None), (b.EndAportadoButton().registrar, None),
            (b.ReporteLaborPanelView().reportar, None), (b.LaboresPanelView().elegir, ["decoracion"]),
        ):
            i = interaccion()
            accion._values = valores
            yield accion, i

    async def test_sin_nick_los_botones_piden_el_nick_primero(self):
        async for accion, i in self.botones():
            await accion.callback(i)
            self.assertIsInstance(i.response.send_modal.await_args.args[0], b.NickModal)

    async def test_con_nick_o_sin_canal_configurado_funcionan_normal(self):
        with mock.patch.object(b, "aplicar_labores", AsyncMock()):
            for preparar in (lambda: b.cursor.execute("INSERT INTO nicks (user_id, nick) VALUES (100, 'Ana')"),
                             lambda: (b.cursor.execute("DELETE FROM nicks"), b.set_progress_value("canal_antecedentes", ""))):
                preparar()
                async for accion, i in self.botones():
                    await accion.callback(i)
                    for llamada in i.response.send_modal.await_args_list:
                        self.assertNotIsInstance(llamada.args[0], b.NickModal)

    async def test_el_staff_corrige_un_nick_y_edita_la_misma_ficha(self):
        await self.dar_nick("Ana")
        await b.setnick.callback(self.contexto(self.canal), persona(), "Beto")
        self.assertEqual(uno("SELECT nick FROM nicks WHERE user_id = 100"), "Beto")
        self.assertEqual(len(self.canal.enviados), 1)
        self.assertIn("Beto", self.canal.enviados[0].edit.await_args.kwargs["embed"].title)

    async def test_faltan_nick(self):
        await self.dar_nick("Ana")
        ctx = self.contexto(self.canal)
        robot = persona(103)
        robot.bot = True
        gente = [persona(100), persona(102)]
        for p in gente:
            p.bot = False
        ctx.guild.get_role.return_value.members = gente + [robot]
        await b.faltannick.callback(ctx)
        texto = ctx.reply.await_args.args[0]
        self.assertIn("<@102>", texto)
        self.assertNotIn("<@100>", texto)
        self.assertNotIn("<@103>", texto)

    async def preparar(self, canal):
        async def historial(limit):
            for x in range(3):
                yield MagicMock(id=x)
        canal.history = historial
        ctx = self.contexto(canal)
        await b.prepararantecedentes.callback(ctx)
        return ctx

    async def test_borrar_exige_confirmacion(self):
        ctx = await self.preparar(self.canal)
        self.canal.purge.assert_not_awaited()
        self.assertIn("3", ctx.reply.await_args.args[0])
        self.assertIn("no se puede deshacer", ctx.reply.await_args.args[0].lower())
        vista = ctx.reply.await_args.kwargs["view"]
        self.assertFalse(await vista.interaction_check(interaccion(persona(2, staff=True))))  # solo confirma quien lo pidió
        self.assertTrue(await vista.interaction_check(interaccion(persona(1, staff=True))))

        i = interaccion(persona(1, staff=True))
        i.channel, i.guild = self.canal, ctx.guild
        await vista.borrar.callback(i)
        self.canal.purge.assert_awaited_once()
        self.assertIsNone(self.canal.purge.await_args.kwargs["limit"])
        self.canal.edit.assert_awaited_once()
        self.assertIsInstance(self.canal.enviados[0].edit.await_args.kwargs["view"], b.AntecedentesPanelView)
        self.canal.enviados[0].pin.assert_awaited_once()

    async def test_no_borra_otro_canal(self):
        ctx = await self.preparar(canal_falso(51, "general"))
        self.assertNotIn("view", ctx.reply.await_args.kwargs)

    async def test_volver_a_vaciar_no_pierde_los_nicks(self):
        await self.dar_nick("Ana")
        vista = (await self.preparar(self.canal)).reply.await_args.kwargs["view"]
        i = interaccion(persona(1, staff=True))
        i.channel = self.canal
        with mock.patch.object(b.asyncio, "sleep", AsyncMock()):
            await vista.borrar.callback(i)
        self.assertIn("Ana", self.canal.send.await_args.kwargs["embed"].title)

    async def test_panel_persistente(self):
        self.assertTrue(b.AntecedentesPanelView().is_persistent())
        with mock.patch.object(b.bot, "add_view") as registrar, mock.patch.object(b.bot, "add_dynamic_items"):
            await b.bot.setup_hook()
        self.assertTrue(any(isinstance(c.args[0], b.AntecedentesPanelView) for c in registrar.call_args_list))


class Anuncios(Canales):
    def setUp(self):
        super().setUp()
        self.importante = self.canales[b.IMPORTANTE_CHANNEL_ID] = canal_falso(b.IMPORTANTE_CHANNEL_ID)
        b.set_progress_value("canal_anuncios", "60")

    def mensaje(self, texto, staff=True, canal=60, adjuntos=(), tipo=discord.MessageType.default):
        m = MagicMock(id=600, content=texto, attachments=list(adjuntos), type=tipo, reply=AsyncMock())
        m.author, m.channel.id = persona(1, staff), canal
        return m

    async def test_publica_con_everyone_y_quien_lo_anuncio(self):
        m = self.mensaje("@everyone Mañana hay evento")
        self.assertTrue(await b.manejar_anuncio(m))
        k = self.importante.send.await_args
        self.assertTrue(k.args[0].startswith("@everyone"))
        self.assertIn("<@1>", k.args[0])
        self.assertTrue(k.kwargs["allowed_mentions"].everyone)
        self.assertFalse(k.kwargs["allowed_mentions"].users)
        self.assertEqual(k.kwargs["embed"].description, "Mañana hay evento")
        self.assertIn("✅", m.reply.await_args.args[0])

    async def test_la_imagen_va_dentro(self):
        a = MagicMock(filename="mapa.png", content_type="image/png", to_file=AsyncMock(return_value="archivo"))
        await b.manejar_anuncio(self.mensaje("", adjuntos=[a]))
        k = self.importante.send.await_args.kwargs
        self.assertEqual((k["files"], k["embed"].image.url), (["archivo"], "attachment://mapa.png"))

    async def test_no_publica_lo_que_no_es_un_anuncio(self):
        for m in (self.mensaje("hola", staff=False), self.mensaje("hola", canal=61), self.mensaje("!stock"),
                  self.mensaje(""), self.mensaje("x", tipo=discord.MessageType.pins_add)):
            self.assertFalse(await b.manejar_anuncio(m))
        self.importante.send.assert_not_awaited()

    async def test_avisa_si_no_se_pudo_publicar(self):
        self.importante.send.side_effect = ERROR_RED
        m = self.mensaje("hola")
        self.assertTrue(await b.manejar_anuncio(m))
        self.assertIn("❌", m.reply.await_args.args[0])

    async def test_editar_el_original_corrige_el_anuncio_sin_volver_a_mencionar(self):
        await b.manejar_anuncio(self.mensaje("Mañna"))
        publicado = self.importante.enviados[0]
        publicado.attachments = []
        await b.on_raw_message_edit(MagicMock(message_id=600, message=self.mensaje("Mañana")))
        self.assertEqual(publicado.edit.await_args.kwargs["embed"].description, "Mañana")
        self.assertEqual(len(self.importante.enviados), 1)
        await b.on_raw_message_edit(MagicMock(message_id=999))  # cualquier otro mensaje

    async def test_elegir_el_canal(self):
        await b.canalanuncios.callback(self.contexto(canal_falso(70)))
        self.assertEqual(b.get_progress_value("canal_anuncios"), "70")
        await b.canalanuncios.callback(self.contexto(self.importante))
        self.assertEqual(b.get_progress_value("canal_anuncios"), "70")


if __name__ == "__main__":
    unittest.main()
