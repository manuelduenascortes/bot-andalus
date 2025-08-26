import os
import random
import asyncio
import discord
from discord.ext import commands
from dotenv import load_dotenv
import traceback

# =======================
# ⚙️ Configuración
# =======================
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

# =======================
# 🎭 Función andaluz
# =======================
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

# =======================
# 📨 Eventos
# =======================
@bot.event
async def on_ready():
    print(f"✅ Bot conectado como {bot.user} (ID: {bot.user.id})")
    await bot.change_presence(activity=discord.Game(name=andaluzear("con mis cositas")))
    print("Cargando cogs...")
    try:
        # Aquí se cargan los cogs
        await bot.load_extension("cogs.music")
        await bot.load_extension("cogs.economy")
        await bot.load_extension("cogs.utils")
        await bot.load_extension("cogs.admin")
        print("Cogs cargados correctamente.")
    except Exception as e:
        print(f"❌ Error al cargar cogs: {e}")
        traceback.print_exc()

@bot.event
async def on_command_error(ctx, error):
    # La gestión de errores ya estaba correcta, la dejamos tal cual
    if isinstance(error, commands.CommandNotFound):
        await ctx.send(andaluzear("Ese comando no me lo sé, illo. Escribe `!ayuda` pa ver lo que sé hacer."))
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ Te falta un argumento, pisha. Revisa el comando con `!ayuda`.")
    elif isinstance(error, commands.NotOwner):
        await ctx.send("❌ Ese comando es solo pa mi dueño.")
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ No tienes permisos pa usar ese comando.")
    elif isinstance(error, commands.BadArgument):
        await ctx.send("❌ Ha metío un tipo de dato que no es. Revisa el comando con `!ayuda`.")
    else:
        print(f"Error sin manejar: {error}")
        traceback.print_exc()

# =======================
# 🆘 Ayuda
# =======================
@bot.command(name="ayuda")
async def ayuda(ctx):
    embed = discord.Embed(
        title="📖 Menú de Ayuda",
        description=andaluzear("Aquí tienes tó lo que sé hacer, illo:"),
        color=discord.Color.purple()
    )
    embed.add_field(
        name="🎶 Música",
        value=(
            "`!play <canción o link>` → Reproduce música\n"
            "`!salta` → Salta a la siguiente\n"
            "`!cola` → Muestra la cola\n"
            "`!sonando` → Lo que suena ahora\n"
            "`!bucle [off|one|all]` → Modo bucle\n"
            "`!adios` → Me salgo del canal"
        ), inline=False
    )
    embed.add_field(
        name="🏆 Niveles y Economía",
        value=(
            "`!nivel` → Muestra tu nivel\n"
            "`!top` → Ranking del servidor\n"
            "`!balance` → Tus monedas\n"
            "`!tienda` → Ver tienda\n"
            "`!comprar <item>` → Comprar un objeto"
        ), inline=False
    )
    embed.add_field(
        name="⚙️ Utilidades",
        value=(
            "`!clima <ciudad>` → El tiempo actual\n"
            "`!recordar <10m> <texto>` → Recordatorio\n"
            "`!encuesta <pregunta> <opciones>` → Crear encuesta\n"
            "`!ping` → Pong\n"
            "`!saluda` → Te saludo 😁"
        ), inline=False
    )
    if ctx.author.guild_permissions.administrator:
        embed.add_field(
            name="👑 Administración (Solo Admins)",
            value=(
                "`!setviprol <nombre>` → Configurar rol VIP\n"
                "`!rol <rol> <usuario>` → Asigna un rol"
            ), inline=False
        )

    embed.set_footer(text=andaluzear("Esto e' to lo que sé hacer, pisha"))
    await ctx.send(embed=embed)

# =======================
# Ejecutar bot
# =======================
if TOKEN:
    bot.run(TOKEN)
else:
    print("❌ No se encontró el token de Discord. Asegúrate de tener un archivo .env con DISCORD_TOKEN.")