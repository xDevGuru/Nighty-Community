@nightyScript(
    name="Permanent Invite Link",
    author="ca0k",
    description="Script to create a permanent invite link without using the server's vanity URL",
    usage="Use (prefix)invite"
)
def permanentInviteLink():
    @bot.command()
    async def invite(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        guild = ctx.guild
        if guild is None:
            showToast(
                text="This command can only be used in a server.",
                type_="ERROR",
                title="Invite Error"
            )
            await ctx.send("❌ This command can only be used in a server.")
            return

        target_channel = guild.system_channel or next(
            (channel for channel in guild.text_channels if channel.permissions_for(guild.me).create_instant_invite), None
        )

        if not target_channel:
            showToast(
                text="No suitable channel found to create an invite.",
                type_="ERROR",
                title="Invite Error"
            )
            await ctx.send("❌ No suitable channel found with permission to create an invite.")
            return

        try:
            inv = await target_channel.create_invite(max_age=0, max_uses=0, unique=True)
            copied = False
            try:
                if pyperclip is not None:
                    pyperclip.copy(inv.url)
                    copied = True
            except Exception:
                pass

            showToast(
                text=f"Permanent invite link: {inv.url}" + (" (Copied to clipboard!)" if copied else ""),
                type_="SUCCESS",
                title="Invite Created"
            )
            await ctx.send(f"🔗 **Permanent Invite:** {inv.url}")
        except Exception as e:
            showToast(
                text=f"An error occurred: {e}",
                type_="ERROR",
                title="Invite Error"
            )
            await ctx.send(f"❌ Failed to create invite: {e}")

permanentInviteLink()
