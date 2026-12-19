@nightyScript(
        name="Hi toast", 
        author="nes", 
        description="script that says hello in toast notification", 
        usage="Use (prefix)hi"
)
def hiToast():
    @bot.command()
    async def hi(ctx):
        await ctx.message.delete()
        showToast(
            text=f"Script test", 
            type_="SUCCESS", 
            title="Hi"
        )

hiToast()