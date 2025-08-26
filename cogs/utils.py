import discord
from discord.ext import commands
import os
import requests
import json
import asyncio
from dotenv import load_dotenv
import random  # <-- ¡Añadida esta línea!

load_dotenv()
OPENWEATHER_KEY = os.getenv("OPENWEATHER_KEY")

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

class Utils(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="recordar")
    async def recordar(self, ctx, tiempo: str, *, mensaje: str):
        """Crea un recordatorio. Ejemplo: !recordar 10m beber agua"""
        unidades = {"s": 1, "m": 60, "h": 3600}
        try:
            segundos = int(tiempo[:-1]) * unidades[tiempo[-1].lower()]
            await ctx.send(f"⏳ Te recordaré: **{mensaje}** en {tiempo}")
            await asyncio.sleep(segundos)
            await ctx.send(f"🔔 {ctx.author.mention} ¡Recuerda!: **{mensaje}**")
        except (ValueError, KeyError):
            await ctx.send("Formato inválido. Ejemplo: `!recordar 10m beber agua`")
            return
        
    @commands.command(name="clima")
    async def clima(self, ctx, *, ciudad: str):
        """Muestra el clima de una ciudad. Ejemplo: !clima Sevilla"""
        if not OPENWEATHER_KEY:
            await ctx.send("⚠️ No tengo configurada la API key de OpenWeather, miarma.")
            return

        ciudad = ciudad.replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u")
        if "," not in ciudad:
            ciudad += ",ES"

        url = f"http://api.openweathermap.org/data/2.5/weather?q={ciudad}&appid={OPENWEATHER_KEY}&units=metric&lang=es"

        try:
            r = requests.get(url)
            r.raise_for_status()
            data = r.json()
            
            temp = data["main"]["temp"]
            desc = data["weather"][0]["description"].capitalize()
            
            embed = discord.Embed(
                title=f"🌤 Clima en {data['name']}, {data['sys']['country']}",
                description=f"**Condiciones:** {desc}\n**Temperatura:** {temp}°C",
                color=discord.Color.orange()
            )
            embed.set_thumbnail(url=f"http://openweathermap.org/img/wn/{data['weather'][0]['icon']}@2x.png")
            await ctx.send(embed=embed)
        except requests.exceptions.HTTPError:
            await ctx.send(f"No encontré el clima de **{ciudad}**, pisha. ¿Escribiste bien el nombre?")
        except Exception:
            await ctx.send("Error al obtener el clima, lo siento.")

    @commands.command(name="encuesta")
    async def encuesta_cmd(self, ctx, pregunta: str, *opciones):
        """Crea una encuesta con reacciones. Máx. 10 opciones."""
        if len(opciones) < 2:
            await ctx.send("Debes dar al menos 2 opciones, miarma.")
            return
        if len(opciones) > 10:
            await ctx.send("Máximo 10 opciones, quillo.")
            return

        emojis = ["1️⃣","2️⃣","3️⃣","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣","🔟"]
        descripcion = ""
        for i, opcion in enumerate(opciones):
            descripcion += f"{emojis[i]} {opcion}\n"

        embed = discord.Embed(title=pregunta, description=descripcion, color=discord.Color.orange())
        mensaje = await ctx.send(embed=embed)

        for i in range(len(opciones)):
            await mensaje.add_reaction(emojis[i])

    @commands.command()
    async def ping(self, ctx):
        """Muestra la latencia del bot."""
        await ctx.send(f"Pong! `({round(self.bot.latency * 1000)}ms)`")

    @commands.command(name="saluda")
    async def saluda(self, ctx):
        """El bot te saluda."""
        await ctx.send(andaluzear("Hola, ¿cómo estás?"))
        
async def setup(bot):
    await bot.add_cog(Utils(bot))