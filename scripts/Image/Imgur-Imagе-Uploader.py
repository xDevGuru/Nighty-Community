@nightyScript(
    name="Imgur Image Uploader",
    author="Brembo.py",
    description="Upload images to Imgur (with automatic fallback host) via Discord command",
    usage="Command: [Prefix]uploadimg (attach or reply to an image)"
)
def imgur_uploader():
    import tempfile

    async def _resolve_attachment(ctx):
        if ctx.message.attachments:
            return ctx.message.attachments[0]
        ref = getattr(ctx.message, "reference", None)
        if ref and getattr(ref, "message_id", None):
            try:
                ref_msg = ref.resolved if isinstance(getattr(ref, "resolved", None), discord.Message) else await ctx.channel.fetch_message(ref.message_id)
                if ref_msg and ref_msg.attachments:
                    return ref_msg.attachments[0]
            except Exception:
                pass
        return None

    def _upload_sync(file_path, orig_name):
        try:
            with open(file_path, "rb") as f:
                r = requests.post(
                    "https://api.imgur.com/3/image",
                    headers={"Authorization": "Client-ID c5ecb1f6c519579", "User-Agent": "Mozilla/5.0"},
                    files={"image": (orig_name, f)},
                    timeout=15,
                )
            if r.status_code == 200:
                rdata = r.json()
                if rdata.get("success") and rdata.get("data", {}).get("link"):
                    return rdata["data"]["link"], None
        except Exception:
            pass

        try:
            with open(file_path, "rb") as f:
                r2 = requests.post(
                    "https://catbox.moe/user/api.php",
                    headers={"User-Agent": "Mozilla/5.0"},
                    data={"reqtype": "fileupload"},
                    files={"fileToUpload": (orig_name, f)},
                    timeout=20,
                )
            txt = (r2.text or "").strip()
            if r2.status_code == 200 and txt.startswith("http"):
                return txt, None
            return None, f"Upload host returned HTTP {r2.status_code}."
        except Exception as exc:
            return None, str(exc)

    @bot.command()
    async def uploadimg(ctx):
        attachment = await _resolve_attachment(ctx)
        if not attachment:
            await ctx.send("❌ Please attach an image (or reply to an image) to upload.")
            return

        status_msg = await ctx.send("⏳ Uploading image...")
        suffix = os.path.splitext(attachment.filename or "image.png")[1] or ".png"
        tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        tmp_path = tmp_file.name
        tmp_file.close()

        try:
            await attachment.save(tmp_path)
            url, err = await asyncio.to_thread(_upload_sync, tmp_path, attachment.filename or "image.png")
            if url:
                await status_msg.edit(content=f"```\n{url}\n```")
            else:
                await status_msg.edit(content=f"❌ Image upload failed: {err or 'Host unavailable'}")
        except Exception as e:
            await status_msg.edit(content=f"❌ Image upload failed: {e}")
        finally:
            try:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
            except Exception:
                pass

imgur_uploader()
