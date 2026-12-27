"""Pruebas de !ordenarroles con los roles reales del servidor, sin red. Ejecutar: python -m unittest test_roles"""
import json
import unittest
from unittest import mock
from unittest.mock import AsyncMock, MagicMock

import discord

from test_registros import Base, b, interaccion, persona

P = discord.Permissions
BASE = P(view_channel=True, send_messages=True)
ADMIN_VIEJO = P(view_channel=True, manage_guild=True, manage_roles=True, ban_members=True, mention_everyone=True, manage_messages=True)
SOBRAN = [
    "⚔️ 𝐈𝐬𝐥𝐚 𝐏𝐫𝐢𝐦𝐚𝐫𝐢𝐚", "⚔️ 𝐈𝐬𝐥𝐚 𝐒𝐞𝐜𝐮𝐧𝐝𝐚𝐫𝐢𝐚", "⚔️ 𝐈𝐬𝐥𝐚 𝐍𝐞𝐮𝐭𝐫𝐚𝐥", "🎖️【𝑷𝒓𝒊𝒎𝒆𝒓 𝑻𝒆𝒏𝒊𝒆𝒏𝒕𝒆】✮ ✮", "🎖️【𝑻𝒆𝒏𝒊𝒆𝒏𝒕𝒆】✮",
    "[🚫 Restringido]", "🦁 𝐎𝐥𝐝", "🐥 𝐊𝐢𝐝", "🎖️【𝑪𝒂𝒑𝒊𝒕𝒂𝒏】⭐", "⭐ Élite",
]


class Rol:
    def __init__(self, rid, nombre, permisos=P.none(), managed=False):
        self.id, self.name, self.permissions, self.managed = rid, nombre, permisos, managed
        self.mention, self.members, self.position = f"<@&{rid}>", [], 0
        self.color, self.hoist, self.mentionable = discord.Color(0), False, False
        self.edit, self.delete = AsyncMock(side_effect=self._editar), AsyncMock()

    async def _editar(self, **k):
        self.name, self.permissions = k.get("name", self.name), k.get("permissions", self.permissions)

    def is_default(self):
        return self.name == "@everyone"


class Canal:
    def __init__(self, nombre):
        self.name, self.mention, self.overwrites = nombre, f"#{nombre}", {}

    def overwrites_for(self, quien):
        return self.overwrites.get(quien, discord.PermissionOverwrite())


class Roles(Base):
    def setUp(self):
        super().setUp()
        b.cursor.execute("DELETE FROM mensajes_fijos")
        self.r = {}

        def rol(clave, nombre, rid=None, **k):
            self.r[clave] = Rol(rid or 9000 + len(self.r), nombre, **k)

        # Mismo orden que hoy en el servidor, de arriba abajo.
        rol("bot", "Shulker Tracker", permisos=P(administrator=True), managed=True)
        rol("boat", "UnbelievaBoat", permisos=P(ban_members=True), managed=True)
        rol("founder", "[👑 Founder]", permisos=P.all())
        rol("admin", "[🛡️ Admin]", permisos=ADMIN_VIEJO)
        rol("coadmin", "🔱【Co-Admin】", permisos=P(view_channel=True, kick_members=True, mention_everyone=True))
        rol("moderador", "⚔️【Moderador】", permisos=P(view_channel=True, manage_messages=True, mention_everyone=True))
        rol("staff", "STAFF", b.ROLE_STAFF_ID, permisos=P(manage_messages=True, mention_everyone=True))
        rol("booster", "☄️【𝕭𝖔𝖔𝖘𝖙𝖊𝖗】☄️", managed=True)
        for i, n in enumerate(SOBRAN[:5]):
            rol(f"s{i}", n)
        for k, emoji, nombre, _, _ in reversed(b.RANGOS):
            rol(f"rango_{k}", f"{emoji} {nombre}")
            b.set_progress_value(f"rol_rango_{k}", str(self.r[f"rango_{k}"].id))
        rol("ecr", "👾𝑬𝑪𝑹 👾", b.ROLE_ECR_ID)
        rol("hook", "Discohook Utils", managed=True)
        for i, n in enumerate(SOBRAN[5:], 5):
            rol(f"s{i}", n)
        rol("invitado", "👥 Invitado", b.ROLE_INVITADO_ID)
        for k, (emoji, nombre, _, _) in b.LABORES.items():
            rol(f"labor_{k}", f"{emoji} {nombre}")
            b.set_progress_value(f"rol_labor_{k}", str(self.r[f"labor_{k}"].id))
        rol("todos", "@everyone", permisos=BASE)

        g = self.g = MagicMock()
        g.chunked, g.default_role, g.premium_subscriber_role = True, self.r["todos"], self.r["booster"]
        g.edit_role_positions = AsyncMock()
        g.channels = [Canal("chat-staff"), Canal("general")]
        g.channels[0].overwrites = {self.r["todos"]: discord.PermissionOverwrite(view_channel=False),
                                    self.r["admin"]: discord.PermissionOverwrite(view_channel=True)}
        self.ordenar()
        self.m = {}
        for clave, nombre, roles, bot in (
            ("edixon", "【CEO】THEEDIXON", "founder admin coadmin moderador staff ecr", False),
            ("facundo", "【ADM】Facundo", "admin moderador staff ecr", False),
            ("snady", "【MNG】snady00", "coadmin staff ecr", False),
            ("xghost", "【MOD】XghostX", "coadmin moderador staff ecr", False),
            ("elias", "EliasDavid256", "admin invitado", False),
            ("boat", "UnbelievaBoat", "admin boat", True),
        ):
            m = self.m[clave] = persona(500 + len(self.m))
            m.display_name, m.bot, m.guild, m.remove_roles = nombre, bot, g, AsyncMock()
            m.roles = [self.r["todos"], *(self.r[c] for c in roles.split())]
            for c in roles.split():
                self.r[c].members.append(m)
        g.members, g.owner = list(self.m.values()), self.m["edixon"]
        g.me.top_role = self.r["bot"]

    def ordenar(self):
        lista = list(self.r.values())
        for i, r in enumerate(reversed(lista)):
            r.position = i
        self.g.roles = sorted(lista, key=lambda r: r.position)
        self.g.get_role = lambda rid: next((r for r in self.g.roles if r.id == rid), None)

    def plan(self):
        return b.planear_roles(self.g)


