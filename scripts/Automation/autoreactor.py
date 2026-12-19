@nightyScript(
    name="Auto Reactor [UI]",
    author="Factz",
    description="Auto react (emoji) to messages from target users with global and per-user customizable servers, emojis, channel filters, and super reactions.",
    usage="<p>autoreact help"
)
def script_function():
    """
    AUTO REACTOR UI
    ---------------
    Adds emoji reactions to qualifying messages from target users.
    Supports global defaults and per-user custom overrides for server, emojis, and channels.

    COMMANDS:
    <p>autoreact help
    <p>autoreact status
    <p>autoreact on | off | toggle
    <p>autoreact add <user_id or mention>
    <p>autoreact remove <user_id>
    <p>autoreact list
    <p>autoreact server [guild_id|clear]
    <p>autoreact emoji <emojis comma-separated>
    <p>autoreact super [on|off]
    <p>autoreact channel <add|remove|clear> [id]
    <p>autoreact user <id> server <guild_id|clear>
    <p>autoreact user <id> emoji <emojis|clear>
    <p>autoreact user <id> reset
    <p>autoreact clear [targets|channels|all]
    """

    import json
    import asyncio
    import urllib.parse
    import collections
    from pathlib import Path

    JSON_DIR = Path(getScriptsPath()) / "json"
    SETTINGS_FILE = JSON_DIR / "auto_reactor_settings.json"

    MAX_EMOJIS = 5
    recent_reacted_ids = collections.deque(maxlen=250)

    DEFAULT_SETTINGS = {
        "enabled": True,
        "target_users": [],
        "target_guild_id": "",
        "channel_allowlist": [],
        "emoji_list": ["👍"],
        "ignore_bots": True,
        "super_reactions": False,
    }

    def ensure_json_dir():
        JSON_DIR.mkdir(parents=True, exist_ok=True)

    def parse_emoji_input(raw: str) -> list:
        parts = [e.strip() for e in raw.split(",") if e.strip()]
        return parts[:MAX_EMOJIS]

    def emoji_list_to_display(emoji_list: list) -> str:
        return ", ".join(emoji_list) if emoji_list else "👍"

    def normalize_target_entry(entry) -> dict:
        if isinstance(entry, str):
            return {
                "id": entry.strip(),
                "server_id": "",
                "emojis": [],
                "channels": [],
            }
        if isinstance(entry, dict):
            raw_emojis = entry.get("emojis", [])
            clean_emojis = [str(e).strip() for e in raw_emojis if str(e).strip()][:MAX_EMOJIS]
            raw_channels = entry.get("channels", [])
            clean_channels = [str(c).strip() for c in raw_channels if str(c).strip()]
            return {
                "id": str(entry.get("id", "")).strip(),
                "server_id": str(entry.get("server_id", "")).strip(),
                "emojis": clean_emojis,
                "channels": clean_channels,
            }
        return {}

    def load_settings():
        ensure_json_dir()
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    return DEFAULT_SETTINGS.copy()
                merged = DEFAULT_SETTINGS.copy()
                merged.update(data)

                # Migration: singular target_user_id -> target_users list
                if "target_user_id" in merged and not merged.get("target_users"):
                    legacy_user = str(merged.get("target_user_id") or "").strip()
                    if legacy_user:
                        merged["target_users"] = [{"id": legacy_user, "server_id": "", "emojis": [], "channels": []}]

                raw_targets = merged.get("target_users", [])
                normalized_targets = []
                seen_ids = set()
                for t in raw_targets:
                    norm = normalize_target_entry(t)
                    if norm and norm["id"] and norm["id"] not in seen_ids:
                        seen_ids.add(norm["id"])
                        normalized_targets.append(norm)
                merged["target_users"] = normalized_targets

                merged["channel_allowlist"] = [str(x).strip() for x in merged.get("channel_allowlist", []) if str(x).strip()]

                # Migration: legacy single emoji string -> emoji_list
                if "emoji_markdown" in merged and "emoji_list" not in data:
                    legacy = (merged.get("emoji_markdown") or "👍").strip()
                    merged["emoji_list"] = [legacy] if legacy else ["👍"]
                if "emoji_list" not in merged or not isinstance(merged["emoji_list"], list):
                    merged["emoji_list"] = ["👍"]
                merged["emoji_list"] = [str(e).strip() for e in merged["emoji_list"] if str(e).strip()][:MAX_EMOJIS]
                if not merged["emoji_list"]:
                    merged["emoji_list"] = ["👍"]

                if "super_reactions" not in merged:
                    merged["super_reactions"] = False

                return merged
        except (FileNotFoundError, json.JSONDecodeError):
            return DEFAULT_SETTINGS.copy()

    def save_settings(data):
        ensure_json_dir()
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    settings = load_settings()

    def persist():
        save_settings(settings)

    def safe_toast(toast_type: str, title: str, description: str):
        try:
            t = str(toast_type).strip().upper()
            if t not in ("INFO", "SUCCESS", "ERROR"):
                t = "ERROR" if any(k in t for k in ("WARN", "FAIL", "ERR")) else "INFO"
            tab.toast(type=t, title=str(title), description=str(description)[:120])
        except Exception:
            pass

    def get_user_display_name(uid_str: str) -> str:
        try:
            uid_int = int(uid_str)
            if hasattr(bot, "user") and bot.user and bot.user.id == uid_int:
                return f"{bot.user.name} (You)"
            user_obj = bot.get_user(uid_int)
            if user_obj:
                return str(user_obj.name)
        except Exception:
            pass
        return f"User {uid_str}"

    def get_channel_display_name(cid_str: str) -> str:
        try:
            cid_int = int(cid_str)
            ch_obj = bot.get_channel(cid_int)
            if ch_obj:
                guild_name = ch_obj.guild.name if hasattr(ch_obj, "guild") and ch_obj.guild else "DM"
                return f"#{ch_obj.name} ({guild_name})"
        except Exception:
            pass
        return f"Channel {cid_str}"

    def format_emoji_for_url(emoji: str) -> str:
        emoji = emoji.strip()
        if emoji.startswith("<") and emoji.endswith(">"):
            inner = emoji[1:-1]
            if inner.startswith("a:"):
                inner = inner[2:]
            elif inner.startswith(":"):
                inner = inner[1:]
            return inner
        return urllib.parse.quote(emoji, safe="")

    async def add_reaction_raw(message, emoji: str, burst: bool = False):
        reaction_type = 1 if burst else 0
        emoji_url = format_emoji_for_url(emoji)
        route_path = (
            f"/channels/{message.channel.id}"
            f"/messages/{message.id}"
            f"/reactions/{emoji_url}/%40me"
            f"?type={reaction_type}"
        )
        try:
            import discord
            route = discord.http.Route("PUT", route_path)
            await bot.http.request(route)
        except Exception as e:
            if hasattr(e, "status") and e.status == 429:
                retry = getattr(e, "retry_after", 2.0)
                await asyncio.sleep(retry + 0.2)
                try:
                    await bot.http.request(route)
                except Exception:
                    pass
            else:
                print(f"[AutoReactor] Failed reaction '{emoji}' (burst={burst}): {e}", type_="ERROR")

    # ── Chat Commands ───────────────────────────────────────────────────────────

    @bot.command(name="autoreact", description="Auto reactor controls")
    async def autoreact_cmd(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        parts = args.strip().split()
        sub = parts[0].lower() if parts else "help"

        if sub == "help":
            await ctx.send(
                "**Auto Reactor Controls**\n"
                "`<p>autoreact status` — View active configuration & stats\n"
                "`<p>autoreact on | off | toggle` — Toggle execution state\n"
                "`<p>autoreact add <id|@mention>` — Add user to target list\n"
                "`<p>autoreact remove <id>` — Remove user from target list\n"
                "`<p>autoreact list` — View all target users & overrides\n"
                "`<p>autoreact server [guild_id|clear]` — Set or clear default server\n"
                "`<p>autoreact emoji <emoji1, emoji2>` — Set default emojis\n"
                "`<p>autoreact super [on|off]` — Toggle super / burst reactions\n"
                "`<p>autoreact channel <add|remove|clear> [id]` — Manage channel filters\n"
                "`<p>autoreact user <id> server <guild_id|clear>` — Set per-user server\n"
                "`<p>autoreact user <id> emoji <emojis|clear>` — Set per-user emojis\n"
                "`<p>autoreact user <id> reset` — Reset user to global defaults\n"
                "`<p>autoreact clear [targets|channels|all]` — Clear lists"
            )
            return

        if sub == "status":
            emoji_disp = emoji_list_to_display(settings["emoji_list"])
            mode = "Super (Burst) 💥" if settings.get("super_reactions") else "Normal"
            scope = f"Server `{settings['target_guild_id']}`" if settings.get("target_guild_id") else "Global (All servers & DMs)"
            targets = settings.get("target_users", [])
            targets_preview = ", ".join([f"`{u['id']}`" for u in targets[:4]]) if targets else "None"
            if len(targets) > 4:
                targets_preview += f" (+{len(targets) - 4} more)"

            await ctx.send(
                f"**Auto Reactor Status**\n"
                f"• Enabled: `{settings['enabled']}`\n"
                f"• Target Users ({len(targets)}): {targets_preview}\n"
                f"• Default Scope: {scope}\n"
                f"• Mode: `{mode}`\n"
                f"• Default Emojis ({len(settings['emoji_list'])}): `{emoji_disp}`\n"
                f"• Channel Filters: `{len(settings.get('channel_allowlist', []))}`"
            )
            return

        if sub in ("on", "enable"):
            settings["enabled"] = True
            persist()
            if "enabled_toggle" in ui_refs:
                ui_refs["enabled_toggle"].checked = True
            await ctx.send("Auto reactor **enabled**.")
            return

        if sub in ("off", "disable"):
            settings["enabled"] = False
            persist()
            if "enabled_toggle" in ui_refs:
                ui_refs["enabled_toggle"].checked = False
            await ctx.send("Auto reactor **disabled**.")
            return

        if sub == "toggle":
            settings["enabled"] = not settings.get("enabled", True)
            persist()
            if "enabled_toggle" in ui_refs:
                ui_refs["enabled_toggle"].checked = settings["enabled"]
            state_str = "enabled" if settings["enabled"] else "disabled"
            await ctx.send(f"Auto reactor is now **{state_str}**.")
            return

        if sub == "super":
            if len(parts) > 1:
                val = parts[1].lower() in ("true", "1", "yes", "on")
            else:
                val = not settings.get("super_reactions", False)
            settings["super_reactions"] = val
            persist()
            if "super_toggle" in ui_refs:
                ui_refs["super_toggle"].checked = val
            val_str = "enabled" if val else "disabled"
            await ctx.send(f"Super reactions (burst) are now **{val_str}**.")
            return

        if sub == "add":
            if len(parts) < 2:
                await ctx.send("Usage: `<p>autoreact add <user_id or mention>`")
                return
            clean_id = parts[1].replace("<@", "").replace("!", "").replace(">", "").strip()
            if not clean_id.isdigit():
                await ctx.send("Error: User ID must be numeric.")
                return
            existing = next((t for t in settings.get("target_users", []) if t["id"] == clean_id), None)
            if not existing:
                settings["target_users"].append({"id": clean_id, "server_id": "", "emojis": [], "channels": []})
                persist()
                sync_target_table()
                await ctx.send(f"Added target user `{clean_id}` ({get_user_display_name(clean_id)}).")
            else:
                await ctx.send(f"User `{clean_id}` is already in the target list.")
            return

        if sub in ("remove", "delete"):
            if len(parts) < 2:
                await ctx.send("Usage: `<p>autoreact remove <user_id>`")
                return
            clean_id = parts[1].replace("<@", "").replace("!", "").replace(">", "").strip()
            existing = next((t for t in settings.get("target_users", []) if t["id"] == clean_id), None)
            if existing:
                settings["target_users"].remove(existing)
                persist()
                sync_target_table()
                await ctx.send(f"Removed target user `{clean_id}`.")
            else:
                await ctx.send(f"User `{clean_id}` not found in target list.")
            return

        if sub == "list":
            targets = settings.get("target_users", [])
            if not targets:
                await ctx.send("No target users configured.")
                return
            lines = []
            for t in targets:
                uid = t["id"]
                custom_notes = []
                if t.get("server_id"):
                    custom_notes.append(f"Server: {t['server_id']}")
                if t.get("emojis"):
                    custom_notes.append(f"Emojis: {', '.join(t['emojis'])}")
                if t.get("channels"):
                    custom_notes.append(f"Channels: {len(t['channels'])}")
                custom_str = f" [{', '.join(custom_notes)}]" if custom_notes else " [Default Scope]"
                lines.append(f"• `{uid}` — **{get_user_display_name(uid)}**{custom_str}")
            await ctx.send(f"**Target Users ({len(targets)})**:\n" + "\n".join(lines))
            return

        if sub == "user":
            if len(parts) < 3:
                await ctx.send("Usage: `<p>autoreact user <id> <server|emoji|reset> [value]`")
                return
            clean_uid = parts[1].replace("<@", "").replace("!", "").replace(">", "").strip()
            target = next((t for t in settings.get("target_users", []) if t["id"] == clean_uid), None)
            if not target:
                await ctx.send(f"Error: User `{clean_uid}` is not in target list. Use `<p>autoreact add {clean_uid}` first.")
                return

            action = parts[2].lower()
            if action == "reset":
                target["server_id"] = ""
                target["emojis"] = []
                target["channels"] = []
                persist()
                sync_target_table()
                await ctx.send(f"Reset `{clean_uid}` ({get_user_display_name(clean_uid)}) to global defaults.")
                return

            if action == "server":
                if len(parts) < 4 or parts[3].lower() in ("clear", "none", "default"):
                    target["server_id"] = ""
                    persist()
                    sync_target_table()
                    await ctx.send(f"Cleared server override for `{clean_uid}` (now inherits default scope).")
                else:
                    new_sid = parts[3].strip()
                    target["server_id"] = new_sid
                    persist()
                    sync_target_table()
                    await ctx.send(f"Set server override for `{clean_uid}` to `{new_sid}`.")
                return

            if action == "emoji":
                if len(parts) < 4 or parts[3].lower() in ("clear", "none", "default"):
                    target["emojis"] = []
                    persist()
                    sync_target_table()
                    await ctx.send(f"Cleared emoji override for `{clean_uid}` (now inherits default emojis).")
                else:
                    raw_e = " ".join(parts[3:]).strip()
                    parsed = parse_emoji_input(raw_e)
                    target["emojis"] = parsed
                    persist()
                    sync_target_table()
                    await ctx.send(f"Set emoji override for `{clean_uid}` to: `{emoji_list_to_display(parsed)}`.")
                return

            await ctx.send("Usage: `<p>autoreact user <id> <server|emoji|reset> [value]`")
            return

        if sub == "server":
            if len(parts) < 2 or parts[1].lower() in ("clear", "all", "none", "global"):
                settings["target_guild_id"] = ""
                persist()
                if "guild_input" in ui_refs:
                    ui_refs["guild_input"].value = ""
                await ctx.send("Default target server cleared. Reactions are now **global** across all servers & DMs.")
                return
            clean_gid = parts[1].strip()
            if not clean_gid.isdigit():
                await ctx.send("Error: Server ID must be numeric.")
                return
            settings["target_guild_id"] = clean_gid
            persist()
            if "guild_input" in ui_refs:
                ui_refs["guild_input"].value = clean_gid
            await ctx.send(f"Default target server scope set to `{clean_gid}`.")
            return

        if sub == "emoji":
            raw_emojis = " ".join(parts[1:]).strip()
            if not raw_emojis:
                await ctx.send("Usage: `<p>autoreact emoji <emoji1, emoji2, ...>`")
                return
            parsed = parse_emoji_input(raw_emojis)
            if not parsed:
                await ctx.send("Error: No valid emojis provided.")
                return
            settings["emoji_list"] = parsed
            persist()
            if "emoji_input" in ui_refs:
                ui_refs["emoji_input"].value = emoji_list_to_display(parsed)
            if "emoji_preview" in ui_refs:
                ui_refs["emoji_preview"].content = f"Preview ({len(parsed)}/{MAX_EMOJIS}): {emoji_list_to_display(parsed)}"
            await ctx.send(f"Default reaction emojis updated ({len(parsed)}): `{emoji_list_to_display(parsed)}`")
            return

        if sub == "channel":
            if len(parts) < 2:
                await ctx.send("Usage: `<p>autoreact channel <add|remove|clear|list> [id]`")
                return
            action = parts[1].lower()
            if action == "list":
                channels = settings.get("channel_allowlist", [])
                if not channels:
                    await ctx.send("No channel filters active (all channels allowed).")
                else:
                    clist = [f"• `{c}` ({get_channel_display_name(c)})" for c in channels]
                    await ctx.send(f"**Channel Filters ({len(channels)})**:\n" + "\n".join(clist))
                return
            if action == "clear":
                settings["channel_allowlist"] = []
                persist()
                sync_channels_table()
                await ctx.send("All channel filters cleared.")
                return
            if len(parts) < 3:
                await ctx.send(f"Usage: `<p>autoreact channel {action} <id>`")
                return
            cid = parts[2].replace("<#", "").replace(">", "").strip()
            if not cid.isdigit():
                await ctx.send("Error: Channel ID must be numeric.")
                return
            if action == "add":
                if cid not in settings.get("channel_allowlist", []):
                    settings["channel_allowlist"].append(cid)
                    persist()
                    sync_channels_table()
                    await ctx.send(f"Added channel `{cid}` ({get_channel_display_name(cid)}) to allowlist.")
                else:
                    await ctx.send(f"Channel `{cid}` is already in allowlist.")
            elif action in ("remove", "delete"):
                if cid in settings.get("channel_allowlist", []):
                    settings["channel_allowlist"].remove(cid)
                    persist()
                    sync_channels_table()
                    await ctx.send(f"Removed channel `{cid}` from allowlist.")
                else:
                    await ctx.send(f"Channel `{cid}` not found in allowlist.")
            return

        if sub == "clear":
            target_to_clear = parts[1].lower() if len(parts) > 1 else "all"
            if target_to_clear in ("targets", "users"):
                settings["target_users"] = []
                persist()
                sync_target_table()
                await ctx.send("Cleared all target users.")
            elif target_to_clear in ("channels", "channel"):
                settings["channel_allowlist"] = []
                persist()
                sync_channels_table()
                await ctx.send("Cleared all channel filters.")
            elif target_to_clear == "all":
                settings["target_users"] = []
                settings["channel_allowlist"] = []
                settings["target_guild_id"] = ""
                persist()
                sync_target_table()
                sync_channels_table()
                if "guild_input" in ui_refs:
                    ui_refs["guild_input"].value = ""
                await ctx.send("Cleared targets, channels, and default server scope.")
            else:
                await ctx.send("Unknown clear target. Use: `<p>autoreact clear [targets|channels|all]`")
            return

        await ctx.send("Unknown subcommand. Use `<p>autoreact help`.")

    # ── Reactor Listener ────────────────────────────────────────────────────────

    @bot.listen("on_message")
    async def auto_react_listener(message):
        if not settings.get("enabled", True):
            return

        author_id_str = str(message.author.id)
        target_entry = None
        for t in settings.get("target_users", []):
            if isinstance(t, dict) and t.get("id") == author_id_str:
                target_entry = t
                break
            if isinstance(t, str) and t == author_id_str:
                target_entry = {"id": t, "server_id": "", "emojis": [], "channels": []}
                break

        if not target_entry:
            return

        # Bot ignore check (except for yourself if your user ID is explicitly targeted)
        is_self = hasattr(bot, "user") and bot.user and (message.author.id == bot.user.id)
        if not is_self and settings.get("ignore_bots", True) and getattr(message.author, "bot", False):
            return

        # Resolve server scope: per-user override or fallback to global
        user_server = target_entry.get("server_id", "").strip()
        effective_guild = user_server if user_server else str(settings.get("target_guild_id", "")).strip()

        if effective_guild and effective_guild.lower() not in ("global", "all"):
            guild_id = getattr(getattr(message, "guild", None), "id", None)
            if not guild_id or str(guild_id) != effective_guild:
                return

        # Resolve channel filters: per-user override or fallback to global
        user_channels = target_entry.get("channels", [])
        effective_channels = user_channels if user_channels else settings.get("channel_allowlist", [])
        if effective_channels and str(message.channel.id) not in effective_channels:
            return

        # Deduplicate recent messages
        if message.id in recent_reacted_ids:
            return
        recent_reacted_ids.append(message.id)

        # Resolve emojis: per-user override or fallback to global
        user_emojis = target_entry.get("emojis", [])
        effective_emojis = user_emojis if user_emojis else settings.get("emoji_list", ["👍"])
        if not effective_emojis:
            return

        burst = bool(settings.get("super_reactions", False))

        for emoji in effective_emojis:
            emoji = emoji.strip()
            if not emoji:
                continue
            await add_reaction_raw(message, emoji, burst=burst)
            await asyncio.sleep(0.4)

    # ── UI Builder ──────────────────────────────────────────────────────────────

    ui_refs = {}
    selected_edit_user = [None]  # tracks active target dict for override editor

    tab = Tab(name="Auto Reactor", icon="star", title="Auto Reactor")
    main_container = tab.create_container(type="rows", gap=4, width="full")

    # ── Top Section: 2 Columns Side-by-Side (50% / 50%) for Controls & Overrides ──
    top_container = main_container.create_container(type="columns", gap=4, width="full")

    # Card 1 - General Configuration
    config_card = top_container.create_card(type="rows", gap=3)
    config_card.create_ui_element(UI.Text, content="General Settings", size="lg", weight="bold")

    # Toggles Row with instant onChange
    toggles_row = config_card.create_group(type="columns", gap=4, full_width=True)
    ui_refs["enabled_toggle"] = toggles_row.create_ui_element(
        UI.Toggle, label="Enabled", checked=bool(settings.get("enabled", True))
    )
    ui_refs["ignore_bots_toggle"] = toggles_row.create_ui_element(
        UI.Toggle, label="Ignore Bots", checked=bool(settings.get("ignore_bots", True))
    )
    ui_refs["super_toggle"] = toggles_row.create_ui_element(
        UI.Toggle, label="Super Reactions", checked=bool(settings.get("super_reactions", False))
    )

    # Default Server Scope Input (Optional)
    guild_input_group = config_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["guild_input"] = guild_input_group.create_ui_element(
        UI.Input,
        label="Default Server ID (Optional)",
        value=settings.get("target_guild_id", ""),
        placeholder="Leave blank for all servers & DMs",
        full_width=True,
    )
    clear_server_btn = guild_input_group.create_ui_element(
        UI.Button, label="Clear Scope", variant="bordered", color="default"
    )

    # Default Emojis Input
    ui_refs["emoji_input"] = config_card.create_ui_element(
        UI.Input,
        label="Default Emojis (up to 5, comma-separated)",
        value=emoji_list_to_display(settings.get("emoji_list", ["👍"])),
        placeholder="👍, ❤️, <:fire:123456789012345678>",
        full_width=True,
    )

    ui_refs["emoji_preview"] = config_card.create_ui_element(
        UI.Text,
        content=f"Default Preview ({len(settings.get('emoji_list', ['👍']))}/{MAX_EMOJIS}): {emoji_list_to_display(settings.get('emoji_list', ['👍']))}",
        size="sm",
    )

    save_btn = config_card.create_ui_element(
        UI.Button, label="Save General Settings", variant="cta", color="primary", full_width=True
    )

    # Card 2 - Per-User Override Inspector
    override_card = top_container.create_card(type="rows", gap=3)
    override_card.create_ui_element(UI.Text, content="Target Overrides", size="lg", weight="bold")

    override_header = override_card.create_ui_element(
        UI.Text,
        content="Click 'Edit' on any target user to customize their specific server, emojis, or channels.",
        size="sm",
        color="#94a3b8"
    )

    override_server_input = override_card.create_ui_element(
        UI.Input,
        label="Server Override",
        placeholder="e.g. 123456789 (leave blank to inherit default, or 'global')",
        full_width=True,
    )

    override_emojis_input = override_card.create_ui_element(
        UI.Input,
        label="Emojis Override",
        placeholder="e.g. 🔥, 💀 (leave blank to inherit default)",
        full_width=True,
    )

    override_channels_input = override_card.create_ui_element(
        UI.Input,
        label="Channels Override (comma-separated IDs)",
        placeholder="e.g. 12345, 67890 (leave blank to inherit)",
        full_width=True,
    )

    override_btn_group = override_card.create_group(type="columns", gap=2, full_width=True)
    save_override_btn = override_btn_group.create_ui_element(
        UI.Button, label="Save Overrides", variant="solid", color="primary"
    )
    reset_override_btn = override_btn_group.create_ui_element(
        UI.Button, label="Reset to Defaults", variant="bordered", color="default"
    )

    # ── Bottom Section: Spacious Full-Width Cards for Tables ───────────────────
    targets_card = main_container.create_card(type="rows", gap=3, width="full", disallow_shrink=True)
    targets_card.create_ui_element(UI.Text, content="Target Users", size="lg", weight="bold")

    add_target_row = targets_card.create_group(type="columns", gap=2, full_width=True)
    target_input = add_target_row.create_ui_element(
        UI.Input,
        label="User ID",
        placeholder="123456789012345678",
        full_width=True,
    )
    add_target_btn = add_target_row.create_ui_element(
        UI.Button, label="Add Target", variant="solid", color="primary"
    )
    clear_targets_btn = add_target_row.create_ui_element(
        UI.Button, label="Clear All", variant="ghost", color="danger"
    )

    def build_target_rows():
        targets = settings.get("target_users", [])
        if not targets:
            return [{
                "id": "none",
                "cells": [
                    {"text": "No targets configured"},
                    {"text": "Add a user ID above"},
                    {"text": "-"},
                    {}
                ]
            }]
        rows = []
        for t in targets:
            uid = t["id"]
            overrides = []
            if t.get("server_id"):
                overrides.append(f"Server: {t['server_id']}")
            if t.get("emojis"):
                overrides.append(f"Emojis: {', '.join(t['emojis'])}")
            if t.get("channels"):
                overrides.append(f"Chs: {len(t['channels'])}")
            override_str = " | ".join(overrides) if overrides else "Default (Global)"

            rows.append({
                "id": str(uid),
                "cells": [
                    {"text": get_user_display_name(str(uid))},
                    {"text": str(uid)},
                    {"text": override_str},
                    {}
                ]
            })
        return rows

    def handle_edit_target(row_id):
        if not row_id or row_id == "none":
            return
        uid = str(row_id).strip()
        target = next((t for t in settings.get("target_users", []) if t["id"] == uid), None)
        if not target:
            safe_toast("ERROR", "Not Found", "Target user not found.")
            return
        selected_edit_user[0] = target
        override_header.content = f"Editing Overrides: {get_user_display_name(uid)} ({uid})"
        override_server_input.value = target.get("server_id", "")
        override_emojis_input.value = ", ".join(target.get("emojis", []))
        override_channels_input.value = ", ".join(target.get("channels", []))
        safe_toast("INFO", "Editing User", f"Loaded overrides for {get_user_display_name(uid)}.")

    def handle_remove_target(row_id):
        if not row_id or row_id == "none":
            return
        uid = str(row_id).strip()
        target = next((t for t in settings.get("target_users", []) if t["id"] == uid), None)
        if target:
            settings["target_users"].remove(target)
            persist()
            sync_target_table()
            if selected_edit_user[0] and selected_edit_user[0].get("id") == uid:
                selected_edit_user[0] = None
                override_header.content = "Click 'Edit' on any target user to customize their specific server, emojis, or channels."
                override_server_input.value = ""
                override_emojis_input.value = ""
                override_channels_input.value = ""
            safe_toast("SUCCESS", "Removed Target", f"User {uid} removed from targets.")

    targets_table = targets_card.create_ui_element(
        UI.Table,
        search=False,
        selectable=False,
        items_per_page=5,
        columns=[
            {"type": "text", "label": "User"},
            {"type": "text", "label": "User ID"},
            {"type": "text", "label": "Overrides"},
            {
                "type": "button",
                "label": "Actions",
                "buttons": [
                    {"label": "Edit", "color": "default", "onClick": handle_edit_target},
                    {"label": "Remove", "color": "danger", "onClick": handle_remove_target}
                ]
            }
        ],
        rows=build_target_rows()
    )
    ui_refs["targets_table"] = targets_table

    def sync_target_table():
        try:
            targets_table.rows = build_target_rows()
        except Exception as e:
            print(f"[AutoReactor] Error updating targets table: {e}", type_="ERROR")

    # ── Channel Filters Table (Full-Width Card) ─────────────────────────────────
    channels_card = main_container.create_card(type="rows", gap=3, width="full", disallow_shrink=True)
    channels_card.create_ui_element(UI.Text, content="Channel Filters", size="lg", weight="bold")

    add_channel_row = channels_card.create_group(type="columns", gap=2, full_width=True)
    channel_input = add_channel_row.create_ui_element(
        UI.Input,
        label="Channel ID",
        placeholder="123456789012345678",
        full_width=True,
    )
    add_channel_btn = add_channel_row.create_ui_element(
        UI.Button, label="Add Channel", variant="solid", color="primary"
    )
    clear_channels_btn = add_channel_row.create_ui_element(
        UI.Button, label="Clear All", variant="ghost", color="danger"
    )

    def build_channel_rows():
        channels = settings.get("channel_allowlist", [])
        if not channels:
            return [{
                "id": "none",
                "cells": [
                    {"text": "No channel filters active"},
                    {"text": "All channels allowed"},
                    {}
                ]
            }]
        rows = []
        for cid in channels:
            rows.append({
                "id": str(cid),
                "cells": [
                    {"text": get_channel_display_name(str(cid))},
                    {"text": str(cid)},
                    {}
                ]
            })
        return rows

    def handle_remove_channel(row_id):
        if not row_id or row_id == "none":
            return
        cid = str(row_id).strip()
        if cid in settings.get("channel_allowlist", []):
            settings["channel_allowlist"].remove(cid)
            persist()
            sync_channels_table()
            safe_toast("SUCCESS", "Removed Channel", f"Channel {cid} removed from allowlist.")

    channels_table = channels_card.create_ui_element(
        UI.Table,
        search=False,
        selectable=False,
        items_per_page=5,
        columns=[
            {"type": "text", "label": "Channel"},
            {"type": "text", "label": "Channel ID"},
            {
                "type": "button",
                "label": "Action",
                "buttons": [
                    {"label": "Remove", "color": "danger", "onClick": handle_remove_channel}
                ]
            }
        ],
        rows=build_channel_rows()
    )
    ui_refs["channels_table"] = channels_table

    def sync_channels_table():
        try:
            channels_table.rows = build_channel_rows()
        except Exception as e:
            print(f"[AutoReactor] Error updating channels table: {e}", type_="ERROR")

    # ── UI Event Callbacks ──────────────────────────────────────────────────────

    # Toggle onChange handlers for instant auto-save
    async def on_enabled_change(checked):
        settings["enabled"] = bool(checked)
        persist()
        safe_toast("SUCCESS", "Auto Reactor", f"Status set to {'Enabled' if checked else 'Disabled'}.")

    async def on_ignore_bots_change(checked):
        settings["ignore_bots"] = bool(checked)
        persist()
        safe_toast("INFO", "Ignore Bots", f"Ignore Bots set to {'On' if checked else 'Off'}.")

    async def on_super_toggle_change(checked):
        settings["super_reactions"] = bool(checked)
        persist()
        safe_toast("INFO", "Super Reactions", f"Super Reactions set to {'On' if checked else 'Off'}.")

    ui_refs["enabled_toggle"].onChange = on_enabled_change
    ui_refs["ignore_bots_toggle"].onChange = on_ignore_bots_change
    ui_refs["super_toggle"].onChange = on_super_toggle_change

    def sync_general_from_ui():
        settings["enabled"] = bool(ui_refs["enabled_toggle"].checked)
        settings["ignore_bots"] = bool(ui_refs["ignore_bots_toggle"].checked)
        settings["super_reactions"] = bool(ui_refs["super_toggle"].checked)
        settings["target_guild_id"] = (ui_refs["guild_input"].value or "").strip()

        raw_emojis = (ui_refs["emoji_input"].value or "").strip()
        parsed = parse_emoji_input(raw_emojis)
        settings["emoji_list"] = parsed if parsed else ["👍"]

    async def on_save_general():
        sync_general_from_ui()
        persist()
        emoji_count = len(settings["emoji_list"])
        ui_refs["emoji_preview"].content = f"Default Preview ({emoji_count}/{MAX_EMOJIS}): {emoji_list_to_display(settings['emoji_list'])}"

        mode = "Super (Burst) 💥" if settings["super_reactions"] else "Normal"
        scope = f"Server {settings['target_guild_id']}" if settings["target_guild_id"] else "Global (all servers & DMs)"
        safe_toast("SUCCESS", "General Settings Saved", f"Mode: {mode} | Scope: {scope}")

    async def on_clear_server():
        settings["target_guild_id"] = ""
        ui_refs["guild_input"].value = ""
        persist()
        safe_toast("SUCCESS", "Default Scope Cleared", "Reactions are now global across all servers & DMs.")

    async def on_add_target():
        raw = (target_input.value or "").strip()
        clean_id = raw.replace("<@", "").replace("!", "").replace(">", "").strip()
        if not clean_id.isdigit():
            safe_toast("ERROR", "Invalid ID", "User ID must be numeric.")
            return
        existing = next((t for t in settings.get("target_users", []) if t["id"] == clean_id), None)
        if not existing:
            new_target = {"id": clean_id, "server_id": "", "emojis": [], "channels": []}
            settings["target_users"].append(new_target)
            persist()
            sync_target_table()
            target_input.value = ""
            safe_toast("SUCCESS", "Target Added", f"Added user {clean_id} ({get_user_display_name(clean_id)}).")
        else:
            safe_toast("INFO", "Already Exists", f"User {clean_id} is already in the target list.")

    async def on_clear_targets():
        if not settings.get("target_users"):
            safe_toast("INFO", "Empty", "Target list is already empty.")
            return
        count = len(settings["target_users"])
        settings["target_users"] = []
        selected_edit_user[0] = None
        override_header.content = "Click 'Edit' on any target user to customize their specific server, emojis, or channels."
        override_server_input.value = ""
        override_emojis_input.value = ""
        override_channels_input.value = ""
        persist()
        sync_target_table()
        safe_toast("SUCCESS", "Cleared Targets", f"Removed {count} targets.")

    async def on_save_overrides():
        if not selected_edit_user[0]:
            safe_toast("ERROR", "No Target Selected", "Click 'Edit' on a user in the table first.")
            return
        target = selected_edit_user[0]
        target["server_id"] = (override_server_input.value or "").strip()
        raw_e = (override_emojis_input.value or "").strip()
        target["emojis"] = parse_emoji_input(raw_e) if raw_e else []
        raw_c = (override_channels_input.value or "").strip()
        target["channels"] = [c.strip() for c in raw_c.split(",") if c.strip() and c.strip().isdigit()]
        persist()
        sync_target_table()
        safe_toast("SUCCESS", "Overrides Saved", f"Saved overrides for {get_user_display_name(target['id'])}.")

    async def on_reset_overrides():
        if not selected_edit_user[0]:
            safe_toast("ERROR", "No Target Selected", "Click 'Edit' on a user in the table first.")
            return
        target = selected_edit_user[0]
        target["server_id"] = ""
        target["emojis"] = []
        target["channels"] = []
        override_server_input.value = ""
        override_emojis_input.value = ""
        override_channels_input.value = ""
        persist()
        sync_target_table()
        safe_toast("SUCCESS", "Reset Overrides", f"Reset {get_user_display_name(target['id'])} to global defaults.")

    async def on_add_channel():
        raw = (channel_input.value or "").strip()
        clean_id = raw.replace("<#", "").replace(">", "").strip()
        if not clean_id.isdigit():
            safe_toast("ERROR", "Invalid ID", "Channel ID must be numeric.")
            return
        if clean_id not in settings.get("channel_allowlist", []):
            settings["channel_allowlist"].append(clean_id)
            persist()
            channel_input.value = ""
            sync_channels_table()
            safe_toast("SUCCESS", "Channel Added", f"Channel {clean_id} added.")
        else:
            safe_toast("INFO", "Already Exists", "Channel already in allowlist.")

    async def on_clear_channels():
        if not settings.get("channel_allowlist"):
            safe_toast("INFO", "Empty", "Channel filter is already empty.")
            return
        count = len(settings["channel_allowlist"])
        settings["channel_allowlist"] = []
        persist()
        sync_channels_table()
        safe_toast("SUCCESS", "Cleared Channels", f"Removed {count} channel filters.")

    save_btn.onClick = on_save_general
    clear_server_btn.onClick = on_clear_server
    add_target_btn.onClick = on_add_target
    clear_targets_btn.onClick = on_clear_targets
    save_override_btn.onClick = on_save_overrides
    reset_override_btn.onClick = on_reset_overrides
    add_channel_btn.onClick = on_add_channel
    clear_channels_btn.onClick = on_clear_channels

    tab.render()


script_function()