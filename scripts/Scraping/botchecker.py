import json
import asyncio
import subprocess
from pathlib import Path
from datetime import datetime

@nightyScript(
    name="Bot Checker",
    author="factz",
    description="Pick a server to scan and list all bots with roles, permissions, avatars, and status.",
    usage="<p>bots [server_id] | <p>botchecker [server_id] | <p>botinfo <bot_id>"
)
def bot_checker_script():
    """
    BOT CHECKER
    -----------
    Discover, inspect, and list all bots in any server.
    Features a server picker styled like VC Manager, deep bot detection,
    and a searchable UI table.

    COMMANDS:
    <p>bots [server_id]       - Scan and list all bots in current or specified server
    <p>botchecker [server_id] - Alias for bots command
    <p>botinfo <bot_id>       - View details for a specific bot
    """

    # ==================== INITIALIZATION ====================
    SCRIPT_NAME = "BotChecker"

    ui_refs = {}
    current_guild = None
    cached_bots = []
    is_scanning = False

    # ==================== CLIPBOARD & UTILS ====================
    def copy_to_clipboard(text: str) -> bool:
        """Copies text to Windows clipboard via clip.exe or tkinter."""
        try:
            p = subprocess.Popen('clip', stdin=subprocess.PIPE, shell=True)
            p.communicate(input=text.encode('utf-16le'))
            return True
        except Exception:
            pass
        try:
            import tkinter as tk
            r = tk.Tk()
            r.withdraw()
            r.clipboard_clear()
            r.clipboard_append(text)
            r.update()
            r.destroy()
            return True
        except Exception:
            pass
        return False

    def delete_after():
        return getConfigData().get('deletetimer', 10)

    # ==================== BOT DETECTION ENGINE ====================
    async def scan_guild_bots(guild, deep_scan=True):
        """
        Deep scans a guild using multiple discovery methods:
        1. Member list scanning (cached members)
        2. Role tags inspection (bot-managed integration roles)
        3. Gateway member chunking (if available)
        4. Guild integrations (if permissions permit)
        5. Visible channel message authors
        """
        discovered_bot_ids = set()
        bot_members = {}

        if not guild:
            return []

        # 1. Scan current cached members
        try:
            for member in getattr(guild, 'members', []):
                if getattr(member, 'bot', False):
                    discovered_bot_ids.add(member.id)
                    bot_members[member.id] = member
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error checking guild.members: {e}", type_="ERROR")

        # 2. Inspect Role Tags (every bot with integration role has role.tags.bot_id)
        try:
            for role in getattr(guild, 'roles', []):
                tags = getattr(role, 'tags', None)
                if tags:
                    bot_id = getattr(tags, 'bot_id', None)
                    if bot_id:
                        discovered_bot_ids.add(bot_id)
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error checking role tags: {e}", type_="ERROR")

        # 3. Gateway Member Chunking (if deep scan enabled)
        if deep_scan and hasattr(guild, 'chunk') and callable(guild.chunk):
            try:
                await asyncio.wait_for(guild.chunk(cache=True), timeout=4.0)
                for member in getattr(guild, 'members', []):
                    if getattr(member, 'bot', False):
                        discovered_bot_ids.add(member.id)
                        bot_members[member.id] = member
            except Exception:
                pass

        # 4. Guild Integrations (if authorized)
        if deep_scan and hasattr(guild, 'integrations'):
            try:
                me = getattr(guild, 'me', None) or (guild.get_member(bot.user.id) if hasattr(guild, 'get_member') else None)
                if me and hasattr(me, 'guild_permissions') and getattr(me.guild_permissions, 'manage_guild', False):
                    integrations = await asyncio.wait_for(guild.integrations(), timeout=3.0)
                    for integ in integrations:
                        app = getattr(integ, 'application', None)
                        if app and getattr(app, 'bot', None):
                            b_user = app.bot
                            discovered_bot_ids.add(b_user.id)
                            if b_user.id not in bot_members and hasattr(guild, 'get_member'):
                                m = guild.get_member(b_user.id)
                                if m:
                                    bot_members[b_user.id] = m
                        elif getattr(integ, 'user', None) and getattr(integ.user, 'bot', False):
                            discovered_bot_ids.add(integ.user.id)
            except Exception:
                pass

        # 5. Visible text channels scan (sample recent message authors)
        if deep_scan and hasattr(guild, 'text_channels'):
            try:
                me = getattr(guild, 'me', None) or (guild.get_member(bot.user.id) if hasattr(guild, 'get_member') else None)
                channels_to_check = []
                for c in getattr(guild, 'text_channels', []):
                    if hasattr(c, 'permissions_for') and me:
                        try:
                            if c.permissions_for(me).read_message_history:
                                channels_to_check.append(c)
                        except Exception:
                            pass
                    if len(channels_to_check) >= 6:
                        break

                for ch in channels_to_check:
                    try:
                        async for msg in ch.history(limit=25):
                            if getattr(msg.author, 'bot', False):
                                discovered_bot_ids.add(msg.author.id)
                                if msg.author.id not in bot_members and hasattr(msg.author, 'guild_permissions'):
                                    bot_members[msg.author.id] = msg.author
                    except Exception:
                        continue
            except Exception:
                pass

        # Resolve bot information for each discovered ID
        results = []
        default_avatar = "https://cdn.discordapp.com/embed/avatars/0.png"

        for bot_id in discovered_bot_ids:
            try:
                member = bot_members.get(bot_id) or (guild.get_member(bot_id) if hasattr(guild, 'get_member') else None)
                bot_user = member

                if not bot_user:
                    bot_user = bot.get_user(bot_id)

                if not bot_user:
                    try:
                        bot_user = await bot.fetch_user(bot_id)
                    except Exception:
                        bot_user = None

                # Extract details
                if bot_user:
                    name = getattr(bot_user, 'display_name', None) or getattr(bot_user, 'name', f"Bot-{bot_id}")
                    username = getattr(bot_user, 'name', name)
                    discrim = getattr(bot_user, 'discriminator', '0000')
                    full_tag = f"{username}#{discrim}" if discrim and discrim != '0' else f"@{username}"
                    avatar_url = bot_user.avatar.url if (hasattr(bot_user, 'avatar') and bot_user.avatar) else default_avatar
                    created_at = bot_user.created_at.strftime('%Y-%m-%d') if hasattr(bot_user, 'created_at') and bot_user.created_at else "Unknown"
                else:
                    name = f"Unknown Bot ({bot_id})"
                    username = name
                    full_tag = name
                    avatar_url = default_avatar
                    created_at = "Unknown"

                # Member-specific details
                is_admin = False
                top_role = "None"
                roles_list = []
                permissions_list = []
                status_str = "Offline"
                status_color = "gray"
                joined_at = "Unknown"

                if member:
                    if hasattr(member, 'guild_permissions'):
                        perms = member.guild_permissions
                        is_admin = bool(getattr(perms, 'administrator', False))
                        if is_admin:
                            permissions_list.append("Administrator")
                        if getattr(perms, 'manage_guild', False):
                            permissions_list.append("Manage Server")
                        if getattr(perms, 'manage_channels', False):
                            permissions_list.append("Manage Channels")
                        if getattr(perms, 'manage_roles', False):
                            permissions_list.append("Manage Roles")
                        if getattr(perms, 'ban_members', False):
                            permissions_list.append("Ban Members")
                        if getattr(perms, 'kick_members', False):
                            permissions_list.append("Kick Members")
                        if getattr(perms, 'manage_messages', False):
                            permissions_list.append("Manage Messages")
                        if getattr(perms, 'mention_everyone', False):
                            permissions_list.append("Mention Everyone")

                    if hasattr(member, 'roles'):
                        user_roles = [r.name for r in member.roles if r.name != "@everyone"]
                        roles_list = user_roles
                        if hasattr(member, 'top_role') and member.top_role and member.top_role.name != "@everyone":
                            top_role = member.top_role.name
                        elif user_roles:
                            top_role = user_roles[-1]

                    if hasattr(member, 'status'):
                        st = str(member.status).lower()
                        if st == "online":
                            status_str = "Online"
                            status_color = "green"
                        elif st == "idle":
                            status_str = "Idle"
                            status_color = "orange"
                        elif st in ("dnd", "do_not_disturb"):
                            status_str = "DND"
                            status_color = "red"
                        else:
                            status_str = "Offline"
                            status_color = "gray"

                    if hasattr(member, 'joined_at') and member.joined_at:
                        joined_at = member.joined_at.strftime('%Y-%m-%d')

                results.append({
                    "id": str(bot_id),
                    "name": name,
                    "username": username,
                    "tag": full_tag,
                    "avatar": avatar_url,
                    "is_admin": is_admin,
                    "top_role": top_role,
                    "roles": roles_list,
                    "permissions": permissions_list,
                    "status": status_str,
                    "status_color": status_color,
                    "joined_at": joined_at,
                    "created_at": created_at
                })

            except Exception as e:
                print(f"[{SCRIPT_NAME}] Error parsing bot {bot_id}: {e}", type_="ERROR")

        # Sort: Admins first, then alphabetically by name
        results.sort(key=lambda x: (not x.get("is_admin", False), str(x.get("name", "")).lower()))
        return results

    # ==================== UI HELPERS ====================
    def update_server_overview(guild=None, bots_list=None):
        """Updates the Server Overview Card details."""
        try:
            if not guild:
                ui_refs['status_text'].content = "No Server Selected"
                ui_refs['status_text'].color = "#888888"
                ui_refs['server_name_text'].content = "Server: -"
                ui_refs['server_id_text'].content = "Guild ID: -"
                ui_refs['server_owner_text'].content = "Owner: -"
                ui_refs['total_members_text'].content = "Members: -"
                ui_refs['total_bots_text'].content = "Bots: -"
                ui_refs['admin_bots_text'].content = "Admin Bots: -"
                ui_refs['bot_ratio_text'].content = "Bot Ratio: -"
                return

            ui_refs['status_text'].content = "Server Loaded"
            ui_refs['status_text'].color = "#22c55e"
            ui_refs['server_name_text'].content = f"Server: {guild.name}"
            ui_refs['server_id_text'].content = f"Guild ID: {guild.id}"

            owner_obj = getattr(guild, 'owner', None)
            if owner_obj and hasattr(owner_obj, 'name'):
                owner_str = f"{owner_obj.name} ({getattr(guild, 'owner_id', 'Unknown')})"
            else:
                owner_str = str(getattr(guild, 'owner_id', 'Unknown'))
            ui_refs['server_owner_text'].content = f"Owner: {owner_str}"

            m_count = getattr(guild, 'member_count', None) or (len(guild.members) if hasattr(guild, 'members') else 0)
            ui_refs['total_members_text'].content = f"Members: {m_count:,}"

            if bots_list is not None:
                bot_count = len(bots_list)
                admin_count = len([b for b in bots_list if b.get("is_admin")])
                ratio = (bot_count / m_count * 100) if m_count > 0 else 0

                ui_refs['total_bots_text'].content = f"Bots: {bot_count}"
                ui_refs['admin_bots_text'].content = f"Admin Bots: {admin_count}"
                ui_refs['bot_ratio_text'].content = f"Bot Ratio: {ratio:.1f}%"
                ui_refs['last_scan_text'].content = f"Last Scanned: {datetime.now().strftime('%H:%M:%S')}"
            else:
                ui_refs['total_bots_text'].content = "Bots: (Not scanned yet)"
                ui_refs['admin_bots_text'].content = "Admin Bots: -"
                ui_refs['bot_ratio_text'].content = "Bot Ratio: -"

        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error updating server overview: {e}", type_="ERROR")

    def update_bots_table(bots_list=None):
        """Populates UI.Table rows from the bots list."""
        try:
            if bots_list is None:
                bots_list = cached_bots

            filter_mode = "all"
            filter_elem = ui_refs.get('filter_select')
            if filter_elem and hasattr(filter_elem, 'selected_items') and filter_elem.selected_items:
                filter_mode = filter_elem.selected_items[0]

            filtered = bots_list
            if filter_mode == "admin":
                filtered = [b for b in bots_list if b.get("is_admin")]
            elif filter_mode == "online":
                filtered = [b for b in bots_list if b.get("status") in ("Online", "Idle", "DND")]

            rows = []
            default_avatar = "https://cdn.discordapp.com/embed/avatars/0.png"

            for b in filtered:
                admin_tag = "Administrator" if b.get("is_admin") else "Standard"
                admin_color = "red" if b.get("is_admin") else "gray"

                rows.append({
                    "id": str(b.get("id")),
                    "cells": [
                        {
                            "text": b.get("name", "Unknown"),
                            "subtext": f"Created: {b.get('created_at', 'Unknown')}",
                            "imageUrl": b.get("avatar") or default_avatar
                        },
                        {"text": str(b.get("id"))},
                        {"text": b.get("status", "Offline"), "color": b.get("status_color", "gray")},
                        {"text": admin_tag, "color": admin_color},
                        {"text": b.get("top_role", "None")},
                        {}  # Actions column (Copy ID / Details)
                    ]
                })

            if not rows:
                if not current_guild:
                    rows = [{
                        "id": "none",
                        "cells": [
                            {"text": "Select a server and click Scan Bots", "imageUrl": default_avatar},
                            {"text": "-"},
                            {"text": "None", "color": "gray"},
                            {"text": "None", "color": "gray"},
                            {"text": "-"},
                            {}
                        ]
                    }]
                else:
                    rows = [{
                        "id": "none",
                        "cells": [
                            {"text": "No bots matched the filter", "imageUrl": default_avatar},
                            {"text": "-"},
                            {"text": "None", "color": "gray"},
                            {"text": "None", "color": "gray"},
                            {"text": "-"},
                            {}
                        ]
                    }]

            ui_refs['bots_table'].rows = rows

        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error updating bots table: {e}", type_="ERROR")

    def display_bot_inspector(bot_data):
        """Displays details of the selected bot in the Inspector card."""
        try:
            if not bot_data:
                ui_refs['detail_name'].content = "Select a bot from the table to view details."
                ui_refs['detail_id'].content = "User ID: -"
                ui_refs['detail_status'].content = "Status: - | Top Role: -"
                ui_refs['detail_dates'].content = "Created: -"
                ui_refs['detail_joined'].content = "Joined Server: -"
                ui_refs['detail_invite'].content = "OAuth2 Link: -"
                ui_refs['detail_roles'].content = "Roles: None"
                ui_refs['detail_perms'].content = "Permissions: None"
                return

            admin_badge = " [ADMIN]" if bot_data.get('is_admin') else ""
            ui_refs['detail_name'].content = f"{bot_data.get('name')} ({bot_data.get('tag')}){admin_badge}"
            ui_refs['detail_id'].content = f"User ID: {bot_data.get('id')}"
            ui_refs['detail_status'].content = f"Status: {bot_data.get('status')} | Top Role: {bot_data.get('top_role')}"
            ui_refs['detail_dates'].content = f"Account Created: {bot_data.get('created_at')}"
            ui_refs['detail_joined'].content = f"Server Joined: {bot_data.get('joined_at')}"
            ui_refs['detail_invite'].content = f"https://discord.com/oauth2/authorize?client_id={bot_data.get('id')}&scope=bot"

            roles = bot_data.get('roles', [])
            roles_str = ", ".join(roles) if roles else "No custom roles"
            ui_refs['detail_roles'].content = f"Roles ({len(roles)}): {roles_str}"

            perms = bot_data.get('permissions', [])
            perms_str = " | ".join(perms) if perms else "Basic member permissions"
            ui_refs['detail_perms'].content = f"Permissions: {perms_str}"

        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error displaying bot inspector: {e}", type_="ERROR")

    # ==================== SERVER LIST MANAGEMENT ====================
    async def refresh_server_list():
        try:
            servers_list = []
            for guild in getattr(bot, 'guilds', []):
                try:
                    icon_url = guild.icon.url if (hasattr(guild, 'icon') and guild.icon) else "https://cdn.discordapp.com/embed/avatars/0.png"
                    servers_list.append({
                        "id": str(guild.id),
                        "title": guild.name,
                        "iconUrl": icon_url
                    })
                except Exception as e:
                    print(f"[{SCRIPT_NAME}] Error processing guild: {e}", type_="ERROR")

            ui_refs['server_select'].items = servers_list if servers_list else [{"id": "none", "title": "No servers available"}]
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error refreshing server list: {e}", type_="ERROR")
            ui_refs['server_select'].items = [{"id": "error", "title": "Error loading servers"}]

    # ==================== UI TAB DEFINITION ====================
    tab = Tab(name="Bot Checker", icon="search", gap=4, title="Server Bot Checker")

    main_container = tab.create_container(type="rows", gap=4)

    # ════════════════════════════════════════════════════════
    # TOP SECTION - 2 Columns (Server Selection & Overview)
    # ════════════════════════════════════════════════════════
    top_container = main_container.create_container(type="columns", gap=4)

    # Card 1: Server Selection & Controls (Left)
    server_card = top_container.create_card(type="rows", gap=3, width="full")
    server_card.create_ui_element(UI.Text, content="Server Selection", size="lg", weight="bold")
    server_card.create_ui_element(
        UI.Text,
        content="Choose a server to discover and inspect all installed bots.",
        size="sm",
        color="#888888"
    )

    use_server_id_toggle = server_card.create_ui_element(
        UI.Toggle, label="Use Server ID", checked=False
    )
    ui_refs['use_server_id_toggle'] = use_server_id_toggle

    server_select = server_card.create_ui_element(
        UI.Select,
        label="Server",
        items=[{"id": "loading", "title": "Loading…"}],
        mode="single",
        full_width=True
    )
    ui_refs['server_select'] = server_select

    server_id_input = server_card.create_ui_element(
        UI.Input,
        label="Server ID",
        placeholder="Enter server ID…",
        full_width=True,
        show_clear_button=True,
        visible=False
    )
    ui_refs['server_id_input'] = server_id_input

    deep_scan_toggle = server_card.create_ui_element(
        UI.Toggle,
        label="Deep Scan (Roles & Integrations)",
        checked=True
    )
    ui_refs['deep_scan_toggle'] = deep_scan_toggle

    btn_row = server_card.create_group(type="columns", gap=2)
    scan_button = btn_row.create_ui_element(
        UI.Button, label="Scan Bots", variant="cta", color="primary", full_width=True
    )
    refresh_list_button = btn_row.create_ui_element(
        UI.Button, label="↻", variant="ghost", color="default"
    )

    copy_all_btn = server_card.create_ui_element(
        UI.Button, label="Copy All IDs", variant="bordered", color="default", full_width=True
    )

    # Card 2: Server Overview Metrics (Right)
    overview_card = top_container.create_card(type="rows", gap=3, width="full")
    overview_card.create_ui_element(UI.Text, content="Server Overview", size="lg", weight="bold")

    status_text = overview_card.create_ui_element(
        UI.Text, content="No Server Selected", size="base", color="#888888"
    )
    ui_refs['status_text'] = status_text

    stats_grid = overview_card.create_group(type="columns", gap=4)
    stat_col_left = stats_grid.create_group(type="rows", gap=2)
    server_name_text = stat_col_left.create_ui_element(
        UI.Text, content="Server: -", size="sm", color="#aaaaaa"
    )
    ui_refs['server_name_text'] = server_name_text

    server_id_text = stat_col_left.create_ui_element(
        UI.Text, content="Guild ID: -", size="sm", color="#888888"
    )
    ui_refs['server_id_text'] = server_id_text

    server_owner_text = stat_col_left.create_ui_element(
        UI.Text, content="Owner: -", size="sm", color="#888888"
    )
    ui_refs['server_owner_text'] = server_owner_text

    stat_col_right = stats_grid.create_group(type="rows", gap=2)
    total_members_text = stat_col_right.create_ui_element(
        UI.Text, content="Members: -", size="sm", color="#888888"
    )
    ui_refs['total_members_text'] = total_members_text

    total_bots_text = stat_col_right.create_ui_element(
        UI.Text, content="Bots: -", size="sm", color="#888888"
    )
    ui_refs['total_bots_text'] = total_bots_text

    admin_bots_text = stat_col_right.create_ui_element(
        UI.Text, content="Admin Bots: -", size="sm", color="#888888"
    )
    ui_refs['admin_bots_text'] = admin_bots_text

    bot_ratio_text = stat_col_right.create_ui_element(
        UI.Text, content="Bot Ratio: -", size="sm", color="#888888"
    )
    ui_refs['bot_ratio_text'] = bot_ratio_text

    last_scan_text = overview_card.create_ui_element(
        UI.Text, content="Last Scanned: Never", size="tiny", color="#666666"
    )
    ui_refs['last_scan_text'] = last_scan_text

    # ════════════════════════════════════════════════════════
    # MIDDLE SECTION - Full Width Detected Bots Table (Expanded)
    # ════════════════════════════════════════════════════════
    table_card = main_container.create_card(type="rows", gap=3, width="full", disallow_shrink=True)

    table_header_group = table_card.create_group(type="columns", gap=4, vertical_align="center")
    table_header_group.create_ui_element(UI.Text, content="Detected Bots", size="lg", weight="bold")

    filter_select = table_header_group.create_ui_element(
        UI.Select,
        label="Filter",
        items=[
            {"id": "all", "title": "All Bots"},
            {"id": "admin", "title": "Admin Bots Only"},
            {"id": "online", "title": "Online Only"}
        ],
        selected_items=["all"],
        mode="single",
        full_width=False
    )
    ui_refs['filter_select'] = filter_select

    def handle_copy_single_id(row_id):
        if not row_id or row_id == "none":
            return
        row_id_str = str(row_id).strip()
        if copy_to_clipboard(row_id_str):
            tab.toast(type="SUCCESS", title="Copied", description=f"Bot ID {row_id_str} copied to clipboard.")
        else:
            tab.toast(type="INFO", title="Bot ID", description=f"ID: {row_id_str}")

    def handle_view_single_details(row_id):
        if not row_id or row_id == "none":
            return
        row_id_str = str(row_id).strip()
        target_bot = None
        for b in cached_bots:
            if b.get("id") == row_id_str:
                target_bot = b
                break

        if target_bot:
            display_bot_inspector(target_bot)
            tab.toast(type="INFO", title="Bot Selected", description=f"Selected {target_bot.get('name')}")
        else:
            tab.toast(type="ERROR", title="Not Found", description="Bot data not available")

    bots_table = table_card.create_ui_element(
        UI.Table,
        search=True,
        items_per_page=15,
        selectable=False,
        columns=[
            {"type": "text", "label": "Bot Name"},
            {"type": "text", "label": "Bot ID"},
            {"type": "tag",  "label": "Status"},
            {"type": "tag",  "label": "Permission"},
            {"type": "text", "label": "Top Role"},
            {
                "type": "button",
                "label": "Actions",
                "buttons": [
                    {"label": "Copy ID", "color": "default", "onClick": handle_copy_single_id},
                    {"label": "Details", "color": "default", "onClick": handle_view_single_details}
                ]
            }
        ],
        rows=[]
    )
    ui_refs['bots_table'] = bots_table

    # ════════════════════════════════════════════════════════
    # BOTTOM SECTION - Full Width Bot Inspector (Expanded)
    # ════════════════════════════════════════════════════════
    inspector_card = main_container.create_card(type="rows", gap=4, width="full", disallow_shrink=True)
    inspector_card.create_ui_element(UI.Text, content="Bot Inspector", size="xl", weight="bold")

    detail_name = inspector_card.create_ui_element(
        UI.Text, content="Select a bot from the table to view details.", size="base", weight="medium", color="#ffffff"
    )
    ui_refs['detail_name'] = detail_name

    # Top Deck: 3 Columns (Identity, Timeline, OAuth)
    top_deck = inspector_card.create_group(type="columns", gap=4)

    deck_identity = top_deck.create_group(type="rows", gap=2)
    deck_identity.create_ui_element(UI.Text, content="IDENTITY & STATUS", size="tiny", weight="bold", color="#71717a")
    detail_id = deck_identity.create_ui_element(
        UI.Text, content="User ID: -", size="base", weight="medium", color="#d4d4d8"
    )
    ui_refs['detail_id'] = detail_id
    detail_status = deck_identity.create_ui_element(
        UI.Text, content="Status: - | Top Role: -", size="base", weight="medium", color="#d4d4d8"
    )
    ui_refs['detail_status'] = detail_status

    deck_timeline = top_deck.create_group(type="rows", gap=2)
    deck_timeline.create_ui_element(UI.Text, content="TIMESTAMPS", size="tiny", weight="bold", color="#71717a")
    detail_dates = deck_timeline.create_ui_element(
        UI.Text, content="Created: -", size="base", weight="medium", color="#d4d4d8"
    )
    ui_refs['detail_dates'] = detail_dates
    detail_joined = deck_timeline.create_ui_element(
        UI.Text, content="Joined Server: -", size="base", weight="medium", color="#d4d4d8"
    )
    ui_refs['detail_joined'] = detail_joined

    deck_invite = top_deck.create_group(type="rows", gap=2)
    deck_invite.create_ui_element(UI.Text, content="OAUTH2 INVITE URL", size="tiny", weight="bold", color="#71717a")
    detail_invite = deck_invite.create_ui_element(
        UI.Text, content="OAuth2 Link: -", size="sm", color="#60a5fa"
    )
    ui_refs['detail_invite'] = detail_invite

    # Bottom Deck: 2 Columns (Privileges & Roles)
    bottom_deck = inspector_card.create_group(type="columns", gap=4)

    deck_perms = bottom_deck.create_group(type="rows", gap=2)
    deck_perms.create_ui_element(UI.Text, content="PERMISSIONS", size="tiny", weight="bold", color="#71717a")
    detail_perms = deck_perms.create_ui_element(
        UI.Text, content="Permissions: None", size="base", color="#e4e4e7"
    )
    ui_refs['detail_perms'] = detail_perms

    deck_roles = bottom_deck.create_group(type="rows", gap=2)
    deck_roles.create_ui_element(UI.Text, content="ROLES", size="tiny", weight="bold", color="#71717a")
    detail_roles = deck_roles.create_ui_element(
        UI.Text, content="Roles: None", size="base", color="#e4e4e7"
    )
    ui_refs['detail_roles'] = detail_roles

    # ==================== UI EVENT HANDLERS ====================
    def handle_server_mode_toggle(checked):
        try:
            if checked:
                ui_refs['server_select'].visible = False
                ui_refs['server_id_input'].visible = True
            else:
                ui_refs['server_select'].visible = True
                ui_refs['server_id_input'].visible = False
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error handling server mode toggle: {e}", type_="ERROR")

    def handle_server_select(selected_items):
        nonlocal current_guild, cached_bots
        try:
            if not selected_items or selected_items[0] in ("loading", "none", "error"):
                current_guild = None
                cached_bots = []
                update_server_overview(None)
                update_bots_table([])
                display_bot_inspector(None)
                return

            guild_id = int(selected_items[0])
            guild = bot.get_guild(guild_id)

            current_guild = guild
            cached_bots = []
            update_server_overview(guild, None)
            update_bots_table([])
            display_bot_inspector(None)

            if guild:
                tab.toast(type="INFO", title="Server Selected", description=f"Selected {guild.name}. Click Scan Bots to inspect.")
            else:
                tab.toast(type="ERROR", title="Error", description="Could not load guild information")

        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error handling server selection: {e}", type_="ERROR")

    async def handle_scan():
        nonlocal current_guild, cached_bots, is_scanning
        if is_scanning:
            tab.toast(type="INFO", title="Scanning", description="A scan is already in progress...")
            return

        is_scanning = True
        scan_button.loading = True
        ui_refs['status_text'].content = "Scanning for bots..."
        ui_refs['status_text'].color = "#eab308"

        try:
            use_id_mode = ui_refs['use_server_id_toggle'].checked
            target_guild = None

            if use_id_mode:
                raw_id = ui_refs['server_id_input'].value
                if not raw_id or not str(raw_id).strip():
                    tab.toast(type="ERROR", title="Error", description="Please enter a Server ID")
                    return
                try:
                    g_id = int(str(raw_id).strip())
                    target_guild = bot.get_guild(g_id)
                    if not target_guild:
                        target_guild = await bot.fetch_guild(g_id)
                except Exception as e:
                    tab.toast(type="ERROR", title="Error", description=f"Invalid server ID or server not found: {e}")
                    return
            else:
                sel = ui_refs['server_select'].selected_items
                if not sel or sel[0] in ("loading", "none", "error"):
                    tab.toast(type="ERROR", title="Error", description="Please select a server first")
                    return
                target_guild = bot.get_guild(int(sel[0]))

            if not target_guild:
                tab.toast(type="ERROR", title="Error", description="Server not accessible")
                return

            current_guild = target_guild
            deep_scan = ui_refs['deep_scan_toggle'].checked

            tab.toast(type="INFO", title="Scanning", description=f"Analyzing bots in {target_guild.name}...")
            bots = await scan_guild_bots(target_guild, deep_scan=deep_scan)
            cached_bots = bots

            update_server_overview(target_guild, bots)
            update_bots_table(bots)

            if bots:
                display_bot_inspector(bots[0])
                admin_count = len([b for b in bots if b.get('is_admin')])
                tab.toast(
                    type="SUCCESS",
                    title="Scan Complete",
                    description=f"Found {len(bots)} bot{'s' if len(bots) != 1 else ''} ({admin_count} Admin)"
                )
            else:
                display_bot_inspector(None)
                tab.toast(type="INFO", title="Scan Complete", description="No bots detected in this server.")

        except Exception as e:
            tab.toast(type="ERROR", title="Error", description=f"Scan failed: {e}")
            print(f"[{SCRIPT_NAME}] Scan error: {e}", type_="ERROR")
        finally:
            is_scanning = False
            scan_button.loading = False
            if current_guild:
                ui_refs['status_text'].content = "Server Loaded"
                ui_refs['status_text'].color = "#22c55e"

    async def handle_refresh_servers():
        refresh_list_button.loading = True
        try:
            await refresh_server_list()
            tab.toast(type="SUCCESS", title="Refreshed", description="Server list refreshed.")
        except Exception as e:
            tab.toast(type="ERROR", title="Error", description=f"Failed to refresh servers: {e}")
        finally:
            refresh_list_button.loading = False

    def handle_copy_all_ids():
        if not cached_bots:
            tab.toast(type="ERROR", title="No Bots", description="Please scan a server first.")
            return

        ids_text = "\n".join([str(b.get("id")) for b in cached_bots])
        if copy_to_clipboard(ids_text):
            tab.toast(
                type="SUCCESS",
                title="Copied",
                description=f"Copied {len(cached_bots)} bot ID{'s' if len(cached_bots) != 1 else ''} to clipboard."
            )
        else:
            tab.toast(type="ERROR", title="Error", description="Failed to copy to clipboard")

    def handle_filter_change(selected_items):
        update_bots_table()

    # Wire up UI event callbacks
    use_server_id_toggle.onChange = handle_server_mode_toggle
    server_select.onChange        = handle_server_select
    scan_button.onClick           = handle_scan
    refresh_list_button.onClick   = handle_refresh_servers
    copy_all_btn.onClick          = handle_copy_all_ids
    filter_select.onChange        = handle_filter_change

    # ==================== CHAT COMMANDS ====================
    @bot.command(
        name="bots",
        aliases=["botchecker", "serverbots", "checkbots"],
        usage="[server_id]",
        description="Scan and display all bots in current or specified server"
    )
    async def cmd_bots(ctx, *, args: str = ""):
        await ctx.message.delete()
        target_guild = None

        if args and args.strip():
            try:
                g_id = int(args.strip().split()[0])
                target_guild = bot.get_guild(g_id) or await bot.fetch_guild(g_id)
            except Exception:
                await ctx.send("> [!] Invalid server ID provided.", delete_after=delete_after())
                return
        else:
            target_guild = ctx.guild

        if not target_guild:
            await ctx.send("> [!] Not in a server. Please provide a server ID: `<p>bots <server_id>`", delete_after=delete_after())
            return

        status_msg = await ctx.send(f"> Scanning bots in **{target_guild.name}**...")
        try:
            bots = await scan_guild_bots(target_guild, deep_scan=True)
            if not bots:
                await status_msg.edit(content=f"> No bots found in **{target_guild.name}**.", delete_after=delete_after())
                return

            admin_count = len([b for b in bots if b.get('is_admin')])
            m_count = getattr(target_guild, 'member_count', len(target_guild.members) if hasattr(target_guild, 'members') else 0)

            lines = [
                f"> **Bot Checker — {target_guild.name}**",
                f"> **Total Bots:** `{len(bots)}` | **Admin Bots:** `{admin_count}` | **Members:** `{m_count:,}`",
                "> ─────────────────────────"
            ]

            for idx, b in enumerate(bots[:15], 1):
                badge = "`[ADMIN]`" if b.get('is_admin') else "`[BOT]`"
                lines.append(f"> **{idx}.** {badge} **{b.get('name')}** (`{b.get('id')}`) — Status: `{b.get('status')}` | Top Role: `{b.get('top_role')}`")

            if len(bots) > 15:
                lines.append(f"> *...and {len(bots) - 15} more bots. View full list in UI.*")

            await status_msg.edit(content="\n".join(lines), delete_after=delete_after() * 2)

        except Exception as e:
            await status_msg.edit(content=f"> Error scanning server: {e}", delete_after=delete_after())

    @bot.command(
        name="botinfo",
        usage="<bot_id>",
        description="Inspect details for a specific bot"
    )
    async def cmd_botinfo(ctx, *, args: str = ""):
        await ctx.message.delete()
        if not args or not args.strip():
            await ctx.send("> Usage: `<p>botinfo <bot_id>`", delete_after=delete_after())
            return

        bot_id_str = args.strip().split()[0]
        try:
            b_id = int(bot_id_str)
        except ValueError:
            await ctx.send("> [!] Invalid bot ID.", delete_after=delete_after())
            return

        status_msg = await ctx.send(f"> Fetching information for bot `{b_id}`...")
        try:
            user = bot.get_user(b_id) or await bot.fetch_user(b_id)
            if not user:
                await status_msg.edit(content="> Bot user not found.", delete_after=delete_after())
                return

            is_bot = getattr(user, 'bot', False)
            name = getattr(user, 'name', 'Unknown')
            discrim = getattr(user, 'discriminator', '0000')
            tag = f"{name}#{discrim}" if discrim and discrim != '0' else f"@{name}"
            created_at = user.created_at.strftime('%Y-%m-%d %H:%M:%S UTC') if hasattr(user, 'created_at') else "Unknown"

            # Check if member in current guild
            member_info = []
            if ctx.guild:
                member = ctx.guild.get_member(b_id)
                if member:
                    is_admin = getattr(member.guild_permissions, 'administrator', False)
                    top_role = member.top_role.name if hasattr(member, 'top_role') else "None"
                    joined_at = member.joined_at.strftime('%Y-%m-%d') if member.joined_at else "Unknown"
                    member_info.append(f"> **Status:** `{member.status}`")
                    member_info.append(f"> **Top Role:** `{top_role}` | **Administrator:** `{'Yes' if is_admin else 'No'}`")
                    member_info.append(f"> **Joined Server:** `{joined_at}`")

            out_lines = [
                f"> **Bot Information — {name}**",
                f"> **Tag / User:** `{tag}`",
                f"> **ID:** `{b_id}`",
                f"> **Bot Account:** `{'Yes' if is_bot else 'No'}`",
                f"> **Created At:** `{created_at}`",
                f"> **OAuth2 Link:** `https://discord.com/oauth2/authorize?client_id={b_id}&scope=bot`"
            ]
            if member_info:
                out_lines.extend(member_info)

            await status_msg.edit(content="\n".join(out_lines), delete_after=delete_after() * 2)

        except Exception as e:
            await status_msg.edit(content=f"> Error fetching bot info: {e}", delete_after=delete_after())

    # ==================== BOOT & INITIALIZATION ====================
    @bot.listen("on_ready")
    async def on_bot_ready():
        try:
            await asyncio.sleep(2)
            await refresh_server_list()
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error in on_ready: {e}", type_="ERROR")

    # Initial server list population
    servers_list = []
    for guild in getattr(bot, 'guilds', []):
        try:
            icon_url = guild.icon.url if (hasattr(guild, 'icon') and guild.icon) else "https://cdn.discordapp.com/embed/avatars/0.png"
            servers_list.append({"id": str(guild.id), "title": guild.name, "iconUrl": icon_url})
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Error initializing guild: {e}", type_="ERROR")

    server_select.items = servers_list if servers_list else [{"id": "none", "title": "No servers available"}]
    update_server_overview(None)
    update_bots_table([])

    tab.render()

bot_checker_script()
