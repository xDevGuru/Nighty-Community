@nightyScript(
    name="Message Deleter",
    author="Polak",
    description="Automates the deletion of messages based on custom settings."
)
def msgdeleterar():
    import json

    def _get_prefix():
        try:
            return str((getConfigData() or {}).get("prefix", ".") or ".")
        except Exception:
            return "."

    jsonFilePath = os.path.join(getScriptsPath(), "scriptsettings", "arsettings.json")
    os.makedirs(os.path.dirname(jsonFilePath), exist_ok=True)

    current_bot_uid = int(getattr(getattr(bot, "user", None), "id", 0) or 0)
    default_data = {
        "yourId": current_bot_uid,
        "deleteInterval": 10,
        "blacklistedIds": [],
        "deleteEnabled": False,
    }

    if not os.path.exists(jsonFilePath):
        with open(jsonFilePath, "w", encoding="utf-8") as file:
            json.dump(default_data, file, indent=4)
        data = dict(default_data)
    else:
        try:
            with open(jsonFilePath, "r", encoding="utf-8") as file:
                data = json.load(file)
        except Exception:
            data = dict(default_data)

    state = {
        "yourId": int(data.get("yourId") or current_bot_uid),
        "deleteInterval": int(data.get("deleteInterval", 10)),
        "blacklisted_ids": list(data.get("blacklistedIds", [])),
        "deleteEnabled": bool(data.get("deleteEnabled", False)),
    }

    def _save_state():
        payload = {
            "yourId": state["yourId"],
            "deleteInterval": state["deleteInterval"],
            "blacklistedIds": state["blacklisted_ids"],
            "deleteEnabled": state["deleteEnabled"],
        }
        with open(jsonFilePath, "w", encoding="utf-8") as file:
            json.dump(payload, file, indent=4)

    @bot.listen()
    async def on_message(message):
        if not state["deleteEnabled"]:
            return
        channel = message.channel
        channel_name = (getattr(channel, "name", "") or "").lower()
        sender_guild_id = message.guild.id if message.guild else None
        if (
            "ticket" not in channel_name
            and "support" not in channel_name
            and message.author.id == state["yourId"]
            and sender_guild_id not in state["blacklisted_ids"]
        ):
            await asyncio.sleep(int(state["deleteInterval"]))
            try:
                await message.delete()
            except Exception:
                pass

    @bot.command(description="Toggle message deletion on or off")
    async def artoggle(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        state["deleteEnabled"] = not state["deleteEnabled"]
        _save_state()
        status = "enabled" if state["deleteEnabled"] else "disabled"
        await ctx.send(f"The automatic message deletion has been `{status}`.")

    @bot.command(usage="<seconds>", description="Set the interval for Anti-Report-deletion")
    async def arinterval(ctx, newInterval=None):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        if newInterval is None:
            await ctx.send("Interval not specified.")
            return
        try:
            val = int(newInterval)
            if val < 1:
                await ctx.send("Interval must be at least 1 second.")
                return
            state["deleteInterval"] = val
            _save_state()
            await ctx.send(f"Interval set to `{val}` seconds.")
        except ValueError:
            await ctx.send("**Invalid interval.** Please enter a `valid` number.")

    @bot.command(usage="<add|remove> <guildid>", description="Manage the Anti-Report blacklist")
    async def arblacklist(ctx, action=None, server_id=None):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        if action not in ["add", "remove"] or server_id is None:
            await ctx.send("**Usage:** `arblacklist <add|remove> <guildid>`")
            return
        try:
            sid = int(server_id)
            if action == "add":
                if sid not in state["blacklisted_ids"]:
                    state["blacklisted_ids"].append(sid)
                    _save_state()
                    await ctx.send(f"Server ID `{sid}` added to the blacklist.")
                else:
                    await ctx.send(f"Server ID `{sid}` is already in the blacklist.")
            else:
                if sid in state["blacklisted_ids"]:
                    state["blacklisted_ids"].remove(sid)
                    _save_state()
                    await ctx.send(f"Server ID `{sid}` removed from the blacklist.")
                else:
                    await ctx.send(f"Server ID `{sid}` is not in the blacklist.")
        except ValueError:
            await ctx.send("**Invalid server ID.** Please enter a `valid` number.")

    @bot.command(description="Change 'yourId' in the Anti-Report settings")
    async def archangeid(ctx, new_id=None):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        if new_id is None:
            await ctx.send("Please specify an ID. `Usage: archangeid <new_id>`")
            return
        try:
            uid = int(str(new_id).strip("<@!>"))
            state["yourId"] = uid
            _save_state()
            await ctx.send(f"ID has been updated to `{uid}`.")
        except ValueError:
            await ctx.send("**Invalid ID.** Please enter a `valid` number.")

    @bot.command(description="Display Anti-Report settings")
    async def arsettings(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        p = _get_prefix()
        lines = [
            "**Anti-Report Settings:**",
            f"Enabled: `{state['deleteEnabled']}`",
            f"Your ID: `{state['yourId']}`",
            f"Delete Interval: `{state['deleteInterval']}` Seconds",
        ]
        if state["blacklisted_ids"]:
            lines.append(f"Blacklist IDs ({len(state['blacklisted_ids'])}):")
            for bid in state["blacklisted_ids"]:
                server = bot.get_guild(bid)
                sname = server.name if server else "Unknown Server"
                lines.append(f"- `{bid}` ({sname})")
        else:
            lines.append("No blacklisted IDs.")
        lines.append(f"-# Use `{p}arhelp` for commands")
        msg = "\n".join(lines)
        for idx in range(0, len(msg), 1950):
            await ctx.send(msg[idx:idx + 1950])

    @bot.command(description="Displays a list of all Anti-Report commands")
    async def arhelp(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        p = _get_prefix()
        help_message = (
            "**Anti-Report Commands:**\n"
            f"- `{p}arhelp` - Displays this help message.\n"
            f"- `{p}artoggle` - Toggle automatic message deletion on or off.\n"
            f"- `{p}arinterval <seconds>` - Set the interval for message deletion.\n"
            f"- `{p}arblacklist <add|remove> <guildid>` - Manage the Anti-Report blacklist.\n"
            f"- `{p}archangeid <new_id>` - Change your ID in Anti-Report settings.\n"
            f"- `{p}arsettings` - Display current Anti-Report settings."
        )
        await ctx.send(help_message)

msgdeleterar()
