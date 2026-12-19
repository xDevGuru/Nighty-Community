@nightyScript(
    name="Ticket Replier",
    author="Flixer",
    description="Ticket replier supporting multi type tickets and multiple servers",
    usage="Works passively after its edited correctly in the script editor"
)
def TicketReplier():
    os.makedirs(f'{getScriptsPath()}/scriptData', exist_ok=True)
    script_config_path = f"{getScriptsPath()}/scriptData/ticketReplier.json"
    
    def updateSetting(key, value):
        json.dump({**(json.load(open(script_config_path, 'r', encoding="utf-8", errors="ignore")) if os.path.exists(script_config_path) else {}), key: value}, open(script_config_path, 'w', encoding="utf-8", errors="ignore"), indent=2)

    def getSetting(key=None):
        return (lambda p: (settings := json.load(open(p, 'r', encoding="utf-8", errors="ignore"))) and settings.get(key) if key else settings)(script_config_path) if os.path.exists(script_config_path) else (None if key else {})

    def updateSelectedTicketServers(selected: list):
        updateSetting("ticket_servers", selected)

    def updateTicketMessageToReply(message):
        updateSetting("message_to_reply", message)

    def setTicketState(checked):
        updateSetting("state", checked)

    servers_select_list = [{"id": "select_server", "title": "Select server(s)"}]
    for server in bot.guilds:
        server_row = {"id": str(server.id), "title": server.name, "iconUrl": "https://cdn.discordapp.com/embed/avatars/0.png"}
        if server.icon:
            server_row = {"id": str(server.id), "title": server.name, "iconUrl": server.icon.url}
        servers_select_list.append(server_row)

    tr_tab = Tab(name='Ticket Replier', title="Ticket Replier", icon="mail")
    tr_container = tr_tab.create_container(type="rows")
    tr_card = tr_container.create_card(height="full", width="full", gap=3)
    tr_toggle = tr_card.create_ui_element(UI.Toggle, label="Ticket replier", onChange=setTicketState, checked=getSetting("state") if getSetting("state") else False)
    tr_message_input = tr_card.create_ui_element(UI.Input, label="Message to reply", show_clear_button=True, full_width=True, required=True, onInput=updateTicketMessageToReply, value=getSetting("message_to_reply"))
    tr_whitelisted = tr_card.create_ui_element(UI.Select, label="Select server(s)", full_width=True, selected_items=getSetting("ticket_servers"), disabled_items=['select_server'], mode="multiple", items=servers_select_list, onChange=updateSelectedTicketServers)

    if not getSetting("message_to_reply"):
        updateSetting("message_to_reply", "Hello, how can I help you.")

    print("Ticket replier running!", type_="SUCCESS")

    @bot.listen('on_socket_raw_receive') # temporary fix until on_guild_channel_create works again
    async def ticketReplier(msg):
        msg = discord.utils._from_json(msg)
        if msg.get("t") == "CHANNEL_CREATE":
            if getSetting("state") and "ticket" in msg["d"].get("name") and msg["d"].get("guild_id") in getSetting("ticket_servers"):
                server = bot.get_guild(int(msg["d"].get("guild_id")))
                channel = await server.fetch_channel(int(msg["d"].get("id")))
                sendAppNotification(f"New ticket in {server}", discord_url=channel.jump_url, channel=channel)
                async with channel.typing():
                    await asyncio.sleep(5)
                message = await channel.send(tr_message_input.value)
                sendAppNotification(f"Ticket replied in {server}", discord_url=message.jump_url, channel=message.channel, message=message, type_="SUCCESS")
    
    tr_tab.render()
TicketReplier()

"""
Not my script (originally of Nes) but i enhanced it.
This script supports multi ticket system and multiple servers that let you have tickets of more types in multiple servers.
If your script doesn't work check that the ticket name which the channel
start with it's the same in the line 14,
also check if server id is correct or not


If you wanna add more ticket types or another server then just copy and paste the script below and edit it

elif 'ticket' in channel.name and channel.guild.id in [1234567890]: # change 1234567890 to your server id
    print(f"New ticket in {channel.guild} (Click to jump to channel)", discord_message_jump=channel)
    async with channel.typing():
        await asyncio.sleep(5)
    message = await channel.send("Hello, how can I help you.")
    print(f"Ticket replied in {channel.guild} (Click to jump to message)", discord_message_jump=message)

"""