@nightyScript(
    name="Server Activity Viewer", 
    author="nighty.one",
    description="UI Script | Be able to see and catch any live events on any of your servers, such as user joins, deleted messages, or even audit log entries, this is meant for moderation purposes", 
    usage="UI Script"
)
def serverActivityViewer():
    def updateServerActivitySettings(key, value):
        file_path = f'{getScriptsPath()}/serverActivity.json'
        try:
            with open(file_path, 'r', encoding="utf-8", errors="ignore") as file:
                settings = json.load(file)
        except FileNotFoundError:
            settings = {}
        settings[key] = value
        with open(file_path, 'w', encoding="utf-8", errors="ignore") as file:
            json.dump(settings, file, indent=2)
            

    def getServerActivitySettings(key=None):
        try:
            with open(f'{getScriptsPath()}/serverActivity.json', 'r') as file:
                settings = json.load(file)
        except FileNotFoundError:
            settings = {}
        if key:
            return settings.get(key)
        else:
            return settings
        
    def getTimeDetails():
        now = datetime.now()
        return {
            "text": now.strftime("%d %B %Y"),
            "subtext": now.strftime("at %H:%M:%S")
        }
    
    bot.selected_rows = []

    # server activity tab
    def updateTableSelection(selected):
        bot.selected_rows = selected
        if bot.selected_rows:
            sa_delete_selected.disabled = False
        else:
            sa_delete_selected.disabled = True
    def deleteSelectedClick():
        sa_table_logs.delete_rows(bot.selected_rows)
        sa_delete_selected.disabled = True

    def updateSelectedServers(selected: list):
        updateServerActivitySettings("selected_servers", selected)

    def updateSelectedEvents(selected: list):
        updateServerActivitySettings("selected_events", selected)

    def getRow(row_id):
        return next((entry for entry in sa_table_logs.rows if entry["id"] == row_id), None)

    def jumpTo(row_id):
        row = getRow(row_id)
        extras = row['cells'][-1]
        if "jump_to" in extras:
            os.startfile(extras['jump_to'])

    def disableServer(row_id):
        row = getRow(row_id)
        extras = row['cells'][-1]
        if "server_id" in extras:
            selection = sa_select.selected_items
            selection.remove(extras['server_id'])
            sa_select.selected_items = selection
            updateSelectedServers(selection)

    def disableEvent(row_id):
        row = getRow(row_id)
        extras = row['cells'][-1]
        if "event" in extras:
            selection = sa_select_events.selected_items
            selection.remove(extras['event'])
            sa_select_events.selected_items = selection
            updateSelectedEvents(selection)


    server_activity_tab = Tab(name='Server Activity', title="Server Activity Viewer", icon="chart")
    sa_container = server_activity_tab.create_container(type="rows")
    sa_card = sa_container.create_card(height="full", width="full", gap=3)

    sa_top_section = sa_card.create_group(type="columns", gap=3, full_width=True)

    servers_select_list = [{"id": "select_server", "title": "Select server(s)"}]
    for server in bot.guilds:
        server_row = {"id": str(server.id), "title": server.name, "iconUrl": "https://cdn.discordapp.com/embed/avatars/0.png"}
        if server.icon:
            server_row = {"id": str(server.id), "title": server.name, "iconUrl": server.icon.url}
        servers_select_list.append(server_row)
    
    events_select_list = [
        {
            "id": "select_event",
            "title": "Select event(s)"
        },
        {
            "id": "joined_server",
            "title": "Server join",
            "color": "green"
        },
        {
            "id": "left_server",
            "title": "Server leave",
            "color": "yellow"
        },
        {
            "id": "timeout",
            "title": "Member timeout",
            "color": "orange"
        },
        {
            "id": "banned",
            "title": "Member ban",
            "color": "red"
        },
        {
            "id": "unbanned",
            "title": "Member unban",
            "color": "blue"
        },
        {
            "id": "admin",
            "title": "Admin privilege",
            "color": "teal"
        },
        {
            "id": "message_create",
            "title": "Message sent",
            "color": "blue"
        },
        {
            "id": "message_edit",
            "title": "Message edit",
            "color": "yellow"
        },
        {
            "id": "message_delete",
            "title": "Message delete",
            "color": "orange"
        },
        {
            "id": "nickname_change",
            "title": "Changed nickname",
            "color": "yellow"
        },
        {
            "id": "role_create",
            "title": "Created role",
            "color": "blue"
        },
        {
            "id": "role_delete",
            "title": "Deleted role",
            "color": "red"
        },
        {
            "id": "channel_create",
            "title": "Created channel",
            "color": "blue"
        },
        {
            "id": "channel_delete",
            "title": "Deleted channel",
            "color": "red"
        },
        {
            "id": "server_update",
            "title": "Server update",
            "color": "purple"
        },
        {
            "id": "audit_log",
            "title": "Audit log",
            "color": "teal"
        },
    ]
    sa_select = sa_top_section.create_ui_element(UI.Select, label="Select server(s)", full_width=True, disabled_items=['select_server'], selected_items=getServerActivitySettings("selected_servers"), mode="multiple", items=servers_select_list, onChange=updateSelectedServers)
    sa_select_events = sa_top_section.create_ui_element(UI.Select, label="Select event(s)", full_width=True, disabled_items=['select_event'], selected_items=getServerActivitySettings("selected_events"), mode="multiple", items=events_select_list, onChange=updateSelectedEvents)
    sa_delete_selected = sa_top_section.create_ui_element(UI.Button, variant="ghost", label='Delete selected logs', disabled=True, full_width=False, color="danger", onClick=deleteSelectedClick)
    sa_table_logs = sa_card.create_ui_element(UI.Table, selectable=True, search=True, items_per_page=4, columns=[
            { "type": "tag", "label": "Event" },
            { "type": "text", "label": "Server" },
            { "type": "text", "label": "User" },
            { "type": "text", "label": "Details" },
            { "type": "text", "label": "Time" },
            { "type": "button", "label": "Actions", "buttons": [
                { "label": "Jump", "color": "default", "onClick": jumpTo },
                { "label": "Disable for this server", "color": "danger", "onClick": disableServer },
                { "label": "Disable for this event", "color": "danger", "onClick": disableEvent },
            ] },
        ],
        rows=[]
    )
    sa_table_logs.onSelectionChange = updateTableSelection

    
        
    
    getChannelDetails = lambda channel: f"#{channel.name}" if isinstance(channel, discord.TextChannel) else str(channel)
    

    def insertRow(event, server, server_icon, channel, user_avatar, display_name, user_name, details, subdetails, extras={}):
        event_data = next((event_type for event_type in events_select_list if event_type["id"] == event), False)
        if event_data:
            extras["event"] = event
            sa_table_logs.insert_rows([{
                "id": str(uuid.uuid4()),
                "cells": [
                    {
                        "text": event_data["title"],
                        "color": event_data["color"]
                    },
                    {
                        "text": server,
                        "subtext": channel,
                        "imageUrl": server_icon
                    },
                    {
                        "text": display_name,
                        "subtext": user_name,
                        "imageUrl": user_avatar
                    },
                    {
                        "text": details,
                        "subtext": subdetails
                    },
                    getTimeDetails(),
                    extras
                ]
            }])

    # listeners
    @bot.listen("on_member_join")
    async def memberJoinActivity(member):
        if member.id == bot.user.id:
            return
        if str(member.guild.id) in sa_select.selected_items and "joined_server" in sa_select_events.selected_items:
            icon_url = None
            member_av = None
            if member.guild.icon:
                icon_url = member.guild.icon.url
            if member.display_avatar:
                member_av = member.display_avatar.url
            insertRow("joined_server", member.guild.name, icon_url, None, member_av, member.display_name, member.name, "Joined server", None, {"jump_to": f"discord://discord.com/users/{member.id}?guild_id={member.guild.id}", "server_id": str(member.guild.id)})

    # nickname, roles, (pending), timeout
    @bot.listen("on_member_update")
    async def memberUpdateActivity(before, after):
        if str(after.guild.id) in sa_select.selected_items:
            if "nickname_change" in sa_select_events.selected_items and before.nick != after.nick:
                icon_url = None
                member_av = None
                if after.guild.icon:
                    icon_url = after.guild.icon.url
                if after.display_avatar:
                    member_av = after.display_avatar.url
                insertRow("nickname_change", after.guild.name, icon_url, None, member_av, after.display_name, after.name, f"New: {after.nick}", f"Old: {before.nick}", {"jump_to": f"discord://discord.com/users/{after.id}?guild_id={after.guild.id}", "server_id": str(after.guild.id)})
            if "timeout" in sa_select_events.selected_items and not before.timed_out_until and after.timed_out_until:
                icon_url = None
                member_av = None
                if after.guild.icon:
                    icon_url = after.guild.icon.url
                if after.display_avatar:
                    member_av = after.display_avatar.url
                timeout_until = after.timed_out_until.strftime("%d %B %Y at %H:%M:%S")
                insertRow("timeout", after.guild.name, icon_url, None, member_av, after.display_name, after.name, "Timed out", f"Expires at {timeout_until}", {"jump_to": f"discord://discord.com/users/{after.id}?guild_id={after.guild.id}", "server_id": str(after.guild.id)})
            if "admin" in sa_select_events.selected_items:
                admin = {}
                before_admin = any(role.permissions.administrator for role in before.roles)
                after_admin = any(role.permissions.administrator for role in after.roles)
                if not before_admin and after_admin:
                    admin["status"] = True
                elif before_admin and not after_admin:
                    admin["status"] = False
                if admin.get("status") is not None:
                    icon_url = None
                    member_av = None
                    if after.guild.icon:
                        icon_url = after.guild.icon.url
                    if after.display_avatar:
                        member_av = after.display_avatar.url
                    admin_status = "User is now Administrator" if admin["status"] else "User is no more Administrator"
                    insertRow("admin", after.guild.name, icon_url, None, member_av, after.display_name, after.name, admin_status, None, {"jump_to": f"discord://discord.com/users/{after.id}?guild_id={after.guild.id}", "server_id": str(after.guild.id)})
                    
    @bot.listen("on_member_remove")
    async def memberRemoveActivity(member):
        if member.id == bot.user.id:
            return
        if str(member.guild.id) in sa_select.selected_items and "left_server" in sa_select_events.selected_items:
            icon_url = None
            member_av = None
            if member.guild.icon:
                icon_url = member.guild.icon.url
            if member.display_avatar:
                member_av = member.display_avatar.url
            insertRow("left_server", member.guild.name, icon_url, None, member_av, member.display_name, member.name, "Left server", None, {"jump_to": f"discord://discord.com/users/{member.id}?guild_id={member.guild.id}", "server_id": str(member.guild.id)})

    @bot.listen("on_member_ban")
    async def memberBanActivity(guild, member):
        if str(guild.id) in sa_select.selected_items and "banned" in sa_select_events.selected_items:
            icon_url = None
            member_av = None
            if guild.icon:
                icon_url = guild.icon.url
            if member.display_avatar:
                member_av = member.display_avatar.url
            insertRow("banned", guild.name, icon_url, None, member_av, member.display_name, member.name, "Banned from server", None, {"jump_to": f"discord://discord.com/users/{member.id}?guild_id={guild.id}", "server_id": str(guild.id)})

    @bot.listen("on_member_unban")
    async def memberUnBanActivity(guild, user):
        if user.id == bot.user.id:
            return
        if str(guild.id) in sa_select.selected_items and "unbanned" in sa_select_events.selected_items:
            icon_url = None
            member_av = None
            if guild.icon:
                icon_url = guild.icon.url
            if user.display_avatar:
                member_av = user.display_avatar.url
            insertRow("unbanned", guild.name, icon_url, None, member_av, user.display_name, user.name, "Unbanned from server", None, {"jump_to": f"discord://discord.com/users/{user.id}?guild_id={guild.id}", "server_id": str(guild.id)})

    @bot.listen("on_message")
    async def messageActivity(message):
        if message.author.id == bot.user.id:
            return
        if message.guild:
            if str(message.guild.id) in sa_select.selected_items and "message_create" in sa_select_events.selected_items:
                icon_url = None
                member_av = None
                if message.guild.icon:
                    icon_url = message.guild.icon.url
                if message.author.display_avatar:
                    member_av = message.author.display_avatar.url
                content = message.clean_content or ""
                if not content and message.attachments:
                    content = "\n".join([attachment.url for attachment in message.attachments])

                insertRow("message_create", message.guild.name, icon_url, getChannelDetails(message.channel), member_av, message.author.display_name, message.author.name, content, None, {"jump_to": message.jump_url.replace("https://", "discord://"), "server_id": str(message.guild.id)})

    @bot.listen("on_message_edit")
    async def messageEditActivity(before, after):
        if after.author.id == bot.user.id or before.clean_content == after.clean_content:
            return
        if before.guild:
            if str(before.guild.id) in sa_select.selected_items and "message_edit" in sa_select_events.selected_items:
                icon_url = None
                member_av = None
                if before.guild.icon:
                    icon_url = before.guild.icon.url
                if before.author.display_avatar:
                    member_av = before.author.display_avatar.url
                before_content = before.clean_content or ""
                if not before and before.attachments:
                    before_content = "\n".join([attachment.url for attachment in before.attachments])
                after_content = after.clean_content or ""
                if not after and after.attachments:
                    after_content = "\n".join([attachment.url for attachment in after.attachments])
                insertRow("message_edit", after.guild.name, icon_url, getChannelDetails(after.channel), member_av, after.author.display_name, after.author.name, after_content, f"Old: {before_content}", {"jump_to": after.jump_url.replace("https://", "discord://"), "server_id": str(after.guild.id)})


    @bot.listen("on_message_delete")
    async def messageDeleteActivity(message):
        if message.author.id == bot.user.id:
            return
        if message.guild:
            if str(message.guild.id) in sa_select.selected_items and "message_delete" in sa_select_events.selected_items:
                icon_url = None
                member_av = None
                if message.guild.icon:
                    icon_url = message.guild.icon.url
                if message.author.display_avatar:
                    member_av = message.author.display_avatar.url
                content = message.clean_content or ""
                if not content and message.attachments:
                    content = "\n".join([attachment.url for attachment in message.attachments])
                insertRow("message_delete", message.guild.name, icon_url, getChannelDetails(message.channel), member_av, message.author.display_name, message.author.name, content, None, {"jump_to": message.jump_url.replace("https://", "discord://"), "server_id": str(message.guild.id)})

    @bot.listen("on_guild_role_create")
    async def roleCreateActivity(role):
        if str(role.guild.id) in sa_select.selected_items and "role_create" in sa_select_events.selected_items:
            icon_url = None
            role_icon = None
            if role.guild.icon:
                icon_url = role.guild.icon.url
            if role.display_icon:
                role_icon = role.display_icon.url
            insertRow("role_create", role.guild.name, icon_url, role.name, role_icon, "Unknown", None, "A role has been made", str(role.id), {"disabled": ["Jump"], "server_id": str(role.guild.id)})

    @bot.listen("on_guild_role_delete")
    async def roleDeleteActivity(role):
        if str(role.guild.id) in sa_select.selected_items and "role_delete" in sa_select_events.selected_items:
            icon_url = None
            role_icon = None
            if role.guild.icon:
                icon_url = role.guild.icon.url
            if role.display_icon:
                role_icon = role.display_icon.url
            insertRow("role_delete", role.guild.name, icon_url, role.name, role_icon, "Unknown", None, "Role has been deleted", str(role.id), {"disabled": ["Jump"], "server_id": str(role.guild.id)})

    @bot.listen("on_guild_channel_create")
    async def channelCreateActivity(channel):
        if str(channel.guild.id) in sa_select.selected_items and "channel_create" in sa_select_events.selected_items:
            icon_url = None
            if channel.guild.icon:
                icon_url = channel.guild.icon.url
            insertRow("channel_create", channel.guild.name, icon_url, channel.name, None, "Unknown", None, "A channel has been made", f"Category: {channel.category.name if channel.category else 'none'}", {"disabled": ["Jump"], "server_id": str(channel.guild.id)})

    @bot.listen("on_guild_channel_delete")
    async def channelCreateActivity(channel):
        if str(channel.guild.id) in sa_select.selected_items and "channel_delete" in sa_select_events.selected_items:
            icon_url = None
            if channel.guild.icon:
                icon_url = channel.guild.icon.url
            insertRow("channel_delete", channel.guild.name, icon_url, channel.name, None, "Unknown", None, "Channel has been deleted", f"Category: {channel.category.name if channel.category else 'none'}", {"disabled": ["Jump"], "server_id": str(channel.guild.id)})

    @bot.listen("on_guild_update")
    async def serverUpdateActivity(before, after):
        if str(after.id) in sa_select.selected_items and "server_update" in sa_select_events.selected_items:
            icon_url = None
            if after.icon:
                icon_url = after.icon.url
            if before.name != after.name:
                insertRow("server_update", after.name, icon_url, None, None, "Server name change", None, f"New {after.name}", f"Old: {before.name}", {"disabled": ["Jump"], "server_id": str(after.id)})

    @bot.listen("on_audit_log_entry_create")
    async def auditLogActivity(audit_entry):
        if str(audit_entry.guild.id) in sa_select.selected_items and "audit_log" in sa_select_events.selected_items:
            icon_url = None
            member_av = None
            if audit_entry.guild.icon:
                icon_url = audit_entry.guild.icon.url
            display_name = None
            user_name = None
            if audit_entry.user:
                display_name = audit_entry.user.display_name
                user_name = audit_entry.user.name
                if audit_entry.user.display_avatar:
                    member_av = audit_entry.user.display_avatar.url
            insertRow("audit_log", audit_entry.guild.name, icon_url, None, member_av, display_name, user_name, "Action: " + str(audit_entry.action.name), "Target: " + str(audit_entry.target), {"disabled": ["Jump"], "server_id": str(audit_entry.guild.id)})

    server_activity_tab.render()

serverActivityViewer()