class Plan(Roles):
    def test_borra_solo_los_diez_acordados(self):
        self.assertEqual({r.name for r in self.plan()["borrar"]}, set(SOBRAN))

    def test_no_sigue_si_falta_un_rol_del_bot(self):
        b.set_progress_value("rol_rango_elite", "0")  # sin saber cuál es el del bot, 💎 Élite podría borrarse
        with self.assertRaisesRegex(ValueError, "crearroles"):
            self.plan()

    def test_no_sigue_si_no_reconoce_los_cargos(self):
        self.r["admin"].name = "Jefazo"
        with self.assertRaisesRegex(ValueError, "(?i)admin"):
            self.plan()

    def test_renombrar_un_rol_lo_salva(self):
        self.r["s9"].name = "🏆 Premio Evento 1"
        self.assertEqual(len(self.plan()["borrar"]), 9)

    def test_un_cargo_por_persona(self):
        quita = {m.display_name: {r.name for r in rs} for m, rs in self.plan()["cargos"]}
        self.assertEqual(quita, {
            "【CEO】THEEDIXON": {"[🛡️ Admin]", "🔱【Co-Admin】", "⚔️【Moderador】"},
            "【ADM】Facundo": {"⚔️【Moderador】"},
            "【MOD】XghostX": {"🔱【Co-Admin】"},
            "EliasDavid256": {"[🛡️ Admin]"},
            "UnbelievaBoat": {"[🛡️ Admin]"},
        })

    def test_permisos_en_escalera(self):
        nuevos = {b.clave_rol(r.name): p for r, _, p in self.plan()["editar"]}
        mod, co, adm, staff = (nuevos[k] for k in ("moderador", "coadmin", "admin", "staff"))
        self.assertTrue(mod < co < adm)
        for p in (mod, co, adm, staff):
            self.assertFalse(p.mention_everyone or p.manage_guild or p.administrator)
        self.assertEqual((mod.kick_members, co.kick_members, co.ban_members, adm.ban_members), (False, True, False, True))
        self.assertFalse(staff.manage_messages)
        self.assertTrue(adm.view_channel)  # lo que ya compartía con @everyone se conserva
        self.assertEqual(nuevos["founder"], P.all())  # a Founder solo le cambia el nombre

    def test_orden(self):
        r = self.r
        esperado = [r["bot"], r["boat"], r["founder"], r["admin"], r["coadmin"], r["moderador"], r["staff"], r["booster"],
                    *(r[f"rango_{k[0]}"] for k in reversed(b.RANGOS)), r["ecr"], *(r[f"labor_{k}"] for k in b.LABORES), r["invitado"], r["hook"]]
        self.assertEqual([x.name for x in self.plan()["orden"]], [x.name for x in esperado])

    def test_el_rol_personal_queda_sobre_leyenda(self):
        self.r["mio"] = Rol(7777, "Señor del End")
        self.r["todos"] = self.r.pop("todos")
        self.ordenar()
        nombres = [x.name for x in self.plan()["orden"]]
        self.assertEqual(nombres.index("Señor del End") + 1, nombres.index("👑 Leyenda"))

    def test_dice_que_canales_deja_de_ver_cada_uno(self):
        self.assertEqual([c.name for c in b.canales_que_pierde(self.m["elias"], [self.r["admin"]])], ["chat-staff"])
        self.assertEqual(b.canales_que_pierde(self.m["facundo"], [self.r["moderador"]]), [])


