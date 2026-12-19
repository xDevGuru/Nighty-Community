@nightyScript(
    name="Account Audit Logger [UI]",
    author="Factz",
    description="24/7 audit logger for your Discord account. Logs all your sent messages, edits, deletes, reactions, voice activity, server changes, and profile updates to a webhook and desktop notifications.",
    usage="<p>audit help"
)
def account_audit_script():
    import os
    import json
    import time
    import asyncio
    import requests
    import collections
    from datetime import datetime, timezone
    from pathlib import Path

    # ── Path Resolution & Safe Persistence ──────────────────────────────────────
    appdata = os.environ.get('APPDATA', '')
    base_dir = os.path.join(appdata, 'Nighty Selfbot') if appdata else os.getcwd()
    json_dir = os.path.join(base_dir, 'data', 'scripts', 'json')
    settings_file = os.path.join(json_dir, 'account_audit_settings.json')

    def ensure_json_dir():
        os.makedirs(json_dir, exist_ok=True)

    DEFAULT_SETTINGS = {
        "enabled": False,
        "webhook_url": "",
        "send_webhook": True,
        "send_toast": False,
        "log_messages_sent": True,
        "log_messages_edited": True,
        "log_messages_deleted": True,
        "log_reactions": True,
        "log_voice": True,
        "log_guilds": True,
        "log_friends": True,
        "log_profile": True,
        "ignored_channels": [],
        "ignored_guilds": [],
        "stats": {
            "total_logged": 0,
            "webhooks_sent": 0,
            "last_action": "None",
            "last_action_time": 0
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
                if "stats" not in merged or not isinstance(merged["stats"], dict):
                    merged["stats"] = json.loads(json.dumps(DEFAULT_SETTINGS["stats"]))
                return merged
        except Exception as e:
            print(f"[AccountAudit] Load settings failed: {e}", type_="ERROR")
            return json.loads(json.dumps(DEFAULT_SETTINGS))

    settings = load_settings()

    def persist():
        ensure_json_dir()
        try:
            with open(settings_file, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[AccountAudit] Save settings failed: {e}", type_="ERROR")

    # In-memory transient caches
    action_history = collections.deque(maxlen=40)
    self_sent_messages = collections.deque(maxlen=500)  # dict with id, channel_id, loc, content, attachments
    ui_refs = {}

    # ── Protective Helpers ──────────────────────────────────────────────────────
    def safe_toast(toast_type: str, title: str, description: str):
        try:
            t = str(toast_type).strip().upper()
            if t not in ("INFO", "SUCCESS", "ERROR"):
                t = "ERROR" if any(k in t for k in ("WARN", "FAIL", "ERR")) else "INFO"
            tab.toast(type=t, title=str(title), description=str(description)[:120])
        except Exception:
            pass

    async def send_webhook_async(webhook_url: str, payload: dict) -> bool:
        if not webhook_url or not webhook_url.startswith("https://discord.com/api/webhooks/"):
            return False

        def _post():
            try:
                headers = {"Content-Type": "application/json"}
                resp = requests.post(webhook_url, headers=headers, json=payload, timeout=8)
                return resp.status_code in (200, 204)
            except Exception as ex:
                print(f"[AccountAudit] Webhook delivery failed: {ex}", type_="ERROR")
                return False

        try:
            loop = bot.loop if hasattr(bot, "loop") and bot.loop else asyncio.get_event_loop()
            return await loop.run_in_executor(None, _post)
        except Exception:
            return False

    def make_embed(title: str, description: str, color: int, fields: list):
        author_name = "Account Audit"
        avatar_url = ""
        if hasattr(bot, "user") and bot.user:
            author_name = getattr(bot.user, "display_name", getattr(bot.user, "name", "Account Audit"))
            if hasattr(bot.user, "display_avatar") and bot.user.display_avatar:
                avatar_url = str(bot.user.display_avatar.url)

        # Sanitize fields so none have empty name or value (Discord requires non-empty strings)
        sanitized_fields = []
        for f in fields[:25]:
            f_name = str(f.get("name", "")).strip() or "Details"
            f_val = str(f.get("value", "")).strip() or "-"
            sanitized_fields.append({
                "name": f_name[:256],
                "value": f_val[:1024],
                "inline": bool(f.get("inline", False))
            })

        embed = {
            "title": title[:256],
            "description": description[:2040] if description else "",
            "color": color,
            "fields": sanitized_fields,
            "footer": {
                "text": "Self Activity Monitor"
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        if author_name:
            embed["author"] = {
                "name": author_name[:256],
                "icon_url": avatar_url
            }
        return embed

    async def record_action(action_type: str, summary: str, location: str, color: int, fields: list, content: str = ""):
        now = time.time()
        time_str = time.strftime("%H:%M:%S")

        action_history.appendleft({
            "time": time_str,
            "action": action_type,
            "location": location[:28] if location else "-",
            "summary": summary[:45] if summary else "-"
        })

        # Update Telemetry
        settings["stats"]["total_logged"] = settings["stats"].get("total_logged", 0) + 1
        settings["stats"]["last_action"] = f"{action_type} ({time_str})"
        settings["stats"]["last_action_time"] = int(now)

        # Desktop Toast Notification
        if settings.get("send_toast", False):
            safe_toast("INFO", f"Audit: {action_type}", f"{location}\n{summary}"[:110])

        # Webhook Delivery
        wh_url = (settings.get("webhook_url") or "").strip()
        if settings.get("send_webhook", True) and wh_url:
            embed = make_embed(
                title=f"Action: {action_type}",
                description=content,
                color=color,
                fields=fields
            )
            payload = {"embeds": [embed]}
            delivered = await send_webhook_async(wh_url, payload)
            if delivered:
                settings["stats"]["webhooks_sent"] = settings["stats"].get("webhooks_sent", 0) + 1

        persist()
        sync_table()
        sync_stats()

    # ── Event Listeners (All Self Actions) ──────────────────────────────────────

    @bot.listen("on_message")
    async def audit_on_message(message):
        if not settings.get("enabled", False) or not settings.get("log_messages_sent", True):
            return
        if not hasattr(bot, "user") or not bot.user or message.author.id != bot.user.id:
            return

        cid_str = str(message.channel.id)
        if cid_str in settings.get("ignored_channels", []):
            return
        if message.guild and str(message.guild.id) in settings.get("ignored_guilds", []):
            return

        is_dm = message.guild is None
        if is_dm:
            recip = getattr(message.channel, "recipient", None)
            loc = f"DM with {recip.name if recip else 'User'}"
        else:
            ch_name = getattr(message.channel, "name", "channel")
            loc = f"{message.guild.name} -> #{ch_name}"

        # Store in self_sent_messages cache for robust delete detection
        att_urls = [att.filename for att in getattr(message, "attachments", [])]
        self_sent_messages.append({
            "id": message.id,
            "channel_id": message.channel.id,
            "location": loc,
            "content": message.content or "",
            "attachments": att_urls
        })

        fields = [
            {"name": "Location", "value": loc, "inline": False},
            {"name": "Message ID", "value": f"`{message.id}`", "inline": True}
        ]
        if hasattr(message, "jump_url"):
            fields.append({"name": "Jump Link", "value": f"[Jump]({message.jump_url})", "inline": True})

        if att_urls:
            fields.append({"name": "Attachments", "value": ", ".join(att_urls[:5]), "inline": False})

        summary_text = message.content[:60] if message.content else "(Attachment/Embed)"
        await record_action(
            action_type="Message Sent",
            summary=summary_text,
            location=loc,
            color=0x3B82F6,  # Blue
            fields=fields,
            content=message.content
        )

    @bot.listen("on_message_edit")
    async def audit_on_message_edit(before, after):
        if not settings.get("enabled", False) or not settings.get("log_messages_edited", True):
            return
        if not hasattr(bot, "user") or not bot.user or after.author.id != bot.user.id:
            return

        before_content = getattr(before, "content", "") or ""
        after_content = getattr(after, "content", "") or ""
        if before_content == after_content:
            return

        cid_str = str(after.channel.id)
        if cid_str in settings.get("ignored_channels", []):
            return
        if after.guild and str(after.guild.id) in settings.get("ignored_guilds", []):
            return

        is_dm = after.guild is None
        if is_dm:
            recip = getattr(after.channel, "recipient", None)
            loc = f"DM with {recip.name if recip else 'User'}"
        else:
            loc = f"{after.guild.name} -> #{getattr(after.channel, 'name', 'chat')}"

        fields = [
            {"name": "Location", "value": loc, "inline": False},
            {"name": "Before", "value": before_content[:450] if before_content else "(empty/uncached)", "inline": False},
            {"name": "After", "value": after_content[:450] if after_content else "(empty)", "inline": False},
            {"name": "Message ID", "value": f"`{after.id}`", "inline": True}
        ]
        if hasattr(after, "jump_url"):
            fields.append({"name": "Jump Link", "value": f"[Jump]({after.jump_url})", "inline": True})

        summary_text = f"Edit: {after_content[:45]}"
        await record_action(
            action_type="Message Edited",
            summary=summary_text,
            location=loc,
            color=0xF59E0B,  # Amber
            fields=fields,
            content=f"**Before:**\n{before_content}\n\n**After:**\n{after_content}"
        )

    @bot.listen("on_raw_message_delete")
    async def audit_on_raw_message_delete(payload):
        if not settings.get("enabled", False) or not settings.get("log_messages_deleted", True):
            return

        # Check if deleted message matches our recent sent messages
        matched_msg = None
        for m in self_sent_messages:
            if m["id"] == payload.message_id:
                matched_msg = m
                break

        # Only process if confirmed as our message
        if not matched_msg:
            return

        cid_str = str(payload.channel_id)
        if cid_str in settings.get("ignored_channels", []):
            return
        if payload.guild_id and str(payload.guild_id) in settings.get("ignored_guilds", []):
            return

        loc = matched_msg.get("location", f"Channel `{payload.channel_id}`")
        deleted_text = matched_msg.get("content", "")
        att = matched_msg.get("attachments", [])

        fields = [
            {"name": "Location", "value": loc, "inline": False},
            {"name": "Deleted Content", "value": deleted_text[:800] if deleted_text else "(no text content)", "inline": False},
            {"name": "Message ID", "value": f"`{payload.message_id}`", "inline": True}
        ]
        if att:
            fields.append({"name": "Attachments", "value": ", ".join(att[:5]), "inline": False})

        summary_text = f"Del: {deleted_text[:45]}" if deleted_text else "(Deleted message)"
        await record_action(
            action_type="Message Deleted",
            summary=summary_text,
            location=loc,
            color=0xEF4444,  # Red
            fields=fields,
            content=deleted_text
        )

    @bot.listen("on_raw_reaction_add")
    async def audit_on_raw_reaction_add(payload):
        if not settings.get("enabled", False) or not settings.get("log_reactions", True):
            return
        if not hasattr(bot, "user") or not bot.user or payload.user_id != bot.user.id:
            return

        emoji_str = str(payload.emoji)
        ch = bot.get_channel(payload.channel_id)
        ch_name = getattr(ch, "name", str(payload.channel_id))
        loc = f"#{ch_name}"
        if payload.guild_id:
            g = bot.get_guild(payload.guild_id)
            if g:
                loc = f"{g.name} -> {loc}"

        fields = [
            {"name": "Emoji", "value": emoji_str, "inline": True},
            {"name": "Channel", "value": loc, "inline": True},
            {"name": "Message ID", "value": f"`{payload.message_id}`", "inline": True}
        ]
        await record_action(
            action_type="Reaction Added",
            summary=f"Added {emoji_str}",
            location=loc,
            color=0x10B981,  # Emerald
            fields=fields,
            content=f"Added reaction `{emoji_str}` on message `{payload.message_id}`"
        )

    @bot.listen("on_raw_reaction_remove")
    async def audit_on_raw_reaction_remove(payload):
        if not settings.get("enabled", False) or not settings.get("log_reactions", True):
            return
        if not hasattr(bot, "user") or not bot.user or payload.user_id != bot.user.id:
            return

        emoji_str = str(payload.emoji)
        ch = bot.get_channel(payload.channel_id)
        ch_name = getattr(ch, "name", str(payload.channel_id))
        loc = f"#{ch_name}"
        if payload.guild_id:
            g = bot.get_guild(payload.guild_id)
            if g:
                loc = f"{g.name} -> {loc}"

        fields = [
            {"name": "Emoji", "value": emoji_str, "inline": True},
            {"name": "Channel", "value": loc, "inline": True},
            {"name": "Message ID", "value": f"`{payload.message_id}`", "inline": True}
        ]
        await record_action(
            action_type="Reaction Removed",
            summary=f"Removed {emoji_str}",
            location=loc,
            color=0x6B7280,  # Gray
            fields=fields,
            content=f"Removed reaction `{emoji_str}` from message `{payload.message_id}`"
        )

    @bot.listen("on_voice_state_update")
    async def audit_on_voice_state_update(member, before, after):
        if not settings.get("enabled", False) or not settings.get("log_voice", True):
            return
        if not hasattr(bot, "user") or not bot.user or member.id != bot.user.id:
            return

        action_desc = ""
        channel_name = ""
        target_ch = after.channel or before.channel
        guild_name = getattr(target_ch, "guild", None)
        g_name = guild_name.name if guild_name else "Unknown Server"

        # Joined VC
        if before.channel is None and after.channel is not None:
            action_desc = "Joined Voice Channel"
            channel_name = f"#{after.channel.name}"
        # Left VC
        elif before.channel is not None and after.channel is None:
            action_desc = "Left Voice Channel"
            channel_name = f"#{before.channel.name}"
        # Moved VC
        elif before.channel != after.channel:
            action_desc = "Moved Voice Channel"
            b_name = getattr(before.channel, "name", "old")
            a_name = getattr(after.channel, "name", "new")
            channel_name = f"#{b_name} -> #{a_name}"
        # Mute / Deafen / Stream change
        else:
            state_deltas = []
            if before.self_mute != after.self_mute:
                state_deltas.append("Muted" if after.self_mute else "Unmuted")
            if before.self_deaf != after.self_deaf:
                state_deltas.append("Deafened" if after.self_deaf else "Undeafened")
            if before.self_stream != after.self_stream:
                state_deltas.append("Screen Share Started" if after.self_stream else "Screen Share Ended")
            if before.self_video != after.self_video:
                state_deltas.append("Camera Enabled" if after.self_video else "Camera Disabled")

            if state_deltas:
                action_desc = f"Voice: {', '.join(state_deltas)}"
                channel_name = f"#{after.channel.name}" if after.channel else "Voice"
            else:
                return

        loc = f"{g_name} -> {channel_name}"
        fields = [
            {"name": "Server", "value": g_name, "inline": True},
            {"name": "Channel", "value": channel_name, "inline": True}
        ]
        await record_action(
            action_type=action_desc,
            summary=action_desc,
            location=loc,
            color=0x8B5CF6,  # Purple
            fields=fields,
            content=f"{action_desc} in `{loc}`"
        )

    @bot.listen("on_guild_join")
    async def audit_on_guild_join(guild):
        if not settings.get("enabled", False) or not settings.get("log_guilds", True):
            return

        fields = [
            {"name": "Server Name", "value": guild.name, "inline": True},
            {"name": "Server ID", "value": f"`{guild.id}`", "inline": True},
            {"name": "Members", "value": str(getattr(guild, "member_count", "N/A")), "inline": True}
        ]
        await record_action(
            action_type="Server Joined",
            summary=f"Joined {guild.name}",
            location=guild.name,
            color=0x10B981,
            fields=fields,
            content=f"Account joined server **{guild.name}** (`{guild.id}`)"
        )

    @bot.listen("on_guild_remove")
    async def audit_on_guild_remove(guild):
        if not settings.get("enabled", False) or not settings.get("log_guilds", True):
            return

        fields = [
            {"name": "Server Name", "value": guild.name, "inline": True},
            {"name": "Server ID", "value": f"`{guild.id}`", "inline": True}
        ]
        await record_action(
            action_type="Server Left / Removed",
            summary=f"Left {guild.name}",
            location=guild.name,
            color=0xEF4444,
            fields=fields,
            content=f"Account left or was removed from server **{guild.name}** (`{guild.id}`)"
        )

    @bot.listen("on_relationship_add")
    async def audit_on_relationship_add(relationship):
        if not settings.get("enabled", False) or not settings.get("log_friends", True):
            return

        u = relationship.user
        rel_type = str(getattr(relationship, "type", "Friend")).replace("RelationshipType.", "")
        fields = [
            {"name": "User", "value": f"{u.name} (`{u.id}`)", "inline": True},
            {"name": "Type", "value": rel_type, "inline": True}
        ]
        await record_action(
            action_type=f"Relationship: {rel_type}",
            summary=f"{rel_type} with {u.name}",
            location=f"@{u.name}",
            color=0xEC4899,  # Pink
            fields=fields,
            content=f"Relationship event: **{rel_type}** with <@{u.id}> (`{u.name}`)"
        )

    @bot.listen("on_user_update")
    async def audit_on_user_update(before, after):
        if not settings.get("enabled", False) or not settings.get("log_profile", True):
            return
        if not hasattr(bot, "user") or not bot.user or after.id != bot.user.id:
            return

        deltas = []
        if before.name != after.name:
            deltas.append(f"Username: `{before.name}` -> `{after.name}`")
        if getattr(before, "display_name", None) != getattr(after, "display_name", None):
            deltas.append(f"Display Name: `{before.display_name}` -> `{after.display_name}`")
        if before.avatar != after.avatar:
            deltas.append("Avatar changed")

        if not deltas:
            return

        fields = [{"name": "Changes", "value": "\n".join(deltas), "inline": False}]
        await record_action(
            action_type="Profile Updated",
            summary=", ".join(deltas),
            location="Account Profile",
            color=0x6366F1,  # Indigo
            fields=fields,
            content="\n".join(deltas)
        )

    # ── Chat Commands Interface ────────────────────────────────────────────────
    @bot.command(name="audit", description="Account audit logger controls")
    async def audit_command(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        parts = args.strip().split()
        sub = parts[0].lower() if parts else "help"

        if sub == "help":
            await ctx.send(
                "**Account Audit Logger Commands**\n"
                "`<p>audit status` — View active configuration & stats\n"
                "`<p>audit on | off | toggle` — Toggle audit logging\n"
                "`<p>audit webhook <url|clear>` — Set or clear logging webhook URL\n"
                "`<p>audit toast [on|off]` — Toggle desktop toast notifications\n"
                "`<p>audit test` — Dispatch a test webhook log\n"
                "`<p>audit clear` — Clear in-memory history log"
            )
            return

        if sub == "status":
            st = "Enabled" if settings.get("enabled", False) else "Disabled"
            wh_set = "Configured" if settings.get("webhook_url") else "Not configured"
            stats_obj = settings.get("stats", {})
            await ctx.send(
                f"**Account Audit Status**\n"
                f"• State: `{st}`\n"
                f"• Webhook: `{wh_set}`\n"
                f"• Webhook Delivery: `{'Active' if settings.get('send_webhook', True) else 'Disabled'}`\n"
                f"• Desktop Toasts: `{'Active' if settings.get('send_toast', False) else 'Disabled'}`\n"
                f"• Total Actions Logged: `{stats_obj.get('total_logged', 0)}`\n"
                f"• Webhooks Sent: `{stats_obj.get('webhooks_sent', 0)}`\n"
                f"• Last Action: `{stats_obj.get('last_action', 'None')}`"
            )
            return

        if sub in ("on", "enable"):
            settings["enabled"] = True
            persist()
            if "master_toggle" in ui_refs:
                ui_refs["master_toggle"].checked = True
            await ctx.send("Account Audit Logger is now **ENABLED**.")
            return

        if sub in ("off", "disable"):
            settings["enabled"] = False
            persist()
            if "master_toggle" in ui_refs:
                ui_refs["master_toggle"].checked = False
            await ctx.send("Account Audit Logger is now **DISABLED**.")
            return

        if sub == "toggle":
            settings["enabled"] = not settings.get("enabled", False)
            persist()
            if "master_toggle" in ui_refs:
                ui_refs["master_toggle"].checked = settings["enabled"]
            st = "ENABLED" if settings["enabled"] else "DISABLED"
            await ctx.send(f"Account Audit Logger is now **{st}**.")
            return

        if sub == "webhook":
            if len(parts) < 2:
                wh = settings.get("webhook_url", "")
                preview = f"`{wh[:35]}...`" if wh else "None"
                await ctx.send(f"Current webhook: {preview}")
                return
            target_url = parts[1].strip()
            if target_url.lower() in ("clear", "none"):
                settings["webhook_url"] = ""
                persist()
                if "webhook_input" in ui_refs:
                    ui_refs["webhook_input"].value = ""
                await ctx.send("Logging webhook cleared.")
                return
            if not target_url.startswith("https://discord.com/api/webhooks/"):
                await ctx.send("Invalid Discord webhook URL format.")
                return
            settings["webhook_url"] = target_url
            persist()
            if "webhook_input" in ui_refs:
                ui_refs["webhook_input"].value = target_url
            await ctx.send("Logging webhook URL updated.")
            return

        if sub == "toast":
            if len(parts) < 2:
                st = "enabled" if settings.get("send_toast", False) else "disabled"
                await ctx.send(f"Desktop toasts are currently `{st}`.")
                return
            opt = parts[1].lower() in ("on", "true", "yes", "1")
            settings["send_toast"] = opt
            persist()
            if "toast_toggle" in ui_refs:
                ui_refs["toast_toggle"].checked = opt
            st = "ENABLED" if opt else "DISABLED"
            await ctx.send(f"Desktop toasts are now **{st}**.")
            return

        if sub == "test":
            wh_url = (settings.get("webhook_url") or "").strip()
            if not wh_url:
                await ctx.send("No webhook URL configured. Set one with `<p>audit webhook <url>` or via UI.")
                return
            await ctx.send("Dispatching test audit webhook...")
            embed = make_embed(
                title="Action: Test Audit Dispatch",
                description="This test confirms your account audit logger can dispatch embeds to Discord.",
                color=0x3B82F6,
                fields=[
                    {"name": "Status", "value": "Operational", "inline": True},
                    {"name": "Timestamp", "value": f"<t:{int(time.time())}:F>", "inline": True}
                ]
            )
            delivered = await send_webhook_async(wh_url, {"embeds": [embed]})
            if delivered:
                settings["stats"]["webhooks_sent"] = settings["stats"].get("webhooks_sent", 0) + 1
                persist()
                sync_stats()
                await ctx.send("Test webhook delivered successfully.")
            else:
                await ctx.send("Failed to deliver test webhook. Verify URL and channel permissions.")
            return

        if sub == "clear":
            action_history.clear()
            sync_table()
            await ctx.send("In-memory audit history cleared.")
            return

        await ctx.send(f"Unknown subcommand `{sub}`. Use `<p>audit help`.")

    # ── UI Construction (Nighty Framework) ─────────────────────────────────────
    tab = Tab(name="AccountAudit", icon="history", title="Account Audit")
    main_container = tab.create_container(type="rows", gap=4, width="full")

    # ── Top Row: 2 Columns Side-by-Side (50% / 50%) ────────────────────────────
    top_container = main_container.create_container(type="columns", gap=4, width="full")

    # Left Card: Webhook Settings
    wh_card = top_container.create_card(type="rows", gap=3)
    wh_card.create_ui_element(UI.Text, content="Webhook Settings", size="lg", weight="bold")

    def on_master_toggle(checked):
        settings["enabled"] = bool(checked)
        persist()
        st = "enabled" if settings["enabled"] else "disabled"
        safe_toast("SUCCESS" if checked else "INFO", "Audit Logger", f"Logging {st}.")

    def on_webhook_toggle(checked):
        settings["send_webhook"] = bool(checked)
        persist()

    def on_toast_toggle(checked):
        settings["send_toast"] = bool(checked)
        persist()

    toggles_row = wh_card.create_group(type="columns", gap=3, full_width=True)
    ui_refs["master_toggle"] = toggles_row.create_ui_element(
        UI.Toggle, label="Enabled", checked=bool(settings.get("enabled", False)), onChange=on_master_toggle
    )
    ui_refs["webhook_toggle"] = toggles_row.create_ui_element(
        UI.Toggle, label="Send Webhooks", checked=bool(settings.get("send_webhook", True)), onChange=on_webhook_toggle
    )
    ui_refs["toast_toggle"] = toggles_row.create_ui_element(
        UI.Toggle, label="Desktop Toasts", checked=bool(settings.get("send_toast", False)), onChange=on_toast_toggle
    )

    ui_refs["webhook_input"] = wh_card.create_ui_element(
        UI.Input,
        label="Discord Webhook URL",
        value=str(settings.get("webhook_url", "")),
        placeholder="https://discord.com/api/webhooks/...",
        full_width=True
    )

    wh_btn_row = wh_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["save_wh_btn"] = wh_btn_row.create_ui_element(
        UI.Button, label="Save Settings", variant="cta", color="primary"
    )
    ui_refs["test_wh_btn"] = wh_btn_row.create_ui_element(
        UI.Button, label="Test Webhook", variant="bordered", color="default"
    )

    # Stats Section
    wh_card.create_ui_element(UI.Text, content="Stats", size="base", weight="bold")
    stats_data = settings.get("stats", {})
    ui_refs["stat_total"] = wh_card.create_ui_element(
        UI.Text, content=f"Total Actions Logged: {stats_data.get('total_logged', 0)}", size="sm"
    )
    ui_refs["stat_webhooks"] = wh_card.create_ui_element(
        UI.Text, content=f"Webhooks Delivered: {stats_data.get('webhooks_sent', 0)}", size="sm"
    )
    ui_refs["stat_last"] = wh_card.create_ui_element(
        UI.Text, content=f"Last Action: {stats_data.get('last_action', 'None')}", size="sm", color="#94a3b8"
    )

    # Right Card: Event Filters
    filter_card = top_container.create_card(type="rows", gap=3)
    filter_card.create_ui_element(UI.Text, content="Events", size="lg", weight="bold")

    def make_filter_toggle_handler(key):
        def _handler(checked):
            settings[key] = bool(checked)
            persist()
        return _handler

    row_events_1 = filter_card.create_group(type="columns", gap=3, full_width=True)
    ui_refs["toggle_msg_sent"] = row_events_1.create_ui_element(
        UI.Toggle, label="Messages Sent", checked=bool(settings.get("log_messages_sent", True)),
        onChange=make_filter_toggle_handler("log_messages_sent")
    )
    ui_refs["toggle_msg_edited"] = row_events_1.create_ui_element(
        UI.Toggle, label="Messages Edited", checked=bool(settings.get("log_messages_edited", True)),
        onChange=make_filter_toggle_handler("log_messages_edited")
    )

    row_events_2 = filter_card.create_group(type="columns", gap=3, full_width=True)
    ui_refs["toggle_msg_deleted"] = row_events_2.create_ui_element(
        UI.Toggle, label="Messages Deleted", checked=bool(settings.get("log_messages_deleted", True)),
        onChange=make_filter_toggle_handler("log_messages_deleted")
    )
    ui_refs["toggle_reactions"] = row_events_2.create_ui_element(
        UI.Toggle, label="Reactions", checked=bool(settings.get("log_reactions", True)),
        onChange=make_filter_toggle_handler("log_reactions")
    )

    row_events_3 = filter_card.create_group(type="columns", gap=3, full_width=True)
    ui_refs["toggle_voice"] = row_events_3.create_ui_element(
        UI.Toggle, label="Voice Activity", checked=bool(settings.get("log_voice", True)),
        onChange=make_filter_toggle_handler("log_voice")
    )
    ui_refs["toggle_guilds"] = row_events_3.create_ui_element(
        UI.Toggle, label="Server Joins/Leaves", checked=bool(settings.get("log_guilds", True)),
        onChange=make_filter_toggle_handler("log_guilds")
    )

    row_events_4 = filter_card.create_group(type="columns", gap=3, full_width=True)
    ui_refs["toggle_friends"] = row_events_4.create_ui_element(
        UI.Toggle, label="Friend Updates", checked=bool(settings.get("log_friends", True)),
        onChange=make_filter_toggle_handler("log_friends")
    )
    ui_refs["toggle_profile"] = row_events_4.create_ui_element(
        UI.Toggle, label="Profile Updates", checked=bool(settings.get("log_profile", True)),
        onChange=make_filter_toggle_handler("log_profile")
    )

    ui_refs["ignored_channels_input"] = filter_card.create_ui_element(
        UI.Input,
        label="Ignored Channel IDs (comma-separated)",
        value=", ".join(settings.get("ignored_channels", [])),
        placeholder="e.g. 123456789, 987654321",
        full_width=True
    )

    ui_refs["save_filters_btn"] = filter_card.create_ui_element(
        UI.Button, label="Save Filters", variant="solid", color="primary", full_width=True
    )

    # ── Bottom Card: Recent Activity Table ──────────────────────────────────────
    table_card = main_container.create_card(type="rows", gap=3, width="full", disallow_shrink=True)

    header_group = table_card.create_group(type="columns", gap=2, full_width=True)
    header_group.create_ui_element(UI.Text, content="Recent Activity", size="lg", weight="bold")
    ui_refs["clear_table_btn"] = header_group.create_ui_element(
        UI.Button, label="Clear", variant="ghost", color="danger"
    )

    def build_table_rows():
        if not action_history:
            return [{
                "id": "__none__",
                "cells": [
                    {"text": "-"},
                    {"text": "No recent actions recorded"},
                    {"text": "Actions taken on your account will appear here"},
                    {"text": "-"}
                ]
            }]

        rows = []
        for idx, entry in enumerate(action_history):
            rows.append({
                "id": f"act_{idx}",
                "cells": [
                    {"text": entry.get("time", "-")},
                    {"text": entry.get("action", "-")},
                    {"text": entry.get("location", "-")},
                    {"text": entry.get("summary", "-")}
                ]
            })
        return rows

    history_table = table_card.create_ui_element(
        UI.Table,
        search=False,
        selectable=False,
        items_per_page=8,
        columns=[
            {"type": "text", "label": "Time"},
            {"type": "text", "label": "Action"},
            {"type": "text", "label": "Location"},
            {"type": "text", "label": "Summary"}
        ],
        rows=build_table_rows()
    )
    ui_refs["history_table"] = history_table

    def sync_table():
        try:
            if "history_table" in ui_refs and ui_refs["history_table"]:
                ui_refs["history_table"].rows = build_table_rows()
        except Exception:
            pass

    def sync_stats():
        try:
            st = settings.get("stats", {})
            if "stat_total" in ui_refs:
                ui_refs["stat_total"].content = f"Total Actions Logged: {st.get('total_logged', 0)}"
            if "stat_webhooks" in ui_refs:
                ui_refs["stat_webhooks"].content = f"Webhooks Delivered: {st.get('webhooks_sent', 0)}"
            if "stat_last" in ui_refs:
                ui_refs["stat_last"].content = f"Last Action: {st.get('last_action', 'None')}"
        except Exception:
            pass

    # ── UI Handlers ────────────────────────────────────────────────────────────
    async def on_save_webhook_settings():
        try:
            settings["enabled"] = bool(ui_refs["master_toggle"].checked)
            settings["send_webhook"] = bool(ui_refs["webhook_toggle"].checked)
            settings["send_toast"] = bool(ui_refs["toast_toggle"].checked)
            wh = (ui_refs["webhook_input"].value or "").strip()
            settings["webhook_url"] = wh
            persist()
            sync_stats()
            safe_toast("SUCCESS", "Settings Saved", "Webhook and dispatch settings saved.")
        except Exception as e:
            safe_toast("ERROR", "Save Error", str(e))

    async def on_test_webhook():
        wh_url = (ui_refs["webhook_input"].value or settings.get("webhook_url", "")).strip()
        if not wh_url:
            safe_toast("ERROR", "Missing Webhook", "Please enter a Discord Webhook URL.")
            return

        safe_toast("INFO", "Testing Webhook", "Dispatching test embed to webhook...")
        embed = make_embed(
            title="Action: Test Audit Dispatch",
            description="Audit logger test event. Connection verified successfully.",
            color=0x3B82F6,
            fields=[
                {"name": "Status", "value": "Operational", "inline": True},
                {"name": "Account", "value": getattr(bot.user, "name", "Selfbot") if hasattr(bot, "user") else "Selfbot", "inline": True}
            ]
        )
        delivered = await send_webhook_async(wh_url, {"embeds": [embed]})
        if delivered:
            settings["stats"]["webhooks_sent"] = settings["stats"].get("webhooks_sent", 0) + 1
            persist()
            sync_stats()
            safe_toast("SUCCESS", "Webhook Delivered", "Test embed received by Discord webhook.")
        else:
            safe_toast("ERROR", "Delivery Failed", "Failed to deliver webhook. Check URL.")

    async def on_save_filters():
        try:
            settings["log_messages_sent"] = bool(ui_refs["toggle_msg_sent"].checked)
            settings["log_messages_edited"] = bool(ui_refs["toggle_msg_edited"].checked)
            settings["log_messages_deleted"] = bool(ui_refs["toggle_msg_deleted"].checked)
            settings["log_reactions"] = bool(ui_refs["toggle_reactions"].checked)
            settings["log_voice"] = bool(ui_refs["toggle_voice"].checked)
            settings["log_guilds"] = bool(ui_refs["toggle_guilds"].checked)
            settings["log_friends"] = bool(ui_refs["toggle_friends"].checked)
            settings["log_profile"] = bool(ui_refs["toggle_profile"].checked)

            raw_c = (ui_refs["ignored_channels_input"].value or "").strip()
            settings["ignored_channels"] = [c.strip() for c in raw_c.split(",") if c.strip()]

            persist()
            safe_toast("SUCCESS", "Filters Saved", "Event filters updated.")
        except Exception as e:
            safe_toast("ERROR", "Filter Error", str(e))

    async def on_clear_table():
        action_history.clear()
        sync_table()
        safe_toast("INFO", "Table Cleared", "Recent activity history cleared.")

    ui_refs["save_wh_btn"].onClick = on_save_webhook_settings
    ui_refs["test_wh_btn"].onClick = on_test_webhook
    ui_refs["save_filters_btn"].onClick = on_save_filters
    ui_refs["clear_table_btn"].onClick = on_clear_table

    # Render tab
    tab.render()


account_audit_script()
