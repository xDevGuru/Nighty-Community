@nightyScript(
    name="Broadcaster [UI]",
    author="Factz",
    description="Multi-channel message and advertisement broadcaster with scheduled rotations, channel pools, and UI management.",
    usage="<p>bc help | <p>bc status | <p>bc list | <p>bc post <name> | <p>bc toggle <name>"
)
def broadcaster_script():
    import os
    import re
    import time
    import json
    import uuid
    import random
    import asyncio
    import threading
    from pathlib import Path

    # ── Path Resolution & Safe Atomic Persistence ──────────────────────────────
    appdata = os.environ.get('APPDATA', '')
    base_dir = os.path.join(appdata, 'Nighty Selfbot') if appdata else os.getcwd()
    json_dir = os.path.join(base_dir, 'data', 'scripts', 'json')
    settings_file = Path(json_dir) / 'broadcaster_settings.json'
    legacy_file = Path(json_dir) / 'market_broadcaster_settings.json'

    save_lock = threading.RLock()

    def ensure_json_dir():
        os.makedirs(json_dir, exist_ok=True)

    # Migrate legacy file if present
    if legacy_file.is_file() and not settings_file.is_file():
        try:
            legacy_file.rename(settings_file)
        except Exception:
            pass

    DEFAULT_SETTINGS = {
        "typing_simulation": True,
        "stagger_delay": 5.0,
        "jitter_seconds": 2.0,
        "ads": [],
        "stats": {
            "total_sent": 0,
            "total_failed": 0,
            "last_ad": "None",
            "last_time": 0
        }
    }

    def load_settings():
        ensure_json_dir()
        if not settings_file.is_file():
            return json.loads(json.dumps(DEFAULT_SETTINGS))
        try:
            with open(settings_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not isinstance(data, dict):
                    return json.loads(json.dumps(DEFAULT_SETTINGS))
                merged = json.loads(json.dumps(DEFAULT_SETTINGS))
                merged.update(data)
                # Migrate campaigns -> ads if present
                if "ads" not in merged or not isinstance(merged["ads"], list):
                    merged["ads"] = merged.get("campaigns", [])
                if "campaigns" in merged:
                    try:
                        del merged["campaigns"]
                    except Exception:
                        pass
                if "stats" not in merged or not isinstance(merged["stats"], dict):
                    merged["stats"] = json.loads(json.dumps(DEFAULT_SETTINGS["stats"]))
                return merged
        except Exception as e:
            print(f"[Broadcaster] Load settings failed: {e}", type_="ERROR")
            return json.loads(json.dumps(DEFAULT_SETTINGS))

    settings = load_settings()

    def persist():
        ensure_json_dir()
        temp_path = settings_file.with_name(f"{settings_file.name}.{uuid.uuid4().hex}.tmp")
        with save_lock:
            try:
                with temp_path.open("w", encoding="utf-8") as f:
                    json.dump(settings, f, indent=2, ensure_ascii=False)
                    f.flush()
                temp_path.replace(settings_file)
                return True
            except Exception as e:
                print(f"[Broadcaster] Save settings failed: {e}", type_="ERROR")
                try:
                    temp_path.unlink(missing_ok=True)
                except Exception:
                    pass
                return False

    # ── Reload Safety & Task Lifecycle ─────────────────────────────────────────
    RUNTIME_KEY = "_broadcaster_runtime"
    previous = getattr(bot, RUNTIME_KEY, None)
    if isinstance(previous, dict):
        previous["closed"] = True
        for task in list(previous.get("tasks", set())):
            try:
                if task and not task.done():
                    task.cancel()
            except Exception:
                pass

    runtime = {
        "tasks": set(),
        "closed": False
    }
    setattr(bot, RUNTIME_KEY, runtime)

    def create_tracked_task(coro):
        task = None
        try:
            if hasattr(bot, "loop") and bot.loop:
                task = bot.loop.create_task(coro)
            else:
                try:
                    loop = asyncio.get_running_loop()
                    task = loop.create_task(coro)
                except RuntimeError:
                    try:
                        coro.close()
                    except Exception:
                        pass
                    return None
        except Exception as err:
            try:
                coro.close()
            except Exception:
                pass
            print(f"[Broadcaster] Task error: {err}", type_="ERROR")
            return None

        if task:
            runtime["tasks"].add(task)
            task.add_done_callback(runtime["tasks"].discard)
        return task

    # ── State References & Lazy Lock ───────────────────────────────────────────
    editing_ad_id = [None]  # None = creating, or str ad_id

    class LazyAsyncLock:
        def __init__(self):
            self._lock = None

        def _get_lock(self):
            if self._lock is None:
                self._lock = asyncio.Lock()
            return self._lock

        async def __aenter__(self):
            return await self._get_lock().__aenter__()

        async def __aexit__(self, exc_type, exc_val, exc_tb):
            return await self._get_lock().__aexit__(exc_type, exc_val, exc_tb)

    broadcasting_lock = LazyAsyncLock()
    ui_refs = {}

    # ── Protective Helpers & Formatting ────────────────────────────────────────
    def safe_toast(toast_type: str, title: str, description: str):
        try:
            t = str(toast_type).strip().upper()
            if t not in ("INFO", "SUCCESS", "ERROR"):
                t = "ERROR" if any(k in t for k in ("WARN", "FAIL", "ERR")) else "INFO"
            tab.toast(type=t, title=str(title), description=str(description)[:120])
        except Exception:
            pass

    def render_template(tmpl: str) -> str:
        now = time.time()
        out = tmpl
        out = out.replace("{time}", time.strftime("%H:%M:%S"))
        out = out.replace("{date}", time.strftime("%Y-%m-%d"))
        out = out.replace("{timestamp}", f"<t:{int(now)}:R>")

        def choose_sub(m):
            opts = [o.strip() for o in m.group(1).split("|") if o.strip()]
            return random.choice(opts) if opts else ""
        out = re.sub(r"\{choose:([^}]+)\}", choose_sub, out)

        def rand_sub(m):
            try:
                low = int(m.group(1))
                high = int(m.group(2))
                return str(random.randint(low, high))
            except Exception:
                return "0"
        out = re.sub(r"\{random:(\d+)-(\d+)\}", rand_sub, out)

        return out

    def format_relative_time(ts: float) -> str:
        if not ts or ts <= 0:
            return "Never"
        diff = max(0, int(time.time() - ts))
        if diff < 60:
            return f"{diff}s ago"
        elif diff < 3600:
            return f"{diff // 60}m ago"
        elif diff < 86400:
            return f"{diff // 3600}h ago"
        else:
            return f"{diff // 86400}d ago"

    def parse_channel_ids(raw_input: str):
        ids = []
        tokens = re.split(r"[\s,;]+", str(raw_input or "").strip())
        for tok in tokens:
            cleaned = re.sub(r"[<#>]+", "", tok).strip()
            if cleaned.isdigit() and len(cleaned) >= 15:
                if cleaned not in ids:
                    ids.append(cleaned)
        return ids

    async def simulate_human_typing(channel, text: str):
        if not settings.get("typing_simulation", True):
            return
        try:
            char_count = len(text)
            calc_delay = min(4.0, max(0.8, char_count / 30.0)) * random.uniform(0.9, 1.2)
            async with channel.typing():
                await asyncio.sleep(calc_delay)
        except Exception:
            pass

    # ── Core Broadcast Executor ────────────────────────────────────────────────
    async def execute_broadcast(ad: dict, is_manual: bool = False):
        channels = ad.get("channels", [])
        if not channels:
            if is_manual:
                safe_toast("ERROR", "No Channels", f"'{ad.get('name')}' has no channels configured.")
            return 0, 0

        raw_msg = ad.get("message", "").strip()
        if not raw_msg:
            if is_manual:
                safe_toast("ERROR", "Empty Message", f"'{ad.get('name')}' has no message content.")
            return 0, 0

        stagger = max(1.0, float(settings.get("stagger_delay", 5.0)))
        jitter = max(0.0, float(settings.get("jitter_seconds", 2.0)))
        auto_del_min = float(ad.get("auto_delete_minutes", 0))

        sent_count = 0
        fail_count = 0

        for cid in channels:
            if runtime["closed"]:
                break
            if not is_manual and not ad.get("enabled", True):
                break

            channel = None
            try:
                channel = bot.get_channel(int(cid))
                if not channel and hasattr(bot, "fetch_channel"):
                    channel = await bot.fetch_channel(int(cid))
            except Exception as e:
                print(f"[Broadcaster] Resolve channel {cid} failed: {e}")

            if not channel:
                fail_count += 1
                continue

            rendered_payload = render_template(raw_msg)
            await simulate_human_typing(channel, rendered_payload)

            sent_msg = None
            try:
                sent_msg = await channel.send(rendered_payload)
                sent_count += 1
            except Exception as e:
                fail_count += 1
                if hasattr(e, "status") and e.status == 429:
                    retry = getattr(e, "retry_after", 3.0)
                    print(f"[Broadcaster] Rate-limited on {cid}. Backing off {retry}s", type_="WARN")
                    await asyncio.sleep(retry + 0.5)
                elif hasattr(e, "status") and e.status in (403, 401):
                    print(f"[Broadcaster] Missing permission in channel {cid}.", type_="ERROR")
                else:
                    print(f"[Broadcaster] Send error in channel {cid}: {e}", type_="ERROR")

            # Handle Auto-Delete if set
            if auto_del_min > 0 and sent_msg:
                del_sec = auto_del_min * 60.0
                async def _delete_later(target_msg, delay):
                    await asyncio.sleep(delay)
                    try:
                        await target_msg.delete()
                    except Exception:
                        pass
                create_tracked_task(_delete_later(sent_msg, del_sec))

            # Channel Stagger delay with random jitter
            delay = stagger + random.uniform(0.0, jitter)
            await asyncio.sleep(delay)

        # Update stats
        now = time.time()
        ad["last_posted"] = int(now)
        ad["total_sent"] = ad.get("total_sent", 0) + sent_count

        stats = settings.setdefault("stats", {})
        stats["total_sent"] = stats.get("total_sent", 0) + sent_count
        stats["total_failed"] = stats.get("total_failed", 0) + fail_count
        stats["last_ad"] = ad.get("name", "Ad")
        stats["last_time"] = int(now)
        persist()

        sync_ads_table()
        sync_stats_display()

        if is_manual:
            safe_toast("SUCCESS", "Broadcast Sent", f"Posted to {sent_count} channel(s) ({fail_count} failed).")

        return sent_count, fail_count

    # ── Continuous Scheduler Worker Loop ───────────────────────────────────────
    async def scheduler_worker():
        try:
            while not runtime["closed"]:
                await asyncio.sleep(10.0)

                ads_list = settings.get("ads", [])
                if not ads_list:
                    continue

                now = time.time()
                for ad in ads_list:
                    if runtime["closed"]:
                        break
                    if not ad.get("enabled", True):
                        continue

                    interval_sec = max(60.0, float(ad.get("interval_minutes", 60.0)) * 60.0)
                    last_posted = float(ad.get("last_posted", 0))

                    if (now - last_posted) >= interval_sec:
                        async with broadcasting_lock:
                            await execute_broadcast(ad, is_manual=False)
                        now = time.time()

        except asyncio.CancelledError:
            return
        except Exception as e:
            print(f"[Broadcaster] Scheduler error: {e}", type_="ERROR")

    create_tracked_task(scheduler_worker())

    # ── Chat Commands Interface ────────────────────────────────────────────────
    @bot.command(name="bc", aliases=["broadcast", "ad"], description="Broadcaster management")
    async def bc_command(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        parts = args.strip().split()
        sub = parts[0].lower() if parts else "help"

        if sub == "help":
            await ctx.send(
                "**Broadcaster Commands**\n"
                "`<p>bc status` — View broadcaster status & stats\n"
                "`<p>bc list` — View all configured ads\n"
                "`<p>bc post <name_or_id>` — Post an ad immediately\n"
                "`<p>bc toggle <name_or_id>` — Toggle an ad on/off\n"
                "`<p>bc del <name_or_id>` — Delete an ad\n"
                "`<p>bc stagger <seconds>` — Set delay between channels\n"
                "`<p>bc typing [on|off]` — Toggle human typing simulation"
            )
            return

        if sub == "status":
            ads_list = settings.get("ads", [])
            active_count = sum(1 for a in ads_list if a.get("enabled", True))
            typing_s = "Yes" if settings.get("typing_simulation", True) else "No"
            stats = settings.get("stats", {})
            last_name = stats.get("last_ad", "None")
            last_t = format_relative_time(stats.get("last_time", 0))

            await ctx.send(
                f"**Broadcaster Status**\n"
                f"• Active Ads: `{active_count}` / `{len(ads_list)}` total\n"
                f"• Channel Stagger: `{settings.get('stagger_delay', 5.0)}s` (jitter: `{settings.get('jitter_seconds', 2.0)}s`)\n"
                f"• Typing Emulation: `{typing_s}`\n"
                f"• Total Sent: `{stats.get('total_sent', 0)}` (failed: `{stats.get('total_failed', 0)}`)\n"
                f"• Last Broadcast: `{last_name}` ({last_t})"
            )
            return

        if sub == "list":
            ads_list = settings.get("ads", [])
            if not ads_list:
                await ctx.send("No ads configured. Create one in the UI tab.")
                return
            lines = ["**Configured Ads:**"]
            for idx, a in enumerate(ads_list[:15], 1):
                st = "[Active]" if a.get("enabled", True) else "[Off]"
                ch_count = len(a.get("channels", []))
                intv = a.get("interval_minutes", 60.0)
                lines.append(f"{idx}. {st} **{a.get('name', 'Ad')}** — {ch_count} chs, every {intv}m (sent: {a.get('total_sent', 0)})")
            if len(ads_list) > 15:
                lines.append(f"...and {len(ads_list) - 15} more in the UI tab.")
            await ctx.send("\n".join(lines))
            return

        if sub == "post":
            target_query = " ".join(parts[1:]).strip().lower()
            if not target_query:
                await ctx.send("Usage: `<p>bc post <name_or_id>`")
                return
            target = None
            for a in settings.get("ads", []):
                if a.get("id") == target_query or a.get("name", "").lower() == target_query:
                    target = a
                    break
            if not target:
                await ctx.send(f"Ad `{target_query}` not found.")
                return

            await ctx.send(f"Broadcasting **{target.get('name')}** to {len(target.get('channels', []))} channel(s)...")
            async with broadcasting_lock:
                sent, failed = await execute_broadcast(target, is_manual=True)
            await ctx.send(f"Broadcast complete: `{sent}` sent, `{failed}` failed.")
            return

        if sub in ("toggle", "toggle_config", "toggle_rule"):
            target_query = " ".join(parts[1:]).strip().lower()
            if not target_query:
                await ctx.send("Usage: `<p>bc toggle <name_or_id>`")
                return
            target = None
            for a in settings.get("ads", []):
                if a.get("id") == target_query or a.get("name", "").lower() == target_query:
                    target = a
                    break
            if not target:
                await ctx.send(f"Ad `{target_query}` not found.")
                return
            target["enabled"] = not target.get("enabled", True)
            persist()
            sync_ads_table()
            sync_stats_display()
            st = "ENABLED" if target["enabled"] else "DISABLED"
            await ctx.send(f"Ad **{target.get('name')}** is now **{st}**.")
            return

        if sub in ("del", "delete", "remove"):
            target_query = " ".join(parts[1:]).strip().lower()
            if not target_query:
                await ctx.send("Usage: `<p>bc del <name_or_id>`")
                return
            removed = False
            for idx, a in enumerate(settings.get("ads", [])):
                if a.get("id") == target_query or a.get("name", "").lower() == target_query:
                    del settings["ads"][idx]
                    removed = True
                    break
            if removed:
                persist()
                sync_ads_table()
                sync_stats_display()
                await ctx.send(f"Deleted ad `{target_query}`.")
            else:
                await ctx.send(f"Ad `{target_query}` not found.")
            return

        if sub == "stagger":
            if len(parts) < 2:
                await ctx.send(f"Current channel stagger delay: `{settings.get('stagger_delay', 5.0)}s`")
                return
            try:
                val = max(1.0, float(parts[1]))
                settings["stagger_delay"] = val
                persist()
                if "stagger_input" in ui_refs:
                    ui_refs["stagger_input"].value = str(val)
                await ctx.send(f"Channel stagger delay set to `{val}s`.")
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

        await ctx.send(f"Unknown subcommand `{sub}`. Use `<p>bc help` for assistance.")

    # ── UI Construction (Nighty Framework) ─────────────────────────────────────
    tab = Tab(name="Broadcaster", icon="share", title="Broadcaster")
    main_container = tab.create_container(type="rows", gap=4, width="full")

    # ── Top Section: 2 Columns Side-by-Side (50% / 50%) ────────────────────────
    top_container = main_container.create_container(type="columns", gap=4, width="full")

    # ── Left Card: Settings & Stats ────────────────────────────────────────────
    settings_card = top_container.create_card(type="rows", gap=3)
    settings_card.create_ui_element(UI.Text, content="Settings", size="lg", weight="bold")

    ui_refs["typing_toggle"] = settings_card.create_ui_element(
        UI.Toggle, label="Human Typing", checked=bool(settings.get("typing_simulation", True))
    )

    timing_group = settings_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["stagger_input"] = timing_group.create_ui_element(
        UI.Input,
        label="Channel Stagger (s)",
        value=str(settings.get("stagger_delay", 5.0)),
        placeholder="e.g. 5.0",
        full_width=True
    )
    ui_refs["jitter_input"] = timing_group.create_ui_element(
        UI.Input,
        label="Random Jitter (s)",
        value=str(settings.get("jitter_seconds", 2.0)),
        placeholder="e.g. 2.0",
        full_width=True
    )

    save_settings_btn = settings_card.create_ui_element(
        UI.Button, label="Save", variant="cta", color="primary", full_width=True
    )

    # Stats Section
    settings_card.create_ui_element(UI.Text, content="Stats", size="base", weight="bold")
    stats_data = settings.get("stats", {})
    ads_list = settings.get("ads", [])
    active_cnt = sum(1 for a in ads_list if a.get("enabled", True))

    ui_refs["stats_sent_text"] = settings_card.create_ui_element(
        UI.Text, content=f"Total Sent: {stats_data.get('total_sent', 0)}", size="sm"
    )
    ui_refs["stats_failed_text"] = settings_card.create_ui_element(
        UI.Text, content=f"Failed: {stats_data.get('total_failed', 0)}", size="sm", color="#94a3b8"
    )
    ui_refs["stats_active_text"] = settings_card.create_ui_element(
        UI.Text, content=f"Active: {active_cnt} / {len(ads_list)}", size="sm"
    )
    ui_refs["stats_last_text"] = settings_card.create_ui_element(
        UI.Text, content=f"Last: {stats_data.get('last_ad', 'None')} ({format_relative_time(stats_data.get('last_time', 0))})", size="sm", color="#94a3b8"
    )

    # ── Right Card: Builder & Editor ───────────────────────────────────────────
    builder_card = top_container.create_card(type="rows", gap=3)
    ui_refs["builder_title"] = builder_card.create_ui_element(
        UI.Text, content="Builder", size="lg", weight="bold"
    )

    ui_refs["ad_name_input"] = builder_card.create_ui_element(
        UI.Input, label="Name", placeholder="e.g. Main Shop Ad", full_width=True
    )

    ui_refs["ad_channels_input"] = builder_card.create_ui_element(
        UI.Input,
        label="Channels (comma-separated)",
        placeholder="e.g. 111111111111111111, 222222222222222222",
        full_width=True
    )

    timing_row = builder_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["ad_interval_input"] = timing_row.create_ui_element(
        UI.Input,
        label="Interval (mins)",
        value="60",
        placeholder="e.g. 60",
        full_width=True
    )
    ui_refs["ad_autodel_input"] = timing_row.create_ui_element(
        UI.Input,
        label="Auto-Delete (mins)",
        value="0",
        placeholder="0 = keep",
        full_width=True
    )

    ui_refs["ad_message_input"] = builder_card.create_ui_element(
        UI.Input,
        label="Message",
        placeholder="Enter your ad or text...",
        full_width=True
    )

    builder_btn_group = builder_card.create_group(type="columns", gap=2, full_width=True)
    ui_refs["save_ad_btn"] = builder_btn_group.create_ui_element(
        UI.Button, label="Save", variant="cta", color="primary"
    )
    ui_refs["clear_ad_btn"] = builder_btn_group.create_ui_element(
        UI.Button, label="Clear", variant="bordered", color="default"
    )

    # ── Bottom Section: Ads Table ──────────────────────────────────────────────
    table_card = main_container.create_card(type="rows", gap=3, width="full", disallow_shrink=True)
    table_card.create_ui_element(UI.Text, content="Ads", size="lg", weight="bold")

    def build_ads_table_rows():
        ads = settings.get("ads", [])
        if not ads:
            return [{
                "id": "__none__",
                "cells": [
                    {"text": "-"},
                    {"text": "No ads configured"},
                    {"text": "Create one in the Builder above"},
                    {"text": "-"},
                    {"text": "-"},
                    {},
                    {}
                ]
            }]

        rows = []
        for a in ads:
            st = "Active" if a.get("enabled", True) else "Disabled"
            name = str(a.get("name", "Untitled"))[:25]
            channels = a.get("channels", [])
            ch_count = len(channels)
            ch_str = f"{ch_count} ch"
            intv_min = a.get("interval_minutes", 60.0)
            intv_str = f"{intv_min}m" if intv_min >= 1 else f"{intv_min * 60:.0f}s"
            last_t = format_relative_time(a.get("last_posted", 0))

            rows.append({
                "id": str(a.get("id")),
                "cells": [
                    {"text": st},
                    {"text": name},
                    {"text": ch_str},
                    {"text": intv_str},
                    {"text": last_t},
                    {},  # Toggle button column
                    {}   # Actions submenu column
                ]
            })
        return rows

    def reset_builder_form():
        editing_ad_id[0] = None
        if "builder_title" in ui_refs:
            ui_refs["builder_title"].content = "Builder"
        if "ad_name_input" in ui_refs:
            ui_refs["ad_name_input"].value = ""
        if "ad_channels_input" in ui_refs:
            ui_refs["ad_channels_input"].value = ""
        if "ad_interval_input" in ui_refs:
            ui_refs["ad_interval_input"].value = "60"
        if "ad_autodel_input" in ui_refs:
            ui_refs["ad_autodel_input"].value = "0"
        if "ad_message_input" in ui_refs:
            ui_refs["ad_message_input"].value = ""
        if "save_ad_btn" in ui_refs:
            ui_refs["save_ad_btn"].label = "Save"

    def handle_toggle_ad(row_id):
        if not row_id or row_id == "__none__":
            return
        for a in settings.get("ads", []):
            if a.get("id") == row_id:
                a["enabled"] = not a.get("enabled", True)
                persist()
                sync_ads_table()
                sync_stats_display()
                st = "Enabled" if a["enabled"] else "Disabled"
                safe_toast("SUCCESS", f"{st}", f"'{a.get('name')}' is now {st.lower()}.")
                return

    def handle_edit_ad(row_id):
        if not row_id or row_id == "__none__":
            return
        target = None
        for a in settings.get("ads", []):
            if a.get("id") == row_id:
                target = a
                break
        if not target:
            return

        editing_ad_id[0] = target["id"]
        ui_refs["builder_title"].content = f"Editing: {target.get('name', 'Ad')}"
        ui_refs["ad_name_input"].value = str(target.get("name", ""))
        ui_refs["ad_channels_input"].value = ", ".join(target.get("channels", []))
        ui_refs["ad_interval_input"].value = str(target.get("interval_minutes", 60.0))
        ui_refs["ad_autodel_input"].value = str(target.get("auto_delete_minutes", 0.0))
        ui_refs["ad_message_input"].value = str(target.get("message", ""))
        ui_refs["save_ad_btn"].label = "Save"
        safe_toast("INFO", "Editing", f"Loaded '{target.get('name')}'.")

    def handle_post_now_ad(row_id):
        if not row_id or row_id == "__none__":
            return
        target = None
        for a in settings.get("ads", []):
            if a.get("id") == row_id:
                target = a
                break
        if not target:
            return

        async def _run_manual():
            async with broadcasting_lock:
                await execute_broadcast(target, is_manual=True)
        create_tracked_task(_run_manual())
        safe_toast("INFO", "Posting", f"Broadcasting '{target.get('name')}'...")

    def handle_delete_ad(row_id):
        if not row_id or row_id == "__none__":
            return
        for idx, a in enumerate(settings.get("ads", [])):
            if a.get("id") == row_id:
                name = a.get("name", "Ad")
                del settings["ads"][idx]
                if editing_ad_id[0] == row_id:
                    reset_builder_form()
                persist()
                sync_ads_table()
                sync_stats_display()
                safe_toast("SUCCESS", "Deleted", f"Removed '{name}'.")
                return

    ads_table = table_card.create_ui_element(
        UI.Table,
        search=False,
        selectable=False,
        items_per_page=6,
        columns=[
            {"type": "text", "label": "Status"},
            {"type": "text", "label": "Name"},
            {"type": "text", "label": "Channels"},
            {"type": "text", "label": "Interval"},
            {"type": "text", "label": "Last Posted"},
            {
                "type": "button",
                "label": "Toggle",
                "buttons": [
                    {"label": "Toggle", "color": "default", "onClick": handle_toggle_ad}
                ]
            },
            {
                "type": "button",
                "label": "Actions",
                "buttons": [
                    {"label": "Edit", "color": "default", "onClick": handle_edit_ad},
                    {"label": "Post Now", "color": "default", "onClick": handle_post_now_ad},
                    {"label": "Delete", "color": "danger", "onClick": handle_delete_ad}
                ]
            }
        ],
        rows=build_ads_table_rows()
    )
    ui_refs["ads_table"] = ads_table

    def sync_ads_table():
        if "ads_table" in ui_refs:
            ui_refs["ads_table"].rows = build_ads_table_rows()

    def sync_stats_display():
        stats = settings.get("stats", {})
        ads = settings.get("ads", [])
        active_cnt = sum(1 for a in ads if a.get("enabled", True))

        if "stats_sent_text" in ui_refs:
            ui_refs["stats_sent_text"].content = f"Total Sent: {stats.get('total_sent', 0)}"
        if "stats_failed_text" in ui_refs:
            ui_refs["stats_failed_text"].content = f"Failed: {stats.get('total_failed', 0)}"
        if "stats_active_text" in ui_refs:
            ui_refs["stats_active_text"].content = f"Active: {active_cnt} / {len(ads)}"
        if "stats_last_text" in ui_refs:
            last_n = stats.get("last_ad", "None")
            last_t = format_relative_time(stats.get("last_time", 0))
            ui_refs["stats_last_text"].content = f"Last: {last_n} ({last_t})"

    # ── UI Button Callbacks ────────────────────────────────────────────────────
    async def on_save_settings_click():
        try:
            settings["typing_simulation"] = bool(ui_refs["typing_toggle"].checked)

            try:
                stagger_val = max(1.0, float(ui_refs["stagger_input"].value or 5.0))
                settings["stagger_delay"] = stagger_val
            except ValueError:
                pass

            try:
                jitter_val = max(0.0, float(ui_refs["jitter_input"].value or 2.0))
                settings["jitter_seconds"] = jitter_val
            except ValueError:
                pass

            persist()
            sync_stats_display()
            safe_toast("SUCCESS", "Saved", "Settings updated.")
        except Exception as e:
            safe_toast("ERROR", "Save Failed", str(e))

    save_settings_btn.onClick = on_save_settings_click

    async def on_save_ad_click():
        try:
            name = str(ui_refs["ad_name_input"].value or "").strip()
            if not name:
                safe_toast("ERROR", "Missing Name", "Enter a name.")
                return

            raw_channels = str(ui_refs["ad_channels_input"].value or "").strip()
            channel_ids = parse_channel_ids(raw_channels)
            if not channel_ids:
                safe_toast("ERROR", "Invalid Channels", "Enter at least one channel ID.")
                return

            msg_content = str(ui_refs["ad_message_input"].value or "").strip()
            if not msg_content:
                safe_toast("ERROR", "Missing Message", "Enter the message text.")
                return

            try:
                interval_min = max(0.5, float(ui_refs["ad_interval_input"].value or 60.0))
            except ValueError:
                interval_min = 60.0

            try:
                autodel_min = max(0.0, float(ui_refs["ad_autodel_input"].value or 0.0))
            except ValueError:
                autodel_min = 0.0

            target_id = editing_ad_id[0]
            if target_id:
                # Update existing ad
                target = None
                for a in settings.get("ads", []):
                    if a.get("id") == target_id:
                        target = a
                        break
                if target:
                    target["name"] = name
                    target["channels"] = channel_ids
                    target["message"] = msg_content
                    target["interval_minutes"] = interval_min
                    target["auto_delete_minutes"] = autodel_min
                    safe_toast("SUCCESS", "Saved", f"Updated '{name}'.")
                else:
                    safe_toast("ERROR", "Save Failed", "Not found.")
            else:
                # Create new ad
                new_ad = {
                    "id": f"ad_{uuid.uuid4().hex[:8]}",
                    "enabled": True,
                    "name": name,
                    "channels": channel_ids,
                    "message": msg_content,
                    "interval_minutes": interval_min,
                    "auto_delete_minutes": autodel_min,
                    "last_posted": 0,
                    "total_sent": 0
                }
                settings["ads"].append(new_ad)
                safe_toast("SUCCESS", "Saved", f"Added '{name}'.")

            persist()
            reset_builder_form()
            sync_ads_table()
            sync_stats_display()

        except Exception as e:
            safe_toast("ERROR", "Save Failed", str(e))

    ui_refs["save_ad_btn"].onClick = on_save_ad_click

    def on_clear_ad_click():
        reset_builder_form()
        safe_toast("INFO", "Cleared", "Form reset.")

    ui_refs["clear_ad_btn"].onClick = on_clear_ad_click

    # ── Final Render ───────────────────────────────────────────────────────────
    tab.render()

broadcaster_script()
