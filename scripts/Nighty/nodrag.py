@nightyScript(
    name="Anti Drag",
    author="Wraith",
    description="Drag's you back to your previous voice channel if you are dragged.", 
    usage="Enable/Disable Script"
)
def antiDrag():
    moving = False

    @bot.listen("on_voice_state_update")
    async def onDrag(member, before, after):
        nonlocal moving

        if member.id != bot.user.id:
            return

        if not member.guild.me.guild_permissions.move_members:
            print("You dont have permission to drag yourself.", type_="ERROR")
            return            

        if before.channel and after.channel:
                if moving:
                    return

                try:
                    moving = True
                    print(f"You were dragged to {after.channel.name}, dragging back to {before.channel.name}.", type_="SUCCESS")
                    await member.move_to(before.channel)
                    await asyncio.sleep(0.5)
                    moving = False
                except discord.HTTPException as er:
                    print(f"Error?: {er}", type_="ERROR")
antiDrag()