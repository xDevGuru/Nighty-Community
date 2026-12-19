@nightyScript(
    name="AFK Mode",
    author="@.yuhkix",
    description="Toggle AFK mode and automatically reply to mentions or DMs with a custom message.",
    usage="Use the UI to toggle AFK mode and set your message. The AFK mode is persistent between restarts."
)
def AfkScript():

    BASE_DIR = Path(getScriptsPath()) / "json"
    AFK_FILE = BASE_DIR / "afk.json"
    AFK_LOG_DIR = BASE_DIR / "afk_log"
    DEFAULT_COOLDOWN_MINUTES = 10

    STATUS_OPTIONS = [
        {"id": "online", "title": "Online"},
        {"id": "idle", "title": "Idle"},
        {"id": "dnd", "title": "Do Not Disturb"},
        {"id": "invisible", "title": "Invisible"}
    ]

    def initialize_files():
        """Ensure necessary files and directories exist."""
        BASE_DIR.mkdir(parents=True, exist_ok=True)
        AFK_LOG_DIR.mkdir(parents=True, exist_ok=True)
        if not AFK_FILE.exists():
            with open(AFK_FILE, "w") as f:
                json.dump({
                    "afk": False, 
                    "message": "I'm currently AFK.", 
                    "subtext": "this is an automated message.",
                    "afk_status": "idle",
                    "return_status": "dnd",
                    "cooldown_minutes": DEFAULT_COOLDOWN_MINUTES,
                    "cooldowns": {}
                }, f, indent=4)

    def load_afk_data():
        """Load AFK data from the JSON file."""
        try:
            with open(AFK_FILE, "r") as f:
                data = json.load(f)
                if "afk_status" not in data:
                    data["afk_status"] = "idle"
                if "return_status" not in data:
                    data["return_status"] = "dnd"
                if "cooldown_minutes" not in data:
                    data["cooldown_minutes"] = DEFAULT_COOLDOWN_MINUTES
                if "subtext" not in data:
                    data["subtext"] = "this is an automated message."
                return data
        except (FileNotFoundError, json.JSONDecodeError):
            return {
                "afk": False, 
                "message": "I'm currently AFK.", 
                "subtext": "this is an automated message.",
                "afk_status": "idle",
                "return_status": "dnd",
                "cooldown_minutes": DEFAULT_COOLDOWN_MINUTES,
                "cooldowns": {}
            }

    def save_afk_data(data):
        """Save the updated AFK data to the JSON file."""
        with open(AFK_FILE, "w") as f:
            json.dump(data, f, indent=4)

    def clean_expired_cooldowns(afk_data):
        """Remove users and channels whose cooldowns have expired."""
        cooldown_seconds = afk_data.get("cooldown_minutes", DEFAULT_COOLDOWN_MINUTES) * 60
        now = time.monotonic()
        expired_users = [
            user_id for user_id, last_time in afk_data["cooldowns"].get("users", {}).items()
            if now - last_time > cooldown_seconds
        ]
        expired_channels = [
            channel_id for channel_id, last_time in afk_data["cooldowns"].get("channels", {}).items()
            if now - last_time > cooldown_seconds
        ]

        for user_id in expired_users:
            del afk_data["cooldowns"]["users"][user_id]

        for channel_id in expired_channels:
            del afk_data["cooldowns"]["channels"][channel_id]

        return afk_data

    def log_afk_message(log_entry, file_name):
        """Log AFK message into a user or channel specific file."""
        log_file_path = AFK_LOG_DIR / f"{file_name}.json"
        try:
            if not log_file_path.exists():
                with open(log_file_path, "w") as f:
                    json.dump([], f, indent=4)

            with open(log_file_path, "r+") as f:
                logs = json.load(f)
                logs.append(log_entry)
                f.seek(0)
                json.dump(logs, f, indent=4)
        except Exception as e:
            print(f"AFK | Error logging AFK message: {e}", type_="ERROR")

    tab = Tab(name="AFK Mode", title="AFK Mode Settings", icon="message", gap=4)
    
    main_container = tab.create_container(type="rows", gap=4)
    
    settings_card = main_container.create_card(gap=4)
    
    toggle_group = settings_card.create_group(type="columns", gap=2, full_width=True)
    afk_toggle = toggle_group.create_ui_element(UI.Toggle, label="AFK Mode Toggle")
    
    status_group = settings_card.create_group(type="rows", gap=4, full_width=True)
    
    afk_status_group = status_group.create_group(type="rows", gap=2, full_width=True)
    afk_status_dropdown = afk_status_group.create_ui_element(
        UI.Select,
        label="AFK Status",
        items=STATUS_OPTIONS,
        mode="single",
        full_width=True
    )
    
    return_status_group = status_group.create_group(type="rows", gap=2, full_width=True)
    return_status_dropdown = return_status_group.create_ui_element(
        UI.Select,
        label="Return Status",
        items=STATUS_OPTIONS,
        mode="single",
        full_width=True
    )
    
    cooldown_group = settings_card.create_group(type="rows", gap=2, full_width=True)
    cooldown_input = cooldown_group.create_ui_element(
        UI.Input,
        label="Minutes between AFK replies",
        placeholder=str(DEFAULT_COOLDOWN_MINUTES),
        full_width=True
    )
    
    message_group = settings_card.create_group(type="rows", gap=2, full_width=True)
    message_input = message_group.create_ui_element(
        UI.Input,
        label="Main AFK message",
        placeholder="I'm currently AFK.",
        full_width=True
    )
    
    subtext_group = settings_card.create_group(type="rows", gap=2, full_width=True)
    subtext_input = subtext_group.create_ui_element(
        UI.Input,
        label="Subtext to display below main message",
        placeholder="this is an automated message",
        full_width=True
    )
    
    display_group = settings_card.create_group(type="rows", gap=2, full_width=True)
    display_group.create_ui_element(UI.Text, content="Current Status:", size="lg", weight="bold")
    
    afk_status_text = display_group.create_ui_element(
        UI.Text,
        content="AFK Mode is currently disabled.",
        size="base",
        color="#f87171"
    )
    
    save_button_group = settings_card.create_group(type="rows", gap=2, full_width=True)
    save_button = save_button_group.create_ui_element(
        UI.Button,
        label="Save Settings",
        variant="cta",
        full_width=True
    )

    def update_status_display(is_afk, message, subtext, cooldown_minutes):
        """Update the status display in the UI."""
        afk_status_text.content = f"AFK Mode is currently {'enabled' if is_afk else 'disabled'}."
        afk_status_text.color = "#4ade80" if is_afk else "#f87171"
    
    initialize_files()
    afk_data = load_afk_data()
    afk_toggle.checked = afk_data["afk"]
    message_input.value = afk_data["message"]
    subtext_input.value = afk_data["subtext"]
    cooldown_input.value = str(afk_data.get("cooldown_minutes", DEFAULT_COOLDOWN_MINUTES))
    
    afk_status_dropdown.selected_items = [afk_data["afk_status"]]
    return_status_dropdown.selected_items = [afk_data["return_status"]]
    
    update_status_display(afk_data["afk"], afk_data["message"], afk_data["subtext"], afk_data.get("cooldown_minutes", DEFAULT_COOLDOWN_MINUTES))
    
    async def on_save_click():
        new_afk_status = afk_toggle.checked
        new_message = message_input.value if message_input.value else "I'm currently AFK."
        new_subtext = subtext_input.value if subtext_input.value else "this is an automated message."
        new_afk_status_setting = afk_status_dropdown.selected_items[0] if afk_status_dropdown.selected_items else "idle"
        new_return_status = return_status_dropdown.selected_items[0] if return_status_dropdown.selected_items else "dnd"
        
        try:
            new_cooldown = int(cooldown_input.value) if cooldown_input.value else DEFAULT_COOLDOWN_MINUTES
            if new_cooldown < 1:
                new_cooldown = 1
                tab.toast(
                    type="WARNING",
                    title="Cooldown Adjusted",
                    description="Minimum cooldown is 1 minute"
                )
        except ValueError:
            new_cooldown = DEFAULT_COOLDOWN_MINUTES
            tab.toast(
                type="ERROR",
                title="Invalid Cooldown",
                description=f"Using default {DEFAULT_COOLDOWN_MINUTES} minutes"
            )
        
        afk_data["afk"] = new_afk_status
        afk_data["message"] = new_message
        afk_data["subtext"] = new_subtext
        afk_data["afk_status"] = new_afk_status_setting
        afk_data["return_status"] = new_return_status
        afk_data["cooldown_minutes"] = new_cooldown
        save_afk_data(afk_data)
        
        update_status_display(new_afk_status, new_message, new_subtext, new_cooldown)
        
        try:
            status_map = {
                "online": discord.Status.online,
                "idle": discord.Status.idle,
                "dnd": discord.Status.dnd,
                "invisible": discord.Status.invisible
            }
            
            new_status = status_map[new_afk_status_setting] if new_afk_status else status_map[new_return_status]
            await bot.change_presence(status=new_status)
            
            tab.toast(
                type="SUCCESS",
                title="Settings Saved",
                description=f"AFK Mode {'enabled' if new_afk_status else 'disabled'}"
            )
        except Exception as e:
            tab.toast(
                type="ERROR",
                title="Error",
                description=f"Failed to update presence: {str(e)}"
            )
    
    save_button.onClick = on_save_click
    
    @bot.listen('on_message')
    async def handle_afk_message(message):
        """Handle incoming messages while AFK mode is enabled."""
        if any([
            message.author.bot,
            message.author == bot.user,
            "@everyone" in message.content,
            "@here" in message.content
        ]):
            return

        afk_data = load_afk_data()
        cooldown_seconds = afk_data.get("cooldown_minutes", DEFAULT_COOLDOWN_MINUTES) * 60

        if afk_data["afk"]:
            clean_expired_cooldowns(afk_data)
            save_afk_data(afk_data)
            now = asyncio.get_event_loop().time()

            user_id = str(message.author.id)
            user_cooldown = afk_data.get("cooldowns", {}).get("users", {}).get(user_id, 0)

            if isinstance(message.channel, discord.DMChannel):
                log_file = f"user_{user_id}"

                if now - user_cooldown < cooldown_seconds:
                    return

                afk_data.setdefault("cooldowns", {}).setdefault("users", {})[user_id] = now
                save_afk_data(afk_data)

                log_entry = {
                    "timestamp": message.created_at.isoformat(),
                    "author_id": user_id,
                    "author_name": message.author.name,
                    "content": message.content,
                    "channel_id": "DM",
                    "channel_name": "DM"
                }
                log_afk_message(log_entry, log_file)

                full_message = f"{afk_data['message']}\n-# {afk_data['subtext']}"
                
                await asyncio.sleep(random.randint(3, 5))
                async with message.channel.typing():
                    await asyncio.sleep(random.randint(3, 10))
                await message.reply(full_message)

            elif bot.user in message.mentions:
                log_file = f"channel_{message.channel.id}"

                if now - user_cooldown < cooldown_seconds:
                    return

                afk_data.setdefault("cooldowns", {}).setdefault("users", {})[user_id] = now

                channel_id = str(message.channel.id)
                channel_cooldown = afk_data.get("cooldowns", {}).get("channels", {}).get(channel_id, 0)

                if now - channel_cooldown < cooldown_seconds:
                    return

                afk_data.setdefault("cooldowns", {}).setdefault("channels", {})[channel_id] = now
                save_afk_data(afk_data)

                log_entry = {
                    "timestamp": message.created_at.isoformat(),
                    "author_id": user_id,
                    "author_name": message.author.name,
                    "content": message.content,
                    "channel_id": str(message.channel.id),
                    "channel_name": message.channel.name
                }
                log_afk_message(log_entry, log_file)

                full_message = f"{afk_data['message']}\n-# {afk_data['subtext']}"
                
                await asyncio.sleep(random.randint(3, 5))
                async with message.channel.typing():
                    await asyncio.sleep(random.randint(3, 10))
                await message.reply(full_message)

    async def afk_on_ready():
        """Handle actions when the bot starts."""
        initialize_files()
        afk_data = load_afk_data()
        
        status_map = {
            "online": discord.Status.online,
            "idle": discord.Status.idle,
            "dnd": discord.Status.dnd,
            "invisible": discord.Status.invisible
        }
        
        if afk_data["afk"]:
            try:
                await bot.change_presence(status=status_map[afk_data["afk_status"]])
                tab.toast(
                    type="INFO",
                    title="AFK Mode",
                    description="AFK mode resumed on startup."
                )
            except Exception as e:
                tab.toast(
                    type="ERROR",
                    title="Error",
                    description=f"Failed to update presence: {str(e)}"
                )
        else:
            try:
                await bot.change_presence(status=status_map[afk_data["return_status"]])
            except Exception as e:
                tab.toast(
                    type="ERROR",
                    title="Error",
                    description=f"Failed to update presence: {str(e)}"
                )
        
        tab.toast(
            type="SUCCESS",
            title="AFK Mode",
            description="Ready to use!"
        )

    asyncio.run_coroutine_threadsafe(afk_on_ready(), bot.loop)
    
    tab.render()

AfkScript()