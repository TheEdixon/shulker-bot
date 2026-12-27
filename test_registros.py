"""Pruebas de los registros de shulkers y End aportada, sin red ni datos reales.

Ejecutar (necesita discord.py instalado): python -m unittest test_registros
"""
import asyncio
import os
import shutil
import sqlite3
import tempfile
import unittest
from unittest import mock
from unittest.mock import AsyncMock, MagicMock

import discord
from discord.ext import commands

AQUI = os.path.dirname(os.path.abspath(__file__))
COPIA = os.path.join(tempfile.mkdtemp(), "prueba.db")
shutil.copyfile(os.path.join(AQUI, "shulker.db"), COPIA)
_conectar = sqlite3.connect
os.environ.setdefault("DISCORD_TOKEN", "x")
# bot.py abre /data y se conecta al importarse: aquí usa la copia temporal y no arranca.
with mock.patch("os.makedirs"), mock.patch("shutil.copy2"), mock.patch.object(commands.Bot, "run"), \
        mock.patch("sqlite3.connect", lambda *a, **k: _conectar(COPIA, check_same_thread=False)):
    import bot as b


def persona(uid=100, staff=False):
    m = MagicMock(spec=discord.Member)
    m.id, m.display_name, m.mention = uid, f"P{uid}", f"<@{uid}>"
    m.roles = [MagicMock(id=b.ROLE_STAFF_ID)] if staff else []
    m.guild_permissions = discord.Permissions.none()
    m.send = AsyncMock()
    return m


def interaccion(quien=None, mensaje_id=None):
    i = MagicMock()
    i.user, i.response, i.followup = quien or persona(), AsyncMock(), AsyncMock()
    i.message.id = mensaje_id
    return i


def uno(sql, *args):
    b.cursor.execute(sql, args)
    return b.cursor.fetchone()[0]


