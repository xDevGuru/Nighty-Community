@nightyScript(
    name="ProxyScraperBot",
    author="Brembo.py",
    description="Scrape free proxy list from ProxyScrape API and attach proxies.txt.",
    usage="<p>proxylist"
)
def ProxyScraperBot():
    API_URL = "https://api.proxyscrape.com/v4/free-proxy-list/get?request=display_proxies&proxy_format=ipport&format=text&timeout=20000"
    OUTPUT_DIR = Path(getDataPath()) / "proxy"
    OUTPUT_FILE = OUTPUT_DIR / "proxies.txt"

    @bot.command()
    async def proxylist(ctx):
        try:
            OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
            response = await asyncio.to_thread(requests.get, API_URL, timeout=30)
            response.raise_for_status()
            proxies = [p.strip() for p in response.text.strip().splitlines() if p.strip()]
            if not proxies:
                await ctx.send("No proxies retrieved from API.")
                return
            formatted_proxies = [f"Proxy {i+1}: {proxy}" for i, proxy in enumerate(proxies)]
            with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
                f.write("\n".join(formatted_proxies))
            if os.path.exists(OUTPUT_FILE) and os.path.getsize(OUTPUT_FILE) > 0:
                await ctx.send(
                    f"✅ Proxy list ready (`proxies.txt`)\nTotal proxies: **{len(proxies)}**",
                    file=discord.File(OUTPUT_FILE, filename="proxies.txt")
                )
            else:
                await ctx.send("No proxies were saved or file is empty.")
        except requests.exceptions.RequestException as e:
            await ctx.send(f"Error fetching proxy list: {e}")
        except IOError as e:
            await ctx.send(f"Error writing proxy output: {e}")
        except Exception as e:
            await ctx.send(f"Unexpected error: {e}")

ProxyScraperBot()
