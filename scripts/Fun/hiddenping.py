@nightyScript(
    name="HiddenPing",
    author="glowx",
    description="Send a hidden ping with a message",
    usage="[p]hiddenping <@user|@role|ID> <message>"
)
def HiddenPingScript():
    def _resolve_mention(guild, raw_target):
        t = str(raw_target or "").strip()
        is_role_tag = t.startswith("<@&")
        digits = t.strip("<@!&>")
        if digits.isdigit():
            tid = int(digits)
            if is_role_tag or (guild and guild.get_role(tid) is not None and guild.get_member(tid) is None):
                return f"<@&{tid}>"
            return f"<@{tid}>"
        lookup = t.lstrip("@").lower()
        if guild:
            member = discord.utils.find(lambda m: m.name.lower() == lookup or m.display_name.lower() == lookup, guild.members)
            if member:
                return member.mention
            role = discord.utils.find(lambda r: r.name.lower() == lookup, guild.roles)
            if role:
                return role.mention
        return None

    @bot.command()
    async def hiddenping(ctx, *args):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        if len(args) < 2:
            await ctx.send("Usage: `hiddenping <@user|@role|ID> <message>`")
            return

        mention = _resolve_mention(ctx.guild, args[0])
        if not mention:
            await ctx.send(f"Could not resolve user or role `{args[0]}`.")
            return

        message = " ".join(args[1:])
        spoiler_block = "||​||"
        max_spoilers = min(198, max(10, (1980 - len(message) - len(mention) - 2) // len(spoiler_block)))
        padding = spoiler_block * max_spoilers
        await ctx.send(f"{message} {padding} {mention}")

HiddenPingScript()
