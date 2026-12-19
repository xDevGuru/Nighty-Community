@nightyScript(
    name="yepee",
    author="fektefh",
    description="yepee, animation", 
    usage="[p]yepee"
)
def yepee_():
    @bot.command()
    async def yepee(ctx):
        updates = ["y", "ye", "yep", "yepe", "yepee", "yepeee", "yepeeee", "yepeeeee", "yepeeeeee", "yepeeeeeee", "yepeeeeeeee", "yepeeeeeeeee", "yepeeeeeeeeee"]

        msg = await ctx.send("** **")

        for update in updates:
            await asyncio.sleep(1)
            await msg.edit(content=f"**{update}**")

yepee_()
