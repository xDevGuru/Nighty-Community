@nightyScript(
    name="Auto Responder [UI]",
    author="Factz",
    description="Auto-responder with pattern matching, response rotation, typing delay, and UI management.",
    usage="<p>autoresponder help"
)
def auto_responder_script():
    import os
    import re
    import time
    import json
    import random
    import asyncio
    import collections
    from pathlib import Path

    # ── Path Resolution & Safe Persistence ──────────────────────────────────────
    appdata = os.environ.get('APPDATA', '')
    base_dir = os.path.join(appdata, 'Nighty Selfbot') if appdata else os.getcwd()
    json_dir = os.path.join(base_dir, 'data', 'scripts', 'json')
    settings_file = os.path.join(json_dir, 'auto_responder_settings.json')

    def ensure_json_dir():
        os.makedirs(json_dir, exist_ok=True)

    DEFAULT_SETTINGS = {
        "enabled": False,
        "target_guild_id": "",
        "global_cooldown": 2.5,
        "default_user_cooldown": 15.0,
        "typing_simulation": True,
        "ignore_bots": True,
        "ignore_dms": False,
        "mention_only_default": False,
        "rules": [],
        "stats": {
            "total_responses": 0,
            "last_triggered_rule": "None",
            "last_triggered_time": 0
        }
    }

    def load_settings():
        ensure_json_dir()
        if not os.path.isfile(settings_file):
            return json.loads(json.dumps(DEFAULT_SETTINGS))
        try:
            with open(settings_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    return json.loads(json.dumps(DEFAULT_SETTINGS))
                merged = json.loads(json.dumps(DEFAULT_SETTINGS))
                merged.update(data)
                if "rules" not in merged or not isinstance(merged["rules"], list):
                    merged["rules"] = json.loads(json.dumps(DEFAULT_SETTINGS["rules"]))
                if "stats" not in merged or not isinstance(merged["stats"], dict):
                    merged["stats"] = json.loads(json.dumps(DEFAULT_SETTINGS["stats"]))
                return merged
        except Exception as e:
            print(f"[AutoResponder] Load settings failed: {e}", type_="ERROR")
            return json.loads(json.dumps(DEFAULT_SETTINGS))

    settings = load_settings()

    def persist():
        ensure_json_dir()
        try:
            with open(settings_file, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[AutoResponder] Save settings failed: {e}", type_="ERROR")

    # ── State & Telemetry ───────────────────────────────────────────────────────
    last_global_response = [0.0]
    rule_cooldowns = {}             # rule_id -> timestamp
    user_cooldowns = {}             # (user_id, rule_id) -> timestamp
    loop_history = collections.deque(maxlen=25)  # (timestamp, (channel_id, user_id))
    recent_processed_msg_ids = collections.deque(maxlen=200)
    editing_rule_id = [None]        # None when creating, or str rule_id when editing

    # ── Protective Helpers ──────────────────────────────────────────────────────
    def safe_toast(toast_type: str, title: str, description: str):
        try:
            t = str(toast_type).strip().upper()
            if t not in ("INFO", "SUCCESS", "ERROR"):
                t = "ERROR" if any(k in t for k in ("WARN", "FAIL", "ERR")) else "INFO"
            tab.toast(type=t, title=str(title), description=str(description)[:120])
        except Exception:
            pass

    def render_template(tmpl: str, message, rule: dict) -> str:
        author = message.author
        guild = getattr(message, "guild", None)
        channel = message.channel

        out = tmpl
        out = out.replace("{user}", getattr(author, "mention", f"@{author.name}"))
        out = out.replace("{username}", getattr(author, "name", "User"))
        out = out.replace("{display_name}", getattr(author, "display_name", author.name))
        out = out.replace("{user_id}", str(author.id))
        out = out.replace("{server}", getattr(guild, "name", "Direct Message") if guild else "Direct Message")
        out = out.replace("{server_id}", str(guild.id) if guild else "0")
        out = out.replace("{channel}", getattr(channel, "mention", f"#{getattr(channel, 'name', 'chat')}") if hasattr(channel, "name") else "DM")
        out = out.replace("{channel_id}", str(channel.id))
        out = out.replace("{count}", str(rule.get("triggers_count", 0) + 1))

        now = time.time()
        out = out.replace("{time}", time.strftime("%H:%M:%S"))
        out = out.replace("{date}", time.strftime("%Y-%m-%d"))
        out = out.replace("{timestamp}", f"<t:{int(now)}:R>")

        # Dynamic random choice: {choose:opt1|opt2|opt3}
        def choose_sub(m):
            opts = [o.strip() for o in m.group(1).split("|") if o.strip()]
            return random.choice(opts) if opts else ""
        out = re.sub(r"\{choose:([^}]+)\}", choose_sub, out)

        # Dynamic number range: {random:min-max}
        def rand_sub(m):
            try:
                low = int(m.group(1))
                high = int(m.group(2))
                return str(random.randint(low, high))
            except Exception:
                return "0"
        out = re.sub(r"\{random:(\d+)-(\d+)\}", rand_sub, out)

        return out

    async def simulate_typing(channel, text: str):
        if not settings.get("typing_simulation", True):
            return
        try:
            # Human typing speed emulation: ~30-50 chars/sec with jitter
            char_count = len(text)
            calc_delay = min(4.0, max(0.8, char_count / 25.0)) * random.uniform(0.9, 1.2)
            async with channel.typing():
                await asyncio.sleep(calc_delay)
        except Exception:
            pass

    def check_rule_match(rule: dict, content: str) -> bool:
        triggers = rule.get("triggers", [])
        if not triggers:
            return False

        case_sensitive = bool(rule.get("case_sensitive", False))
        norm_content = content if case_sensitive else content.lower()
        match_type = str(rule.get("match_type", "contains")).lower()

        if match_type == "regex":
            flags = 0 if case_sensitive else re.IGNORECASE
            for pattern in triggers:
                try:
                    if re.search(pattern, content, flags):
                        return True
                except Exception:
                    pass
            return False

        if match_type == "all_of":
            # Message must contain every keyword in triggers
            for t in triggers:
                clean_t = t if case_sensitive else t.lower()
                if clean_t and clean_t not in norm_content:
                    return False
            return True

        if match_type == "any_of":
            # Message must contain at least one keyword in triggers
            for t in triggers:
                clean_t = t if case_sensitive else t.lower()
                if clean_t and clean_t in norm_content:
                    return True
            return False

        # Single or multi item standard comparisons
        for t in triggers:
            clean_t = t if case_sensitive else t.lower()
            if not clean_t:
                continue

            if match_type == "exact":
                if norm_content.strip() == clean_t.strip():
                    return True
            elif match_type == "startswith":
                if norm_content.startswith(clean_t):
                    return True
            elif match_type == "endswith":
                if norm_content.endswith(clean_t):
                    return True
            else:  # contains fallback
                if clean_t in norm_content:
                    return True

        return False

    # ── Core Message Dispatcher ────────────────────────────────────────────────
    @bot.listen("on_message")
    async def auto_responder_listener(message):
        if not settings.get("enabled", False):
            return

        # Permanent Self-Immunity (Anti-Feedback Guard)
        if hasattr(bot, "user") and bot.user and (message.author.id == bot.user.id):
            return

        # Bot and Webhook filtering
        if settings.get("ignore_bots", True) and getattr(message.author, "bot", False):
            return
        if getattr(message, "webhook_id", None):
            return

        # Deduplicate processed snowflakes
        if message.id in recent_processed_msg_ids:
            return
        recent_processed_msg_ids.append(message.id)

        # Message Content
        content = getattr(message, "content", "") or ""
        if not content and not getattr(message, "attachments", None):
            return

        now = time.time()
        is_dm = message.guild is None

        # Master DM filter
        if is_dm and settings.get("ignore_dms", False):
            return

        # Ping-Pong / Fast Loop Shield (Max 3 triggers per 6s per channel+user pair)
        loop_key = (message.channel.id, message.author.id)
        loop_history.append((now, loop_key))
        recent_hits = sum(1 for t, k in loop_history if (now - t) < 6.0 and k == loop_key)
        if recent_hits > 3:
            return

        # Global Script Cooldown Check
        global_cd = float(settings.get("global_cooldown", 2.5))
        if (now - last_global_response[0]) < global_cd:
            return

        # Global Server Filter Check
        target_guild = str(settings.get("target_guild_id", "")).strip()
        if target_guild and target_guild.lower() not in ("all", "global", "none", ""):
            if not message.guild or str(message.guild.id) != target_guild:
                return

        # Scan Rules
        for rule in settings.get("rules", []):
            if not rule.get("enabled", True):
                continue

            rule_id = rule.get("id", "")

            # Per-Rule Server Filter Check
            rule_guild = str(rule.get("guild_id", "")).strip()
            if rule_guild and rule_guild.lower() not in ("all", "global", "none", ""):
                if not message.guild or str(message.guild.id) != rule_guild:
                    continue

            # Scope Check
            scope = str(rule.get("scope", "everywhere")).lower()
            if scope == "servers_only" and is_dm:
                continue
            if scope == "dms_only" and not is_dm:
                continue

            # Whitelist / Blacklist Filters
            if message.guild:
                gid_str = str(message.guild.id)
                w_guilds = rule.get("whitelist_guilds", [])
                if w_guilds and gid_str not in w_guilds:
                    continue
                b_guilds = rule.get("blacklist_guilds", [])
                if b_guilds and gid_str in b_guilds:
                    continue

            cid_str = str(message.channel.id)
            w_channels = rule.get("whitelist_channels", [])
            if w_channels and cid_str not in w_channels:
                continue
            b_channels = rule.get("blacklist_channels", [])
            if b_channels and cid_str in b_channels:
                continue

            uid_str = str(message.author.id)
            w_users = rule.get("whitelist_users", [])
            if w_users and uid_str not in w_users:
                continue
            b_users = rule.get("blacklist_users", [])
            if b_users and uid_str in b_users:
                continue

            # Mention-Only Requirement
            mention_only = rule.get("mention_only", False) or settings.get("mention_only_default", False)
            if mention_only:
                is_mentioned = False
                if hasattr(bot, "user") and bot.user:
                    if bot.user in getattr(message, "mentions", []):
                        is_mentioned = True
                    ref = getattr(message, "reference", None)
                    if ref and hasattr(ref, "resolved") and getattr(ref.resolved, "author", None):
                        if ref.resolved.author.id == bot.user.id:
                            is_mentioned = True
                if not is_mentioned:
                    continue

            # Pattern Match Verification
            if not check_rule_match(rule, content):
                continue

            # Rule Cooldown Check
            rule_cd = float(rule.get("rule_cooldown", 4.0))
            if (now - rule_cooldowns.get(rule_id, 0.0)) < rule_cd:
                continue

            # Per-User Cooldown Check
            user_cd = float(rule.get("user_cooldown", settings.get("default_user_cooldown", 15.0)))
            user_key = (message.author.id, rule_id)
            if (now - user_cooldowns.get(user_key, 0.0)) < user_cd:
                continue

            # Candidate confirmed! Choose random response template
            responses = rule.get("responses", [])
            raw_response = random.choice(responses) if responses else "Hello!"
            rendered_resp = render_template(raw_response, message, rule)

            # Record cooldowns immediately to prevent race conditions
            last_global_response[0] = now
            rule_cooldowns[rule_id] = now
            user_cooldowns[user_key] = now

            # Execute Response
            sent_msg = None
            reply_mode = str(rule.get("reply_mode", "reply")).lower()

            try:
                if reply_mode == "dm":
                    dm_channel = message.author.dm_channel
                    if not dm_channel:
                        dm_channel = await message.author.create_dm()
                    await simulate_typing(dm_channel, rendered_resp)
                    sent_msg = await dm_channel.send(rendered_resp)
                elif reply_mode == "message":
                    await simulate_typing(message.channel, rendered_resp)
                    sent_msg = await message.channel.send(rendered_resp)
                else:  # reply
                    await simulate_typing(message.channel, rendered_resp)
                    mention_author = bool(rule.get("mention_author", True))
                    try:
                        sent_msg = await message.reply(rendered_resp, mention_author=mention_author)
                    except Exception:
                        sent_msg = await message.channel.send(rendered_resp)

            except Exception as e:
                if hasattr(e, 'status') and e.status == 429:
                    retry = getattr(e, 'retry_after', 2.0)
                    await asyncio.sleep(retry + 0.2)
                else:
                    print(f"[AutoResponder] Send failed: {e}", type_="ERROR")

            # Execute Reaction Emojis if configured
            reactions = rule.get("reaction_emojis", [])
            if reactions:
                for em in reactions:
                    em_clean = str(em).strip()
                    if not em_clean:
                        continue
                    try:
                        await message.add_reaction(em_clean)
                        await asyncio.sleep(0.3)
                    except Exception:
                        pass

            # Auto-Delete if configured
            autodel_sec = float(rule.get("auto_delete_seconds", 0))
            if autodel_sec > 0 and sent_msg:
                async def _delete_later(target_msg, delay):
                    await asyncio.sleep(delay)
                    try:
                        await target_msg.delete()
                    except Exception:
                        pass
                bot.loop.create_task(_delete_later(sent_msg, autodel_sec))

            # Update Telemetry & Persist
            rule["triggers_count"] = rule.get("triggers_count", 0) + 1
            rule["last_triggered"] = int(now)
            settings["stats"]["total_responses"] = settings["stats"].get("total_responses", 0) + 1
            settings["stats"]["last_triggered_rule"] = rule.get("name", rule_id)
            settings["stats"]["last_triggered_time"] = int(now)
            persist()

            # Refresh UI if active
            sync_rules_table()
            sync_stats_display()

            # Process only first qualifying rule per message
            break

    # ── Chat Commands Interface ────────────────────────────────────────────────
    @bot.command(name="autoresponder", aliases=["arui"], description="Auto responder management")
    async def ar_command(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        parts = args.strip().split()
        sub = parts[0].lower() if parts else "help"

        if sub == "help":
            await ctx.send(
                "**Auto Responder Commands**\n"
                "`<p>ar status` — View active configuration & stats\n"
                "`<p>ar on | off | toggle` — Toggle execution state\n"
                "`<p>ar list` — List all configured rules\n"
                "`<p>ar server [guild_id|clear]` — Set or clear default server filter\n"
                "`<p>ar add <trigger> | <response>` — Quick create a simple rule\n"
                "`<p>ar del <name_or_id>` — Delete a rule\n"
                "`<p>ar toggle_rule <name_or_id>` — Enable/disable a specific rule\n"
                "`<p>ar cooldown <seconds>` — Set global cooldown\n"
                "`<p>ar typing [on|off]` — Toggle human typing simulation"
            )
            return

        if sub == "status":
            rules = settings.get("rules", [])
            active_count = sum(1 for r in rules if r.get("enabled", True))
            state = "Enabled" if settings.get("enabled", False) else "Disabled"
            typing_s = "Yes" if settings.get("typing_simulation", True) else "No"
            stats = settings.get("stats", {})
            last_rule = stats.get("last_triggered_rule", "None")
            srv = settings.get("target_guild_id", "")
            srv_text = f"`{srv}`" if srv else "All servers & DMs"

            await ctx.send(
                f"**Auto Responder Status**\n"
                f"• State: {state}\n"
                f"• Server Filter: {srv_text}\n"
                f"• Rules: `{active_count}` active / `{len(rules)}` total\n"
                f"• Typing Emulation: `{typing_s}`\n"
                f"• Global Cooldown: `{settings.get('global_cooldown', 2.5)}s`\n"
                f"• Total Responses Sent: `{stats.get('total_responses', 0)}`\n"
                f"• Last Rule Fired: `{last_rule}`"
            )
            return

        if sub in ("on", "enable"):
            settings["enabled"] = True
            persist()
            if "master_toggle" in ui_refs:
                ui_refs["master_toggle"].checked = True
            await ctx.send("Auto Responder is now **ENABLED**.")
            return

        if sub in ("off", "disable"):
            settings["enabled"] = False
            persist()
            if "master_toggle" in ui_refs:
                ui_refs["master_toggle"].checked = False
            await ctx.send("Auto Responder is now **DISABLED**.")
            return

        if sub == "toggle":
            settings["enabled"] = not settings.get("enabled", False)
            persist()
            if "master_toggle" in ui_refs:
                ui_refs["master_toggle"].checked = settings["enabled"]
            st = "ENABLED" if settings["enabled"] else "DISABLED"
            await ctx.send(f"Auto Responder is now **{st}**.")
            return

        if sub == "list":
            rules = settings.get("rules", [])
            if not rules:
                await ctx.send("No auto-responder rules configured.")
                return
            lines = ["**Configured Auto-Responder Rules:**"]
            for idx, r in enumerate(rules[:15], 1):
                st = "[Active]" if r.get("enabled", True) else "[Off]"
                trigs = ", ".join(r.get("triggers", []))[:30]
                lines.append(f"{idx}. {st} **{r.get('name', 'Rule')}** (`{r.get('match_type', 'contains')}`): `{trigs}` — {r.get('triggers_count', 0)} hits")
            if len(rules) > 15:
                lines.append(f"...and {len(rules) - 15} more in UI tab.")
            await ctx.send("\n".join(lines))
            return

        if sub == "add":
            raw_payload = " ".join(parts[1:]).strip()
            if "|" not in raw_payload:
                await ctx.send("Usage: `<p>ar add <trigger> | <response>`")
                return
            t_part, r_part = raw_payload.split("|", 1)
            t_part = t_part.strip()
            r_part = r_part.strip()
            if not t_part or not r_part:
                await ctx.send("Both trigger and response are required.")
                return

            new_id = f"rule_{int(time.time()*1000)}"
            new_rule = {
                "id": new_id,
                "name": f"Rule: {t_part[:15]}",
                "enabled": True,
                "match_type": "contains",
                "case_sensitive": False,
                "triggers": [t_part],
                "responses": [r_part],
                "scope": "everywhere",
                "reply_mode": "reply",
                "mention_author": True,
                "reaction_emojis": [],
                "user_cooldown": 15.0,
                "rule_cooldown": 4.0,
                "auto_delete_seconds": 0,
                "mention_only": False,
                "whitelist_guilds": [],
                "whitelist_channels": [],
                "whitelist_users": [],
                "blacklist_guilds": [],
                "blacklist_channels": [],
                "blacklist_users": [],
                "triggers_count": 0,
                "last_triggered": 0
            }
            settings.setdefault("rules", []).append(new_rule)
            persist()
            sync_rules_table()
            await ctx.send(f"Added new rule **{new_rule['name']}** for trigger `{t_part}`.")
            return

        if sub == "server":
            if len(parts) < 2:
                cur = settings.get("target_guild_id", "")
                await ctx.send(f"Current server filter: `{cur if cur else 'None (All servers)'}`")
                return
            target_gid = parts[1].strip()
            if target_gid.lower() in ("clear", "none", "all", "global"):
                settings["target_guild_id"] = ""
                persist()
                if "global_guild_input" in ui_refs:
                    ui_refs["global_guild_input"].value = ""
                await ctx.send("Server filter cleared (active across all servers).")
                return
            settings["target_guild_id"] = target_gid
            persist()
            if "global_guild_input" in ui_refs:
                ui_refs["global_guild_input"].value = target_gid
            await ctx.send(f"Server filter set to `{target_gid}`.")
            return

        if sub in ("del", "delete", "remove"):
            target_query = " ".join(parts[1:]).strip().lower()
            if not target_query:
                await ctx.send("Usage: `<p>ar del <name_or_id>`")
                return
            removed = False
            for idx, r in enumerate(settings.get("rules", [])):
                if r.get("id") == target_query or r.get("name", "").lower() == target_query:
                    del settings["rules"][idx]
                    removed = True
                    break
            if removed:
                persist()
                sync_rules_table()
                await ctx.send(f"Deleted rule `{target_query}`.")
            else:
                await ctx.send(f"Rule `{target_query}` not found.")
            return

        if sub == "cooldown":
            if len(parts) < 2:
                await ctx.send(f"Current global cooldown: `{settings.get('global_cooldown', 2.5)}s`")
                return
            try:
                val = max(0.5, float(parts[1]))
                settings["global_cooldown"] = val
                persist()
                if "global_cd_input" in ui_refs:
                    ui_refs["global_cd_input"].value = str(val)
                await ctx.send(f"Global cooldown set to `{val}s`.")
            except ValueError:
                await ctx.send("Please provide a valid numeric value.")
            return

        if sub == "typing":
            if len(parts) < 2:
                st = "enabled" if settings.get("typing_simulation", True) else "disabled"
                await ctx.send(f"Typing simulation is `{st}`.")
                return
            opt = parts[1].lower() in ("on", "true", "yes", "1")
            settings["typing_simulation"] = opt
            persist()
            if "typing_toggle" in ui_refs:
                ui_refs["typing_toggle"].checked = opt
            st = "ENABLED" if opt else "DISABLED"
            await ctx.send(f"Typing simulation is now **{st}**.")
            return

        await ctx.send(f"Unknown subcommand `{sub}`. Use `<p>ar help` for assistance.")

    # ── UI Construction (Nighty Framework) ─────────────────────────────────────
    ui_refs = {}

    tab = Tab(name="Auto Responder", icon="message", title="Auto Responder")
    main_container = tab.create_container(type="rows", gap=4, width="full")

    # ── Top Section: 2 Columns Side-by-Side (50% / 50%) ────────────────────────
    top_container = main_container.create_container(type="columns", gap=4, width="full")

    # Left Card: Settings & Stats
    settings_card = top_container.create_card(type="rows", gap=3)
    settings_card.create_ui_element(UI.Text, content="Settings", size="lg", weight="bold")

    # Row 1 Toggles
    toggles_row_1 = settings_card.create_group(type="columns", gap=3, full_width=True)
    ui_refs["master_toggle"] = toggles_row_1.create_ui_element(
        UI.Toggle, label="Enabled", checked=bool(settings.get("enabled", False))
    )
    ui_refs["ignore_bots_toggle"] = toggles_row_1.create_ui_element(
        UI.Toggle, label="Ignore Bots", checked=bool(settings.get("ignore_bots", True))
    )
    ui_refs["ignore_dms_toggle"] = toggles_row_1.create_ui_element(
        UI.Toggle, label="Ignore DMs", checked=bool(settings.get("ignore_dms", False))
    )

    # Row 2 Toggles
    toggles_row_2 = settings_card.create_group(type="columns", gap=3, full_width=True)
    ui_refs["typing_toggle"] = toggles_row_2.create_ui_element(
        UI.Toggle, label="Human Typing", checked=bool(settings.get("typing_simulation", True))
    )
    ui_refs["mention_default_toggle"] = toggles_row_2.create_ui_element(
        UI.Toggle, label="Mentions Only", checked=bool(settings.get("mention_only_default", False))
    )

    # Cooldowns Group
    cooldowns_group = settings_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["global_cd_input"] = cooldowns_group.create_ui_element(
        UI.Input,
        label="Global Cooldown (s)",
        value=str(settings.get("global_cooldown", 2.5)),
        placeholder="e.g. 2.5",
        full_width=True
    )
    ui_refs["user_cd_input"] = cooldowns_group.create_ui_element(
        UI.Input,
        label="Default User Cooldown (s)",
        value=str(settings.get("default_user_cooldown", 15.0)),
        placeholder="e.g. 15.0",
        full_width=True
    )

    ui_refs["global_guild_input"] = settings_card.create_ui_element(
        UI.Input,
        label="Server Filter (optional)",
        value=str(settings.get("target_guild_id", "")),
        placeholder="e.g. 123456789012345678 (blank for all)",
        full_width=True
    )

    save_settings_btn = settings_card.create_ui_element(
        UI.Button, label="Save Settings", variant="cta", color="primary", full_width=True
    )

    # Stats Section
    settings_card.create_ui_element(UI.Text, content="Stats", size="base", weight="bold")
    stats_data = settings.get("stats", {})
    rules_list = settings.get("rules", [])
    active_cnt = sum(1 for r in rules_list if r.get("enabled", True))

    ui_refs["stats_responses_text"] = settings_card.create_ui_element(
        UI.Text, content=f"Total Responses: {stats_data.get('total_responses', 0)}", size="sm"
    )
    ui_refs["stats_rules_text"] = settings_card.create_ui_element(
        UI.Text, content=f"Active Rules: {active_cnt} / {len(rules_list)} configured", size="sm"
    )
    ui_refs["stats_last_text"] = settings_card.create_ui_element(
        UI.Text, content=f"Last Triggered: {stats_data.get('last_triggered_rule', 'None')}", size="sm", color="#94a3b8"
    )

    # Right Card: Rule Builder & Editor
    builder_card = top_container.create_card(type="rows", gap=3)
    ui_refs["builder_title"] = builder_card.create_ui_element(
        UI.Text, content="Rule Builder", size="lg", weight="bold"
    )

    ui_refs["rule_name_input"] = builder_card.create_ui_element(
        UI.Input, label="Rule Name", placeholder="e.g. Help Auto-Reply", full_width=True
    )

    ui_refs["rule_triggers_input"] = builder_card.create_ui_element(
        UI.Input, label="Trigger Pattern(s)", placeholder="hello, hi there, hey (comma-separated)", full_width=True
    )

    ui_refs["rule_guild_input"] = builder_card.create_ui_element(
        UI.Input,
        label="Server Filter (optional)",
        placeholder="e.g. 123456789012345678 (blank for any server)",
        full_width=True
    )

    # Select Mode, Scope, Reply
    select_row = builder_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["match_mode_select"] = select_row.create_ui_element(
        UI.Select,
        label="Match Mode",
        items=[
            {"id": "contains", "title": "Contains"},
            {"id": "exact", "title": "Exact Match"},
            {"id": "startswith", "title": "Starts With"},
            {"id": "endswith", "title": "Ends With"},
            {"id": "regex", "title": "Regex Pattern"},
            {"id": "all_of", "title": "All Keywords"},
            {"id": "any_of", "title": "Any Keyword"}
        ],
        mode="single",
        selected_items=["contains"],
        full_width=True
    )

    ui_refs["scope_select"] = select_row.create_ui_element(
        UI.Select,
        label="Scope",
        items=[
            {"id": "everywhere", "title": "Everywhere"},
            {"id": "servers_only", "title": "Servers Only"},
            {"id": "dms_only", "title": "DMs Only"}
        ],
        mode="single",
        selected_items=["everywhere"],
        full_width=True
    )

    ui_refs["reply_mode_select"] = select_row.create_ui_element(
        UI.Select,
        label="Reply Action",
        items=[
            {"id": "reply", "title": "Reply to Msg"},
            {"id": "message", "title": "Channel Msg"},
            {"id": "dm", "title": "Direct Message"}
        ],
        mode="single",
        selected_items=["reply"],
        full_width=True
    )

    ui_refs["rule_responses_input"] = builder_card.create_ui_element(
        UI.Input,
        label="Responses (separate variations with || or newlines)",
        placeholder="Hey {username} || Hello there || What's up?",
        full_width=True
    )

    ui_refs["rule_reactions_input"] = builder_card.create_ui_element(
        UI.Input,
        label="Reaction Emojis (optional)",
        placeholder="e.g. :thumbsup:, :heart: (comma-separated)",
        full_width=True
    )

    timing_row = builder_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["rule_user_cd_input"] = timing_row.create_ui_element(
        UI.Input, label="User Cooldown (s)", placeholder="15.0", value="15.0", full_width=True
    )
    ui_refs["rule_autodel_input"] = timing_row.create_ui_element(
        UI.Input, label="Auto-Delete (s)", placeholder="0 (disabled)", value="0", full_width=True
    )

    rule_toggles_row = builder_card.create_group(type="columns", gap=3, full_width=True)
    ui_refs["rule_case_toggle"] = rule_toggles_row.create_ui_element(
        UI.Toggle, label="Case Sensitive", checked=False
    )
    ui_refs["rule_mention_only_toggle"] = rule_toggles_row.create_ui_element(
        UI.Toggle, label="Mention Only", checked=False
    )
    ui_refs["rule_mention_author_toggle"] = rule_toggles_row.create_ui_element(
        UI.Toggle, label="Ping Author", checked=True
    )

    builder_btn_group = builder_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["save_rule_btn"] = builder_btn_group.create_ui_element(
        UI.Button, label="Save Rule", variant="cta", color="primary"
    )
    ui_refs["clear_rule_btn"] = builder_btn_group.create_ui_element(
        UI.Button, label="Clear / New", variant="bordered", color="default"
    )

    # ── Bottom Section: Rules Management Table ─────────────────────────────────
    rules_card = main_container.create_card(type="rows", gap=3, width="full", disallow_shrink=True)
    rules_card.create_ui_element(UI.Text, content="Rules", size="lg", weight="bold")

    def build_rules_table_rows():
        rules = settings.get("rules", [])
        if not rules:
            return [{
                "id": "__none__",
                "cells": [
                    {"text": "-"},
                    {"text": "No rules configured"},
                    {"text": "Create one in the Rule Builder above"},
                    {"text": "-"},
                    {"text": "-"},
                    {"text": "0"},
                    {}
                ]
            }]

        rows = []
        for r in rules:
            st = "Active" if r.get("enabled", True) else "Disabled"
            trigs = ", ".join(r.get("triggers", []))
            if len(trigs) > 28:
                trigs = trigs[:25] + "..."
            mode = str(r.get("match_type", "contains")).capitalize()
            gid = str(r.get("guild_id", "")).strip()
            if gid:
                scope = f"Server: {gid[:8]}..."
            else:
                scope = str(r.get("scope", "everywhere")).replace("_", " ").title()
            hits = str(r.get("triggers_count", 0))

            rows.append({
                "id": str(r.get("id")),
                "cells": [
                    {"text": st},
                    {"text": str(r.get("name", "Untitled"))[:20]},
                    {"text": trigs},
                    {"text": mode},
                    {"text": scope},
                    {"text": hits},
                    {}
                ]
            })
        return rows

    def handle_toggle_rule(row_id):
        if not row_id or row_id == "__none__":
            return
        for r in settings.get("rules", []):
            if r.get("id") == row_id:
                r["enabled"] = not r.get("enabled", True)
                persist()
                sync_rules_table()
                sync_stats_display()
                st = "Enabled" if r["enabled"] else "Disabled"
                safe_toast("SUCCESS", f"Rule {st}", f"Rule '{r.get('name')}' is now {st.lower()}.")
                return

    def handle_edit_rule(row_id):
        if not row_id or row_id == "__none__":
            return
        target = None
        for r in settings.get("rules", []):
            if r.get("id") == row_id:
                target = r
                break
        if not target:
            return

        editing_rule_id[0] = target["id"]
        ui_refs["builder_title"].content = f"Editing: {target.get('name', 'Rule')}"
        ui_refs["rule_name_input"].value = str(target.get("name", ""))
        ui_refs["rule_triggers_input"].value = ", ".join(target.get("triggers", []))
        ui_refs["rule_guild_input"].value = str(target.get("guild_id", ""))
        ui_refs["match_mode_select"].selected_items = [target.get("match_type", "contains")]
        ui_refs["scope_select"].selected_items = [target.get("scope", "everywhere")]
        ui_refs["reply_mode_select"].selected_items = [target.get("reply_mode", "reply")]
        ui_refs["rule_responses_input"].value = " || ".join(target.get("responses", []))
        ui_refs["rule_reactions_input"].value = ", ".join(target.get("reaction_emojis", []))
        ui_refs["rule_user_cd_input"].value = str(target.get("user_cooldown", 15.0))
        ui_refs["rule_autodel_input"].value = str(target.get("auto_delete_seconds", 0))
        ui_refs["rule_case_toggle"].checked = bool(target.get("case_sensitive", False))
        ui_refs["rule_mention_only_toggle"].checked = bool(target.get("mention_only", False))
        ui_refs["rule_mention_author_toggle"].checked = bool(target.get("mention_author", True))
        safe_toast("INFO", "Editing Rule", f"Loaded '{target.get('name')}' into the builder.")

    def handle_delete_rule(row_id):
        if not row_id or row_id == "__none__":
            return
        for idx, r in enumerate(settings.get("rules", [])):
            if r.get("id") == row_id:
                name = r.get("name", "Rule")
                del settings["rules"][idx]
                if editing_rule_id[0] == row_id:
                    reset_builder_form()
                persist()
                sync_rules_table()
                sync_stats_display()
                safe_toast("SUCCESS", "Rule Deleted", f"Removed rule '{name}'.")
                return

    rules_table = rules_card.create_ui_element(
        UI.Table,
        search=False,
        selectable=False,
        items_per_page=6,
        columns=[
            {"type": "text", "label": "Status"},
            {"type": "text", "label": "Name"},
            {"type": "text", "label": "Trigger(s)"},
            {"type": "text", "label": "Mode"},
            {"type": "text", "label": "Scope"},
            {"type": "text", "label": "Hits"},
            {
                "type": "button",
                "label": "Actions",
                "buttons": [
                    {"label": "Toggle", "color": "default", "onClick": handle_toggle_rule},
                    {"label": "Edit", "color": "default", "onClick": handle_edit_rule},
                    {"label": "Delete", "color": "danger", "onClick": handle_delete_rule}
                ]
            }
        ],
        rows=build_rules_table_rows()
    )
    ui_refs["rules_table"] = rules_table

    def sync_rules_table():
        try:
            if "rules_table" in ui_refs and ui_refs["rules_table"]:
                ui_refs["rules_table"].rows = build_rules_table_rows()
        except Exception:
            pass

    def sync_stats_display():
        try:
            stats = settings.get("stats", {})
            rules = settings.get("rules", [])
            act = sum(1 for r in rules if r.get("enabled", True))
            if "stats_responses_text" in ui_refs:
                ui_refs["stats_responses_text"].content = f"Total Responses: {stats.get('total_responses', 0)}"
            if "stats_rules_text" in ui_refs:
                ui_refs["stats_rules_text"].content = f"Active Rules: {act} / {len(rules)} configured"
            if "stats_last_text" in ui_refs:
                ui_refs["stats_last_text"].content = f"Last Triggered: {stats.get('last_triggered_rule', 'None')}"
        except Exception:
            pass

    def reset_builder_form():
        editing_rule_id[0] = None
        ui_refs["builder_title"].content = "Rule Builder"
        ui_refs["rule_name_input"].value = ""
        ui_refs["rule_triggers_input"].value = ""
        ui_refs["rule_guild_input"].value = ""
        ui_refs["match_mode_select"].selected_items = ["contains"]
        ui_refs["scope_select"].selected_items = ["everywhere"]
        ui_refs["reply_mode_select"].selected_items = ["reply"]
        ui_refs["rule_responses_input"].value = ""
        ui_refs["rule_reactions_input"].value = ""
        ui_refs["rule_user_cd_input"].value = "15.0"
        ui_refs["rule_autodel_input"].value = "0"
        ui_refs["rule_case_toggle"].checked = False
        ui_refs["rule_mention_only_toggle"].checked = False
        ui_refs["rule_mention_author_toggle"].checked = True

    # ── UI Action Handlers ─────────────────────────────────────────────────────
    async def on_save_master_settings():
        try:
            settings["enabled"] = bool(ui_refs["master_toggle"].checked)
            settings["ignore_bots"] = bool(ui_refs["ignore_bots_toggle"].checked)
            settings["ignore_dms"] = bool(ui_refs["ignore_dms_toggle"].checked)
            settings["typing_simulation"] = bool(ui_refs["typing_toggle"].checked)
            settings["mention_only_default"] = bool(ui_refs["mention_default_toggle"].checked)
            settings["target_guild_id"] = (ui_refs["global_guild_input"].value or "").strip()

            try:
                gcd = max(0.5, float(ui_refs["global_cd_input"].value or 2.5))
                settings["global_cooldown"] = gcd
            except ValueError:
                pass

            try:
                ucd = max(0.0, float(ui_refs["user_cd_input"].value or 15.0))
                settings["default_user_cooldown"] = ucd
            except ValueError:
                pass

            persist()
            sync_stats_display()
            safe_toast("SUCCESS", "Settings Saved", "Settings updated.")
        except Exception as e:
            safe_toast("ERROR", "Save Error", str(e))

    async def on_save_rule():
        try:
            name = (ui_refs["rule_name_input"].value or "").strip()
            raw_triggers = (ui_refs["rule_triggers_input"].value or "").strip()
            raw_responses = (ui_refs["rule_responses_input"].value or "").strip()

            if not raw_triggers:
                safe_toast("ERROR", "Missing Trigger", "Please enter at least one trigger pattern.")
                return

            if not raw_responses:
                safe_toast("ERROR", "Missing Response", "Please enter at least one response template.")
                return

            # Parse triggers
            match_sel = ui_refs["match_mode_select"].selected_items
            match_mode = match_sel[0] if match_sel else "contains"

            if match_mode == "regex":
                triggers = [raw_triggers]
            else:
                triggers = [t.strip() for t in raw_triggers.split(",") if t.strip()]
            if not triggers:
                safe_toast("ERROR", "Invalid Triggers", "No valid trigger strings parsed.")
                return

            # Parse responses (split by || or newlines)
            if "||" in raw_responses:
                responses = [r.strip() for r in raw_responses.split("||") if r.strip()]
            elif "\n" in raw_responses:
                responses = [r.strip() for r in raw_responses.split("\n") if r.strip()]
            else:
                responses = [raw_responses]

            # Parse reactions
            raw_react = (ui_refs["rule_reactions_input"].value or "").strip()
            reactions = [em.strip() for em in raw_react.split(",") if em.strip()]

            # Timing values
            try:
                user_cd = max(0.0, float(ui_refs["rule_user_cd_input"].value or 15.0))
            except ValueError:
                user_cd = 15.0

            try:
                autodel = max(0.0, float(ui_refs["rule_autodel_input"].value or 0))
            except ValueError:
                autodel = 0.0

            scope_sel = ui_refs["scope_select"].selected_items
            scope = scope_sel[0] if scope_sel else "everywhere"

            reply_sel = ui_refs["reply_mode_select"].selected_items
            reply_mode = reply_sel[0] if reply_sel else "reply"

            if not name:
                name = f"Rule: {triggers[0][:15]}"

            # Update existing or create new
            target_id = editing_rule_id[0]
            existing_rule = None
            if target_id:
                for r in settings.get("rules", []):
                    if r.get("id") == target_id:
                        existing_rule = r
                        break

            if existing_rule:
                existing_rule["name"] = name
                existing_rule["triggers"] = triggers
                existing_rule["guild_id"] = (ui_refs["rule_guild_input"].value or "").strip()
                existing_rule["match_type"] = match_mode
                existing_rule["scope"] = scope
                existing_rule["reply_mode"] = reply_mode
                existing_rule["responses"] = responses
                existing_rule["reaction_emojis"] = reactions
                existing_rule["user_cooldown"] = user_cd
                existing_rule["auto_delete_seconds"] = autodel
                existing_rule["case_sensitive"] = bool(ui_refs["rule_case_toggle"].checked)
                existing_rule["mention_only"] = bool(ui_refs["rule_mention_only_toggle"].checked)
                existing_rule["mention_author"] = bool(ui_refs["rule_mention_author_toggle"].checked)
                action_text = f"Updated rule '{name}'."
            else:
                new_id = f"rule_{int(time.time()*1000)}"
                new_rule = {
                    "id": new_id,
                    "name": name,
                    "enabled": True,
                    "guild_id": (ui_refs["rule_guild_input"].value or "").strip(),
                    "match_type": match_mode,
                    "case_sensitive": bool(ui_refs["rule_case_toggle"].checked),
                    "triggers": triggers,
                    "responses": responses,
                    "scope": scope,
                    "reply_mode": reply_mode,
                    "mention_author": bool(ui_refs["rule_mention_author_toggle"].checked),
                    "reaction_emojis": reactions,
                    "user_cooldown": user_cd,
                    "rule_cooldown": 4.0,
                    "auto_delete_seconds": autodel,
                    "mention_only": bool(ui_refs["rule_mention_only_toggle"].checked),
                    "whitelist_guilds": [],
                    "whitelist_channels": [],
                    "whitelist_users": [],
                    "blacklist_guilds": [],
                    "blacklist_channels": [],
                    "blacklist_users": [],
                    "triggers_count": 0,
                    "last_triggered": 0
                }
                settings.setdefault("rules", []).append(new_rule)
                action_text = f"Created new rule '{name}'."

            persist()
            sync_rules_table()
            sync_stats_display()
            reset_builder_form()
            safe_toast("SUCCESS", "Rule Saved", action_text)

        except Exception as e:
            safe_toast("ERROR", "Rule Save Failed", str(e))

    async def on_clear_rule():
        reset_builder_form()
        safe_toast("INFO", "Editor Cleared", "Rule Builder form reset to defaults.")

    save_settings_btn.onClick = on_save_master_settings
    ui_refs["save_rule_btn"].onClick = on_save_rule
    ui_refs["clear_rule_btn"].onClick = on_clear_rule

    # Final rendering invocation
    tab.render()


auto_responder_script()
