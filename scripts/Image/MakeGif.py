@nightyScript(
    name="MakeGif",
    author="feketefh",
    description="Make a gif with this simple command.", 
    usage="[p]mkgif <gif length in sec> <text - optional> | attach an image/video - optional"
)
def MakeGif():
    import asyncio
    import discord
    import os
    import subprocess
    import tempfile
    from io import BytesIO
    from PIL import Image, ImageDraw, ImageFont

    def _measure_text(text, font):
        probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
        bbox = probe.multiline_textbbox((0, 0), text, font=font)
        return (bbox[2] - bbox[0], bbox[3] - bbox[1])

    def _load_font(font_path, size):
        try:
            return ImageFont.truetype(font_path, size=size)
        except Exception:
            return ImageFont.load_default()

    @bot.command()
    async def mkgif(ctx, length: int, *, text: str = ""):
        try:
            await ctx.message.delete()

            if not (1 <= length <= 10):
                return await ctx.send("Error: GIF length must be between 1 and 10 seconds.")

            gif_bytes = None
            loop = asyncio.get_running_loop()

            if ctx.message.attachments:
                attachment = ctx.message.attachments[0]
                file_format = attachment.filename.split(".")[-1].lower()
                image_formats = {"png", "jpg", "jpeg", "webp"}
                video_formats = {"mp4", "mkv", "mov", "webm", "gif"}

                file_bytes = BytesIO(await attachment.read())

                if file_format in image_formats:
                    gif_bytes = await loop.run_in_executor(None, process_image, file_bytes, text, length)
                elif file_format in video_formats:
                    gif_bytes = await loop.run_in_executor(None, process_video, file_bytes, text, length)
                else:
                    return await ctx.send("Error: Unsupported file format.")
            else:
                gif_bytes = await loop.run_in_executor(None, create_black_screen_gif, text, length)

            if gif_bytes:
                await ctx.send(file=discord.File(gif_bytes, filename="output.gif"))
            else:
                await ctx.send("Error: Failed to generate GIF.")
        except Exception as e:
            await ctx.send(f"Error: {e}")

    def wrap_text(text, font, max_width):
        wrapped_lines = []
        words = str(text or "").split(" ")
        line = ""
        for word in words:
            test_line = line + " " + word if line else word
            text_width, _ = _measure_text(test_line, font)
            if text_width <= max_width or not line:
                line = test_line
            else:
                wrapped_lines.append(line)
                line = word
        if line:
            wrapped_lines.append(line)
        return "\n".join(wrapped_lines)

    def adjust_text(text, font_path, max_width, max_height):
        font_size = max(14, min(48, max_height // 2))
        font = _load_font(font_path, font_size)
        wrapped = wrap_text(text, font, max_width)
        while font_size > 10:
            tw, th = _measure_text(wrapped, font)
            if tw <= max_width and th <= max_height:
                break
            font_size -= 2
            font = _load_font(font_path, font_size)
            wrapped = wrap_text(text, font, max_width)
        return wrapped, font

    def process_image(image_bytes, text, length):
        try:
            image = Image.open(image_bytes).convert("RGB")
            width, height = image.size

            if text:
                text_height = max(40, height // 5)
                new_image = Image.new("RGB", (width, height + text_height), "white")
                new_image.paste(image, (0, text_height))

                draw = ImageDraw.Draw(new_image)
                wrapped_text, font = adjust_text(text, "arial.ttf", width - 20, text_height - 10)
                tw, th = _measure_text(wrapped_text, font)
                text_position = ((width - tw) // 2, (text_height - th) // 2)
                draw.multiline_text(text_position, wrapped_text, font=font, fill="black", align="center")
            else:
                new_image = image

            gif_bytes = BytesIO()
            new_image.save(gif_bytes, format="GIF", duration=length * 1000, loop=0)
            gif_bytes.seek(0)
            return gif_bytes
        except Exception as e:
            print(f"Error processing image: {e}")
            return None

    def create_black_screen_gif(text, length):
        try:
            width, height = 500, 500
            image = Image.new("RGB", (width, height), "black")
            if text:
                draw = ImageDraw.Draw(image)
                wrapped_text, font = adjust_text(text, "arial.ttf", width - 40, height - 40)
                tw, th = _measure_text(wrapped_text, font)
                text_position = ((width - tw) // 2, (height - th) // 2)
                draw.multiline_text(text_position, wrapped_text, font=font, fill="white", align="center")

            gif_bytes = BytesIO()
            image.save(gif_bytes, format="GIF", duration=length * 1000, loop=0)
            gif_bytes.seek(0)
            return gif_bytes
        except Exception as e:
            print(f"Error creating black screen GIF: {e}")
            return None

    def process_video(video_bytes, text, length):
        try:
            tmp_dir = tempfile.gettempdir()
            temp_video_path = os.path.join(tmp_dir, "nighty_mkgif_in.mp4")
            output_gif_path = os.path.join(tmp_dir, "nighty_mkgif_out.gif")
            with open(temp_video_path, "wb") as f:
                f.write(video_bytes.getbuffer())

            if text:
                safe_txt = str(text).replace("'", "")
                ffmpeg_cmd = [
                    "ffmpeg", "-y", "-t", str(length), "-i", temp_video_path,
                    "-vf", f"fps=10,scale=500:-1:flags=lanczos,drawtext=text='{safe_txt}':x=(w-text_w)/2:y=(h-text_h)-10:fontsize=30:fontcolor=white",
                    "-loop", "0", output_gif_path
                ]
            else:
                ffmpeg_cmd = [
                    "ffmpeg", "-y", "-t", str(length), "-i", temp_video_path,
                    "-vf", "fps=10,scale=500:-1:flags=lanczos",
                    "-loop", "0", output_gif_path
                ]

            subprocess.run(ffmpeg_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            gif_bytes = BytesIO()
            with open(output_gif_path, "rb") as f:
                gif_bytes.write(f.read())
            gif_bytes.seek(0)
            return gif_bytes
        except Exception as e:
            print(f"Error processing video: {e}")
            return None

MakeGif()
