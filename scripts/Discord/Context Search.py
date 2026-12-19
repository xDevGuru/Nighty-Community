@nightyScript(
    name="Context Search",
    author="zmni",
    description="Monitors specific words in your specified channels.",
    usage="[p]csearch [on|off] | [p]csearch_add <words> <target>"
)
def ContextSearch():
    settings = {
        "toggle": True,
        "words": ["example", "test"],
        "targets": []
    }

    def nightyNotify(text, *, title=None, type="INFO", url=None, channel=None, message=None, details=None, toast=True):
        sendAppNotification(details or text, type_=type, discord_url=url, channel=channel, message=message)
        if toast:
            showToast(title=title if not channel else title + f" - {getChannelInfo(channel)}", text=text, type_=type, url=url, details=details)

    nightyNotify("Context Search running!", title="Context Search", type="SUCCESS", details="Initialised successfully.")

    @bot.command()
    async def csearch(ctx, toggle: str = None):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        if toggle is not None:
            if toggle.lower() in ["on", "off"]:
                settings["toggle"] = toggle.lower() == "on"
                status_msg = f"Context Search has been turned **{'ON' if settings['toggle'] else 'OFF'}**."
                nightyNotify(status_msg, title="Context Search", type="SUCCESS")
                await ctx.send(status_msg)
            else:
                nightyNotify("Invalid toggle value. Use 'on' or 'off'.", title="Context Search", type="ERROR")
                await ctx.send("Usage: `csearch [on|off]`")
        else:
            words_str = ", ".join(settings["words"]) if settings["words"] else "None"
            targets_str = ", ".join(str(t) for t in settings["targets"]) if settings["targets"] else "None"
            status_msg = f"Context Search is currently **{'ON' if settings['toggle'] else 'OFF'}**.\n- **Words:** {words_str}\n- **Targets:** {targets_str}"
            nightyNotify(f"Context Search is currently {'ON' if settings['toggle'] else 'OFF'}.", toast=False)
            await ctx.send(status_msg)

    @bot.command()
    async def csearch_add(ctx, words: str, target: str):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        word_list = [word.strip() for word in words.split(",") if word.strip()]
        try:
            target_id = int(target.strip("<@#>!"))
        except ValueError:
            err = "Invalid target format! Use a server ID, channel ID, or #channel mention."
            nightyNotify("Invalid target format!", title="Context Search", details=err, type="ERROR")
            await ctx.send(err)
            return

        settings["words"] = list(dict.fromkeys(settings["words"] + word_list))
        settings["targets"] = list(dict.fromkeys(settings["targets"] + [target_id]))

        msg = f"Context Search monitoring **{', '.join(word_list)}** in target `{target_id}`."
        nightyNotify("Words and target added successfully!", title="Context Search", details=msg, type="SUCCESS")
        await ctx.send(msg)

    @bot.listen('on_message')
    async def monitorMessages(message):
        if getattr(message.author, "bot", False) or not settings.get("toggle", False):
            return
        guild_id = message.guild.id if message.guild else None
        if message.channel.id in settings["targets"] or (guild_id is not None and guild_id in settings["targets"]):
            content_low = (message.content or "").lower()
            for word in settings["words"]:
                if word.lower() in content_low:
                    details = f"Word detected: {word}\nUser: {message.author.display_name}\nContent: {message.clean_content}"
                    nightyNotify(f"Word detected: {word}", title="Context Search", details=details, url=message.jump_url, channel=message.channel, message=message)
                    return

ContextSearch()
