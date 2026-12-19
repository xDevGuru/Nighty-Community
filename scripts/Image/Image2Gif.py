import requests
import os
from PIL import Image
from discord.ext import commands

@nightyScript(
    name="Image to Gif",
    author="DeFirestarRX",
    description="Attach images to the message to convert them to a gif!",
    usage="I2G <attachments go here>"
)
def Image2Gif():
    import io
    import tempfile

    if bot.get_command("I2G"):
        bot.remove_command("I2G")

    def _build_gif_sync(frame_paths, out_path):
        opened = []
        try:
            for fp in frame_paths:
                im = Image.open(fp).convert("RGBA")
                opened.append(im)
            if not opened:
                return False
            base_size = opened[0].size
            frames = [im if im.size == base_size else im.resize(base_size) for im in opened]
            frames[0].save(
                out_path,
                save_all=True,
                append_images=frames[1:],
                duration=200,
                loop=0,
                disposal=2,
            )
            return True
        finally:
            for im in opened:
                try:
                    im.close()
                except Exception:
                    pass

    @bot.command(usage="I2G <attachments go here>", description="Convert images to a gif")
    async def I2G(ctx):
        if not ctx.message.attachments:
            await ctx.send("Please attach images to convert.")
            return

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
            frame_paths = []
            for idx, attachment in enumerate(ctx.message.attachments):
                try:
                    raw_path = os.path.join(tmpdir, f"frame_{idx}_{os.path.basename(attachment.filename or 'img.png')}")
                    await attachment.save(raw_path)
                    frame_paths.append(raw_path)
                except Exception:
                    resp = await asyncio.to_thread(requests.get, attachment.url, timeout=15)
                    if resp.status_code == 200:
                        raw_path = os.path.join(tmpdir, f"frame_{idx}.png")
                        with open(raw_path, "wb") as f:
                            f.write(resp.content)
                        frame_paths.append(raw_path)

            if not frame_paths:
                await ctx.send("Failed to download any valid images.")
                return

            gif_path = os.path.join(tmpdir, "I2G.gif")
            ok = await asyncio.to_thread(_build_gif_sync, frame_paths, gif_path)
            if not ok:
                await ctx.send("Failed to build GIF from attachments.")
                return

            try:
                await ctx.message.delete()
            except Exception:
                pass

            with open(gif_path, "rb") as gf:
                gif_bytes = gf.read()
            await ctx.send(file=discord.File(io.BytesIO(gif_bytes), "I2G.gif"))

Image2Gif()
