@nightyScript(
    name="Inspiring quote",
    author="_fxd.",
    description="Fetches a random inspiring quote.",
    usage="quote"
)
def QuoteScript():
    import aiohttp

    async def _fetch_quote():
        endpoints = (
            ("https://dummyjson.com/quotes/random", lambda d: (d.get("quote"), d.get("author"))),
            ("https://zenquotes.io/api/random", lambda d: (d[0].get("q"), d[0].get("a")) if isinstance(d, list) and d else (None, None)),
        )
        timeout = aiohttp.ClientTimeout(total=10)
        headers = {"User-Agent": "Mozilla/5.0"}
        async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
            for url, parser in endpoints:
                try:
                    async with session.get(url) as response:
                        if response.status == 200:
                            data = await response.json(content_type=None)
                            q_text, q_author = parser(data)
                            if q_text:
                                return q_text.strip(), (q_author or "Unknown").strip()
                except Exception:
                    continue
        return None, None

    @bot.command()
    async def quote(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        quote_text, quote_author = await _fetch_quote()
        if quote_text:
            await ctx.send(f"**{quote_text}**\n-# {quote_author}")
        else:
            await ctx.send("❌ **Failed to fetch a quote. Try again later.**")

QuoteScript()
