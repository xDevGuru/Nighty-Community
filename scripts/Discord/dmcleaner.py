
@nightyScript(
    name="DM Cleaner",
    author="factz",
    description="Deletes the last N messages you sent in every DM, then optionally sends a follow-up message to each person.",
    usage="<p>dmclean"
)
def dm_cleaner():
    """
    DM CLEANER
    ----------
    Iterates through all open DM channels, finds and deletes your last N
    sent messages in each one, and optionally sends a follow-up/apology
    message to every recipient afterwards.

    COMMANDS:
    <p>dmclean   - Opens the UI tab (alternative to using the tab directly)

    NOTES:
    - Only affects Private Message (DM) channels — not group DMs, not servers.
    - Rate-limit safe: includes adaptive delays and 429 retry handling.
    - Progress is shown live in the UI tab while the operation runs.
    - Only one operation can run at a time (the button disables itself).
    """

    import asyncio
    import os

    # ── State ─────────────────────────────────────────────────────────────────
    _state = {
        "running": False,
    }

    # ── Safe toast helper ──────────────────────────────────────────────────────
    def safe_toast(toast_type: str, title: str, description: str):
        try:
            t = str(toast_type).strip().upper()
            if t not in ("INFO", "SUCCESS", "ERROR"):
                t = "ERROR" if any(k in t for k in ("WARN", "FAIL", "ERR")) else "INFO"
            tab.toast(type=t, title=str(title), description=str(description)[:120])
        except Exception:
            pass

    # ── UI Setup ───────────────────────────────────────────────────────────────
    tab = Tab(name="DM Cleaner", icon="clean", title="DM Cleaner", gap=4)

    main_container = tab.create_container(type="rows", gap=4, width="full")

    # ── Top row: Settings (2 columns) ─────────────────────────────────────────
    top_cols = main_container.create_container(type="columns", gap=4, width="full")

    # Left card: Deletion settings
    left_card = top_cols.create_card(type="rows", gap=3)
    left_card.create_ui_element(
        UI.Text,
        content="Deletion Settings",
        size="base",
        weight="bold",
        color="#d5e0e6",
    )
    msg_count_input = left_card.create_ui_element(
        UI.Input,
        label="Messages to delete per DM",
        placeholder="e.g. 2",
        description="How many of your last messages to remove from each DM.",
        show_clear_button=True,
        full_width=True,
    )
    msg_count_input.value = "2"

    # Right card: Follow-up settings
    right_card = top_cols.create_card(type="rows", gap=3)
    right_card.create_ui_element(
        UI.Text,
        content="Follow-up Message",
        size="base",
        weight="bold",
        color="#d5e0e6",
    )
    send_apology_toggle = right_card.create_ui_element(
        UI.Toggle,
        label="Send follow-up message after deleting",
        checked=False,
    )
    apology_input = right_card.create_ui_element(
        UI.Input,
        label="Follow-up message text",
        placeholder="e.g. Sorry, my account was compromised — please ignore the previous message.",
        description="Sent to every DM after deletion (only if toggle is enabled).",
        show_clear_button=True,
        full_width=True,
        disabled=True,
    )

    def on_toggle_change(checked):
        apology_input.disabled = not checked

    send_apology_toggle.onChange = on_toggle_change

    # ── Status card ────────────────────────────────────────────────────────────
    status_card = main_container.create_card(type="rows", gap=2, width="full", disallow_shrink=True)
    status_card.create_ui_element(
        UI.Text,
        content="Status",
        size="base",
        weight="bold",
        color="#d5e0e6",
    )
    status_text = status_card.create_ui_element(
        UI.Text,
        content="Idle — configure settings above and press Start.",
        size="sm",
        color="#8b9ab0",
    )
    progress_text = status_card.create_ui_element(
        UI.Text,
        content="",
        size="sm",
        color="#8b9ab0",
        visible=False,
    )

    # ── Log table ──────────────────────────────────────────────────────────────
    log_card = main_container.create_card(type="rows", gap=2, width="full", disallow_shrink=True)
    log_card.create_ui_element(
        UI.Text,
        content="Log",
        size="base",
        weight="bold",
        color="#d5e0e6",
    )
    log_table = log_card.create_ui_element(
        UI.Table,
        search=False,
        items_per_page=50,
        selectable=False,
        columns=[
            {"type": "text", "label": "Recipient"},
            {"type": "tag",  "label": "Result"},
            {"type": "text", "label": "Details"},
        ],
        rows=[],
    )

    # ── Action row ─────────────────────────────────────────────────────────────
    action_card = main_container.create_card(
        type="columns", gap=3, width="full",
        vertical_align="center", horizontal_align="start",
    )
    start_btn = action_card.create_ui_element(
        UI.Button,
        label="Start Clean",
        variant="cta",
        color="primary",
        size="md",
        full_width=False,
    )
    stop_btn = action_card.create_ui_element(
        UI.Button,
        label="Stop",
        variant="bordered",
        color="danger",
        size="md",
        full_width=False,
        disabled=True,
    )
    clear_log_btn = action_card.create_ui_element(
        UI.Button,
        label="Clear Log",
        variant="ghost",
        color="default",
        size="md",
        full_width=False,
    )

    # ── Log helper ─────────────────────────────────────────────────────────────
    _log_counter = [0]

    def add_log_row(recipient: str, result: str, details: str):
        _log_counter[0] += 1
        color_map = {
            "deleted": "green",
            "follow-up sent": "blue",
            "skipped": "gray",
            "error": "red",
            "stopped": "orange",
        }
        color = color_map.get(result.lower(), "gray")
        log_table.insert_rows(
            [
                {
                    "id": f"log_{_log_counter[0]}",
                    "cells": [
                        {"text": recipient},
                        {"text": result, "color": color},
                        {"text": details},
                    ],
                }
            ],
            position=0,  # newest on top
        )

    def clear_log():
        log_table.rows = []
        _log_counter[0] = 0

    clear_log_btn.onClick = clear_log

    # ── Core async worker ──────────────────────────────────────────────────────
    async def run_clean():
        if _state["running"]:
            safe_toast("INFO", "Already Running", "A clean operation is already in progress.")
            return

        # Parse message count
        try:
            count = int(str(msg_count_input.value).strip())
            if count < 1:
                raise ValueError
        except (ValueError, TypeError):
            safe_toast("ERROR", "Invalid Count", "Enter a positive integer for messages to delete.")
            return

        send_followup = send_apology_toggle.checked
        followup_text = str(apology_input.value).strip() if send_followup else ""
        if send_followup and not followup_text:
            safe_toast("ERROR", "Missing Message", "Enter a follow-up message or disable the toggle.")
            return

        # Collect all private (DM) channels from cache
        dm_channels = []
        for ch in bot.private_channels:
            # Only true 1-on-1 DMs have a `recipient` attribute
            if hasattr(ch, "recipient") and ch.recipient is not None:
                dm_channels.append(ch)

        if not dm_channels:
            safe_toast("INFO", "No DMs Found", "No open DM channels found in cache.")
            return

        _state["running"] = True
        start_btn.disabled = True
        stop_btn.disabled = False
        start_btn.loading = True

        total = len(dm_channels)
        deleted_total = 0
        followup_total = 0
        skipped_total = 0
        errors_total = 0

        status_text.content = f"Running — scanning {total} DM channel(s)..."
        progress_text.visible = True

        try:
            for idx, channel in enumerate(dm_channels):
                if not _state["running"]:
                    status_text.content = "Stopped by user."
                    safe_toast("INFO", "Stopped", f"Operation stopped after {idx} DM(s).")
                    break

                recipient_obj = getattr(channel, "recipient", None)
                if recipient_obj is None:
                    skipped_total += 1
                    continue
                recipient_name = str(getattr(recipient_obj, "name", str(recipient_obj.id)))

                progress_text.content = f"[{idx + 1}/{total}] Processing: {recipient_name}..."

                # Fetch history to find our own messages
                my_msgs = []
                try:
                    async for msg in channel.history(limit=200):
                        if msg.author.id == bot.user.id:
                            my_msgs.append(msg)
                        if len(my_msgs) >= count:
                            break
                except Exception as e:
                    errors_total += 1
                    add_log_row(recipient_name, "Error", f"History fetch failed: {str(e)[:60]}")
                    await asyncio.sleep(1.0)
                    continue

                if not my_msgs:
                    skipped_total += 1
                    add_log_row(recipient_name, "Skipped", "No messages found from you in this DM.")
                    await asyncio.sleep(0.3)
                    continue

                # Delete each found message
                deleted_here = 0
                for msg in my_msgs:
                    if not _state["running"]:
                        break
                    try:
                        await msg.delete()
                        deleted_here += 1
                        deleted_total += 1
                        await asyncio.sleep(0.6)  # safe rate-limit buffer
                    except Exception as e:
                        err_str = str(e)
                        if "429" in err_str or "rate limit" in err_str.lower():
                            # Adaptive retry on 429
                            try:
                                import re as _re
                                m = _re.search(r"(\d+\.?\d*)", err_str)
                                retry_val = float(m.group(1)) if m else 3.0
                            except Exception:
                                retry_val = 3.0
                            await asyncio.sleep(retry_val + 0.5)
                            try:
                                await msg.delete()
                                deleted_here += 1
                                deleted_total += 1
                            except Exception:
                                errors_total += 1
                        else:
                            errors_total += 1

                add_log_row(recipient_name, "Deleted", f"Deleted {deleted_here}/{len(my_msgs)} message(s)")

                # Send follow-up if enabled
                if send_followup and _state["running"]:
                    try:
                        await channel.send(followup_text)
                        followup_total += 1
                        add_log_row(recipient_name, "Follow-up Sent", "Message delivered.")
                        await asyncio.sleep(0.8)
                    except Exception as e:
                        errors_total += 1
                        add_log_row(recipient_name, "Error", f"Follow-up failed: {str(e)[:60]}")
                        await asyncio.sleep(1.0)
                else:
                    await asyncio.sleep(0.4)

        except Exception as e:
            errors_total += 1
            safe_toast("ERROR", "Unexpected Error", str(e)[:100])
        finally:
            _state["running"] = False
            start_btn.disabled = False
            stop_btn.disabled = True
            start_btn.loading = False
            progress_text.visible = False

            summary = (
                f"Done — {deleted_total} message(s) deleted"
                + (f", {followup_total} follow-up(s) sent" if send_followup else "")
                + (f", {skipped_total} DM(s) skipped" if skipped_total else "")
                + (f", {errors_total} error(s)" if errors_total else "")
                + "."
            )
            status_text.content = summary
            toast_type = "SUCCESS" if errors_total == 0 else "INFO"
            safe_toast(toast_type, "DM Clean Complete", summary)

    def on_start():
        asyncio.ensure_future(run_clean())

    def on_stop():
        if _state["running"]:
            _state["running"] = False
            stop_btn.disabled = True
            status_text.content = "Stop requested — finishing current DM..."

    start_btn.onClick = on_start
    stop_btn.onClick = on_stop

    tab.render()


dm_cleaner()