class Comando(Roles):
    async def lanzar(self):
        ctx = MagicMock(guild=self.g, author=persona(1, staff=True), reply=AsyncMock())
        await b.ordenarroles.callback(ctx)
        return ctx

    async def confirmar(self, ctx, dm=None):
        vista, i = ctx.reply.await_args.kwargs["view"], interaccion(persona(1, staff=True))
        i.guild, i.edit_original_response = self.g, AsyncMock()
        i.user.send = dm or AsyncMock()
        await vista.aplicar.callback(i)
        return i

    async def test_la_vista_previa_no_cambia_nada_y_cabe(self):
        ctx = await self.lanzar()
        e = ctx.reply.await_args.kwargs["embed"]
        self.assertLessEqual(len(e), 6000)
        self.assertTrue(all(0 < len(f.value) <= 1024 for f in e.fields))
        texto = str(e.to_dict())
        for esperado in ("EliasDavid256", "chat-staff", "⭐ Élite", "no se puede deshacer"):
            self.assertIn(esperado, texto)
        for r in self.r.values():
            r.edit.assert_not_awaited()
            r.delete.assert_not_awaited()
        self.assertFalse(await ctx.reply.await_args.kwargs["view"].interaction_check(interaccion(persona(2))))

    async def test_aplica_despues_de_enviar_la_copia(self):
        i = await self.confirmar(await self.lanzar())
        copia = json.loads(i.user.send.await_args.kwargs["file"].fp.read())
        elite = next(r for r in copia if r["nombre"] == "⭐ Élite")
        self.assertEqual(set(elite), {"id", "nombre", "color", "permisos", "posicion", "separado", "mencionable", "miembros", "canales"})
        self.assertIn("EliasDavid256", str(next(r for r in copia if "Admin]" in r["nombre"])["miembros"]))
        self.assertEqual(sum(r.delete.await_count for r in self.r.values()), 10)
        self.m["elias"].remove_roles.assert_awaited_once()
        self.assertEqual((self.r["ecr"].name, self.r["coadmin"].name), ("👾 ECR", "🔱 Co-Admin"))
        posiciones = self.g.edit_role_positions.await_args.args[0]
        self.assertNotIn(self.r["bot"], posiciones)
        self.assertGreater(posiciones[self.r["founder"]], posiciones[self.r["ecr"]])
        self.assertIn("✅", i.edit_original_response.await_args.kwargs["content"])

    async def test_sin_copia_no_cambia_nada(self):
        dm = AsyncMock(side_effect=discord.Forbidden(MagicMock(status=403), "x"))
        i = await self.confirmar(await self.lanzar(), dm)
        self.assertIn("❌", i.edit_original_response.await_args.kwargs["content"])
        self.assertEqual(sum(r.delete.await_count + r.edit.await_count for r in self.r.values()), 0)
        self.m["elias"].remove_roles.assert_not_awaited()

    async def test_un_fallo_no_frena_el_resto_y_se_avisa(self):
        self.r["s0"].delete.side_effect = discord.HTTPException(MagicMock(status=500), "x")
        i = await self.confirmar(await self.lanzar())
        self.assertEqual(sum(r.delete.await_count for r in self.r.values()), 10)
        self.assertIn(SOBRAN[0], i.edit_original_response.await_args.kwargs["content"])

    async def test_repetirlo_no_encuentra_nada(self):
        await self.confirmar(await self.lanzar())
        plan = self.plan()
        for m, sobran in plan["cargos"]:
            m.roles = [r for r in m.roles if r not in sobran]
        self.r = {str(n): r for n, r in enumerate([*plan["orden"], self.r["todos"]])}
        self.ordenar()
        ctx = await self.lanzar()
        self.assertNotIn("view", ctx.reply.await_args.kwargs)

    async def test_actualiza_la_explicacion_de_roles(self):
        yo = MagicMock(id=7)
        viejo = MagicMock(id=33, author=yo, embeds=[discord.Embed(description="ROLES DE ENDCORE TEAM")], edit=AsyncMock())
        canal = MagicMock(spec=discord.TextChannel)

        async def historial(limit):
            yield viejo

        canal.history, canal.fetch_message = historial, AsyncMock(return_value=viejo)
        self.canales[b.ROLES_CHANNEL_ID] = canal
        with mock.patch.object(type(b.bot), "user", yo):
            await b.publicar_explicacion_roles(self.g)
        canal.send.assert_not_awaited()
        texto = str(viejo.edit.await_args.kwargs["embed"].to_dict())
        self.assertIn(self.r["ecr"].mention, texto)
        self.assertNotIn(self.r["s0"].mention, texto)


class QuienEsStaff(Base):
    def test_solo_el_rol_staff_o_un_administrador(self):
        m = persona()
        m.guild_permissions = P(manage_messages=True, manage_guild=True)
        self.assertFalse(b.is_staff_member(m))
        m.guild_permissions = P(administrator=True)
        self.assertTrue(b.is_staff_member(m))
        self.assertTrue(b.is_staff_member(persona(staff=True)))


if __name__ == "__main__":
    unittest.main()
