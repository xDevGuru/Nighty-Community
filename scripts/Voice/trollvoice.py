@nightyScript(
    name="Troll Voice Move",
    author="Luxed",
    description="Moves a user between voice channels repeatedly.",
    usage="Use (prefix)trollvoicemove (UserID or @Mention) (Number of times to move) | Use (prefix)trollvoicestop to stop."
)
def troll_voice_move():
    active_trolls = {}

    @bot.command()
    async def trollvoicemove(ctx, user: discord.User, times: int):
        await ctx.message.delete()  

        if ctx.guild is None:  
            showToast(
                text="This command can only be used in a server.",
                type_="ERROR",
                title="TrollVoiceMove Error"
            )
            return

        guild = ctx.guild
        user_id = user.id

        member = guild.get_member(user_id)
        if member is None:
            showToast(
                text=f"User `{user.name}` is not in this server.",
                type_="ERROR",
                title="TrollVoiceMove Error"
            )
            active_trolls.pop(user_id, None)
            return

        if member.voice is None:
            showToast(
                text=f"User `{user.name}` is not in a voice channel.",
                type_="ERROR",
                title="TrollVoiceMove Error"
            )
            active_trolls.pop(user_id, None)
            return

        afk_channel = guild.afk_channel
        channels = [ch for ch in guild.voice_channels if ch != afk_channel]
        if len(channels) < 2:
            showToast(
                text="Not enough valid voice channels to troll.",
                type_="ERROR",
                title="TrollVoiceMove Error"
            )
            active_trolls.pop(user_id, None)
            return

        if user_id in active_trolls:
            showToast(
                text=f"User `{user.name}` is already being trolled.",
                type_="INFO",
                title="TrollVoiceMove Info"
            )
            return

        active_trolls[user_id] = True
        showToast(
            text=f"Starting to troll `{user.name}` by moving them {times} times.",
            type_="INFO",
            title="TrollVoiceMove Info"
        )

        try:
            for _ in range(times):
                if not active_trolls[user_id]:
                    break
                current_channel = member.voice.channel
                next_channel = random.choice([ch for ch in channels if ch != current_channel])
                await member.move_to(next_channel)
                await asyncio.sleep(1)  
        except discord.Forbidden:
            showToast(
                text="Missing permissions to move the user.",
                type_="ERROR",
                title="TrollVoiceMove Error"
            )
        except discord.HTTPException as e:
            showToast(
                text=f"Failed to move user due to `{e}`.",
                type_="ERROR",
                title="TrollVoiceMove Error"
            )
        finally:
            active_trolls.pop(user_id, None)
            showToast(
                text=f"Finished trolling `{user.name}`.",
                type_="SUCCESS",
                title="TrollVoiceMove Success"
            )

    @bot.command()
    async def trollvoicestop(ctx, user: discord.User = None):
        await ctx.message.delete()  

        if ctx.guild is None:  
            showToast(
                text="This command can only be used in a server.",
                type_="ERROR",
                title="TrollVoiceMove Error"
            )
            return

        if user is None:
            if not active_trolls:
                showToast(
                    text="No users are currently being trolled.",
                    type_="INFO",
                    title="TrollVoiceMove Info"
                )
                return

            active_trolls.clear()  
            showToast(
                text="Stopped trolling all users.",
                type_="SUCCESS",
                title="TrollVoiceMove Success"
            )
            return

        user_id = user.id
        if user_id not in active_trolls:
            showToast(
                text=f"User `{user.name}` is not currently being trolled.",
                type_="INFO",
                title="TrollVoiceMove Info"
            )
            return

        active_trolls[user_id] = False
        showToast(
            text=f"Stopped trolling `{user.name}`.",
            type_="SUCCESS",
            title="TrollVoiceMove Success"
        )

    @bot.listen()
    async def on_command_error(ctx, error):
        await ctx.message.delete() 

        if isinstance(error, commands.BadArgument):
            showToast(
                text="Invalid argument. Make sure to mention the user (@User) or provide a valid user ID and the number of moves.",
                type_="ERROR",
                title="TrollVoiceMove Error"
            )
        elif isinstance(error, commands.MissingRequiredArgument):
            showToast(
                text=f"Missing argument(s) | {str(error)}",
                type_="ERROR",
                title="TrollVoiceMove Error"
            )
        else:
            raise error  

troll_voice_move()