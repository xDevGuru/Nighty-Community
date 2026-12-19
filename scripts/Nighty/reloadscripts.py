@bot.command(aliases=["reloadscript", "rs"], description="Reload all installed Nighty scripts")
async def reloadscripts(ctx):
    try:
        await ctx.message.delete()
    except discord.NotFound:
        pass
    reloadScripts()
    await ctx.send("```ini\n [ Nighty ] Scripts reloaded!```", delete_after=5)
