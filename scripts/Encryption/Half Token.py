@nightyScript(
    name="Half Token",
    author="Imperf3ct",
    description="Generate users half token.", 
    usage="halftoken @user"
)
def HalfTokenScript():
    @bot.command(name="halftoken", description="Get the half token of an user")
    async def halftoken(ctx, user: discord.User = None):
        await ctx.message.delete()
        if not user:
            return await ctx.send("⚠️ Please mention a user.", delete_after=10)
        half_token = b64encode(str(user.id).encode('ascii')).decode('ascii')
        
        await ctx.send(f"> {user.mention}'s half token: `{half_token}`")

HalfTokenScript()
