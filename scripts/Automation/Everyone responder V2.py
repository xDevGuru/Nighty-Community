@nightyScript(
    name="@everyone Ping Responder V1.2",
    author="Boredom + Claude",
    description="Responds to everyone pings with a fallback reaction",
    usage="""<p>pingresponse on/off
<p>pingthreshold <number>
<p>pingmessage <message> (or blank to disable message response)
<p>pingemoji <emoji> (or blank to disable emoji reaction)
<p>addpingserver <server_id>
<p>removepingserver <server_id>
<p>listpingservers
<p>pingstatus"""
)
def ping_response_script():
    import json
    from pathlib import Path
    import time
    import asyncio

    ENABLED_KEY = "ping_response_enabled"
    THRESHOLD_KEY = "ping_threshold"
    MESSAGE_KEY = "ping_message"
    EMOJI_KEY = "ping_emoji"
    INERT_EVERYONE = "@\u200beveryone"

    BASE_DIR = Path(getScriptsPath()) / "json"
    PING_FILE = BASE_DIR / "ping_tracking.json"
    SERVERS_FILE = BASE_DIR / "ping_servers.json"

    def ensure_dir():
        BASE_DIR.mkdir(parents=True, exist_ok=True)

    def load_ping_data():
        ensure_dir()
        try:
            with open(PING_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def save_ping_data(data):
        ensure_dir()
        with open(PING_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)

    def load_servers():
        ensure_dir()
        try:
            with open(SERVERS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def save_servers(servers):
        ensure_dir()
        with open(SERVERS_FILE, "w", encoding="utf-8") as f:
            json.dump(servers, f, indent=4)

    if getConfigData().get(ENABLED_KEY) is None:
        updateConfigData(ENABLED_KEY, True)
    if getConfigData().get(THRESHOLD_KEY) is None:
        updateConfigData(THRESHOLD_KEY, 3)
    if getConfigData().get(MESSAGE_KEY) is None:
        updateConfigData(MESSAGE_KEY, "")
    if getConfigData().get(EMOJI_KEY) is None:
        updateConfigData(EMOJI_KEY, "")

    if not PING_FILE.exists():
        save_ping_data({})
    if not SERVERS_FILE.exists():
        save_servers([])

    @bot.command(name="pingresponse", description="Enable/disable everyone ping responses")
    async def ping_response_cmd(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        val = args.strip().lower()
        p = str((getConfigData() or {}).get("prefix", ".") or ".")
        if val == "on":
            updateConfigData(ENABLED_KEY, True)
            await ctx.send(f"{INERT_EVERYONE} ping response enabled.")
        elif val == "off":
            updateConfigData(ENABLED_KEY, False)
            await ctx.send(f"{INERT_EVERYONE} ping response disabled.")
        else:
            await ctx.send(f"Usage: `{p}pingresponse on/off`")

    @bot.command(name="pingthreshold", description="Set the number of pings before responding")
    async def ping_threshold_cmd(ctx, *, args: str):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        try:
            threshold = int(args.strip())
            if threshold < 1:
                await ctx.send("Threshold must be at least 1.")
                return
            updateConfigData(THRESHOLD_KEY, threshold)
            await ctx.send(f"Ping threshold set to {threshold}.")
        except ValueError:
            await ctx.send("Please provide a valid number.")

    @bot.command(name="pingmessage", description="Set the message to send after ping threshold (blank to disable)")
    async def ping_message_cmd(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        message = args.strip()
        updateConfigData(MESSAGE_KEY, message)
        if message:
            await ctx.send(f"Ping response message set to: `{message}`")
        else:
            await ctx.send("Ping response message disabled.")

    @bot.command(name="pingemoji", description="Set the emoji to react with (blank to disable)")
    async def ping_emoji_cmd(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        emoji = args.strip()
        updateConfigData(EMOJI_KEY, emoji)
        if emoji:
            await ctx.send(f"Ping response emoji set to: {emoji}")
        else:
            await ctx.send("Ping response emoji disabled.")

    @bot.command(name="addpingserver", description="Add a server to the whitelist")
    async def add_ping_server_cmd(ctx, *, server_id: str):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        try:
            server_id = str(int(server_id.strip()))
            servers = load_servers()
            if server_id not in servers:
                servers.append(server_id)
                save_servers(servers)
                await ctx.send(f"Server {server_id} added to whitelist.")
            else:
                await ctx.send("Server already in whitelist.")
        except ValueError:
            await ctx.send("Please provide a valid server ID.")

    @bot.command(name="removepingserver", description="Remove a server from the whitelist")
    async def remove_ping_server_cmd(ctx, *, server_id: str):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        servers = load_servers()
        server_id = server_id.strip()
        if server_id in servers:
            servers.remove(server_id)
            save_servers(servers)
            await ctx.send(f"Server {server_id} removed from whitelist.")
        else:
            await ctx.send("Server not in whitelist.")

    @bot.command(name="listpingservers", description="List whitelisted servers")
    async def list_ping_servers_cmd(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        servers = load_servers()
        if servers:
            await ctx.send("Whitelisted servers: " + ", ".join(servers))
        else:
            await ctx.send("No servers are whitelisted. Script will work in all servers.")

    @bot.command(name="pingstatus", description="Show current ping response settings")
    async def ping_status_cmd(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        enabled = getConfigData().get(ENABLED_KEY, True)
        threshold = getConfigData().get(THRESHOLD_KEY, 3)
        message = getConfigData().get(MESSAGE_KEY, "")
        emoji = getConfigData().get(EMOJI_KEY, "")
        servers = load_servers()
        message_status = f"`{message}`" if message else "Disabled"
        emoji_status = emoji if emoji else "Disabled"
        status = f"""**{INERT_EVERYONE} Ping Response Status**
Enabled: {enabled}
Threshold: {threshold} pings
Response Message: {message_status}
Response Emoji: {emoji_status}
Whitelisted Servers: {len(servers)}"""
        await ctx.send(status)

    @bot.listen("on_message")
    async def ping_response_handler(message):
        if message.author.id == bot.user.id or not message.guild:
            return
        if not getConfigData().get(ENABLED_KEY, True):
            return
        if "@everyone" in (message.content or "") or message.mention_everyone:
            whitelisted_servers = load_servers()
            if whitelisted_servers and str(message.guild.id) not in whitelisted_servers:
                return
            threshold = getConfigData().get(THRESHOLD_KEY, 3)
            response_message = getConfigData().get(MESSAGE_KEY, "")
            response_emoji = getConfigData().get(EMOJI_KEY, "")
            if not response_message and not response_emoji:
                return
            ping_data = load_ping_data()
            server_id = str(message.guild.id)
            if server_id not in ping_data:
                ping_data[server_id] = {"count": 0, "last_ping": time.time(), "responded": False}
            if time.time() - ping_data[server_id]["last_ping"] > 1800:
                ping_data[server_id]["count"] = 0
                ping_data[server_id]["responded"] = False
            ping_data[server_id]["count"] += 1
            ping_data[server_id]["last_ping"] = time.time()
            if ping_data[server_id]["count"] >= threshold and not ping_data[server_id]["responded"]:
                ping_data[server_id]["responded"] = True
                save_ping_data(ping_data)
                response_sent = False
                if response_message:
                    try:
                        async with message.channel.typing():
                            await asyncio.sleep(3)
                            await message.channel.send(response_message)
                            response_sent = True
                    except Exception:
                        pass
                if response_emoji and (not response_sent or not response_message):
                    try:
                        await message.add_reaction(response_emoji)
                    except Exception:
                        pass
            else:
                save_ping_data(ping_data)

ping_response_script()
