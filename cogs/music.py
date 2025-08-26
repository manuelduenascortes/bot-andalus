import asyncio
import discord
from discord.ext import commands
from discord.ui import View, Button
from discord import ButtonStyle
import yt_dlp
import functools
import traceback
import itertools
import os
import random

# Mover las variables globales de música aquí
queues = {}
current_song = {}
loop_mode = {}
disconnect_tasks = {}
guild_locks = {}

def get_lock(guild_id):
    if guild_id not in guild_locks:
        guild_locks[guild_id] = asyncio.Lock()
    return guild_locks[guild_id]

def get_queue(guild_id):
    if guild_id not in queues:
        queues[guild_id] = []
    return queues[guild_id]

def set_current_song(guild_id, song):
    current_song[guild_id] = song

def get_loop_mode(guild_id):
    if guild_id not in loop_mode:
        loop_mode[guild_id] = "off"
    return loop_mode[guild_id]

def set_loop_mode(guild_id, mode):
    loop_mode[guild_id] = mode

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

async def schedule_disconnect(bot, ctx):
    guild_id = ctx.guild.id
    if guild_id in disconnect_tasks:
        disconnect_tasks[guild_id].cancel()
    
    disconnect_delay = 300  # 5 minutos
    
    async def disconnect_task():
        await asyncio.sleep(disconnect_delay)
        if ctx.voice_client and not ctx.voice_client.is_playing() and not get_queue(guild_id):
            await ctx.voice_client.disconnect()
            await ctx.send("⏹ Me he salío del canal por inactividad, pisha.")
            if guild_id in disconnect_tasks:
                del disconnect_tasks[guild_id]

    task = bot.loop.create_task(disconnect_task())
    disconnect_tasks[guild_id] = task


async def play_next(bot, ctx):
    guild_id = ctx.guild.id
    queue = get_queue(guild_id)
    current = current_song.get(guild_id)
    loop = get_loop_mode(guild_id)

    if loop == "one" and current:
        await ctx.cog.play_song(ctx, current)
        return

    if loop == "all" and current:
        queue.append(current)

    if queue:
        song = queue.pop(0)
        await ctx.cog.play_song(ctx, song)
    else:
        set_current_song(guild_id, {})
        asyncio.create_task(schedule_disconnect(bot, ctx))


# =======================
# 🎵 Control de música con botones
# =======================
class MusicControl(View):
    def __init__(self, bot, ctx):
        super().__init__(timeout=None)
        self.bot = bot
        self.ctx = ctx

    @discord.ui.button(label="⏯ Pausar/Reanudar", style=ButtonStyle.primary)
    async def pause_resume(self, interaction: discord.Interaction, button: Button):
        vc = self.ctx.voice_client
        if not vc:
            await interaction.response.send_message("❌ No estoy conectado a un canal de voz", ephemeral=True)
            return

        if vc.is_paused():
            vc.resume()
            await interaction.response.send_message("▶ Reanudada la canción", ephemeral=True)
        else:
            vc.pause()
            await interaction.response.send_message("⏸ Pausada la canción", ephemeral=True)

    @discord.ui.button(label="⏭ Saltar", style=ButtonStyle.success)
    async def skip(self, interaction: discord.Interaction, button: Button):
        vc = self.ctx.voice_client
        if vc and (vc.is_playing() or vc.is_paused()):
            # La clave aquí es llamar a vc.stop() para que el callback se active
            vc.stop()
            await interaction.response.send_message("⏭ Saltando a la siguiente", ephemeral=True)
        else:
            await interaction.response.send_message("❌ No hay canción para saltar", ephemeral=True)

    @discord.ui.button(label="⏹ Parar", style=ButtonStyle.danger)
    async def stop(self, interaction: discord.Interaction, button: Button):
        vc = self.ctx.voice_client
        queue = get_queue(self.ctx.guild.id)
        if vc:
            vc.stop()
            queue.clear()
            await interaction.response.send_message("⏹ Canción parada y cola limpiada", ephemeral=True)
        else:
            await interaction.response.send_message("❌ No estoy conectado a un canal de voz", ephemeral=True)

