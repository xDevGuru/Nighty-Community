@nightyScript(
    name="typewrite",
    author="feketefh",
    description="This script will print your message with typewriter animation", 
    usage="[p]typewrite {message}"
)
def typewrite():
    @bot.command()
    async def typewrite(ctx, *, message):
        await ctx.message.delete()
        msg = await ctx.send('_')
        current_text = ''
        
        for char in message:
            current_text += char
            await msg.edit(content=current_text + '▌')
            await asyncio.sleep(0.25)
        
        await msg.edit(content=current_text)

typewrite()
