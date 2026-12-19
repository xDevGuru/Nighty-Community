@nightyScript(
    name="TikTok Downloader",
    author="Brembo.py",
    description="A simple downloader for TikTok videos.",
    usage="Prefix: downtiktok <link>"
)
def tiktok_downloader():
    import tempfile
    from urllib.parse import urljoin

    def _download_tiktok_sync(target_url):
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        last_err = "Failed to retrieve the video. Please check the link."
        for attempt in range(2):
            try:
                resp = requests.get("https://www.tikwm.com/api/", params={"url": target_url}, headers=headers, timeout=15)
                if resp.status_code != 200:
                    last_err = f"TikTok API returned HTTP {resp.status_code}."
                    continue
                payload = resp.json()
                info = payload.get("data")
                if not isinstance(info, dict):
                    msg = payload.get("msg") or last_err
                    if "limit" in str(msg).lower() and attempt == 0:
                        time.sleep(1.2)
                        continue
                    return None, msg
                candidates = []
                for key in ("play", "hdplay", "wmplay"):
                    raw_u = info.get(key)
                    if raw_u:
                        candidates.append(urljoin("https://www.tikwm.com/", str(raw_u)))
                for vid_url in candidates:
                    try:
                        vr = requests.get(vid_url, headers=headers, timeout=25)
                        ct = (vr.headers.get("Content-Type") or "").lower()
                        content = vr.content or b""
                        if vr.status_code == 200 and len(content) >= 2048 and not ct.startswith(("text/", "application/json")):
                            return content, None
                    except Exception:
                        continue
                last_err = "Downloaded video payload was empty or blocked by CDN."
            except Exception as exc:
                last_err = str(exc)
        return None, last_err

    @bot.command()
    async def downtiktok(ctx, url: str):
        status_msg = await ctx.send("🔄 Downloading video...")
        tmp_path = None
        try:
            video_bytes, err = await asyncio.to_thread(_download_tiktok_sync, url.strip())
            if not video_bytes:
                await status_msg.edit(content=f"❌ {err}")
                return
            if len(video_bytes) > 24 * 1024 * 1024:
                await status_msg.edit(content="❌ Video exceeds Discord's upload size limit.")
                return
            tf = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
            tmp_path = tf.name
            tf.write(video_bytes)
            tf.close()
            try:
                await status_msg.delete()
            except Exception:
                pass
            dfile = discord.File(tmp_path, filename="tiktok_video.mp4")
            try:
                await ctx.send("✅ Video downloaded!", file=dfile)
            finally:
                try:
                    dfile.close()
                except Exception:
                    pass
        except Exception as e:
            try:
                await status_msg.edit(content=f"❌ Error: {e}")
            except Exception:
                await ctx.send(f"❌ Error: {e}")
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

tiktok_downloader()
