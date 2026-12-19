@nightyScript(
    name="Speedtest",
    author="Boredom",
    description="Run a network speed test and display results in an embed.",
    usage="<p>speedtest"
)
def speedtest_script():
    import time
    import random
    import string
    import aiohttp
    import asyncio
    import textwrap
    from datetime import datetime

    def debug_log(message, type_="INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [SPEEDTEST] [{type_}] {message}", type_=type_)

    # Balanced public test sizes (512 KB + 2 MB down, 256 KB + 1 MB up) so even slower lines complete in ~10-25s without hitting 300s timeouts
    TEST_URLS = [
        "https://speed.cloudflare.com/__down?bytes=524288",
        "https://speed.cloudflare.com/__down?bytes=2097152",
    ]
    UPLOAD_URL = "https://speed.cloudflare.com/__up"
    PING_URL = "https://www.cloudflare.com/cdn-cgi/trace"

    @bot.command(name="speedtest", description="Run a network speed test")
    async def speedtest_command(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        status_msg = await ctx.send("🔄 Running speed test, please wait...")

        try:
            results = await run_speed_test()
            current_private = getConfigData().get("private")
            updateConfigData("private", False)
            try:
                title = "📶 Network Speed Test Results"
                content = textwrap.dedent(f"""
                    ⏱️ **Ping**: {results['ping']} ms
                    ⬇️ **Download**: {results['download']} Mbps
                    ⬆️ **Upload**: {results['upload']} Mbps

                    ℹ️ Test completed at {datetime.now().strftime('%H:%M:%S')}
                """).strip()
                await forwardEmbedMethod(
                    channel_id=ctx.channel.id,
                    content=content,
                    title=title
                )
            finally:
                updateConfigData("private", current_private)

            try:
                await status_msg.delete()
            except Exception:
                pass
        except Exception as e:
            err_txt = f"{type(e).__name__}: {e}" if str(e) else type(e).__name__
            debug_log(f"Error during speed test: {err_txt}", type_="ERROR")
            try:
                await status_msg.edit(content=f"❌ Error running speed test: {err_txt}")
            except Exception:
                await ctx.send(f"❌ Error running speed test: {err_txt}")

    async def measure_ping():
        ping_times = []
        timeout = aiohttp.ClientTimeout(total=10, sock_read=8)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            for _ in range(3):
                start_time = time.time()
                async with session.get(PING_URL) as response:
                    await response.text()
                    end_time = time.time()
                ping_times.append((end_time - start_time) * 1000)
                await asyncio.sleep(0.3)
        return round(sum(ping_times) / len(ping_times), 2)

    async def measure_download_speed():
        download_speeds = []
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        timeout = aiohttp.ClientTimeout(total=30, sock_read=15)
        async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
            for url in TEST_URLS:
                start_time = time.time()
                byte_count = 0
                try:
                    async with session.get(url) as response:
                        async for chunk in response.content.iter_chunked(65536):
                            byte_count += len(chunk)
                            if (time.time() - start_time) >= 15 and byte_count >= 131072:
                                break
                except asyncio.TimeoutError:
                    if byte_count < 65536:
                        raise
                duration = max(0.001, time.time() - start_time)
                speed_mbps = (byte_count * 8) / 1_000_000 / duration
                download_speeds.append(speed_mbps)
        return round(sum(download_speeds) / len(download_speeds), 2)

    async def measure_upload_speed():
        upload_speeds = []
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        timeout = aiohttp.ClientTimeout(total=30, sock_read=15)
        test_sizes = [262_144, 1_048_576]
        async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
            for size in test_sizes:
                payload = ("NightySpeedtest0123456789" * ((size // 25) + 1))[:size].encode()
                start_time = time.time()
                async with session.post(UPLOAD_URL, data=payload) as response:
                    await response.read()
                    end_time = time.time()
                duration = max(0.001, end_time - start_time)
                speed_mbps = (size * 8) / 1_000_000 / duration
                upload_speeds.append(speed_mbps)
        return round(sum(upload_speeds) / len(upload_speeds), 2)

    async def run_speed_test():
        debug_log("Starting speed test")
        debug_log("Measuring ping")
        ping = await measure_ping()
        debug_log(f"Ping: {ping} ms")
        debug_log("Measuring download speed")
        download = await measure_download_speed()
        debug_log(f"Download: {download} Mbps")
        debug_log("Measuring upload speed")
        upload = await measure_upload_speed()
        debug_log(f"Upload: {upload} Mbps")
        return {"ping": ping, "download": download, "upload": upload}

    debug_log("Speedtest script initialized")

speedtest_script()
