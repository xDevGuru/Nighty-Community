@nightyScript(
    name="Edit & Reaction Snipe v1.1",
    author="thedorekaczynski",
    description="Recovers edited messages and removed reactions in channels and DMs",
    usage="""<p>editsnipe [count] - Show last edited message(s)
<p>reactionsnipe [count] - Show last removed reaction(s)
<p>clearsnipes - Clear stored edits and reactions"""
)
def edit_reaction_snipe():
    from pathlib import Path
    import json
    import datetime
    import asyncio

    BASE_DIR = Path(getScriptsPath()) / "json"
    EDITS_FILE = BASE_DIR / "edit_snipes.json"
    REACTIONS_FILE = BASE_DIR / "reaction_snipes.json"
    BASE_DIR.mkdir(parents=True, exist_ok=True)

    MAX_STORAGE = 50
    DEFAULT_DISPLAY = 1

    for file_path in (EDITS_FILE, REACTIONS_FILE):
        if not file_path.exists():
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump({}, f, indent=4)

    def load_edits():
        try:
            with open(EDITS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def save_edits(data):
        with open(EDITS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    def load_reactions():
        try:
            with open(REACTIONS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def save_reactions(data):
        with open(REACTIONS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    @bot.listen("on_message_edit")
    async def on_edit(before, after):
        if before.content == after.content:
            return
        channel_id = str(before.channel.id)
        edits_data = load_edits()
        edits_data.setdefault(channel_id, [])
        edit_entry = {
            "author_id": str(before.author.id),
            "author_name": str(before.author),
            "message_id": str(before.id),
            "old_content": before.content,
            "new_content": after.content,
            "timestamp": datetime.datetime.now().isoformat(),
            "jump_url": before.jump_url,
        }
        edits_data[channel_id].insert(0, edit_entry)
        edits_data[channel_id] = edits_data[channel_id][:MAX_STORAGE]
        save_edits(edits_data)

    @bot.listen("on_raw_reaction_remove")
    async def on_raw_reaction_remove(payload):
        channel_id = str(payload.channel_id)
        user_id = getattr(payload, "user_id", None)
        user_name = f"<@{user_id}>" if user_id else "Unknown User"
        if user_id:
            u = bot.get_user(user_id)
            if u is None:
                try:
                    u = await bot.fetch_user(user_id)
                except Exception:
                    u = None
            if u is not None:
                if getattr(u, "bot", False):
                    return
                user_name = str(u)

        msg_content = "(Unavailable)"
        author_name = "Unknown"
        jump_url = f"https://discord.com/channels/{payload.guild_id or '@me'}/{payload.channel_id}/{payload.message_id}"
        cached_msg = discord.utils.get(getattr(bot, "cached_messages", ()), id=payload.message_id)
        if cached_msg is None:
            try:
                ch = bot.get_channel(payload.channel_id) or await bot.fetch_channel(payload.channel_id)
                if ch is not None and hasattr(ch, "fetch_message"):
                    cached_msg = await ch.fetch_message(payload.message_id)
            except Exception:
                cached_msg = None
        if cached_msg is not None:
            txt = cached_msg.content or "[Embed/Attachment]"
            msg_content = txt[:200] + ("..." if len(txt) > 200 else "")
            author_name = str(cached_msg.author)
            jump_url = cached_msg.jump_url

        reactions_data = load_reactions()
        reactions_data.setdefault(channel_id, [])
        reaction_entry = {
            "user_id": str(user_id or ""),
            "user_name": user_name,
            "message_id": str(payload.message_id),
            "message_content": msg_content,
            "emoji": str(payload.emoji),
            "author_name": author_name,
            "timestamp": datetime.datetime.now().isoformat(),
            "jump_url": jump_url,
        }
        reactions_data[channel_id].insert(0, reaction_entry)
        reactions_data[channel_id] = reactions_data[channel_id][:MAX_STORAGE]
        save_reactions(reactions_data)

    async def safe_send_embed(channel_id, content, title):
        try:
            await forwardEmbedMethod(channel_id, content, title)
        except Exception as e:
            print(f"Error sending embed: {e}", type_="WARNING")
            ch = bot.get_channel(int(channel_id)) or await bot.fetch_channel(int(channel_id))
            if ch:
                await ch.send(f"**{title}**\n\n{content}"[:1950])

    @bot.command(name="editsnipe", description="Display recently edited messages", usage="[count]")
    async def editsnipe(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        try:
            count = min(max(1, int(args.strip())), MAX_STORAGE) if args.strip() else DEFAULT_DISPLAY
        except ValueError:
            count = DEFAULT_DISPLAY

        channel_id = str(ctx.channel.id)
        edits_data = load_edits()
        if channel_id not in edits_data or not edits_data[channel_id]:
            await ctx.send("No edited messages found in this channel.")
            return

        edits_to_display = edits_data[channel_id][:count]
        for idx, edit in enumerate(edits_to_display):
            ts = datetime.datetime.fromisoformat(edit["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
            embed_content = (
                f"**Author:** {edit['author_name']}\n"
                f"**Before:** {edit['old_content']}\n"
                f"**After:** {edit['new_content']}\n"
                f"**Edited at:** {ts}\n"
                f"[Jump to Message]({edit['jump_url']})"
            )
            await safe_send_embed(ctx.channel.id, embed_content, f"Edit Snipe {idx + 1}/{len(edits_to_display)}")
            if idx < len(edits_to_display) - 1:
                await asyncio.sleep(0.5)

    @bot.command(name="reactionsnipe", description="Display recently removed reactions", usage="[count]")
    async def reactionsnipe(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        try:
            count = min(max(1, int(args.strip())), MAX_STORAGE) if args.strip() else DEFAULT_DISPLAY
        except ValueError:
            count = DEFAULT_DISPLAY

        channel_id = str(ctx.channel.id)
        reactions_data = load_reactions()
        if channel_id not in reactions_data or not reactions_data[channel_id]:
            await ctx.send("No removed reactions found in this channel.")
            return

        reactions_to_display = reactions_data[channel_id][:count]
        for idx, reaction in enumerate(reactions_to_display):
            ts = datetime.datetime.fromisoformat(reaction["timestamp"]).strftime("%Y-%m-%d %H:%M:%S")
            embed_content = (
                f"**User:** {reaction['user_name']}\n"
                f"**Emoji:** {reaction['emoji']}\n"
                f"**Message:** {reaction['message_content']}\n"
                f"**Author:** {reaction['author_name']}\n"
                f"**Removed at:** {ts}\n"
                f"[Jump to Message]({reaction['jump_url']})"
            )
            await safe_send_embed(ctx.channel.id, embed_content, f"Reaction Snipe {idx + 1}/{len(reactions_to_display)}")
            if idx < len(reactions_to_display) - 1:
                await asyncio.sleep(0.5)

    @bot.command(name="clearsnipes", description="Clear stored edits and reactions")
    async def clearsnipes(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        channel_id = str(ctx.channel.id)
        edits_data = load_edits()
        reactions_data = load_reactions()
        cleared = False
        if channel_id in edits_data and edits_data[channel_id]:
            edits_data[channel_id] = []
            cleared = True
            save_edits(edits_data)
        if channel_id in reactions_data and reactions_data[channel_id]:
            reactions_data[channel_id] = []
            cleared = True
            save_reactions(reactions_data)
        await ctx.send("Cleared all edit and reaction snipes for this channel." if cleared else "No snipes to clear for this channel.")

edit_reaction_snipe()
