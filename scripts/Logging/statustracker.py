@nightyScript(
    name="Status Tracker",
    author="factz",
    description="Real-time online and status tracker with automated channel creation (#<userid>), webhook logging with target user's avatar and name, and elapsed time tracking.",
    usage="Configure via UI tab or use chat commands: <p>tracker help | add <uid> [guild_id] | remove <uid> | test <uid> | list"
)
def status_tracker_script():
    import os
    import sys
    import json
    import time
    import uuid
    import asyncio
    import requests
    import re
    from pathlib import Path
    from datetime import datetime, timezone

    try:
        import discord
    except ImportError:
        discord = None

    SCRIPT_NAME = "Status Tracker"
    try:
        BASE_DIR = Path(getScriptsPath())
    except Exception:
        appdata = os.environ.get("APPDATA", "")
        BASE_DIR = Path(appdata) / "Nighty Selfbot" / "data" / "scripts" if appdata else Path(os.getcwd())

    JSON_DIR = BASE_DIR / "json"
    JSON_DIR.mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE = JSON_DIR / "status_tracker_settings.json"

    DEFAULT_SETTINGS = {
        "enabled": True,
        "webhook_enabled": True,
        "track_clients": True,
        "track_activities": True,
        "selected_guild_id": "",
        "tracked_users": {},
        "stats": {
            "total_transitions": 0,
            "webhooks_sent": 0,
            "channels_created": 0,
            "last_event_time": "Never"
        },
        "recent_events": []
    }

    def load_settings():
        try:
            if SETTINGS_FILE.exists():
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        merged = DEFAULT_SETTINGS.copy()
                        merged["stats"] = DEFAULT_SETTINGS["stats"].copy()
                        merged["stats"].update(data.get("stats", {}))
                        merged["enabled"] = data.get("enabled", True)
                        merged["webhook_enabled"] = data.get("webhook_enabled", True)
                        merged["track_clients"] = data.get("track_clients", True)
                        merged["track_activities"] = data.get("track_activities", True)
                        merged["selected_guild_id"] = str(data.get("selected_guild_id", ""))
                        merged["tracked_users"] = data.get("tracked_users", {})
                        merged["recent_events"] = data.get("recent_events", [])
                        return merged
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error loading settings: {e}", type_="ERROR")
        return DEFAULT_SETTINGS.copy()

    def save_settings(data):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error saving settings: {e}", type_="ERROR")
            return False

    settings = load_settings()

    def persist():
        save_settings(settings)

    ui_refs = {}
    _user_last_event_time = {}

    def safe_toast(toast_type: str, title: str, description: str):
        try:
            t = str(toast_type).strip().upper()
            if t not in ("INFO", "SUCCESS", "ERROR"):
                t = "ERROR" if any(k in t for k in ("WARN", "FAIL", "ERR")) else "INFO"
            tab.toast(type=t, title=str(title)[:60], description=str(description)[:120])
        except Exception:
            pass

    def format_duration_clean(seconds: int) -> str:
        s = max(0, int(seconds))
        if s < 60:
            return f"{s}s"
        m = s // 60
        sec = s % 60
        if m < 60:
            return f"{m}m {sec}s" if sec > 0 else f"{m}m"
        h = m // 60
        rem_m = m % 60
        if h < 24:
            return f"{h}h {rem_m}m {sec}s" if sec > 0 else f"{h}h {rem_m}m"
        d = h // 24
        rem_h = h % 24
        return f"{d}d {rem_h}h {rem_m}m"

    def status_badge(status: str) -> str:
        s = str(status).lower()
        if s == "online":
            return "[ONLINE]"
        elif s == "idle":
            return "[IDLE]"
        elif s in ("dnd", "do_not_disturb"):
            return "[DND]"
        elif s == "streaming":
            return "[STREAMING]"
        return "[OFFLINE]"

    def status_color(status: str) -> int:
        s = str(status).lower()
        if s == "online":
            return 0x43B581
        elif s == "idle":
            return 0xFAA61A
        elif s in ("dnd", "do_not_disturb"):
            return 0xF04747
        elif s == "streaming":
            return 0x593695
        return 0x747F8D

    def format_devices(client_status: dict) -> str:
        if not isinstance(client_status, dict):
            return "None detected"
        parts = []
        d = client_status.get("desktop")
        m = client_status.get("mobile")
        w = client_status.get("web")
        if d and d != "offline":
            parts.append(f"Desktop ({d.title()})")
        if m and m != "offline":
            parts.append(f"Mobile ({m.title()})")
        if w and w != "offline":
            parts.append(f"Web ({w.title()})")
        return " - ".join(parts) if parts else "None (Offline)"

    def summarize_activity(act) -> dict:
        if isinstance(act, dict):
            return {
                "name": act.get("name", "Unknown"),
                "type": act.get("type", 0),
                "state": act.get("state", ""),
                "details": act.get("details", "")
            }
        act_name = getattr(act, "name", "Unknown")
        act_type = getattr(act, "type", 0)
        act_state = getattr(act, "state", "")
        act_details = getattr(act, "details", "")
        return {
            "name": str(act_name) if act_name else "Unknown",
            "type": int(act_type) if isinstance(act_type, int) else 0,
            "state": str(act_state) if act_state else "",
            "details": str(act_details) if act_details else ""
        }

    def format_activities_summary(activities: list) -> str:
        if not activities:
            return "None active"
        lines = []
        for a in activities[:3]:
            a_type = a.get("type", 0)
            a_name = a.get("name", "")
            a_state = a.get("state", "")
            a_details = a.get("details", "")

            if a_type == 4:
                text = str(a_state).strip()
                if text:
                    lines.append(f"Custom Status: \"{text}\"")
            elif a_type == 2 or "spotify" in a_name.lower():
                track = a_details or a_name
                artist = a_state or ""
                lines.append(f"Spotify: {track}" + (f" by {artist}" if artist else ""))
            elif a_type == 1:
                lines.append(f"Streaming: {a_name}" + (f" - {a_details}" if a_details else ""))
            elif a_type == 0:
                lines.append(f"Playing: {a_name}" + (f" ({a_details})" if a_details else ""))
            elif a_type == 3:
                lines.append(f"Watching: {a_name}")
            elif a_type == 5:
                lines.append(f"Competing: {a_name}")
            else:
                lines.append(f"- {a_name}")
        return "\n".join(lines) if lines else "None active"

    def get_user_avatar_url(user, user_id: str) -> str:
        try:
            if user:
                if hasattr(user, "display_avatar") and user.display_avatar:
                    return str(user.display_avatar.url)
                if hasattr(user, "avatar") and user.avatar:
                    return str(user.avatar.url)
            numeric_id = int(re.sub(r"\D", "", str(user_id))) if re.sub(r"\D", "", str(user_id)) else 0
            return f"https://cdn.discordapp.com/embed/avatars/{numeric_id % 5}.png"
        except Exception:
            return "https://cdn.discordapp.com/embed/avatars/0.png"

    async def send_webhook_payload_async(webhook_url: str, payload: dict):
        if not webhook_url:
            return False

        def _do_post():
            try:
                headers = {"Content-Type": "application/json"}
                resp = requests.post(webhook_url, headers=headers, data=json.dumps(payload), timeout=10, verify=False)
                return resp.status_code in (200, 204)
            except Exception as ex:
                print(f"[{SCRIPT_NAME}] Webhook delivery error: {ex}", type_="ERROR")
                return False

        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _do_post)

    def build_status_change_embed(cfg: dict, old_status: str, new_status: str, duration_sec: int, new_clients: dict, new_activities: list) -> dict:
        uid = cfg.get("user_id", "")
        display_name = cfg.get("display_name") or f"User-{uid}"
        username = cfg.get("username") or uid
        avatar_url = cfg.get("avatar_url") or f"https://cdn.discordapp.com/embed/avatars/{int(uid)%5 if uid.isdigit() else 0}.png"
        channel_name = cfg.get("channel_name", uid)
        guild_name = cfg.get("guild_name", "Server")
        color = status_color(new_status)
        duration_clean = format_duration_clean(duration_sec)
        now_unix = int(time.time())

        session_online = int(cfg.get("total_online_seconds", 0))
        session_online_str = format_duration_clean(session_online)

        fields = [
            {
                "name": "Status Transition",
                "value": f"{status_badge(old_status)} **{old_status.upper()}** -> {status_badge(new_status)} **{new_status.upper()}**",
                "inline": True
            },
            {
                "name": "Time in Previous Status",
                "value": f"**{duration_clean}**",
                "inline": True
            },
            {
                "name": "Current Status",
                "value": f"{status_badge(new_status)} **{new_status.title()}**",
                "inline": True
            },
            {
                "name": "Active Devices",
                "value": format_devices(new_clients),
                "inline": False
            }
        ]

        act_summary = format_activities_summary(new_activities)
        fields.append({
            "name": "Activity and Presence",
            "value": act_summary,
            "inline": False
        })

        total_events = cfg.get("total_events", 0) + 1
        fields.append({
            "name": "Tracking Telemetry",
            "value": (
                f"Total Online: `{session_online_str}`\n"
                f"Status Changes: `{total_events}`\n"
                f"Timestamp: <t:{now_unix}:f> (<t:{now_unix}:R>)"
            ),
            "inline": False
        })

        embed = {
            "title": f"{display_name} is now {new_status.title()}",
            "color": color,
            "description": f"Target: <@{uid}> (`{username}`)\nChannel: `#{channel_name}` in **{guild_name}**",
            "author": {
                "name": f"{display_name} (@{username})",
                "icon_url": avatar_url,
                "url": f"https://discord.com/users/{uid}"
            },
            "thumbnail": {
                "url": avatar_url
            },
            "fields": fields,
            "footer": {
                "text": f"Status Tracker - Channel #{channel_name}",
                "icon_url": "https://cdn.discordapp.com/embed/avatars/0.png"
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        return embed

    def build_initial_setup_embed(cfg: dict, current_status: str, current_clients: dict, current_activities: list) -> dict:
        uid = cfg.get("user_id", "")
        display_name = cfg.get("display_name") or f"User-{uid}"
        username = cfg.get("username") or uid
        avatar_url = cfg.get("avatar_url") or f"https://cdn.discordapp.com/embed/avatars/{int(uid)%5 if uid.isdigit() else 0}.png"
        channel_name = cfg.get("channel_name", uid)
        guild_name = cfg.get("guild_name", "Server")
        now_unix = int(time.time())

        embed = {
            "title": "Status Tracker Initialized",
            "color": 0x5865F2,
            "description": (
                f"Status tracking active for <@{uid}> (`{username}`).\n"
                f"Status transitions, device connections, and uptime will be logged to this channel."
            ),
            "author": {
                "name": f"{display_name} (@{username})",
                "icon_url": avatar_url,
                "url": f"https://discord.com/users/{uid}"
            },
            "thumbnail": {
                "url": avatar_url
            },
            "fields": [
                {
                    "name": "Current Status",
                    "value": f"{status_badge(current_status)} **{current_status.title()}**",
                    "inline": True
                },
                {
                    "name": "Active Devices",
                    "value": format_devices(current_clients),
                    "inline": True
                },
                {
                    "name": "Channel",
                    "value": f"#{channel_name} in {guild_name}",
                    "inline": True
                },
                {
                    "name": "Activity and Presence",
                    "value": format_activities_summary(current_activities),
                    "inline": False
                },
                {
                    "name": "Tracking Started",
                    "value": f"<t:{now_unix}:F> (<t:{now_unix}:R>)",
                    "inline": False
                }
            ],
            "footer": {
                "text": f"Status Tracker - User ID: {uid}",
                "icon_url": "https://cdn.discordapp.com/embed/avatars/0.png"
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        return embed

    async def process_presence_event(user_id_str: str, new_status: str, client_status: dict, activities: list):
        if not settings.get("enabled", True):
            return

        user_id_str = str(user_id_str).strip()
        if user_id_str not in settings.get("tracked_users", {}):
            return

        now = time.time()
        last_event = _user_last_event_time.get(user_id_str, 0.0)
        # 5-second per-user cooldown to prevent multi-guild duplicate spam
        if now - last_event < 5.0:
            return

        cfg = settings["tracked_users"][user_id_str]
        old_status = str(cfg.get("current_status", "offline")).lower()
        new_status = str(new_status).lower()

        old_acts = cfg.get("activities", [])
        old_clients = cfg.get("client_status", {})
        status_changed = (old_status != new_status)
        clients_changed = (old_clients != client_status)
        acts_changed = (old_acts != activities)

        if not status_changed and not clients_changed and not acts_changed:
            return

        _user_last_event_time[user_id_str] = now

        status_since = float(cfg.get("status_since", now))
        duration_sec = max(0, int(now - status_since))
        duration_str = format_duration_clean(duration_sec)

        if old_status in ("online", "idle", "dnd", "streaming"):
            cfg["total_online_seconds"] = float(cfg.get("total_online_seconds", 0.0)) + duration_sec

        if new_status in ("online", "idle", "dnd", "streaming"):
            cfg["last_seen_online"] = now

        cfg["current_status"] = new_status
        cfg["client_status"] = client_status
        cfg["activities"] = activities
        cfg["status_since"] = now
        cfg["total_events"] = int(cfg.get("total_events", 0)) + 1
        cfg["last_event_time"] = datetime.now().strftime("%H:%M:%S")

        settings["stats"]["total_transitions"] = settings["stats"].get("total_transitions", 0) + 1
        settings["stats"]["last_event_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        event_record = {
            "id": str(uuid.uuid4())[:8],
            "user_id": user_id_str,
            "user_name": cfg.get("display_name", user_id_str),
            "user_tag": cfg.get("username", user_id_str),
            "avatar_url": cfg.get("avatar_url", ""),
            "transition": f"{status_badge(old_status)} {old_status.upper()} -> {status_badge(new_status)} {new_status.upper()}",
            "duration": duration_str,
            "old_status": old_status,
            "new_status": new_status,
            "devices": format_devices(client_status),
            "activity": format_activities_summary(activities),
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "channel_name": cfg.get("channel_name", user_id_str)
        }
        if "recent_events" not in settings:
            settings["recent_events"] = []
        settings["recent_events"].insert(0, event_record)
        if len(settings["recent_events"]) > 50:
            settings["recent_events"] = settings["recent_events"][:50]

        persist()

        # Send Webhook Log (no UI toasts on presence updates)
        webhook_url = cfg.get("webhook_url")
        if settings.get("webhook_enabled", True) and cfg.get("notify_webhook", True) and webhook_url:
            embed = build_status_change_embed(cfg, old_status, new_status, duration_sec, client_status, activities)
            payload = {
                "username": cfg.get("display_name") or f"User-{user_id_str}",
                "avatar_url": cfg.get("avatar_url") or "https://cdn.discordapp.com/embed/avatars/0.png",
                "embeds": [embed]
            }
            delivered = await send_webhook_payload_async(webhook_url, payload)
            if delivered:
                settings["stats"]["webhooks_sent"] = settings["stats"].get("webhooks_sent", 0) + 1
                persist()

        update_telemetry_ui()
        update_tracked_users_table()
        update_recent_events_table()

    # Dedicated single presence listener
    if hasattr(bot, "_status_tracker_on_presence_update"):
        try:
            bot.remove_listener(bot._status_tracker_on_presence_update, "on_presence_update")
        except Exception:
            pass

    async def tracker_presence_listener(before, after):
        try:
            uid = str(after.id)
            if uid not in settings.get("tracked_users", {}):
                return
            st = str(after.status).lower()
            cs = {}
            if hasattr(after, "client_status") and after.client_status:
                cs = {
                    "desktop": str(getattr(after.client_status, "desktop", "offline")),
                    "mobile": str(getattr(after.client_status, "mobile", "offline")),
                    "web": str(getattr(after.client_status, "web", "offline"))
                }
            acts = [summarize_activity(a) for a in getattr(after, "activities", [])]
            await process_presence_event(uid, st, cs, acts)
        except Exception as ex:
            print(f"[{SCRIPT_NAME}] Presence listener error: {ex}", type_="ERROR")

    bot._status_tracker_on_presence_update = tracker_presence_listener
    bot.add_listener(tracker_presence_listener, "on_presence_update")

    # Background duration & sync ticker
    if hasattr(bot, "_status_tracker_ticker_task") and bot._status_tracker_ticker_task:
        try:
            bot._status_tracker_ticker_task.cancel()
        except Exception:
            pass

    async def status_tracker_ticker_loop():
        while True:
            try:
                await asyncio.sleep(10)
                if not settings.get("enabled", True):
                    continue

                tracked = settings.get("tracked_users", {})
                if not tracked:
                    continue

                for uid, cfg in list(tracked.items()):
                    for g in getattr(bot, "guilds", []):
                        m = g.get_member(int(uid)) if uid.isdigit() else None
                        if m:
                            st = str(m.status).lower()
                            cs = {
                                "desktop": str(getattr(m.client_status, "desktop", "offline")),
                                "mobile": str(getattr(m.client_status, "mobile", "offline")),
                                "web": str(getattr(m.client_status, "web", "offline"))
                            } if hasattr(m, "client_status") and m.client_status else {}
                            acts = [summarize_activity(a) for a in getattr(m, "activities", [])]
                            if st != cfg.get("current_status"):
                                await process_presence_event(uid, st, cs, acts)
                            break

                update_tracked_users_table()
            except asyncio.CancelledError:
                break
            except Exception:
                pass

    bot._status_tracker_ticker_task = bot.loop.create_task(status_tracker_ticker_loop())

    async def setup_tracker_channel_and_webhook(target_user_id: str, guild_id: str, category_id: str = "none"):
        guild = bot.get_guild(int(guild_id))
        if not guild:
            return None, "Selected server is not accessible or not found in bot cache."

        if len(guild.channels) >= 500:
            return None, "Discord server limit reached (500 channels max)."

        me = guild.me if hasattr(guild, "me") else guild.get_member(bot.user.id)
        if not getattr(me.guild_permissions, "manage_channels", False):
            return None, f"Bot lacks Manage Channels permission in {guild.name}."
        if not getattr(me.guild_permissions, "manage_webhooks", False):
            return None, f"Bot lacks Manage Webhooks permission in {guild.name}."

        target_uid_clean = re.sub(r"\D", "", str(target_user_id))
        if not target_uid_clean or len(target_uid_clean) < 15:
            return None, "Invalid Discord User ID."

        user_obj = bot.get_user(int(target_uid_clean))
        if not user_obj:
            try:
                user_obj = await bot.fetch_user(int(target_uid_clean))
            except Exception:
                user_obj = None

        user_name = getattr(user_obj, "display_name", None) or getattr(user_obj, "name", f"User-{target_uid_clean}") if user_obj else f"User-{target_uid_clean}"
        user_tag = getattr(user_obj, "name", target_uid_clean) if user_obj else target_uid_clean
        avatar_url = get_user_avatar_url(user_obj, target_uid_clean)

        channel_name = str(target_uid_clean)
        channel = discord.utils.get(guild.text_channels, name=channel_name)

        category = None
        if category_id and category_id not in ("none", "__none__") and category_id.isdigit():
            category = guild.get_channel(int(category_id))

        if not channel:
            try:
                channel = await guild.create_text_channel(
                    name=channel_name,
                    category=category,
                    topic=f"Status Tracker logs for @{user_name} ({target_uid_clean}) | Managed by Nighty"
                )
                settings["stats"]["channels_created"] = settings["stats"].get("channels_created", 0) + 1
            except Exception as e:
                return None, f"Failed to create channel #{channel_name}: {e}"

        webhook_url = None
        try:
            webhooks = await channel.webhooks()
            valid_wh = next((wh for wh in webhooks if getattr(wh, "token", None)), None)
            if valid_wh:
                webhook_url = valid_wh.url
            else:
                new_wh = await channel.create_webhook(
                    name=f"Tracker-{target_uid_clean}",
                    reason="Status Tracker logging webhook"
                )
                webhook_url = new_wh.url
        except Exception as e:
            return None, f"Failed to setup webhook in #{channel.name}: {e}"

        baseline_status = "offline"
        baseline_clients = {"desktop": "offline", "mobile": "offline", "web": "offline"}
        baseline_activities = []
        for g in getattr(bot, "guilds", []):
            m = g.get_member(int(target_uid_clean))
            if m:
                baseline_status = str(m.status).lower()
                if hasattr(m, "client_status") and m.client_status:
                    baseline_clients = {
                        "desktop": str(getattr(m.client_status, "desktop", "offline")),
                        "mobile": str(getattr(m.client_status, "mobile", "offline")),
                        "web": str(getattr(m.client_status, "web", "offline"))
                    }
                baseline_activities = [summarize_activity(a) for a in getattr(m, "activities", [])]
                break

        now_ts = time.time()
        cfg_entry = {
            "user_id": str(target_uid_clean),
            "username": user_tag,
            "display_name": user_name,
            "avatar_url": avatar_url,
            "guild_id": str(guild.id),
            "guild_name": guild.name,
            "channel_id": str(channel.id),
            "channel_name": channel.name,
            "webhook_url": webhook_url,
            "current_status": baseline_status,
            "client_status": baseline_clients,
            "activities": baseline_activities,
            "status_since": now_ts,
            "last_seen_online": now_ts if baseline_status != "offline" else 0.0,
            "total_online_seconds": 0.0,
            "total_events": 0,
            "created_at": now_ts,
            "last_event_time": "Never",
            "notify_webhook": True,
            "track_status": True,
            "track_activities": True,
            "track_clients": True
        }

        settings["tracked_users"][str(target_uid_clean)] = cfg_entry
        persist()

        try:
            init_embed = build_initial_setup_embed(cfg_entry, baseline_status, baseline_clients, baseline_activities)
            init_payload = {
                "username": user_name,
                "avatar_url": avatar_url,
                "embeds": [init_embed]
            }
            await send_webhook_payload_async(webhook_url, init_payload)
            settings["stats"]["webhooks_sent"] = settings["stats"].get("webhooks_sent", 0) + 1
            persist()
        except Exception:
            pass

        return cfg_entry, None

    def update_telemetry_ui():
        try:
            is_enabled = bool(settings.get("enabled", True))
            tracked_map = settings.get("tracked_users", {})
            total_count = len(tracked_map)

            online_count = sum(1 for u in tracked_map.values() if u.get("current_status") == "online")
            idle_dnd_count = sum(1 for u in tracked_map.values() if u.get("current_status") in ("idle", "dnd", "streaming"))
            offline_count = sum(1 for u in tracked_map.values() if u.get("current_status") == "offline")

            if ui_refs.get("status_badge"):
                if not is_enabled:
                    ui_refs["status_badge"].content = "Status: Disabled"
                    ui_refs["status_badge"].color = "#ef4444"
                elif total_count == 0:
                    ui_refs["status_badge"].content = "Status: Idle (No Users Tracked)"
                    ui_refs["status_badge"].color = "#eab308"
                else:
                    ui_refs["status_badge"].content = f"Status: Monitoring {total_count} User(s)"
                    ui_refs["status_badge"].color = "#22c55e"

            stats = settings.get("stats", {})
            if ui_refs.get("stat_tracked"):
                ui_refs["stat_tracked"].content = f"Tracked: {total_count}"
            if ui_refs.get("stat_online"):
                ui_refs["stat_online"].content = f"Online: {online_count}"
            if ui_refs.get("stat_away"):
                ui_refs["stat_away"].content = f"Idle/DND: {idle_dnd_count}"
            if ui_refs.get("stat_offline"):
                ui_refs["stat_offline"].content = f"Offline: {offline_count}"
            if ui_refs.get("stat_transitions"):
                ui_refs["stat_transitions"].content = f"Transitions: {stats.get('total_transitions', 0):,}"
            if ui_refs.get("stat_webhooks"):
                ui_refs["stat_webhooks"].content = f"Webhooks: {stats.get('webhooks_sent', 0):,}"
            if ui_refs.get("stat_last_time"):
                ui_refs["stat_last_time"].content = f"Last: {stats.get('last_event_time', 'Never')}"
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error updating telemetry UI: {e}", type_="ERROR")

    def update_tracked_users_table():
        try:
            if not ui_refs.get("users_table"):
                return

            rows = []
            default_avatar = "https://cdn.discordapp.com/embed/avatars/0.png"
            now = time.time()

            for uid, cfg in settings.get("tracked_users", {}).items():
                st = str(cfg.get("current_status", "offline")).lower()
                tag_color = "gray"
                if st == "online":
                    tag_color = "green"
                elif st == "idle":
                    tag_color = "yellow"
                elif st in ("dnd", "do_not_disturb"):
                    tag_color = "red"
                elif st == "streaming":
                    tag_color = "purple"

                since = float(cfg.get("status_since", now))
                dur_now = max(0, int(now - since))
                duration_str = format_duration_clean(dur_now)

                total_online = int(cfg.get("total_online_seconds", 0))
                if st in ("online", "idle", "dnd", "streaming"):
                    total_online += dur_now
                total_online_str = format_duration_clean(total_online)

                rows.append({
                    "id": str(uid),
                    "cells": [
                        {
                            "text": cfg.get("display_name", f"User-{uid}"),
                            "subtext": f"@{cfg.get('username', uid)}",
                            "imageUrl": cfg.get("avatar_url") or default_avatar
                        },
                        {"text": str(uid)},
                        {"text": cfg.get("guild_name", "Server")},
                        {"text": f"#{cfg.get('channel_name', uid)}"},
                        {"text": st.upper(), "color": tag_color},
                        {"text": duration_str},
                        {"text": total_online_str},
                        {}
                    ]
                })

            if not rows:
                rows = [{
                    "id": "none",
                    "cells": [
                        {"text": "No users currently tracked", "imageUrl": default_avatar},
                        {"text": "-"},
                        {"text": "-"},
                        {"text": "-"},
                        {"text": "OFFLINE", "color": "gray"},
                        {"text": "-"},
                        {"text": "-"},
                        {}
                    ]
                }]

            ui_refs["users_table"].rows = rows
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error updating users table: {e}", type_="ERROR")

    def update_recent_events_table():
        try:
            if not ui_refs.get("events_table"):
                return

            rows = []
            events = settings.get("recent_events", [])
            for ev in events[:15]:
                st_new = ev.get("new_status", "offline")
                color = "green" if st_new == "online" else ("yellow" if st_new == "idle" else ("red" if st_new in ("dnd", "do_not_disturb") else "gray"))

                rows.append({
                    "id": str(ev.get("id", "")),
                    "cells": [
                        {
                            "text": ev.get("user_name", "User"),
                            "subtext": f"@{ev.get('user_tag', '')}",
                            "imageUrl": ev.get("avatar_url") or "https://cdn.discordapp.com/embed/avatars/0.png"
                        },
                        {"text": ev.get("transition", "-"), "color": color},
                        {"text": ev.get("duration", "-")},
                        {"text": f"#{ev.get('channel_name', '-')}"},
                        {"text": ev.get("timestamp", "-")}
                    ]
                })

            if not rows:
                rows = [{
                    "id": "none",
                    "cells": [
                        {"text": "No status transitions logged yet", "imageUrl": "https://cdn.discordapp.com/embed/avatars/0.png"},
                        {"text": "-"},
                        {"text": "-"},
                        {"text": "-"},
                        {"text": "-"}
                    ]
                }]

            ui_refs["events_table"].rows = rows
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error updating events table: {e}", type_="ERROR")

    def display_user_inspector(uid: str):
        try:
            if not uid or uid == "none" or uid not in settings.get("tracked_users", {}):
                if ui_refs.get("insp_header"):
                    ui_refs["insp_header"].content = "Select a tracked user from the table above."
                if ui_refs.get("insp_id"):
                    ui_refs["insp_id"].content = "User ID: -"
                if ui_refs.get("insp_location"):
                    ui_refs["insp_location"].content = "Server: - | Channel: -"
                if ui_refs.get("insp_status"):
                    ui_refs["insp_status"].content = "Current Status: -"
                if ui_refs.get("insp_devices"):
                    ui_refs["insp_devices"].content = "Devices: -"
                if ui_refs.get("insp_activities"):
                    ui_refs["insp_activities"].content = "Activities: None"
                if ui_refs.get("insp_telemetry"):
                    ui_refs["insp_telemetry"].content = "Telemetry: Total Online: 0s | Events: 0"
                return

            cfg = settings["tracked_users"][uid]
            now = time.time()
            st = str(cfg.get("current_status", "offline")).lower()
            dur = max(0, int(now - float(cfg.get("status_since", now))))
            tot_online = int(cfg.get("total_online_seconds", 0)) + (dur if st in ("online", "idle", "dnd", "streaming") else 0)

            if ui_refs.get("insp_header"):
                ui_refs["insp_header"].content = f"Target: {cfg.get('display_name')} (@{cfg.get('username')})"
            if ui_refs.get("insp_id"):
                ui_refs["insp_id"].content = f"User ID: {uid}"
            if ui_refs.get("insp_location"):
                ui_refs["insp_location"].content = f"Server: {cfg.get('guild_name', 'Server')} | Channel: #{cfg.get('channel_name', uid)}"
            if ui_refs.get("insp_status"):
                ui_refs["insp_status"].content = f"Status: {st.upper()} (for {format_duration_clean(dur)})"
            if ui_refs.get("insp_devices"):
                ui_refs["insp_devices"].content = f"Active Devices: {format_devices(cfg.get('client_status', {}))}"
            if ui_refs.get("insp_activities"):
                ui_refs["insp_activities"].content = f"Activities:\n{format_activities_summary(cfg.get('activities', []))}"
            if ui_refs.get("insp_telemetry"):
                ui_refs["insp_telemetry"].content = (
                    f"Total Online: {format_duration_clean(tot_online)} | "
                    f"Events Logged: {cfg.get('total_events', 0)} | "
                    f"Last Event: {cfg.get('last_event_time', 'Never')}"
                )
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error displaying inspector: {e}", type_="ERROR")

    if hasattr(bot, "remove_command"):
        try:
            bot.remove_command("tracker")
            bot.remove_command("st")
        except Exception:
            pass

    @bot.command(name="tracker", aliases=["st"])
    async def tracker_command(ctx, *args):
        if not args:
            sub = "help"
        else:
            sub = args[0].lower()

        if sub == "help":
            await ctx.send(
                "> **Status Tracker Commands:**\n"
                "> `<p>tracker add <user_id> [server_id]` - Setup channel `#<user_id>` and track user\n"
                "> `<p>tracker remove <user_id>` - Stop tracking user\n"
                "> `<p>tracker test <user_id>` - Dispatch test webhook log\n"
                "> `<p>tracker list` - List all monitored users\n"
                "> `<p>tracker on` / `off` - Toggle global monitoring\n"
                "> `<p>tracker status` - Overview of tracking telemetry"
            )
            return

        if sub == "status":
            stats = settings.get("stats", {})
            state = "Enabled" if settings.get("enabled", True) else "Disabled"
            count = len(settings.get("tracked_users", {}))
            await ctx.send(
                f"**Status Tracker Status: `{state}`**\n"
                f"- Monitored Users: `{count}`\n"
                f"- Status Transitions: `{stats.get('total_transitions', 0):,}`\n"
                f"- Webhooks Dispatched: `{stats.get('webhooks_sent', 0):,}`\n"
                f"- Channels Created: `{stats.get('channels_created', 0):,}`\n"
                f"- Last Transition: `{stats.get('last_event_time', 'Never')}`"
            )
            return

        if sub == "on":
            settings["enabled"] = True
            persist()
            update_telemetry_ui()
            await ctx.send("> **[Status Tracker]** Monitoring **ENABLED**.")
            return

        if sub == "off":
            settings["enabled"] = False
            persist()
            update_telemetry_ui()
            await ctx.send("> **[Status Tracker]** Monitoring **DISABLED**.")
            return

        if sub == "list":
            tracked = settings.get("tracked_users", {})
            if not tracked:
                await ctx.send("> **[Status Tracker]** No users are currently being tracked.")
                return
            lines = [f"**Monitored Users ({len(tracked)}):**"]
            for uid, cfg in tracked.items():
                st = cfg.get("current_status", "offline")
                lines.append(f"- <@{uid}> (`{uid}`) - `{st.upper()}` in `#{cfg.get('channel_name', uid)}`")
            await ctx.send("\n".join(lines[:20]))
            return

        if sub == "add":
            if len(args) < 2:
                await ctx.send("> [!] Usage: `<p>tracker add <user_id> [server_id]`")
                return
            uid = re.sub(r"\D", "", args[1])
            if not uid:
                await ctx.send("> [!] Invalid User ID.")
                return

            guild_id = None
            if len(args) >= 3:
                guild_id = re.sub(r"\D", "", args[2])
            elif ctx.guild:
                guild_id = str(ctx.guild.id)
            elif settings.get("selected_guild_id"):
                guild_id = settings["selected_guild_id"]
            elif bot.guilds:
                guild_id = str(bot.guilds[0].id)

            if not guild_id:
                await ctx.send("> [!] Please specify a server ID where the channel `#<user_id>` will be created.")
                return

            await ctx.send(f"> Setting up channel `#{uid}` and webhook in guild `{guild_id}`...")
            cfg, err = await setup_tracker_channel_and_webhook(uid, guild_id)
            if err:
                await ctx.send(f"> [!] Setup failed: {err}")
            else:
                update_telemetry_ui()
                update_tracked_users_table()
                await ctx.send(f"> **[Status Tracker]** Successfully created `#{cfg['channel_name']}` and configured webhook for <@{uid}>.")
            return

        if sub == "remove":
            if len(args) < 2:
                await ctx.send("> [!] Usage: `<p>tracker remove <user_id>`")
                return
            uid = re.sub(r"\D", "", args[1])
            if uid in settings.get("tracked_users", {}):
                del settings["tracked_users"][uid]
                persist()
                update_telemetry_ui()
                update_tracked_users_table()
                await ctx.send(f"> **[Status Tracker]** Stopped tracking user `{uid}`.")
            else:
                await ctx.send(f"> [!] User `{uid}` is not currently tracked.")
            return

        if sub == "test":
            if len(args) < 2:
                await ctx.send("> [!] Usage: `<p>tracker test <user_id>`")
                return
            uid = re.sub(r"\D", "", args[1])
            cfg = settings.get("tracked_users", {}).get(uid)
            if not cfg or not cfg.get("webhook_url"):
                await ctx.send(f"> [!] Tracked user or webhook not found for `{uid}`.")
                return
            embed = build_status_change_embed(cfg, "offline", "online", 3600, {"desktop": "online"}, [])
            payload = {
                "username": cfg.get("display_name") or f"User-{uid}",
                "avatar_url": cfg.get("avatar_url") or "https://cdn.discordapp.com/embed/avatars/0.png",
                "embeds": [embed]
            }
            delivered = await send_webhook_payload_async(cfg["webhook_url"], payload)
            if delivered:
                await ctx.send(f"> **[Status Tracker]** Dispatched test webhook log for `{uid}`.")
            else:
                await ctx.send(f"> [!] Failed to dispatch test webhook.")
            return

        await ctx.send("> Unknown command. Use `<p>tracker help`.")

    # UI Construction
    tab = Tab(name="StatusTracker", icon="users", title="Status Tracker", gap=4)
    main_container = tab.create_container(type="rows", gap=4, width="full")

    # Section 1: Telemetry & Status
    telemetry_card = main_container.create_card(type="rows", gap=2, width="full", height="auto", disallow_shrink=True)

    top_header = telemetry_card.create_group(type="columns", gap=3, vertical_align="center")
    top_header.create_ui_element(UI.Text, content="Telemetry & Status", size="base", weight="bold")

    master_toggle = top_header.create_ui_element(
        UI.Toggle, label="Enabled", checked=bool(settings.get("enabled", True))
    )
    ui_refs["master_toggle"] = master_toggle

    status_badge_el = top_header.create_ui_element(
        UI.Text, content="Status: Initializing...", size="sm", weight="bold", color="#22c55e"
    )
    ui_refs["status_badge"] = status_badge_el

    reset_stats_btn = top_header.create_ui_element(UI.Button, label="Reset Statistics", variant="ghost", color="danger")

    stats_row = telemetry_card.create_group(type="columns", gap=4, vertical_align="center")
    stat_tracked = stats_row.create_ui_element(UI.Text, content="Tracked: 0", size="sm", color="#d4d4d8")
    stat_online = stats_row.create_ui_element(UI.Text, content="Online: 0", size="sm", color="#22c55e")
    stat_away = stats_row.create_ui_element(UI.Text, content="Idle/DND: 0", size="sm", color="#eab308")
    stat_offline = stats_row.create_ui_element(UI.Text, content="Offline: 0", size="sm", color="#a1a1aa")
    stat_transitions = stats_row.create_ui_element(UI.Text, content="Transitions: 0", size="sm", color="#d4d4d8")
    stat_webhooks = stats_row.create_ui_element(UI.Text, content="Webhooks: 0", size="sm", color="#38bdf8")
    stat_last_time = stats_row.create_ui_element(UI.Text, content="Last: Never", size="sm", color="#71717a")

    ui_refs["stat_tracked"] = stat_tracked
    ui_refs["stat_online"] = stat_online
    ui_refs["stat_away"] = stat_away
    ui_refs["stat_offline"] = stat_offline
    ui_refs["stat_transitions"] = stat_transitions
    ui_refs["stat_webhooks"] = stat_webhooks
    ui_refs["stat_last_time"] = stat_last_time

    # Section 2: Setup & Preferences
    mid_cols = main_container.create_container(type="columns", gap=4, width="full")

    setup_card = mid_cols.create_card(type="rows", gap=3)
    setup_card.create_ui_element(UI.Text, content="Setup Tracked User", size="lg", weight="bold")
    setup_card.create_ui_element(
        UI.Text,
        content="Enter user ID and target server. Creates a dedicated channel (#<userid>) and automated logging webhook.",
        size="sm",
        color="#888888"
    )

    user_id_input = setup_card.create_ui_element(
        UI.Input,
        label="Target User ID",
        placeholder="Enter Discord User ID...",
        description="User ID to monitor for status changes.",
        full_width=True
    )
    ui_refs["user_id_input"] = user_id_input

    server_select = setup_card.create_ui_element(
        UI.Select,
        label="Target Server",
        items=[{"id": "none", "title": "Select a server..."}],
        mode="single",
        full_width=True
    )
    ui_refs["server_select"] = server_select

    category_select = setup_card.create_ui_element(
        UI.Select,
        label="Category (Optional)",
        items=[{"id": "none", "title": "Server Root (No Category)"}],
        mode="single",
        full_width=True
    )
    ui_refs["category_select"] = category_select

    manual_server_input = setup_card.create_ui_element(
        UI.Input,
        label="Manual Server ID (Optional)",
        placeholder="Override server ID directly...",
        description="Leave blank if selecting from the dropdown above.",
        full_width=True
    )
    ui_refs["manual_server_input"] = manual_server_input

    setup_btn_row = setup_card.create_group(type="columns", gap=2)
    setup_tracker_btn = setup_btn_row.create_ui_element(
        UI.Button, label="Create Channel & Setup Tracker", variant="cta", color="primary"
    )

    pref_card = mid_cols.create_card(type="rows", gap=3)
    pref_card.create_ui_element(UI.Text, content="Preferences", size="lg", weight="bold")
    pref_card.create_ui_element(
        UI.Text,
        content="Configure webhook logging behavior and presence details.",
        size="sm",
        color="#888888"
    )

    pref_toggles_group = pref_card.create_group(type="rows", gap=2)
    wh_log_toggle = pref_toggles_group.create_ui_element(
        UI.Toggle, label="Send Webhook Logs to Channel", checked=bool(settings.get("webhook_enabled", True))
    )
    track_clients_toggle = pref_toggles_group.create_ui_element(
        UI.Toggle, label="Track Device Clients (Desktop/Mobile/Web)", checked=bool(settings.get("track_clients", True))
    )
    track_acts_toggle = pref_toggles_group.create_ui_element(
        UI.Toggle, label="Track Rich Presence, Spotify & Activities", checked=bool(settings.get("track_activities", True))
    )

    pref_btn_row = pref_card.create_group(type="columns", gap=2)
    save_pref_btn = pref_btn_row.create_ui_element(UI.Button, label="Save Preferences", variant="solid", color="primary")
    sync_presences_btn = pref_btn_row.create_ui_element(UI.Button, label="Sync All Presences", variant="bordered", color="default")

    # Section 3: Tracked Users Table
    users_table_card = main_container.create_card(type="rows", gap=3, width="full", height="auto", disallow_shrink=True)

    users_tbl_header = users_table_card.create_group(type="columns", gap=4, vertical_align="center")
    users_tbl_header.create_ui_element(UI.Text, content="Tracked Users", size="lg", weight="bold")
    refresh_tbl_btn = users_tbl_header.create_ui_element(UI.Button, label="Refresh", variant="ghost", color="default")
    clear_all_btn = users_tbl_header.create_ui_element(UI.Button, label="Remove All", variant="ghost", color="danger")

    def handle_inspect_user(row_id):
        if not row_id or row_id == "none":
            return
        display_user_inspector(str(row_id))

    async def handle_test_webhook(row_id):
        if not row_id or row_id == "none":
            return
        uid = str(row_id)
        cfg = settings.get("tracked_users", {}).get(uid)
        if not cfg or not cfg.get("webhook_url"):
            return
        embed = build_status_change_embed(cfg, "offline", "online", 3600, {"desktop": "online"}, [])
        payload = {
            "username": cfg.get("display_name") or f"User-{uid}",
            "avatar_url": cfg.get("avatar_url") or "https://cdn.discordapp.com/embed/avatars/0.png",
            "embeds": [embed]
        }
        await send_webhook_payload_async(cfg["webhook_url"], payload)

    def handle_remove_user(row_id):
        if not row_id or row_id == "none":
            return
        uid = str(row_id)
        if uid in settings.get("tracked_users", {}):
            del settings["tracked_users"][uid]
            persist()
            update_telemetry_ui()
            update_tracked_users_table()
            display_user_inspector("none")

    users_table = users_table_card.create_ui_element(
        UI.Table,
        search=True,
        items_per_page=8,
        selectable=False,
        columns=[
            {"type": "text", "label": "User"},
            {"type": "text", "label": "User ID"},
            {"type": "text", "label": "Server"},
            {"type": "text", "label": "Channel"},
            {"type": "tag",  "label": "Status"},
            {"type": "text", "label": "Time in Status"},
            {"type": "text", "label": "Total Online"},
            {
                "type": "button",
                "label": "Actions",
                "buttons": [
                    {"label": "Inspect", "color": "default", "onClick": handle_inspect_user},
                    {"label": "Test", "color": "default", "onClick": handle_test_webhook},
                    {"label": "Remove", "color": "danger", "onClick": handle_remove_user}
                ]
            }
        ],
        rows=[]
    )
    ui_refs["users_table"] = users_table

    # Section 4: Details & Recent Feed
    bottom_cols = main_container.create_container(type="columns", gap=4, width="full")

    insp_card = bottom_cols.create_card(type="rows", gap=2)
    insp_card.create_ui_element(UI.Text, content="User Inspector", size="lg", weight="bold")

    insp_header = insp_card.create_ui_element(UI.Text, content="Select a tracked user from the table above.", size="base", weight="bold", color="#d4d4d8")
    insp_id = insp_card.create_ui_element(UI.Text, content="User ID: -", size="sm", color="#a1a1aa")
    insp_location = insp_card.create_ui_element(UI.Text, content="Server: - | Channel: -", size="sm", color="#a1a1aa")
    insp_status = insp_card.create_ui_element(UI.Text, content="Current Status: -", size="sm", color="#a1a1aa")
    insp_devices = insp_card.create_ui_element(UI.Text, content="Active Devices: -", size="sm", color="#a1a1aa")
    insp_activities = insp_card.create_ui_element(UI.Text, content="Activities: None", size="sm", color="#a1a1aa")
    insp_telemetry = insp_card.create_ui_element(UI.Text, content="Telemetry: Total Online: 0s | Events: 0", size="sm", color="#71717a")

    ui_refs["insp_header"] = insp_header
    ui_refs["insp_id"] = insp_id
    ui_refs["insp_location"] = insp_location
    ui_refs["insp_status"] = insp_status
    ui_refs["insp_devices"] = insp_devices
    ui_refs["insp_activities"] = insp_activities
    ui_refs["insp_telemetry"] = insp_telemetry

    feed_card = bottom_cols.create_card(type="rows", gap=2)
    feed_header_group = feed_card.create_group(type="columns", gap=3, vertical_align="center")
    feed_header_group.create_ui_element(UI.Text, content="Recent Transitions", size="lg", weight="bold")
    clear_feed_btn = feed_header_group.create_ui_element(UI.Button, label="Clear Feed", variant="ghost", color="danger")

    events_table = feed_card.create_ui_element(
        UI.Table,
        search=False,
        items_per_page=6,
        selectable=False,
        columns=[
            {"type": "text", "label": "User"},
            {"type": "tag",  "label": "Transition"},
            {"type": "text", "label": "Duration"},
            {"type": "text", "label": "Channel"},
            {"type": "text", "label": "Time"}
        ],
        rows=[]
    )
    ui_refs["events_table"] = events_table

    def on_master_toggle(checked):
        settings["enabled"] = bool(checked)
        persist()
        update_telemetry_ui()

    master_toggle.onChange = on_master_toggle

    def on_server_select(selected_items):
        try:
            if not selected_items or selected_items[0] in ("none", "__none__", "loading"):
                category_select.items = [{"id": "none", "title": "Server Root (No Category)"}]
                category_select.selected_items = ["none"]
                return

            guild_id_str = str(selected_items[0])
            settings["selected_guild_id"] = guild_id_str
            guild = bot.get_guild(int(guild_id_str))
            if not guild:
                category_select.items = [{"id": "none", "title": "Server unavailable"}]
                category_select.selected_items = ["none"]
                return

            cat_items = [{"id": "none", "title": "Server Root (No Category)"}]
            for cat in getattr(guild, "categories", []):
                cat_items.append({
                    "id": str(cat.id),
                    "title": cat.name
                })
            category_select.items = cat_items
            category_select.selected_items = ["none"]
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Server select error: {e}", type_="ERROR")

    server_select.onChange = on_server_select

    async def on_setup_tracker():
        raw_uid = (user_id_input.value or "").strip()
        cleaned_uid = re.sub(r"\D", "", raw_uid)
        if not cleaned_uid or len(cleaned_uid) < 15:
            safe_toast("ERROR", "Invalid User ID", "Please enter a valid numeric Discord User ID.")
            return

        manual_gid = (manual_server_input.value or "").strip()
        gid = manual_gid if (manual_gid and manual_gid.isdigit()) else (server_select.selected_items[0] if server_select.selected_items else "none")

        if not gid or gid in ("none", "__none__"):
            safe_toast("ERROR", "Select Server", "Please select a server or enter a manual server ID.")
            return

        cat_id = category_select.selected_items[0] if category_select.selected_items else "none"

        cfg, err = await setup_tracker_channel_and_webhook(cleaned_uid, gid, cat_id)
        if err:
            safe_toast("ERROR", "Setup Failed", str(err))
        else:
            user_id_input.value = ""
            update_telemetry_ui()
            update_tracked_users_table()
            display_user_inspector(cleaned_uid)
            safe_toast("SUCCESS", "Tracker Active", f"Created #{cfg['channel_name']} and webhook in {cfg['guild_name']}.")

    setup_tracker_btn.onClick = on_setup_tracker

    def on_save_preferences():
        settings["webhook_enabled"] = bool(wh_log_toggle.checked)
        settings["track_clients"] = bool(track_clients_toggle.checked)
        settings["track_activities"] = bool(track_acts_toggle.checked)
        persist()
        safe_toast("SUCCESS", "Saved", "Preferences updated.")

    save_pref_btn.onClick = on_save_preferences

    async def on_sync_presences():
        count = 0
        for uid, cfg in settings.get("tracked_users", {}).items():
            for g in getattr(bot, "guilds", []):
                m = g.get_member(int(uid)) if uid.isdigit() else None
                if m:
                    st = str(m.status).lower()
                    cs = {
                        "desktop": str(getattr(m.client_status, "desktop", "offline")),
                        "mobile": str(getattr(m.client_status, "mobile", "offline")),
                        "web": str(getattr(m.client_status, "web", "offline"))
                    } if hasattr(m, "client_status") and m.client_status else {}
                    acts = [summarize_activity(a) for a in getattr(m, "activities", [])]
                    await process_presence_event(uid, st, cs, acts)
                    count += 1
                    break
        update_telemetry_ui()
        update_tracked_users_table()

    sync_presences_btn.onClick = on_sync_presences

    def on_reset_stats():
        settings["stats"] = {
            "total_transitions": 0,
            "webhooks_sent": 0,
            "channels_created": 0,
            "last_event_time": "Never"
        }
        persist()
        update_telemetry_ui()

    reset_stats_btn.onClick = on_reset_stats

    def on_refresh_table():
        update_telemetry_ui()
        update_tracked_users_table()
        update_recent_events_table()

    refresh_tbl_btn.onClick = on_refresh_table

    def on_clear_all():
        settings["tracked_users"] = {}
        persist()
        update_telemetry_ui()
        update_tracked_users_table()
        display_user_inspector("none")

    clear_all_btn.onClick = on_clear_all

    def on_clear_feed():
        settings["recent_events"] = []
        persist()
        update_recent_events_table()

    clear_feed_btn.onClick = on_clear_feed

    servers_list = [{"id": "none", "title": "Select a server..."}]
    for guild in getattr(bot, "guilds", []):
        try:
            icon_url = guild.icon.url if (hasattr(guild, "icon") and guild.icon) else "https://cdn.discordapp.com/embed/avatars/0.png"
            servers_list.append({
                "id": str(guild.id),
                "title": guild.name,
                "iconUrl": str(icon_url)
            })
        except Exception:
            pass

    if len(servers_list) > 1:
        server_select.items = servers_list
        if settings.get("selected_guild_id") and any(s["id"] == settings["selected_guild_id"] for s in servers_list):
            server_select.selected_items = [settings["selected_guild_id"]]
            on_server_select([settings["selected_guild_id"]])
        else:
            server_select.selected_items = ["none"]
    else:
        server_select.items = [{"id": "none", "title": "No servers available"}]
        server_select.selected_items = ["none"]

    update_telemetry_ui()
    update_tracked_users_table()
    update_recent_events_table()

    first_uid = next(iter(settings.get("tracked_users", {})), None)
    if first_uid:
        display_user_inspector(first_uid)

    tab.render()

status_tracker_script()
