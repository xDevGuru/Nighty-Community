@nightyScript(
    name="Better Spam [UI]",
    author="Factz",
    description="Channel spammer using initial messages and fast edits.",
    usage="<p>spam help | <p>spam start | <p>spam stop | <p>spam status"
)
def better_spam_script():
    import os
    import re
    import time
    import json
    import random
    import asyncio
    import traceback
    from pathlib import Path

    # ── Path Resolution & Safe Persistence ──────────────────────────────────────
    appdata = os.environ.get('APPDATA', '')
    base_dir = os.path.join(appdata, 'Nighty Selfbot') if appdata else os.getcwd()
    json_dir = os.path.join(base_dir, 'data', 'scripts', 'json')
    legacy_file = os.path.join(json_dir, 'stealth_spammer_settings.json')
    settings_file = os.path.join(json_dir, 'better_spam_settings.json')

    def ensure_json_dir():
        os.makedirs(json_dir, exist_ok=True)

    # Migrate legacy file if present
    if os.path.isfile(legacy_file) and not os.path.isfile(settings_file):
        try:
            import shutil
            shutil.copyfile(legacy_file, settings_file)
        except Exception:
            pass

    DEFAULT_WORDS = [
        "hey", "hi", "hello", "whats good", "yo", "sup", "howdy", "gm", "gn",
        "morning", "evening", "chilling", "vibe", "fr", "tbh", "ngl", "lol",
        "nice", "clean", "facts", "alr", "bet", "sure", "cool", "yeah", "yep",
        "whats up", "all good", "solid", "valid", "w", "huge", "true", "real",
        "haha", "lmao", "gg", "gl", "take care", "later", "cya", "peace",
        "good day", "anyone on", "active", "vibing", "mood", "same", "word",
        "yessir", "got it", "sounds good", "alright", "fair", "makes sense",
        "agreed", "definitely", "nah", "yup", "no cap", "legit", "fire",
        "sheesh", "crazy", "wild", "insane", "lit", "hard", "goated",
        "smooth", "easy", "w move", "w chat", "hello everyone", "hi all",
        "hope everyones good", "hows it going", "what you guys doing",
        "anyone alive", "late night", "early grind", "good vibes", "stay safe",
        "appreciate it", "thanks", "ty", "np", "all love", "blessed",
        "always", "for real", "on god", "straight up", "no doubt", "say less",
        "gotcha", "respect", "salute", "understood", "check dm"
    ]

    DEFAULT_EDITED_MESSAGES = [
        "dm for orders and info",
        "dm me if interested | fast responses",
        "open a dm for pricing details"
    ]

    DEFAULT_SETTINGS = {
        "enabled": False,
        "delay_seconds": 60.0,
        "edit_delay": 0.5,
        "jitter_seconds": 3.0,
        "total_count": 100,
        "delete_after_seconds": 0.0,
        "channel_mode": "round_robin",
        "channel_pool": [],
        "edit_payloads": DEFAULT_EDITED_MESSAGES,
        "word_pool": DEFAULT_WORDS,
        "stats": {
            "total_sent": 0,
            "total_edited": 0,
            "total_failed": 0,
            "current_cycle": 0,
            "last_run_timestamp": 0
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
                if not isinstance(merged.get("channel_pool"), list):
                    merged["channel_pool"] = []
                if not isinstance(merged.get("edit_payloads"), list) or not merged["edit_payloads"]:
                    merged["edit_payloads"] = list(DEFAULT_EDITED_MESSAGES)
                if not isinstance(merged.get("word_pool"), list) or not merged["word_pool"]:
                    merged["word_pool"] = list(DEFAULT_WORDS)
                if not isinstance(merged.get("stats"), dict):
                    merged["stats"] = json.loads(json.dumps(DEFAULT_SETTINGS["stats"]))
                return merged
        except Exception as e:
            print(f"[BetterSpam] Load settings failed: {e}", type_="ERROR")
            return json.loads(json.dumps(DEFAULT_SETTINGS))

    settings = load_settings()

    def persist():
        ensure_json_dir()
        try:
            with open(settings_file, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[BetterSpam] Save settings failed: {e}", type_="ERROR")

    # ── State Variables ────────────────────────────────────────────────────────
    worker_task = [None]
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

    def safe_create_task(coro):
        try:
            loop = asyncio.get_running_loop()
            return loop.create_task(coro)
        except RuntimeError:
            if hasattr(bot, "loop") and bot.loop:
                return bot.loop.create_task(coro)
        return None

    # ── UI Table Sync Routines ─────────────────────────────────────────────────
    def sync_channel_table():
        if "channel_table" not in ui_refs:
            return
        pool = settings.get("channel_pool", [])
        if not pool:
            ui_refs["channel_table"].rows = [{
                "id": "__none__",
                "cells": [
                    {"text": "-"},
                    {"text": "No channels in pool"},
                    {"text": "Add a channel above"},
                    {}
                ]
            }]
            return

        rows = []
        for ch in pool:
            rows.append({
                "id": str(ch.get("id")),
                "cells": [
                    {"text": f"#{ch.get('name', 'channel')[:18]}"},
                    {"text": str(ch.get("guild_name", "DM"))[:20]},
                    {"text": str(ch.get("id"))},
                    {}
                ]
            })
        ui_refs["channel_table"].rows = rows

    def sync_initial_words_table():
        if "word_table" not in ui_refs:
            return
        words = settings.get("word_pool", [])
        if not words:
            ui_refs["word_table"].rows = [{
                "id": "__none__",
                "cells": [
                    {"text": "No initial words"},
                    {}
                ]
            }]
            return

        rows = []
        for idx, w in enumerate(words):
            rows.append({
                "id": f"w_{idx}",
                "cells": [
                    {"text": str(w)[:40]},
                    {}
                ]
            })
        ui_refs["word_table"].rows = rows

    def sync_edited_messages_table():
        if "payload_table" not in ui_refs:
            return
        payloads = settings.get("edit_payloads", [])
        if not payloads:
            ui_refs["payload_table"].rows = [{
                "id": "__none__",
                "cells": [
                    {"text": "No edited messages"},
                    {"text": "0"},
                    {}
                ]
            }]
            return

        rows = []
        for idx, pl in enumerate(payloads):
            disp = pl if len(pl) <= 45 else pl[:42] + "..."
            rows.append({
                "id": f"pl_{idx}",
                "cells": [
                    {"text": disp},
                    {"text": str(len(pl))},
                    {}
                ]
            })
        ui_refs["payload_table"].rows = rows

    def sync_stats_display():
        stats = settings.get("stats", {})
        is_running = settings.get("enabled", False)
        tot_cnt = settings.get("total_count", 100)
        cur_cycle = stats.get("current_cycle", 0)

        limit_str = str(tot_cnt) if tot_cnt > 0 else "Infinite"
        st_badge = f"[RUNNING: Cycle {cur_cycle}/{limit_str}]" if is_running else "[IDLE / STOPPED]"

        if "status_badge" in ui_refs:
            ui_refs["status_badge"].content = f"Status: {st_badge}"
            ui_refs["status_badge"].color = "#22c55e" if is_running else "#94a3b8"

        if "toggle_btn" in ui_refs:
            if is_running:
                ui_refs["toggle_btn"].label = "Stop Spammer"
                ui_refs["toggle_btn"].color = "danger"
            else:
                ui_refs["toggle_btn"].label = "Start Spammer"
                ui_refs["toggle_btn"].color = "primary"

        ch_cnt = len(settings.get("channel_pool", []))
        w_cnt = len(settings.get("word_pool", []))
        pl_cnt = len(settings.get("edit_payloads", []))

        if "telemetry_text" in ui_refs:
            ui_refs["telemetry_text"].content = (
                f"Sent: {stats.get('total_sent', 0)} | "
                f"Edited: {stats.get('total_edited', 0)} | "
                f"Failed: {stats.get('total_failed', 0)} | "
                f"Pools: {ch_cnt} ch, {w_cnt} initial, {pl_cnt} edited"
            )

    # ── Execution Worker ───────────────────────────────────────────────────────
    async def run_spammer_loop():
        try:
            stats = settings.setdefault("stats", {})
            while settings.get("enabled", False):
                channel_pool = settings.get("channel_pool", [])
                payloads = settings.get("edit_payloads", [])
                words = settings.get("word_pool", [])

                if not channel_pool:
                    settings["enabled"] = False
                    persist()
                    sync_stats_display()
                    safe_toast("ERROR", "Stopped", "No channels in pool. Add at least one channel.")
                    break

                if not words:
                    settings["enabled"] = False
                    persist()
                    sync_stats_display()
                    safe_toast("ERROR", "Stopped", "Initial message pool is empty.")
                    break

                if not payloads:
                    settings["enabled"] = False
                    persist()
                    sync_stats_display()
                    safe_toast("ERROR", "Stopped", "Edited message pool is empty.")
                    break

                tot_count = settings.get("total_count", 100)
                cur_cycle = stats.get("current_cycle", 0)
                if tot_count > 0 and cur_cycle >= tot_count:
                    settings["enabled"] = False
                    persist()
                    sync_stats_display()
                    safe_toast("SUCCESS", "Completed", f"Reached target of {tot_count} cycles.")
                    break

                mode = settings.get("channel_mode", "round_robin")
                if mode == "broadcast":
                    targets = list(channel_pool)
                else:
                    target_idx = cur_cycle % len(channel_pool)
                    targets = [channel_pool[target_idx]]

                for ch_info in targets:
                    if not settings.get("enabled", False):
                        break

                    ch_id = ch_info.get("id")
                    channel = None
                    try:
                        channel = bot.get_channel(int(ch_id))
                        if not channel and hasattr(bot, "fetch_channel"):
                            channel = await bot.fetch_channel(int(ch_id))
                    except Exception as e:
                        print(f"[BetterSpam] Fetch channel {ch_id} failed: {e}")

                    if not channel:
                        stats["total_failed"] = stats.get("total_failed", 0) + 1
                        persist()
                        sync_stats_display()
                        await asyncio.sleep(2.0)
                        continue

                    # 1. Select initial message
                    init_word = random.choice(words)

                    # 2. Send initial message
                    sent_msg = None
                    try:
                        sent_msg = await channel.send(content=init_word)
                        stats["total_sent"] = stats.get("total_sent", 0) + 1
                        persist()
                        sync_stats_display()
                    except Exception as e:
                        stats["total_failed"] = stats.get("total_failed", 0) + 1
                        persist()
                        sync_stats_display()
                        if hasattr(e, "status") and e.status == 429:
                            retry = getattr(e, "retry_after", 3.0)
                            await asyncio.sleep(retry + 0.5)
                        elif hasattr(e, "status") and e.status in (403, 401):
                            safe_toast("ERROR", "Permission Denied", f"Cannot send in #{ch_info.get('name', ch_id)}.")
                        await asyncio.sleep(2.0)
                        continue

                    # 3. Micro-delay before edit
                    edit_delay = max(0.2, float(settings.get("edit_delay", 0.5)))
                    await asyncio.sleep(edit_delay)

                    # 4. Select edited message
                    final_payload = random.choice(payloads)

                    # 5. Perform edit
                    try:
                        await sent_msg.edit(content=final_payload)
                        stats["total_edited"] = stats.get("total_edited", 0) + 1
                        persist()
                        sync_stats_display()
                    except Exception as e:
                        stats["total_failed"] = stats.get("total_failed", 0) + 1
                        persist()
                        sync_stats_display()
                        if hasattr(e, "status") and e.status == 429:
                            retry = getattr(e, "retry_after", 3.0)
                            await asyncio.sleep(retry + 0.5)

                    # 6. Optional auto-deletion
                    del_after = float(settings.get("delete_after_seconds", 0.0))
                    if del_after > 0:
                        async def _auto_del(m, sec):
                            await asyncio.sleep(sec)
                            try:
                                await m.delete()
                            except Exception:
                                pass
                        safe_create_task(_auto_del(sent_msg, del_after))

                # Increment cycle count
                stats["current_cycle"] = stats.get("current_cycle", 0) + 1
                stats["last_run_timestamp"] = int(time.time())
                persist()
                sync_stats_display()

                # Calculate cycle delay with jitter
                base_delay = max(2.0, float(settings.get("delay_seconds", 60.0)))
                jitter = max(0.0, float(settings.get("jitter_seconds", 3.0)))
                total_sleep = max(1.0, base_delay + random.uniform(-jitter, jitter))

                # Responsive interruptible sleep
                sleep_start = time.time()
                while time.time() - sleep_start < total_sleep:
                    if not settings.get("enabled", False):
                        break
                    await asyncio.sleep(0.5)

        except asyncio.CancelledError:
            pass
        except Exception as e:
            tb = traceback.format_exc()
            print(f"[BetterSpam] Loop error: {tb}", type_="ERROR")
            safe_toast("ERROR", "Error", str(e))
        finally:
            settings["enabled"] = False
            persist()
            sync_stats_display()

    def start_worker():
        if worker_task[0] and not worker_task[0].done():
            worker_task[0].cancel()
        settings["enabled"] = True
        persist()
        sync_stats_display()
        worker_task[0] = safe_create_task(run_spammer_loop())
        safe_toast("SUCCESS", "Started", "Better Spam is now active.")

    def stop_worker():
        settings["enabled"] = False
        persist()
        if worker_task[0] and not worker_task[0].done():
            worker_task[0].cancel()
        sync_stats_display()
        safe_toast("INFO", "Stopped", "Better Spam stopped.")

    # ── UI Construction ────────────────────────────────────────────────────────
    tab = Tab(name="Better Spam", icon="convert", title="Better Spam")
    main_container = tab.create_container(type="rows", gap=4, width="full")

    # ── Top Container (Columns 50% / 50%) ──────────────────────────────────────
    top_container = main_container.create_container(type="columns", gap=4, width="full")

    # Left Card: Settings & Timings
    ctrl_card = top_container.create_card(type="rows", gap=3)
    ctrl_card.create_ui_element(UI.Text, content="Settings", size="lg", weight="bold")

    # Master Toggle Button (Full Card Width)
    is_running_init = bool(settings.get("enabled", False))
    ui_refs["toggle_btn"] = ctrl_card.create_ui_element(
        UI.Button,
        label="Stop Spammer" if is_running_init else "Start Spammer",
        variant="cta",
        color="danger" if is_running_init else "primary",
        full_width=True
    )

    # Status & Telemetry
    ui_refs["status_badge"] = ctrl_card.create_ui_element(
        UI.Text, content="Status: [IDLE / STOPPED]", size="sm", weight="bold", color="#94a3b8"
    )
    ui_refs["telemetry_text"] = ctrl_card.create_ui_element(
        UI.Text, content="Sent: 0 | Edited: 0 | Failed: 0", size="tiny", color="#94a3b8"
    )

    # Timing Inputs (Row 1)
    timings_row_1 = ctrl_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["delay_input"] = timings_row_1.create_ui_element(
        UI.Input, label="Cycle Interval (s)", value=str(settings.get("delay_seconds", 60.0)),
        placeholder="e.g. 60.0", full_width=True
    )
    ui_refs["edit_delay_input"] = timings_row_1.create_ui_element(
        UI.Input, label="Edit Delay (s)", value=str(settings.get("edit_delay", 0.5)),
        placeholder="e.g. 0.5", full_width=True
    )

    # Timing Inputs (Row 2)
    timings_row_2 = ctrl_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["jitter_input"] = timings_row_2.create_ui_element(
        UI.Input, label="Jitter (s)", value=str(settings.get("jitter_seconds", 3.0)),
        placeholder="e.g. 3.0", full_width=True
    )
    ui_refs["total_count_input"] = timings_row_2.create_ui_element(
        UI.Input, label="Total Count", value=str(settings.get("total_count", 100)),
        placeholder="e.g. 100 (0=inf)", full_width=True
    )

    # Row 3: Delete After & Mode
    timings_row_3 = ctrl_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["del_after_input"] = timings_row_3.create_ui_element(
        UI.Input, label="Delete After (s)", value=str(settings.get("delete_after_seconds", 0.0)),
        placeholder="0 = keep", full_width=True
    )
    cur_mode = settings.get("channel_mode", "round_robin")
    ui_refs["channel_mode_select"] = timings_row_3.create_ui_element(
        UI.Select,
        label="Dispatch Mode",
        items=[
            {"id": "round_robin", "title": "Round-Robin"},
            {"id": "broadcast", "title": "Broadcast All"}
        ],
        mode="single",
        selected_items=[cur_mode],
        full_width=True
    )

    ui_refs["save_settings_btn"] = ctrl_card.create_ui_element(
        UI.Button, label="Save Settings", variant="solid", color="primary", full_width=True
    )

    # Right Card: Channel Pool
    channel_card = top_container.create_card(type="rows", gap=3)
    channel_card.create_ui_element(UI.Text, content="Channel Pool", size="lg", weight="bold")

    add_ch_group = channel_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["new_channel_input"] = add_ch_group.create_ui_element(
        UI.Input, label="Channel ID", placeholder="e.g. 123456789012345678", full_width=True
    )
    ui_refs["add_channel_btn"] = add_ch_group.create_ui_element(
        UI.Button, label="Add Channel", variant="cta", color="primary", full_width=False
    )

    def handle_remove_channel(row_id):
        if not row_id or row_id == "__none__":
            return
        pool = settings.get("channel_pool", [])
        settings["channel_pool"] = [ch for ch in pool if str(ch.get("id")) != str(row_id)]
        persist()
        sync_channel_table()
        sync_stats_display()
        safe_toast("INFO", "Channel Removed", f"Removed channel {row_id}.")

    ui_refs["channel_table"] = channel_card.create_ui_element(
        UI.Table,
        search=False,
        selectable=False,
        items_per_page=5,
        columns=[
            {"type": "text", "label": "Channel"},
            {"type": "text", "label": "Server"},
            {"type": "text", "label": "Channel ID"},
            {"type": "button", "label": "Action", "buttons": [{"label": "Remove", "color": "danger", "onClick": handle_remove_channel}]}
        ],
        rows=[]
    )

    # ── Bottom Container (Columns 50% / 50%) ───────────────────────────────────
    bottom_container = main_container.create_container(type="columns", gap=4, width="full")

    # LEFT Card: Initial Messages (Word Pool)
    word_card = bottom_container.create_card(type="rows", gap=3)
    word_card.create_ui_element(UI.Text, content="Initial Messages", size="lg", weight="bold")

    add_w_group = word_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["new_word_input"] = add_w_group.create_ui_element(
        UI.Input, label="New Initial Word", placeholder="e.g. hey, sup, whats good", full_width=True
    )
    ui_refs["add_word_btn"] = add_w_group.create_ui_element(
        UI.Button, label="Add Word", variant="cta", color="primary", full_width=False
    )
    ui_refs["reset_words_btn"] = add_w_group.create_ui_element(
        UI.Button, label="Reset Defaults", variant="bordered", color="primary", full_width=False
    )

    def handle_remove_word(row_id):
        if not row_id or row_id == "__none__":
            return
        try:
            idx = int(str(row_id).replace("w_", ""))
            words = settings.get("word_pool", [])
            if 0 <= idx < len(words):
                removed = words.pop(idx)
                persist()
                sync_initial_words_table()
                sync_stats_display()
                safe_toast("INFO", "Word Removed", f"Removed '{removed}'.")
        except Exception:
            pass

    ui_refs["word_table"] = word_card.create_ui_element(
        UI.Table,
        search=False,
        selectable=False,
        items_per_page=5,
        columns=[
            {"type": "text", "label": "Initial Word / Phrase"},
            {"type": "button", "label": "Action", "buttons": [{"label": "Remove", "color": "danger", "onClick": handle_remove_word}]}
        ],
        rows=[]
    )

    # RIGHT Card: Edited Messages (Payload Pool)
    payload_card = bottom_container.create_card(type="rows", gap=3)
    payload_card.create_ui_element(UI.Text, content="Edited Messages", size="lg", weight="bold")

    add_pl_group = payload_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["new_payload_input"] = add_pl_group.create_ui_element(
        UI.Input, label="New Edited Message", placeholder="e.g. dm for info", full_width=True
    )
    ui_refs["add_payload_btn"] = add_pl_group.create_ui_element(
        UI.Button, label="Add Message", variant="cta", color="primary", full_width=False
    )

    def handle_remove_payload(row_id):
        if not row_id or row_id == "__none__":
            return
        try:
            idx = int(str(row_id).replace("pl_", ""))
            payloads = settings.get("edit_payloads", [])
            if 0 <= idx < len(payloads):
                removed = payloads.pop(idx)
                persist()
                sync_edited_messages_table()
                sync_stats_display()
                safe_toast("INFO", "Message Removed", f"Removed: {removed[:30]}")
        except Exception:
            pass

    ui_refs["payload_table"] = payload_card.create_ui_element(
        UI.Table,
        search=False,
        selectable=False,
        items_per_page=5,
        columns=[
            {"type": "text", "label": "Edited Message"},
            {"type": "text", "label": "Chars"},
            {"type": "button", "label": "Action", "buttons": [{"label": "Remove", "color": "danger", "onClick": handle_remove_payload}]}
        ],
        rows=[]
    )

    # ── UI Event Callbacks ─────────────────────────────────────────────────────
    async def on_toggle_click():
        if settings.get("enabled", False):
            stop_worker()
        else:
            start_worker()

    async def on_save_settings_click():
        try:
            try:
                settings["delay_seconds"] = max(2.0, float(ui_refs["delay_input"].value or 60.0))
            except ValueError:
                pass

            try:
                settings["edit_delay"] = max(0.2, float(ui_refs["edit_delay_input"].value or 0.5))
            except ValueError:
                pass

            try:
                settings["jitter_seconds"] = max(0.0, float(ui_refs["jitter_input"].value or 3.0))
            except ValueError:
                pass

            try:
                settings["total_count"] = max(0, int(ui_refs["total_count_input"].value or 100))
            except ValueError:
                pass

            try:
                settings["delete_after_seconds"] = max(0.0, float(ui_refs["del_after_input"].value or 0.0))
            except ValueError:
                pass

            sel_mode = ui_refs["channel_mode_select"].selected_items
            if sel_mode:
                settings["channel_mode"] = sel_mode[0]

            persist()
            sync_stats_display()
            safe_toast("SUCCESS", "Settings Saved", "Settings updated.")
        except Exception as e:
            safe_toast("ERROR", "Save Failed", str(e))

    async def on_add_channel_click():
        raw = (ui_refs["new_channel_input"].value or "").strip()
        if not raw:
            safe_toast("ERROR", "Invalid Input", "Please provide a numeric Channel ID.")
            return

        match = re.search(r"(\d{15,22})", raw)
        if not match:
            safe_toast("ERROR", "Invalid ID", "Could not parse a valid Discord channel snowflake.")
            return

        cid = match.group(1)
        pool = settings.setdefault("channel_pool", [])
        if any(str(c.get("id")) == str(cid) for c in pool):
            safe_toast("INFO", "Duplicate", "This channel is already in the pool.")
            return

        name = "channel"
        guild_name = "Direct Message"
        guild_id = ""

        try:
            ch = bot.get_channel(int(cid))
            if not ch and hasattr(bot, "fetch_channel"):
                ch = await bot.fetch_channel(int(cid))
            if ch:
                name = getattr(ch, "name", "channel")
                g = getattr(ch, "guild", None)
                if g:
                    guild_name = getattr(g, "name", "Server")
                    guild_id = str(g.id)
        except Exception:
            pass

        pool.append({
            "id": str(cid),
            "name": name,
            "guild_name": guild_name,
            "guild_id": guild_id
        })
        persist()
        sync_channel_table()
        sync_stats_display()
        ui_refs["new_channel_input"].value = ""
        safe_toast("SUCCESS", "Channel Added", f"Added #{name} ({guild_name}).")

    async def on_add_payload_click():
        text = (ui_refs["new_payload_input"].value or "").strip()
        if not text:
            safe_toast("ERROR", "Empty Input", "Please enter message text.")
            return

        payloads = settings.setdefault("edit_payloads", [])
        payloads.append(text)
        persist()
        sync_edited_messages_table()
        sync_stats_display()
        ui_refs["new_payload_input"].value = ""
        safe_toast("SUCCESS", "Message Added", f"Added: {text[:30]}")

    async def on_add_word_click():
        raw = (ui_refs["new_word_input"].value or "").strip()
        if not raw:
            safe_toast("ERROR", "Empty Input", "Please enter a word or phrase.")
            return

        words = settings.setdefault("word_pool", [])
        items = [w.strip() for w in raw.split(",") if w.strip()]
        for w in items:
            if w not in words:
                words.append(w)
        persist()
        sync_initial_words_table()
        sync_stats_display()
        ui_refs["new_word_input"].value = ""
        safe_toast("SUCCESS", "Words Added", f"Added {len(items)} initial word(s).")

    async def on_reset_words_click():
        settings["word_pool"] = list(DEFAULT_WORDS)
        persist()
        sync_initial_words_table()
        sync_stats_display()
        safe_toast("SUCCESS", "Reset", f"Restored {len(DEFAULT_WORDS)} default initial words.")

    ui_refs["toggle_btn"].onClick = on_toggle_click
    ui_refs["save_settings_btn"].onClick = on_save_settings_click
    ui_refs["add_channel_btn"].onClick = on_add_channel_click
    ui_refs["add_payload_btn"].onClick = on_add_payload_click
    ui_refs["add_word_btn"].onClick = on_add_word_click
    ui_refs["reset_words_btn"].onClick = on_reset_words_click

    # ── Initial Table Populations ─────────────────────────────────────────────
    sync_channel_table()
    sync_initial_words_table()
    sync_edited_messages_table()
    sync_stats_display()

    # ── Chat Commands Companion ────────────────────────────────────────────────
    @bot.command(name="betterspam", aliases=["spammer"], description="Better Spam Controls")
    async def spam_command(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        parts = args.strip().split()
        sub = parts[0].lower() if parts else "help"

        if sub == "help":
            await ctx.send(
                "**Better Spam Commands**\n"
                "`<p>spam start` — Launch execution\n"
                "`<p>spam stop` — Halt execution\n"
                "`<p>spam status` — View active configuration & stats\n"
                "`<p>spam add [channel_id]` — Add current or specified channel to pool\n"
                "`<p>spam del <channel_id>` — Remove a channel from pool\n"
                "`<p>spam interval <sec>` — Set cycle interval\n"
                "`<p>spam count <num>` — Set target cycle count (0=inf)\n"
                "`<p>spam reset_stats` — Reset stats"
            )
            return

        if sub in ("start", "on", "run"):
            start_worker()
            await ctx.send("Better Spam **STARTED**.")
            return

        if sub in ("stop", "off", "pause"):
            stop_worker()
            await ctx.send("Better Spam **STOPPED**.")
            return

        if sub == "status":
            stats = settings.get("stats", {})
            st = "RUNNING" if settings.get("enabled", False) else "IDLE"
            ch_cnt = len(settings.get("channel_pool", []))
            w_cnt = len(settings.get("word_pool", []))
            pl_cnt = len(settings.get("edit_payloads", []))
            delay = settings.get("delay_seconds", 60.0)
            jit = settings.get("jitter_seconds", 3.0)
            tot = settings.get("total_count", 100)
            cur = stats.get("current_cycle", 0)

            await ctx.send(
                f"**Better Spam Status**\n"
                f"• State: `{st}`\n"
                f"• Cycle: `{cur}` / `{tot if tot > 0 else 'inf'}`\n"
                f"• Interval: `{delay}s` (±`{jit}s`)\n"
                f"• Channel Pool: `{ch_cnt}` channels\n"
                f"• Initial Words: `{w_cnt}` words\n"
                f"• Edited Messages: `{pl_cnt}` messages\n"
                f"• Sent: `{stats.get('total_sent', 0)}` | Edited: `{stats.get('total_edited', 0)}` | Failed: `{stats.get('total_failed', 0)}`"
            )
            return

        if sub == "add":
            target_cid = parts[1] if len(parts) > 1 else str(ctx.channel.id)
            match = re.search(r"(\d{15,22})", target_cid)
            if not match:
                await ctx.send("Invalid channel ID specified.")
                return
            cid = match.group(1)
            pool = settings.setdefault("channel_pool", [])
            if any(str(c.get("id")) == str(cid) for c in pool):
                await ctx.send(f"Channel `{cid}` is already in the pool.")
                return

            name = "channel"
            guild_name = "Direct Message"
            guild_id = ""
            try:
                ch = bot.get_channel(int(cid))
                if not ch and hasattr(bot, "fetch_channel"):
                    ch = await bot.fetch_channel(int(cid))
                if ch:
                    name = getattr(ch, "name", "channel")
                    g = getattr(ch, "guild", None)
                    if g:
                        guild_name = getattr(g, "name", "Server")
                        guild_id = str(g.id)
            except Exception:
                pass

            pool.append({"id": str(cid), "name": name, "guild_name": guild_name, "guild_id": guild_id})
            persist()
            sync_channel_table()
            sync_stats_display()
            await ctx.send(f"Added `#{name}` ({guild_name}) to channel pool.")
            return

        if sub in ("del", "remove", "rem"):
            if len(parts) < 2:
                await ctx.send("Usage: `<p>spam del <channel_id>`")
                return
            target_cid = parts[1].strip()
            pool = settings.get("channel_pool", [])
            settings["channel_pool"] = [c for c in pool if str(c.get("id")) != target_cid]
            persist()
            sync_channel_table()
            sync_stats_display()
            await ctx.send(f"Removed channel `{target_cid}` from pool.")
            return

        if sub in ("interval", "delay"):
            if len(parts) < 2:
                await ctx.send(f"Current cycle interval: `{settings.get('delay_seconds', 60.0)}s`")
                return
            try:
                val = max(2.0, float(parts[1]))
                settings["delay_seconds"] = val
                persist()
                if "delay_input" in ui_refs:
                    ui_refs["delay_input"].value = str(val)
                await ctx.send(f"Cycle interval updated to `{val}s`.")
            except ValueError:
                await ctx.send("Invalid number provided.")
            return

        if sub == "count":
            if len(parts) < 2:
                await ctx.send(f"Current target count: `{settings.get('total_count', 100)}`")
                return
            try:
                val = max(0, int(parts[1]))
                settings["total_count"] = val
                persist()
                if "total_count_input" in ui_refs:
                    ui_refs["total_count_input"].value = str(val)
                await ctx.send(f"Target count set to `{val}` (0=infinite).")
            except ValueError:
                await ctx.send("Invalid count provided.")
            return

        if sub in ("reset_stats", "clear_stats"):
            settings["stats"] = {
                "total_sent": 0,
                "total_edited": 0,
                "total_failed": 0,
                "current_cycle": 0,
                "last_run_timestamp": 0
            }
            persist()
            sync_stats_display()
            await ctx.send("Statistics reset.")
            return

    # ── Final Tab Rendering ────────────────────────────────────────────────────
    tab.render()


better_spam_script()
