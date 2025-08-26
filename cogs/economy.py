import discord
from discord.ext import commands
import json
from pathlib import Path
import random  # <-- ¡Añadida esta línea!
import os
from dotenv import load_dotenv

load_dotenv()

# Mover las variables y la lógica de la tienda aquí
vip_role_name = None
tienda_items = {
    "rol_vip": {"precio": 500, "descripcion": "Rol VIP exclusivo"},
    "sonido": {"precio": 200, "descripcion": "Reproduce un sonido especial"},
    "color": {"precio": 100, "descripcion": "Cambia tu color en el servidor"}
}

niveles_file = Path("niveles.json")
economia_file = Path("economia.json")

def cargar_niveles():
    if not niveles_file.exists():
        with open(niveles_file, "w") as f:
            json.dump({}, f)
    with open(niveles_file, "r") as f:
        return json.load(f)

def guardar_niveles(data):
    with open(niveles_file, "w") as f:
        json.dump(data, f, indent=4)

def cargar_economia():
    if not economia_file.exists():
        with open(economia_file, "w") as f:
            json.dump({}, f)
    with open(economia_file, "r") as f:
        return json.load(f)

def guardar_economia(data):
    with open(economia_file, "w") as f:
        json.dump(data, f, indent=4)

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

class Economy(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message):
        """Gestiona el XP y las monedas por cada mensaje."""
        if message.author.bot:
            return

        user_id = str(message.author.id)

        # 🎮 Niveles
        niveles = cargar_niveles()
        if user_id not in niveles:
            niveles[user_id] = {"xp": 0, "nivel": 1, "nombre": message.author.name}
        niveles[user_id]["xp"] += random.randint(5, 15)
        xp_necesario = niveles[user_id]["nivel"] * 100
        if niveles[user_id]["xp"] >= xp_necesario:
            niveles[user_id]["nivel"] += 1
            niveles[user_id]["xp"] = 0
            await message.channel.send(f"🎉 {message.author.mention} ha subido a **nivel {niveles[user_id]['nivel']}**! Que arte, pisha.")
        guardar_niveles(niveles)

        # 💰 Economía
        economia = cargar_economia()
        if user_id not in economia:
            economia[user_id] = {"coins": 50}
        economia[user_id]["coins"] += random.randint(1, 5)
        guardar_economia(economia)

    @commands.command(name="nivel")
    async def nivel(self, ctx):
        """Muestra tu nivel y XP actual."""
        niveles = cargar_niveles()
        user_id = str(ctx.author.id)
        if user_id not in niveles:
            await ctx.send("Aún no tienes nivel, escribe algo pa' empezar a ganar XP.")
            return
        xp = niveles[user_id]["xp"]
        nivel_actual = niveles[user_id]["nivel"]
        await ctx.send(f"📈 {ctx.author.mention} estás en **nivel {nivel_actual}** con **{xp} XP**.")

    @commands.command(name="top")
    async def top(self, ctx):
        """Muestra el ranking de los 10 mejores jugadores."""
        niveles = cargar_niveles()
        ranking = sorted(niveles.items(), key=lambda x: (x[1]["nivel"], x[1]["xp"]), reverse=True)
        texto = ""
        for i, (user_id, datos) in enumerate(ranking[:10], start=1):
            texto += f"**{i}.** {datos.get('nombre', 'Desconocido')} - Nivel {datos['nivel']} ({datos['xp']} XP)\n"
        embed = discord.Embed(title="🏆 Top jugadores", description=texto, color=discord.Color.gold())
        await ctx.send(embed=embed)

    @commands.command(name="balance", aliases=["bal"])
    async def balance(self, ctx):
        """Muestra la cantidad de monedas que tienes."""
        economia = cargar_economia()
        user_id = str(ctx.author.id)
        monedas = economia.get(user_id, {}).get("coins", 0)
        await ctx.send(f"💰 {ctx.author.mention} tienes **{monedas}** monedas, miarma.")

    @commands.command(name="tienda")
    async def tienda(self, ctx):
        """Muestra los artículos disponibles en la tienda."""
        texto = ""
        for item, datos in tienda_items.items():
            texto += f"**{item.replace('_', ' ').title()}** - `{datos['precio']}` monedas → {datos['descripcion']}\n"
        embed = discord.Embed(title="🛒 Tienda del servidor", description=texto, color=discord.Color.green())
        await ctx.send(embed=embed)

    @commands.command(name="comprar")
    async def comprar(self, ctx, *, item: str):
        """Compra un artículo de la tienda."""
        economia = cargar_economia()
        user_id = str(ctx.author.id)
        
        item_key = item.lower().replace(' ', '_')

        if item_key not in tienda_items:
            await ctx.send("Ese artículo no existe en la tienda, illo.")
            return

        precio = tienda_items[item_key]["precio"]
        if economia.get(user_id, {}).get("coins", 0) < precio:
            await ctx.send("No tienes monedas suficientes, pisha.")
            return
        
        economia[user_id]["coins"] -= precio
        guardar_economia(economia)
        
        await ctx.send(f"✅ Has comprado **{item}** por {precio} monedas.")

        if item_key == "rol_vip" and vip_role_name:
            rol = discord.utils.get(ctx.guild.roles, name=vip_role_name)
            if rol:
                try:
                    await ctx.author.add_roles(rol)
                    await ctx.send(f"🏅 {ctx.author.mention} ahora tiene el rol **{vip_role_name}**, qué arte!")
                except discord.Forbidden:
                    await ctx.send("⚠️ No tengo permisos para asignar ese rol. Revisa la jerarquía y permisos del bot.")
            else:
                await ctx.send(f"⚠️ No encontré el rol VIP con el nombre `{vip_role_name}` en este servidor. Pídele a un admin que lo configure.")

async def setup(bot):
    await bot.add_cog(Economy(bot))