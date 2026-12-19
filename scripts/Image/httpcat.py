@nightyScript(
    name="httpcat", 
    author="feketefh",
    description="Get a http.cat image.", 
    usage="[p]httpcat <http status code>"
)
def httpcat():
    @bot.command()
    async def httpcat(ctx, code: str):
        await ctx.message.delete()
        await ctx.send(f"https://http.cat/{code}")

httpcat()
