@nightyScript(
    name="ISS location fetcher",
    author="_fxd.",
    description="Fetches the current ISS location.",
    usage="iss"
)
def IssLocationScript():
    import aiohttp
    import asyncio

    @bot.command()
    async def iss(ctx):
        await ctx.message.delete()

        fetching = await ctx.send("🔄 Fetching ISS location data...")
        
        await asyncio.sleep(1)

        api_url = "http://api.open-notify.org/iss-now.json"

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(api_url) as response:
                    if response.status == 200:
                        data = await response.json()

                        latitude = float(data['iss_position']['latitude'])
                        longitude = float(data['iss_position']['longitude'])
                        timestamp = data['timestamp']

                        latitude_str = f"{abs(latitude)}° {'N' if latitude >= 0 else 'S'}"
                        longitude_str = f"{abs(longitude)}° {'E' if longitude >= 0 else 'W'}"

                        google_maps_link = f"https://www.google.com/maps?q={latitude},{longitude}"

                        timestamp = f"<t:{timestamp}:R>"

                        message = (
                            f"# Current ISS Location \n"
                            f"- Latitude: {latitude_str}\n"
                            f"- Longitude: {longitude_str}\n"
                            f"- Timestamp: {timestamp}\n"
                            f"- [View on Google Maps]({google_maps_link})"
                        )

                        await fetching.edit(content=message)
                    else:
                        await fetching.edit(content="❌ **Failed to fetch location. Try again later.**")

        except Exception as e:
            await fetching.edit(content=f"❌ **Error occurred: {str(e)}**")

                    
IssLocationScript()
