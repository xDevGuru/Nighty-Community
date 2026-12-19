@nightyScript(
    name="Universal Time Converter",
    author="ChatGPT, fixed by .yuhki",
    description="Enter a date/time and transform it so everyone sees it in their local Discord timezone",
    usage="(prefix)unixtime <YYYY-MM-DD HH:MM | DD.MM.YYYY [HH:MM]>"
)
def UniversalTimeConverter():
    def parse_datetime(input_str: str):
        cleaned = " ".join((input_str or "").strip().split())
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M",
            "%Y-%m-%d",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M",
            "%d.%m.%Y %H:%M:%S",
            "%d.%m.%Y %H:%M",
            "%d.%m.%Y",
            "%H:%M %d.%m.%Y",
            "%H:%M:%S %d.%m.%Y",
            "%Y/%m/%d %H:%M:%S",
            "%Y/%m/%d %H:%M",
            "%Y/%m/%d",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(cleaned, fmt)
            except ValueError:
                continue
        raise ValueError(
            "Invalid format! Accepted examples:\n"
            "- `2026-12-25` or `2026-12-25 12:00`\n"
            "- `25.12.2026` or `12:00 25.12.2026`"
        )

    @bot.command(name="unixtime")
    async def unixtime(ctx, *, date_time: str):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        try:
            local_time = parse_datetime(date_time)
            unix_time = int(local_time.timestamp())
            await ctx.send(f"Discord Formatted Time: <t:{unix_time}> (`<t:{unix_time}>`)")
        except ValueError as e:
            await ctx.send(f"Error: {str(e)}")

UniversalTimeConverter()