class Base(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        for t in ("shulker", "shulker_secundaria", "shulker_evento", "end_aportado", "end_requests", "user_cooldowns", "puntos"):
            b.cursor.execute(f"DELETE FROM {t}")
        b.db.commit()
        b.set_stock_shulkers("principal", 100)
        self.review = MagicMock(spec=discord.TextChannel)
        self.review.send.return_value = MagicMock(id=900)
        self.canales = {b.END_APORTE_REVIEW_CHANNEL_ID: self.review}
        # Lo que ocurre después de guardar (tops, logs, avisos) no es lo que se prueba aquí.
        for nombre in ("otorgar_pa_end", "actualizar_shulker_post_registro", "actualizar_panel_stock", "actualizar_rankings_end"):
            self.parche(mock.patch.object(b, nombre, AsyncMock()))
        self.parche(mock.patch.object(b.bot, "get_channel", self.canales.get))
        self.usuario_dm = persona()
        self.parche(mock.patch.object(b.bot, "fetch_user", AsyncMock(return_value=self.usuario_dm)))

    def parche(self, p):
        p.start()
        self.addCleanup(p.stop)

    def aviso(self, i):
        """El único mensaje privado de la respuesta; exige que se borre solo."""
        i.response.send_message.assert_awaited_once()
        i.followup.send.assert_not_awaited()
        k = i.response.send_message.await_args
        self.assertTrue(k.kwargs["ephemeral"])
        self.assertLessEqual(k.kwargs["delete_after"], 20)
        return k.args[0]


class Shulkers(Base):
    async def registrar(self, cantidad="27", destino="principal", origen="propia", quien=None):
        m, i = b.ShulkerModal(), interaccion(quien)
        m.destino._values, m.origen._values, m.cantidad._value = [destino], [origen], cantidad
        await m.on_submit(i)
        return i

    async def test_el_boton_abre_el_formulario_sin_dejar_mensajes(self):
        v, i = b.ShulkerButton(), interaccion()
        await v.children[0].callback(i)
        self.assertIsInstance(i.response.send_modal.await_args.args[0], b.ShulkerModal)
        i.response.send_message.assert_not_awaited()

    async def test_registra_y_deja_un_solo_aviso_que_se_borra(self):
        texto = self.aviso(await self.registrar())
        self.assertIn("27", texto)
        self.assertEqual(uno("SELECT total FROM shulker WHERE user_id = 100"), 27)

    async def test_suma_al_total_del_dia(self):
        await self.registrar("20")
        b.set_cooldown("shulker_normal", 100, 0)
        self.assertIn("25", self.aviso(await self.registrar("5")))
        self.assertEqual(uno("SELECT total FROM shulker WHERE user_id = 100"), 25)

    async def test_solo_la_del_almacen_resta_stock(self):
        await self.registrar("30", origen="propia")
        self.assertEqual(b.get_stock_shulkers("principal"), 100)
        await self.registrar("30", origen="almacen", quien=persona(101))
        self.assertEqual(b.get_stock_shulkers("principal"), 70)

    async def test_avisa_si_el_almacen_no_alcanza(self):
        texto = self.aviso(await self.registrar("130", origen="almacen"))
        self.assertIn("100", texto)
        self.assertEqual(b.get_stock_shulkers("principal"), 0)
        self.assertEqual(uno("SELECT total FROM shulker WHERE user_id = 100"), 130)

    async def test_secundaria_va_a_su_tabla(self):
        await self.registrar("9", destino="secundaria")
        self.assertEqual(uno("SELECT total FROM shulker_secundaria WHERE user_id = 100"), 9)
        self.assertEqual(uno("SELECT COUNT(*) FROM shulker"), 0)

    async def test_rechaza_cantidades_malas(self):
        for mala in ("abc", "0", "-5", "1.000", "1_0", ""):
            self.assertIn("❌", self.aviso(await self.registrar(mala)))
        self.assertEqual(uno("SELECT COUNT(*) FROM shulker"), 0)

    async def test_espera_entre_registros(self):
        await self.registrar()
        self.assertIn("⏳", self.aviso(await self.registrar()))
        self.assertEqual(uno("SELECT total FROM shulker WHERE user_id = 100"), 27)

    async def test_evento_solo_si_esta_activo(self):
        self.assertNotIn("evento", [o.value for o in b.ShulkerModal().destino.options])
        self.assertIn("🏁", self.aviso(await self.registrar(destino="evento")))
        with mock.patch.object(b, "evento_usa_registro_shulker", return_value=True):
            self.assertIn("evento", [o.value for o in b.ShulkerModal().destino.options])
            await self.registrar("4", destino="evento", origen="almacen")
        self.assertEqual(uno("SELECT total FROM shulker_evento WHERE user_id = 100"), 4)
        self.assertEqual(b.get_stock_shulkers("principal"), 100)


class EndAportada(Base):
    def captura(self, nombre="foto 1.PNG", tipo="image/png"):
        a = MagicMock(spec=discord.Attachment)
        a.filename, a.content_type = nombre, tipo
        a.to_file = AsyncMock(side_effect=lambda filename: MagicMock(filename=filename))
        return a

    async def enviar(self, cantidad="54", captura=None, ubicacion="Cofre del spawn"):
        m, i = b.EndAportadoModal(), interaccion()
        m.cantidad._value, m.ubicacion._value, m.captura._values = cantidad, ubicacion, [captura or self.captura()]
        await m.on_submit(i)
        return i

    def pendiente(self, cantidad=54):
        b.cursor.execute(
            "INSERT INTO end_requests (user_id, username, fecha, cantidad, image_url, status, created_at, review_message_id) "
            "VALUES (100, 'P100', '2026-12-27', ?, 'attachment://evidencia.png', 'pending', 'x', 900)", (cantidad,))
        b.db.commit()
        return b.cursor.lastrowid

    async def test_la_captura_va_en_el_formulario(self):
        datos = b.EndAportadoModal().to_dict()
        self.assertEqual(len(datos["components"]), 3)
        self.assertEqual(datos["components"][2]["component"]["type"], discord.ComponentType.file_upload.value)

    async def test_un_solo_mensaje_al_staff_con_la_imagen_dentro(self):
        i = await self.enviar()
        self.review.send.assert_awaited_once()
        k = self.review.send.await_args.kwargs
        self.assertEqual(k["file"].filename, "evidencia.png")
        self.assertEqual(k["embed"].image.url, "attachment://evidencia.png")
        fila = b.get_request_by_review_message_id(900)
        self.assertEqual((fila["status"], fila["cantidad"], fila["ubicacion"]), ("pending", 54, "Cofre del spawn"))
        i.followup.send.assert_awaited_once()
        self.assertLessEqual(i.followup.send.return_value.delete.await_args.kwargs["delay"], 20)

    async def test_si_falla_el_envio_no_queda_nada_a_medias(self):
        for fallo in (discord.HTTPException(MagicMock(status=500), "x"), asyncio.TimeoutError()):
            self.review.send.side_effect = fallo
            i = await self.enviar()
            self.assertIn("❌", i.followup.send.await_args.args[0])
            self.assertEqual(uno("SELECT COUNT(*) FROM end_requests"), 0)
            self.assertEqual(b.get_cooldown_remaining("end_aportada", 100), 0)

    async def test_doble_envio_crea_una_sola_solicitud(self):
        await asyncio.gather(self.enviar(), self.enviar())
        self.assertEqual(uno("SELECT COUNT(*) FROM end_requests"), 1)

    async def test_rechaza_datos_malos(self):
        self.assertIn("❌", self.aviso(await self.enviar("0")))
        self.assertIn("dónde", self.aviso(await self.enviar(ubicacion="    ")))
        self.assertIn("imagen", self.aviso(await self.enviar(captura=self.captura("a.pdf", "application/pdf"))))
        self.assertEqual(uno("SELECT COUNT(*) FROM end_requests"), 0)

    async def test_aprobar_suma_una_sola_vez(self):
        self.pendiente()
        i = interaccion(persona(1, staff=True), 900)
        await b.EndReviewView().approve.callback(i)
        await b.EndReviewView().approve.callback(interaccion(persona(2, staff=True), 900))
        self.assertEqual(uno("SELECT total FROM end_aportado WHERE user_id = 100"), 54)
        k = i.response.edit_message.await_args.kwargs
        self.assertIsNone(k["view"])
        self.assertEqual(k["embed"].image.url, "attachment://evidencia.png")
        self.usuario_dm.send.assert_awaited_once()

    async def test_aprobar_funciona_aunque_falle_el_mensaje_privado(self):
        self.pendiente()
        self.usuario_dm.send.side_effect = asyncio.TimeoutError()
        i = interaccion(persona(1, staff=True), 900)
        await b.EndReviewView().approve.callback(i)
        self.assertIsInstance(i.followup.send.await_args.kwargs["view"], b.StockAsignarView)

    async def test_rechazar_no_suma_y_avisa_el_motivo(self):
        rid = self.pendiente()
        i = interaccion(persona(1, staff=True), 900)
        await b.EndReviewView().reject.callback(i)
        m = i.response.send_modal.await_args.args[0]
        m.reason._value = "No se ve la cantidad"
        await m.on_submit(interaccion(persona(1, staff=True), 900))
        self.assertEqual(b.get_request_by_id(rid)["status"], "rejected")
        self.assertEqual(uno("SELECT COUNT(*) FROM end_aportado"), 0)
        self.assertIn("No se ve la cantidad", self.usuario_dm.send.await_args.args[0])

    async def test_solo_el_staff_revisa(self):
        self.pendiente()
        for boton in ("approve", "reject"):
            i = interaccion(persona(), 900)
            await getattr(b.EndReviewView(), boton).callback(i)
            self.assertIn("staff", self.aviso(i))
            i.response.send_modal.assert_not_awaited()
        self.assertEqual(uno("SELECT status FROM end_requests"), "pending")

    async def test_doble_clic_suma_el_stock_una_vez(self):
        v = b.StockAsignarView(cantidad=10, request_id=1)
        i = interaccion(persona(1, staff=True))
        await asyncio.gather(v.a_principal.callback(i), v.a_principal.callback(interaccion(persona(1, staff=True))))
        self.assertEqual(b.get_stock_shulkers("principal"), 110)
        self.assertLessEqual(i.response.edit_message.await_args.kwargs["delete_after"], 20)

    async def test_al_arrancar_solo_repasa_las_pendientes(self):
        self.pendiente()
        b.cursor.execute(
            "INSERT INTO end_requests (user_id, username, fecha, cantidad, image_url, status, created_at, review_message_id) "
            "VALUES (100, 'P100', '2026-12-01', 5, 'http://x/a.png', 'approved', 'x', 901)")
        self.review.fetch_message.side_effect = asyncio.TimeoutError()  # un corte de red no debe frenar el arranque
        await b.sincronizar_mensajes_revision()
        self.assertEqual([c.args[0] for c in self.review.fetch_message.await_args_list], [900])


class Correcciones(Base):
    """Comandos del staff que quitan o mueven shulkers ya registradas."""

    def setUp(self):
        super().setUp()
        for nombre in ("actualizar_todos_los_ranking", "actualizar_rankings_secundaria", "actualizar_panel_progreso",
                       "actualizar_estado_evento", "otorgar_pa_end"):
            self.parche(mock.patch.object(b, nombre, AsyncMock()))
        self.hoy, self.antes = b.local_date_str(), "2026-01-15"
        self.parche(mock.patch.object(b, "pa_desde", return_value="2026-01-01"))
        for sufijo in ("", "_secundaria"):
            b.set_progress_value(f"base_level{sufijo}", "1000")
            b.set_progress_value(f"base_shulkers{sufijo}", "100")
            b.set_progress_value(f"base_date{sufijo}", self.hoy)

    def poner(self, fecha, total, tabla="shulker"):
        b.cursor.execute(f"INSERT INTO {tabla} VALUES (100, 'P100', ?, ?)", (fecha, total))

    async def quitar(self, cantidad, destino="principal", fecha=None):
        ctx = MagicMock(reply=AsyncMock(), author=persona(1, staff=True))
        await b.quitarshulker.callback(ctx, persona(), cantidad, destino, fecha)
        return ctx.reply.await_args.args[0]

    def nuevas(self, sufijo="", total=b.total_shulkers_all_time):
        base = int(b.get_progress_value(f"base_shulkers{sufijo}"))
        return b._calcular_progreso_isla(1000, base, total(), 0)["nuevos_sh"]

    async def test_quitar_algo_anterior_a_la_calibracion_no_baja_el_nivel(self):
        for destino, tabla, sufijo, total in (("principal", "shulker", "", b.total_shulkers_all_time),
                                              ("secundaria", "shulker_secundaria", "_secundaria", b.total_secundaria_all_time)):
            self.poner(self.antes, 100, tabla)
            self.poner(self.hoy, 30, tabla)
            await self.quitar(50, destino, self.antes)
            self.assertEqual(self.nuevas(sufijo, total), 30)

    async def test_quitar_algo_nuevo_si_baja_el_nivel(self):
        self.poner(self.antes, 100)
        self.poner(self.hoy, 30)
        await self.quitar(10)
        self.assertEqual(self.nuevas(), 20)

    async def test_lo_siguiente_que_se_registre_siempre_suma(self):
        self.poner(self.hoy, 100)  # registradas el mismo día, antes de calibrar
        await self.quitar(40)
        b.cursor.execute("UPDATE shulker SET total = total + 5")
        self.assertEqual(self.nuevas(), 5)

    async def test_quitar_corrige_los_pa_y_queda_anotado(self):
        antes = uno("SELECT COUNT(*) FROM contabilidad_ledger")
        self.poner(self.hoy, 100)
        self.assertIn("stocksumar", await self.quitar(60))
        b.otorgar_pa_end.assert_awaited_once()
        self.assertEqual(uno("SELECT COUNT(*) FROM contabilidad_ledger"), antes + 1)
        self.assertEqual(uno("SELECT actor_id FROM contabilidad_ledger ORDER BY id DESC LIMIT 1"), 1)

    async def test_el_evento_no_toca_niveles_ni_pa(self):
        self.poner(self.antes, 50, "shulker_evento")
        self.assertNotIn("stocksumar", await self.quitar(20, "evento", self.antes))
        b.otorgar_pa_end.assert_not_awaited()
        self.assertEqual(b.get_progress_value("base_shulkers"), "100")

    async def test_migrar_evento_solo_con_un_evento_activo(self):
        self.poner(self.hoy, 30)
        ctx = MagicMock(reply=AsyncMock())
        await b.migrarevento.callback(ctx)
        self.assertIn("❌", ctx.reply.await_args.args[0])
        self.assertEqual(b.total_shulkers_all_time(), 30)
        with mock.patch.object(b, "evento_usa_registro_shulker", return_value=True):
            await b.migrarevento.callback(ctx)
        self.assertEqual(b.total_shulkers_all_time(), 0)
        self.assertEqual(uno("SELECT SUM(total) FROM shulker_evento"), 30)


class Canal(Base):
    def mensaje(self, texto, autor, canal=b.END_APORTE_FORM_CHANNEL_ID):
        m = MagicMock(content=texto, author=autor, attachments=[])
        m.delete, m.channel.send, m.channel.id = AsyncMock(), AsyncMock(), canal
        return m

    async def test_borra_lo_que_se_escribe_en_aportar_end(self):
        m = self.mensaje("hola", persona())
        self.assertTrue(await b.manejar_restriccion_canal_end_aportada(m))
        m.delete.assert_awaited_once()
        self.assertIsNotNone(m.channel.send.await_args.kwargs["delete_after"])

    async def test_deja_pasar_comandos_del_staff_y_otros_canales(self):
        for m in (self.mensaje("!stock", persona(1, staff=True)), self.mensaje("hola", persona(), canal=5)):
            self.assertFalse(await b.manejar_restriccion_canal_end_aportada(m))
            m.delete.assert_not_awaited()

    async def test_limpiar_no_borra_capturas_de_evidencia(self):
        def evidencia(mid):
            m = MagicMock(id=mid, pinned=False, components=[], content="📥 Evidencia", attachments=[object()])
            m.author.id = 7
            m.embeds = [discord.Embed(title="🪨 Evidencia recibida", description="Archivo reenviado")]
            return m

        async def historial(limit):
            for mid in (3, 2, 1):
                yield evidencia(mid)

        canal = MagicMock(category=None, history=historial)
        canal.permissions_for.return_value = discord.Permissions.all()
        with mock.patch.object(type(b.bot), "user", MagicMock(id=7)):
            self.assertEqual(await b.analizar_repetidos(MagicMock(text_channels=[canal])), {})


class Paneles(Base):
    async def test_los_paneles_usan_el_estilo_nuevo(self):
        for e in (b.construir_embed_panel_shulker(), b.construir_embed_panel_end(), b.construir_embed_panel_progreso()):
            self.assertEqual(e.color.value, 0x9B59B6)
            self.assertIsNone(e.timestamp)
            self.assertTrue(e.footer.text.startswith("ENDCORE TEAM"))

    async def test_los_botones_ya_publicados_siguen_funcionando(self):
        ids = [v.children[0].custom_id for v in (b.ShulkerButton(), b.EndAportadoButton(), b.StatsPanelView())]
        self.assertEqual(ids, ["registrar_shulker_btn_v2", "registrar_end_aportada_btn_v2", "panel_estadisticas_personales_v1"])
        self.assertEqual([c.custom_id for c in b.EndReviewView().children], ["end_review_approve_v2", "end_review_reject_v2"])


if __name__ == "__main__":
    unittest.main()
