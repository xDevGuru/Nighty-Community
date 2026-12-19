@nightyScript(
    name="Message Logger with Attachments",
    author="@Rayyy",
    description=(
        "Logs deleted, edited, and bulk deleted messages to a webhook for DMs, Groups, and specified servers. "
        "Supports dynamic server management, including commands to add, remove, and view monitored servers."
    ),
    usage=(
        "Commands:\n"
        "• `(prefix)addmsglog <server_id>` → Adds a server to the message log monitored servers.\n"
        "• `(prefix)removemsglog <server_id>` → Removes a server from the monitored servers.\n"
        "• `(prefix)showmsglog` → Displays all monitored servers.\n\n"
        "Automatically logs deleted, edited, and bulk deleted messages for servers in the monitored servers, "
        "including message content and attachments."
    )
)
def messageLogger():
    BASE_DIR = Path(getScriptsPath()) / "json"
    SERVER_FILE = BASE_DIR / "msglogservers.json"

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

    # Webhook URLs
    main_webhook = ""
    image_dump_webhook = ""

    # Custom webhook avatar and username
    custom_avatar_url = "https://image.lexica.art/full_webp/01e5442b-99b4-4dc6-8094-3d5bfdea324e"
    custom_username = "Message Logger"

    def get_current_time():
        """Get the current time formatted for the embed."""
        current_time = datetime.utcnow() + timedelta(hours=8)
        return current_time.strftime('%Y-%m-%d %I:%M %p (UTC+8)')

    async def upload_image_to_dump(image_url, message):
        """Upload an image to the image dump webhook and send a message with user, server, and channel info."""
        try:
            # Get the image data
            img_data = requests.get(image_url).content

            # Determine the type of conversation (Server, Group, or DM)
            if message.guild:
                location_info = f"🌍 **Server:** {message.guild.name} (`{message.guild.id}`)\n" \
                                f"📺 **Channel:** {message.channel.mention} (`{message.channel.id}`)"
            elif message.channel.type == discord.ChannelType.group:
                location_info = f"👥 **Group Chat:** {message.channel.name or 'Unnamed Group'} (`{message.channel.id}`)"
            else:
                location_info = "📩 **Direct Message**"

            # Send message + image in a single request
            response = requests.post(image_dump_webhook, files={"file": ("image.png", img_data, "image/png")}, data={
                "content": f"🗑 **Deleted Image**\n"
                        f"🧑 **User:** <@{message.author.id}> (`{message.author.id}`)\n"
                        f"{location_info}"
            })

            if response.status_code == 200:
                uploaded_data = response.json()
                if "attachments" in uploaded_data and len(uploaded_data["attachments"]) > 0:
                    return uploaded_data["attachments"][0]["url"]
            else:
                print(f"Failed to upload image. Response: {response.text}")
                return None
        except Exception as e:
            print(f"Error uploading image: {e}")
            return None



    async def send_to_webhook(webhook_url, data):
        """Send data (embed or text) to a specified webhook."""
        try:
            response = requests.post(webhook_url, json=data)
            if response.status_code != 204:
                print(f"Failed to send webhook: {response.status_code} - {response.text}")
        except Exception as e:
            print(f"Error posting to webhook: {e}")

    async def fetch_server_name(server_id: str):
        """Fetch the server name using the server ID."""
        guild = bot.get_guild(int(server_id))
        if not guild:
            try:
                guild = await bot.fetch_guild(int(server_id))
            except discord.NotFound:
                return None
        return guild.name

    @bot.listen('on_message_delete')
    async def log_deleted_message(message):
        """Log single deleted messages."""
        if message.author.bot or message.author.id == bot.user.id:
            return

        watch_servers = load_servers()
        if message.guild and not any(server["id"] == str(message.guild.id) for server in watch_servers):
            return

        channel_name = message.channel.mention if message.guild else "📩 **Direct Message**"
        timestamp = get_current_time()
        message_content = message.content or "*No Message Content*"

        # Attachments and Images
        attachment_names = [attachment.filename for attachment in message.attachments]
        image_attachments = [attachment for attachment in message.attachments if attachment.filename.lower().endswith(('png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'))]

        attachment_text = "No Attachments" if not attachment_names else ", ".join(attachment_names)
        image_text = "No Images" if not image_attachments else ", ".join([f"[{attachment.filename}]({attachment.url})" for attachment in image_attachments])

        embed_data = {
            "title": "🗑️ Deleted Message",
            "description": f"**{message.author.name}** deleted a message.",
            "color": 0xFF4500,
            "fields": [
                {"name": "📜 Content", "value": f"`{message_content}`", "inline": False},
                {"name": "📎 Attachments", "value": attachment_text, "inline": False},
                {"name": "🖼️ Images", "value": image_text, "inline": False},
                {"name": "🧑 User", "value": f"<@{message.author.id}>", "inline": True},
                {"name": "🔗 Channel", "value": channel_name, "inline": True},
                {"name": "⏰ Timestamp", "value": timestamp, "inline": True},
            ],
            "footer": {"text": "Message Logger"},
            "timestamp": datetime.utcnow().isoformat()
        }

        image_urls = [
            await upload_image_to_dump(attachment.url, message)
            for attachment in message.attachments
            if attachment.content_type and attachment.content_type.startswith("image/")
        ]

        image_links = "\n".join(filter(None, image_urls)) if image_urls else "*No Images*"


        await send_to_webhook(main_webhook, {"username": custom_username, "avatar_url": custom_avatar_url, "embeds": [embed_data]})

    @bot.listen('on_bulk_message_delete')
    async def log_bulk_deleted_messages(messages):
        """Log bulk deleted messages as plain text, with the count of deleted messages."""
        if not messages:
            return

        watch_servers = load_servers()
        if messages[0].guild and not any(server["id"] == str(messages[0].guild.id) for server in watch_servers):
            return

        channel_name = messages[0].channel.mention if messages[0].guild else "📩 **Direct Message**"
        timestamp = get_current_time()

        message_log = "\n".join(
            [f"**{msg.author.name}:** `{msg.content or '*No Content*'}`" for msg in messages[:2000]]
        )

        deleted_count = len(messages)

        text_data = {
            "username": custom_username,
            "avatar_url": custom_avatar_url,
            "content": f"🗑️ **Bulk Deleted Messages**\nIn {channel_name} at {timestamp}\n\n"
            f"Deleted {deleted_count} messages:\n\n{message_log}"
        }

        await send_to_webhook(main_webhook, text_data)

    @bot.listen('on_message_edit')
    async def log_edited_message(before, after):
        """Log edited messages."""
        if before.author.bot or before.author.id == bot.user.id:
            return

        watch_servers = load_servers()
        if before.guild and not any(server["id"] == str(before.guild.id) for server in watch_servers):
            return

        channel_name = before.channel.mention if before.guild else "📩 **Direct Message**"
        timestamp = get_current_time()
        before_content = before.content or "*No Message Content*"
        after_content = after.content or "*No Message Content*"


        attachment_names = [attachment.filename for attachment in before.attachments]
        image_attachments = [attachment for attachment in before.attachments if attachment.filename.lower().endswith(('png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'))]

        attachment_text = "No Attachments" if not attachment_names else ", ".join(attachment_names)
        image_text = "No Images" if not image_attachments else ", ".join([f"[{attachment.filename}]({attachment.url})" for attachment in image_attachments])

        embed_data = {
            "title": "✏️ Edited Message",
            "description": f"**{before.author.name}** edited a message.",
            "color": 0xFF9900,
            "fields": [
                {"name": "📜 Before", "value": f"`{before_content}`", "inline": False},
                {"name": "📜 After", "value": f"`{after_content}`", "inline": False},
                {"name": "📎 Attachments", "value": attachment_text, "inline": False},
                {"name": "🖼️ Images", "value": image_text, "inline": False},
                {"name": "🧑 User", "value": f"<@{before.author.id}>", "inline": True},
                {"name": "🔗 Channel", "value": channel_name, "inline": True},
                {"name": "⏰ Timestamp", "value": timestamp, "inline": True},
            ],
            "footer": {"text": "Message Logger"},
            "timestamp": datetime.utcnow().isoformat()
        }

        await send_to_webhook(main_webhook, {"username": custom_username, "avatar_url": custom_avatar_url, "embeds": [embed_data]})


    @bot.command()
    async def addmsglog(ctx, server_id: str):
        """Add a server to the message monitored servers with its name."""
        watch_servers = load_servers()

        
        if any(server["id"] == server_id for server in watch_servers):
            await ctx.send(f"⚠️ Server ID `{server_id}` is already in the monitored servers.")
            return


        server_name = await fetch_server_name(server_id)
        if not server_name:
            await ctx.send(f"❌ Unable to find a server with the ID `{server_id}`.")
            return

        
        watch_servers.append({"id": server_id, "name": server_name})
        save_servers(watch_servers)
        await ctx.send(f"✅ Server **{server_name}** (`{server_id}`) has been added to the monitored servers.")

    @bot.command()
    async def removemsglog(ctx, server_id: str):
        """Remove a server from the message log monitored servers."""
        watch_servers = load_servers()

    
        for server in watch_servers:
            if server["id"] == server_id:
                watch_servers.remove(server)
                save_servers(watch_servers)
                await ctx.send(f"✅ Server **{server['name']}** (`{server_id}`) has been removed.")
                return

        await ctx.send(f"⚠️ Server ID `{server_id}` is not in the monitored servers.")

    @bot.command()
    async def showmsglog(ctx):
        """Show all servers currently in the message monitored servers."""
        watch_servers = load_servers()

        if not watch_servers:
            await ctx.send("⚠️ The monitored servers is currently empty.")
            return

        server_list = "\n".join([f"- **{server['name']}** (`{server['id']}`)" for server in watch_servers])
        await ctx.send(f"📋 **Monitored Servers:**\n{server_list}")


messageLogger()