@nightyScript(
    name="Check if User is in a Voice Call",
    author="Polak",
    description="Check if a friend is in a voice channel.",
    usage="checkvc <@user>"
)
def CheckIfUserInVoiceCall():
    @bot.command(usage="[Mention/ID]", description="Check if a friend is in a voice channel")
    async def checkvc(ctx, friend: discord.User):
        try:
            await ctx.message.delete()
        except:
            pass
        
        friend_user = await bot.fetch_user(friend.id)
        
        for guild in bot.guilds:
            member = guild.get_member(friend_user.id)
            if member is not None and member.voice is not None:
                vc_mention = f"<#{member.voice.channel.id}>"
                vc_link = f"https://discord.com/channels/{guild.id}/{member.voice.channel.id}"
                message = await ctx.send(f"> **{friend_user.mention} is connected to {vc_mention} in ({guild.name}). [Voice Channel Link]({vc_link})**")
                await asyncio.sleep(15)
                await message.delete()
                return
        
        message = await ctx.send(f"> **{friend_user.mention} is not in any voice channel!**")
        await asyncio.sleep(15)
        await message.delete()

CheckIfUserInVoiceCall()