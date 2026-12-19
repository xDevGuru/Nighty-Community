@nightyScript(
    name="GhostPingRole",
    author="glowx",
    description="Ghostping a role",
    usage="[p]gprole"
)

def GhostPingRole():
    @bot.command()
    async def gprole(ctx):
        await ctx.message.delete()
        
GhostPingRole()