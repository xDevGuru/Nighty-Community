@nightyScript(
    name="Dice",
    author="ohhq",
    description="A quick script to roll a dice (1-6) with Discord reply and toast notification",
    usage="Use (prefix)dice"
)
def RandomNbm():
    @bot.command()
    async def dice(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        nbm = random.randint(1, 6)
        showToast(
            text=f"{nbm}",
            type_="SUCCESS",
            title="Dice rolled a"
        )
        await ctx.send(f"🎲 Rolled a **{nbm}**!")

RandomNbm()
