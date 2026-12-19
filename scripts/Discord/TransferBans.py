@nightyScript(
    name="Transfer Bans",
    author="Luxed",
    description="Transfers all bans from one server to another.",
    usage="Use (prefix)transferbans (FromServerID) (ToServerID)"
)
def transferbans():
    @bot.command()
    async def transferbans(ctx, from_server_id: int, to_server_id: int):
        from_server = bot.get_guild(from_server_id)
        to_server = bot.get_guild(to_server_id)

        if from_server is None:
            showToast(
                text=f"Server with ID `{from_server_id}` not found.",
                type_="ERROR",
                title="TransferBans Error"
            )
            return

        if to_server is None:
            showToast(
                text=f"Server with ID `{to_server_id}` not found.",
                type_="ERROR",
                title="TransferBans Error"
            )
            return

        if not from_server.me.guild_permissions.ban_members:
            showToast(
                text=f"I don't have permission to view bans in `{from_server.name}`.",
                type_="ERROR",
                title="TransferBans Error"
            )
            return

        if not to_server.me.guild_permissions.ban_members:
            showToast(
                text=f"I don't have permission to ban members in `{to_server.name}`.",
                type_="ERROR",
                title="TransferBans Error"
            )
            return

        showToast(
            text=f"Starting to transfer bans from `{from_server.name}` to `{to_server.name}`...",
            type_="INFO",
            title="TransferBans Info"
        )

        successful_bans = 0

        try:
            async for ban_entry in from_server.bans():
                user = ban_entry.user
                reason = ban_entry.reason or "Transferred ban"

                try:
                    await to_server.ban(user, reason=reason)
                    successful_bans += 1
                except discord.Forbidden:
                    showToast(
                        text=f"Missing permissions to ban `{user}` in `{to_server.name}`.",
                        type_="ERROR",
                        title="TransferBans Error"
                    )
                except discord.HTTPException as e:
                    showToast(
                        text=f"Failed to ban `{user}` due to `{e}`.",
                        type_="ERROR",
                        title="TransferBans Error"
                    )
        except discord.Forbidden:
            showToast(
                text=f"Missing permissions to retrieve bans from `{from_server.name}`.",
                type_="ERROR",
                title="TransferBans Error"
            )
            return
        except discord.HTTPException as e:
            showToast(
                text=f"Failed to retrieve bans due to `{e}`.",
                type_="ERROR",
                title="TransferBans Error"
            )
            return

        showToast(
            text=f"Transfer completed! Successfully transferred `{successful_bans}` ban(s) from `{from_server.name}` to `{to_server.name}`.",
            type_="SUCCESS",
            title="TransferBans Success"
        )

transferbans()