# =======================
# 🎵 Música: Cogs
# =======================
class Music(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def play_song(self, ctx, song):
        vc = ctx.voice_client
        if not vc:
            return

        set_current_song(ctx.guild.id, song)
        lock = get_lock(ctx.guild.id)

        async with lock:
            mins, secs = divmod(song['duration'], 60)
            duracion_str = f"{mins:02d}:{secs:02d}"
            embed = discord.Embed(
                title=song['title'],
                url=song['url'],
                description=f"⏱ **Duración:** {duracion_str}\n🎤 **Pedido por:** {song['requester']}",
                color=discord.Color.green()
            )
            embed.set_thumbnail(url=song['thumbnail'])
            embed.set_footer(text=andaluzear("Vamos a poné temazo"))
            await ctx.send(embed=embed, view=MusicControl(self.bot, ctx))

            source = await discord.FFmpegOpusAudio.from_probe(song['audio_url'], method='fallback')
            # Es importante asegurarse de que el bot se desconecte si no hay canciones
            # al final, por lo que la gestión de `schedule_disconnect` se mueve aquí
            
            # Definimos el callback dentro de la función para que tenga acceso al contexto (ctx)
            def after_playing(error):
                coro = play_next(self.bot, ctx)
                # Ejecutar la coroutine en el bucle de eventos del bot
                asyncio.run_coroutine_threadsafe(coro, self.bot.loop)

            vc.play(source, after=after_playing)

    @commands.command(name="play", aliases=["p"])
    async def play(self, ctx, *, query: str):
        """Reproduce una canción o añade a la cola."""
        if not ctx.author.voice:
            await ctx.send("Tienes que estar en un canal de voz pa que te ponga musiquita, pisha.")
            return

        channel = ctx.author.voice.channel
        vc = ctx.voice_client

        if not vc:
            try:
                vc = await channel.connect()
            except asyncio.TimeoutError:
                await ctx.send("No me he podío conectar al canal de voz, miarma.")
                return

        if vc.channel.id != channel.id:
            await ctx.send("Ya estoy en otro canal, quillo. Entra tú en el mío o avísame allí.")
            return

        await ctx.send(f"Buscando `{query}`... espera un poco, armaíta.")

        try:
            song = await self.bot.loop.run_in_executor(
                None,
                functools.partial(self.search_youtube, query)
            )
        except Exception:
            await ctx.send("❌ Ha habío un error al buscar la canción. Inténtalo de nuevo, por favor.")
            return

        song['requester'] = ctx.author.display_name
        queue = get_queue(ctx.guild.id)

        if vc.is_playing() or vc.is_paused():
            queue.append(song)
            await ctx.send(f"➕ Añadida a la cola: **{song['title']}** pedía por **{song['requester']}**.")
        else:
            await self.play_song(ctx, song)

    def search_youtube(self, query):
        """Busca una canción en YouTube de forma síncrona."""
        ydl_opts = {
            'format': 'bestaudio/best',
            'noplaylist': True,
            'quiet': True,
            'default_search': 'ytsearch',
            'skip_download': True
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch:{query}", download=False)
            if 'entries' in info:
                info = info['entries'][0]
            return {
                'url': info['webpage_url'],
                'title': info['title'],
                'duration': info.get('duration', 0),
                'thumbnail': info.get('thumbnail', ''),
                'audio_url': info['url']
            }

    @commands.command(name="salta", aliases=["skip", "fuera"])
    async def skip_cmd(self, ctx):
        """Salta la canción actual."""
        if ctx.voice_client and (ctx.voice_client.is_playing() or ctx.voice_client.is_paused()):
            # La clave es llamar a vc.stop()
            ctx.voice_client.stop()
            await ctx.send("⏭ Saltando a la siguiente, quillo.")
        else:
            await ctx.send("❌ No hay ná sonando ahora mismo pa saltá, picha.")

    @commands.command(name="cola", aliases=["queue", "q"])
    async def queue_cmd(self, ctx):
        """Muestra las canciones en la cola."""
        queue = get_queue(ctx.guild.id)
        if not queue:
            await ctx.send("La cola está más vacía que la nevera de un tieso.")
        else:
            lista = "\n".join([
                f"{i+1}. {song['title']} ({song['duration']//60:02d}:{song['duration']%60:02d}) - pedía por {song['requester']}"
                for i, song in enumerate(queue)
            ])
            embed = discord.Embed(title="📜 Cola de canciones:", description=lista, color=discord.Color.blurple())
            await ctx.send(embed=embed)

    @commands.command(name="sonando", aliases=["np"])
    async def now_playing(self, ctx):
        """Muestra la canción que se está reproduciendo."""
        vc = ctx.voice_client
        current = current_song.get(ctx.guild.id)
        if not vc or not vc.is_playing() or not current:
            await ctx.send("❌ No hay ninguna canción sonando ahora mismo, illo.")
            return

        mins, secs = divmod(current['duration'], 60)
        duracion_str = f"{mins:02d}:{secs:02d}"
        embed = discord.Embed(
            title="🎶 Ahora suena:",
            description=f"**{current.get('title','')}**\n⏱ **Duración:** {duracion_str}\n**Pedido por:** {current.get('requester','')}",
            color=discord.Color.blurple()
        )
        embed.set_thumbnail(url=current['thumbnail'])
        await ctx.send(embed=embed, view=MusicControl(self.bot, ctx))

    @commands.command(name="bucle", aliases=["loop"])
    async def loop_cmd(self, ctx, mode: str = None):
        """Configura el modo bucle."""
        opciones = {"off", "one", "all"}
        if mode is None or mode not in opciones:
            await ctx.send("Usa: `!bucle off` (apagao), `!bucle one` (repite la misma), `!bucle all` (repite toda la cola)")
            return
        set_loop_mode(ctx.guild.id, mode)
        textos = {"off": "apagao", "one": "repitiendo la misma", "all": "repitiendo toda la cola"}
        await ctx.send(f"🔁 Modo bucle: {textos[mode]}")
        
    @commands.command(name="adios", aliases=["leave"])
    async def adios(self, ctx):
        """Desconecta el bot del canal de voz."""
        vc = ctx.voice_client
        if vc:
            await vc.disconnect()
            await ctx.send("👋 Me salgo de la llamada, illo.")
        else:
            await ctx.send("❌ No estoy en ningún canal de voz.")

async def setup(bot):
    await bot.add_cog(Music(bot))