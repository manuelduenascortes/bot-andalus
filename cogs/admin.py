import discord
from discord.ext import commands
from cogs.economy import vip_role_name
import random  # <-- ¡Añadida esta línea!

def andaluzear(texto):
    reglas = [
        ("para", "pa"), ("estás", "etá"), ("está", "etá"),
        ("muchacho", "mushasho"), ("chico", "quillo"),
        ("amigo", "illo"), ("vosotros", "ustede"),
    ]
    for original, cambio in reglas:
        if random.random() < 0.5:
            texto = texto.replace(original, cambio)
            texto = texto.replace(original.capitalize(), cambio.capitalize())
    palabras = texto.split()
    for i, palabra in enumerate(palabras):
        if palabra.endswith("s") and random.random() < 0.4:
            palabras[i] = palabra[:-1]
    texto = " ".join(palabras)
    coletillas = [
        "miarma", "illo", "quillo", "armaíta", "pisha", "ome",
        "illo, no veas", "illo, qué arte", "illo, qué jartá",
        "illo, picha", "illo, miarma"
    ]
    texto += " " + random.choice(coletillas)
    if random.random() < 0.3:
        texto += " " + random.choice(coletillas)
    return texto

class Admin(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="setviprol")
    @commands.has_permissions(administrator=True)
    async def set_vip_role(self, ctx, *, nombre_rol: str = None):
        """Configura el rol VIP para la tienda."""
        # Nota: La forma de gestionar vip_role_name aquí es un poco delicada.
        # Una solución más robusta sería guardarlo en un archivo o base de datos.
        global vip_role_name
        vip_role_name = nombre_rol
        if nombre_rol is None:
            await ctx.send("⚙️ Rol VIP desactivado. Ya no se asignará automáticamente, pisha.")
        else:
            await ctx.send(f"⚙️ Rol VIP configurado como: **{nombre_rol}**.")
            
    @commands.command(name="rol", aliases=["addrole"])
    @commands.has_permissions(administrator=True)
    async def rol(self, ctx, rol: discord.Role, usuario: discord.Member):
        """Asigna un rol a un usuario. Ejemplo: !rol @Miembro @usuario"""
        try:
            await usuario.add_roles(rol)
            await ctx.send(f"✅ Rol **{rol.name}** asignao a **{usuario.display_name}**, miarma.")
        except discord.Forbidden:
            await ctx.send(andaluzear("No tengo permisos pa eso, pisha. Revisa que mi rol esté por encima del que quiero asignar."))
        except Exception as e:
            await ctx.send(f"Ha habío un error: {e}")

    @rol.error
    async def rol_error(self, ctx, error):
        if isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ No tienes permisos de administrador pa eso, illo.")
        if isinstance(error, commands.BadArgument):
            await ctx.send("❌ Uso incorrecto, quillo. La sintaxis es: `!rol <nombre_del_rol> <usuario>`")

    @set_vip_role.error
    async def set_vip_role_error(self, ctx, error):
        if isinstance(error, commands.MissingPermissions):
            await ctx.send("❌ No tienes permisos de administrador pa configurar el rol VIP.")

async def setup(bot):
    await bot.add_cog(Admin(bot))