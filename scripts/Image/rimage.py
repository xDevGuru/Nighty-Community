@nightyScript(
    name="RandomImages",
    author="feketefh",
    description="A script to get random/dog/cat etc..", 
    usage="[prefix]rimage - Get a random image\n[prefix]rdog - Get a random image of a dog\n[prefix]rcat - Get a random image of a cat\n[prefix]rcapybara - Get a random image of a capybara\n[prefix]rfox - Get a random image of a fox\n[prefix]rkoala - Get a random image of a koala\n[prefix]rkangaroo - Get a random image of a kangaroo\n[prefix]rwhale - Get a random image of a whale\n[prefix]rpanda - Get a random image of a panda\n[prefix]rredpanda - Get a random image of a red panda"
)
def RandomImage():
    import requests

    @bot.command()
    async def rimage(ctx):
        await ctx.message.delete()
        r = requests.get("https://picsum.photos/300/300")
        await ctx.send(r.url)

    @bot.command()
    async def rdog(ctx):
        await ctx.message.delete()
        r = requests.get("https://dog.ceo/api/breeds/image/random")
        await ctx.send(r.json()["message"])
    
    @bot.command()
    async def rcat(ctx):
        await ctx.message.delete()
        r = requests.get("https://api.thecatapi.com/v1/images/search")
        await ctx.send(r.json()[0]["url"])

    @bot.command()
    async def rcapybara(ctx):
        await ctx.message.delete()
        await ctx.send("https://api.capy.lol/v1/capybara")

    @bot.command()
    async def rfox(ctx):
        await ctx.message.delete()
        r = requests.get("https://randomfox.ca/floof/")
        await ctx.send(r.json()["image"])

    @bot.command()
    async def rbird(ctx):
        await ctx.message.delete()
        r = requests.get("https://api.some-random-api.com/animal/bird")
        await ctx.send(r.json()["image"])

    @bot.command()
    async def rpanda(ctx):
        await ctx.message.delete()
        r = requests.get("https://api.some-random-api.com/animal/panda")
        await ctx.send(r.json()["image"])

    @bot.command()
    async def rredpanda(ctx):
        await ctx.message.delete()
        r = requests.get("https://api.some-random-api.com/animal/red_panda")
        await ctx.send(r.json()["image"])
    
    @bot.command()
    async def rracoon(ctx):
        await ctx.message.delete()
        r = requests.get("https://api.some-random-api.com/animal/racoon")
        await ctx.send(r.json()["image"])
    
    @bot.command()
    async def rkoala(ctx):
        await ctx.message.delete()
        r = requests.get("https://api.some-random-api.com/animal/koala")
        await ctx.send(r.json()["image"])

    @bot.command()
    async def rwhale(ctx):
        await ctx.message.delete()
        r = requests.get("https://api.some-random-api.com/animal/whale")
        await ctx.send(r.json()["image"])

    @bot.command()
    async def rkangaroo(ctx):
        await ctx.message.delete()
        r = requests.get("https://api.some-random-api.com/animal/kangaroo")
        await ctx.send(r.json()["image"])


RandomImage()
