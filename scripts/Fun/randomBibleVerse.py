@nightyScript(
    name="Random bible verse", 
    author="nes",
    description="Get random bible verse.", 
    usage=".verse"
)
def randomBibleVerse():
    @bot.command(description="Get random bible verse")
    async def verse(ctx):
        await ctx.message.delete()
        response = requests.get("https://bible-api.com/data/kjv/random")
        data = response.json()
        random_verse = f'{data["random_verse"]["text"]}\n> -# {data["random_verse"]["book"]} {data["random_verse"]["chapter"]}:{data["random_verse"]["verse"]} ({data["translation"]["identifier"].upper()}'.replace("\n\n", "\n")
        await ctx.send(random_verse)

randomBibleVerse()
