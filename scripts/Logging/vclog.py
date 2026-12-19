@nightyScript(
    name="Voice State Logger with Dynamic Server Management",
    author="Rayyy",
    description=(
        "Monitors and logs voice channel activity, including joins, leaves, and switches. "
        "Supports dynamic server management, allowing you to add or remove monitored servers via commands."
    ),
    usage=(
        "Features:\n"
        "• 🔊 Logs when users **join, leave, or switch** voice channels.\n"
        "• 🌐 Dynamically manages monitored servers via commands.\n"
        "• 📡 Sends logs to a configured webhook with detailed information.\n\n"
        "Commands:\n"
        "• `(prefix)addvclog <server_id>` → Adds a server to the voice log watch list.\n"
        "• `(prefix)removevclog <server_id>` → Removes a server from the watch list.\n"
        "• `(prefix)showvclog` → Displays all monitored servers.\n\n"
        "💡 Only logs activity for servers that are in the watch list."
    )
)

def voiceStateLogger():
    # Define the file path for JSON storage
    BASE_DIR = Path(getScriptsPath()) / "json"
    SERVER_FILE = BASE_DIR / "vclogservers.json"

    # Ensure the JSON file exists
    def initialize_server_file():
        BASE_DIR.mkdir(parents=True, exist_ok=True)
        if not SERVER_FILE.exists():
            with open(SERVER_FILE, "w") as f:
                json.dump({"servers": []}, f, indent=4)

    # Load server IDs from the JSON file
    def load_servers():
        try:
            with open(SERVER_FILE, "r") as f:
                return json.load(f)["servers"]
        except (FileNotFoundError, json.JSONDecodeError):
            return []

    # Save server IDs to the JSON file
    def save_servers(servers):
        with open(SERVER_FILE, "w") as f:
            json.dump({"servers": servers}, f, indent=4)

    # Initialize the server file
    initialize_server_file()

    # Function to fetch server (guild) information using its ID
    async def fetch_server_name(server_id: str):
        guild = bot.get_guild(int(server_id))  # Try to get the guild from cache
        if not guild:
            try:
                guild = await bot.fetch_guild(int(server_id))  # Fetch from Discord API if not in cache
            except discord.NotFound:
                return None  # Return None if the server ID is invalid
        return guild.name

    @bot.listen('on_voice_state_update')
    async def logVoiceStateUpdate(member, before, after):
        # Reload the server list dynamically
        watch_servers = load_servers()

        # WEBHOOK URL
        webhook_url = ""
        custom_avatar_url = "https://image.lexica.art/full_webp/01e5442b-99b4-4dc6-8094-3d5bfdea324e"
        custom_username = "Rayyy Log"

        # Check if the member's server is in the watch list
        if not any(server["id"] == str(member.guild.id) for server in watch_servers):
            return

        # Ignore bot users and the bot itself
        if member.bot or member.id == bot.user.id:
            return

        # Get current time (UTC+8) and format it
        current_time = datetime.utcnow() + timedelta(hours=8)
        day = current_time.strftime('%A')
        date = current_time.strftime('%Y-%m-%d')
        time = current_time.strftime('%I:%M %p')

        action = None
        channel_name = None
        channel_link = None
        embed_color = 0xFFCCCC
        emoji = "❓"

        # Determine the action and details
        if before.channel is None and after.channel is not None:
            action = "joined"
            emoji = "✅"
            channel_name = after.channel.name
            channel_link = f"[{channel_name}](https://discord.com/channels/{member.guild.id}/{after.channel.id})"
            embed_color = 0x32CD32
        elif before.channel is not None and after.channel is None:
            action = "left"
            emoji = "❌"
            channel_name = before.channel.name
            channel_link = f"[{channel_name}](https://discord.com/channels/{member.guild.id}/{before.channel.id})"
            embed_color = 0xFF4500
        elif before.channel != after.channel:
            action = "switched"
            emoji = "🔄"
            channel_name = f"from {before.channel.name} to {after.channel.name}"
            channel_link = f"[{before.channel.name}](https://discord.com/channels/{member.guild.id}/{before.channel.id}) to [{after.channel.name}](https://discord.com/channels/{member.guild.id}/{after.channel.id})"
            embed_color = 0xFFD700

        if action is None:
            return

        try:
            author_name = f"<@{member.id}>"
            author_pfp = str(member.avatar.url) if member.avatar else str(member.default_avatar.url)
            server_name = f"[{member.guild.name}](https://discord.com/channels/{member.guild.id})"
            
            embed_data = {
                "title": f"{emoji} **Voice Channel Activity Detected**",
                "description": f"{emoji} **{member.name}** has **{action}** the voice channel **{channel_name}**.",
                "color": embed_color,
                "thumbnail": {"url": author_pfp},
                "fields": [
                    {"name": "👤 User", "value": author_name, "inline": True},
                    {"name": "🎙️ Channel", "value": channel_link, "inline": True},
                    {"name": "🌐 Server", "value": server_name, "inline": True},
                    {"name": "📅 Day", "value": day, "inline": True},
                    {"name": "📆 Date", "value": date, "inline": True},
                    {"name": "⏰ Time", "value": time, "inline": True},
                    {"name": "🆔 User ID", "value": str(member.id), "inline": False}
                ],
                "footer": {"text": "Voice Channel Logger | Rayyy Bot"},
                "timestamp": datetime.utcnow().isoformat()
            }

            response = requests.post(webhook_url, json={
                "username": custom_username,
                "avatar_url": custom_avatar_url,
                "embeds": [embed_data]
            })

            if response.status_code != 204:
                print(f"Failed to post to webhook: {response.status_code} - {response.text}")

        except Exception as e:
            print(f"Error posting to webhook: {e}")

    # Add commands for managing the watch list
    @bot.command()
    async def addvclog(ctx, server_id: str):
        """Add a server to the watch list by its ID and automatically fetch the server name."""
        watch_servers = load_servers()

        if any(server["id"] == server_id for server in watch_servers):
            await ctx.send(f"⚠️ Server ID `{server_id}` is already in the watch list.")
            return

        server_name = await fetch_server_name(server_id)
        if not server_name:
            await ctx.send(f"❌ Unable to find a server with the ID `{server_id}`.")
            return

        watch_servers.append({"id": server_id, "name": server_name})
        save_servers(watch_servers)
        await ctx.send(f"✅ Server **{server_name}** (`{server_id}`) has been added to the watch list.")

    @bot.command()
    async def removevclog(ctx, server_id: str):
        """Remove a server from the watch list by its ID."""
        watch_servers = load_servers()

        for server in watch_servers:
            if server["id"] == server_id:
                watch_servers.remove(server)
                save_servers(watch_servers)
                await ctx.send(f"✅ Server **{server['name']}** (`{server_id}`) has been removed.")
                return

        await ctx.send(f"⚠️ Server ID `{server_id}` is not in the watch list.")

    @bot.command()
    async def showvclog(ctx):
        """Show all servers currently in the watch list."""
        watch_servers = load_servers()

        if not watch_servers:
            await ctx.send("⚠️ The watch list is currently empty.")
            return

        server_list = "\n".join([f"- **{server['name']}** (`{server['id']}`)" for server in watch_servers])
        await ctx.send(f"📋 **Watch List Servers:**\n{server_list}")

voiceStateLogger()
