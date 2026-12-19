@nightyScript(
    name="Welcome Message",
    author="Polak",
    description="Handles welcome messages for specified servers",
    help="wlchelp"
)
def welcomescript():
    import json
    from collections import defaultdict
    from datetime import datetime, timedelta

    def _get_prefix():
        try:
            return str((getConfigData() or {}).get("prefix", ".") or ".")
        except Exception:
            return "."

    jsonFilePath = os.path.join(getScriptsPath(), "scriptsettings", "welcomemsg.json")

    if not os.path.exists(jsonFilePath):
        default_config = {
            "12345": {
                "channel_id": None,
                "welcome_message": "Welcome to the server, {member.mention}!",
                "raid_limit": 10,
                "raid_limit_window": 30,
                "raid_block_duration": 60,
                "raid_notification_channel": None,
                "raid_message": "Raid detected in {guild.name}!",
                "enable_prints": True,
                "sleep_duration": 10
            }
        }
        os.makedirs(os.path.dirname(jsonFilePath), exist_ok=True)
        with open(jsonFilePath, 'w', encoding='utf-8') as f:
            json.dump(default_config, f, indent=4)
        config = default_config
    else:
        try:
            with open(jsonFilePath, 'r', encoding='utf-8') as f:
                config = json.load(f)
        except Exception:
            config = {}

    join_timestamps = defaultdict(list)
    raid_blocked_servers = {}
    raid_prints_done = defaultdict(bool)

    @bot.listen()
    async def on_member_join(member):
        if str(member.guild.id) not in config:
            return

        server_config = config[str(member.guild.id)]
        channel_id = server_config.get('channel_id')
        raid_limit = server_config.get('raid_limit', 1)
        raid_limit_window = server_config.get('raid_limit_window', 30)
        raid_block_duration = server_config.get('raid_block_duration', 60)
        welcome_message = server_config.get('welcome_message', "Hello {member.mention}, welcome to the server!")
        enable_prints = server_config.get('enable_prints', True)
        sleep_duration = server_config.get('sleep_duration', None)
        raid_notification_channel = server_config.get('raid_notification_channel', None)
        raid_message = server_config.get('raid_message', "Raid detected!")

        if member.guild.id in raid_blocked_servers:
            if datetime.now() > raid_blocked_servers[member.guild.id]:
                del raid_blocked_servers[member.guild.id]
                raid_prints_done[member.guild.id] = False
            else:
                return

        now = datetime.now()
        join_timestamps[member.guild.id].append(now)
        join_timestamps[member.guild.id] = [
            ts for ts in join_timestamps[member.guild.id] if now - ts <= timedelta(seconds=raid_limit_window)
        ]

        if len(join_timestamps[member.guild.id]) > raid_limit:
            raid_blocked_servers[member.guild.id] = datetime.now() + timedelta(seconds=raid_block_duration)
            if raid_notification_channel is not None:
                channel = discord.utils.get(member.guild.channels, id=raid_notification_channel)
                if channel and raid_message:
                    await channel.send(raid_message.format(guild=member.guild))
            return

        channel = discord.utils.get(member.guild.channels, id=channel_id)
        if channel:
            if sleep_duration:
                await asyncio.sleep(sleep_duration)
            await channel.send(welcome_message.format(member=member))
            if enable_prints:
                print(f"Welcome message sent in {member.guild.name}.")

    @bot.command(description="Displays server-specific welcome and raid protection settings")
    async def wlchelp(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        p = _get_prefix()
        help_message = (
            "**Welcome and Raid Protection Help:**\n"
            f"1. **{p}wlchelp** - Displays this help message.\n"
            f"2. **{p}updatewlc `<server_id>` `<setting>` `<value>`** - Updates a server setting.\n"
            f"   - Example: `{p}updatewlc 123456 raid_limit 20`\n\n"
            "**Settings Overview:**\n"
            "- **channel_id**: Welcome channel ID.\n"
            "- **welcome_message**: Message template (`{member.mention}`).\n"
            "- **raid_limit**: Max joins in window before pausing.\n"
            "- **raid_limit_window**: Detection window (seconds).\n"
            "- **raid_block_duration**: Pause duration (seconds).\n"
            "- **raid_notification_channel**: Alert channel ID or `null`.\n"
            "- **raid_message**: Raid alert template or `null`.\n"
            "- **enable_prints**: Console logs (`True`/`False`).\n"
            "- **sleep_duration**: Delay seconds or `null`.\n"
            "-# Config file: `data/scripts/scriptsettings/welcomemsg.json`"
        )
        await ctx.send(help_message)

    @bot.command(description="Updates the server-specific configuration")
    async def updatewlc(ctx, server_id: str = None, setting: str = None, value: str = None):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        p = _get_prefix()
        if not ctx.guild:
            await ctx.send("This command can only be used in a server.")
            return
        if not server_id or not setting or not value:
            await ctx.send(f"**Missing arguments!**\nUsage: `{p}updatewlc <server_id> <setting> <value>`\n-# Type `{p}wlchelp` for help.")
            return

        valid_settings = [
            "channel_id", "welcome_message", "raid_limit", "raid_limit_window",
            "raid_block_duration", "raid_notification_channel", "raid_message", "enable_prints", "sleep_duration"
        ]
        if setting not in valid_settings:
            await ctx.send(f"**Invalid setting** '{setting}'. Use `{p}wlchelp` to see valid settings.")
            return

        try:
            with open(jsonFilePath, 'r', encoding='utf-8') as f:
                cfg = json.load(f)
            if server_id not in cfg:
                cfg[server_id] = {
                    "channel_id": None,
                    "welcome_message": "Welcome to the server, {member.mention}!",
                    "raid_limit": 10,
                    "raid_limit_window": 30,
                    "raid_block_duration": 60,
                    "raid_notification_channel": None,
                    "raid_message": "Raid detected in {guild.name}!",
                    "enable_prints": True,
                    "sleep_duration": 10,
                }
            if setting in ["raid_limit", "raid_limit_window", "raid_block_duration", "sleep_duration", "channel_id", "raid_notification_channel"]:
                value = None if value.lower() == "null" else int(value)
            elif setting == "enable_prints":
                value = value.lower() in ("true", "1", "yes", "on")
            cfg[server_id][setting] = value
            config[server_id] = cfg[server_id]
            with open(jsonFilePath, 'w', encoding='utf-8') as f:
                json.dump(cfg, f, indent=4)
            await ctx.send(f"Setting `{setting}` updated to `{value}` for server `{server_id}`.")
        except Exception as e:
            await ctx.send(f"Error updating configuration: {e}")

welcomescript()
