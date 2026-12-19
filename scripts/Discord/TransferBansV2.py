# V2 version
# Changes: Added a UI where you can select the servers to transfer bans to, the command still works
# Future Changes: Unban people from the UI and Ban people from the UI and more
# You need to have a role with ban permissions or Administrator permissions.

@nightyScript(
    name="Transfer Bans V2",
    author="Luxed",
    description="Transfers all bans from one server to another.",
    usage="Use (prefix)transferbans (FromServerID) (ToServerID) or use the UI"
)
def transfer_bans():
    def has_admin_permissions(guild):
        return guild.owner_id == bot.user.id or guild.me.guild_permissions.administrator

    def get_servers_with_admin():
        return [
            guild for guild in bot.guilds 
            if guild.me.guild_permissions.ban_members
            ]

    async def transfer_bans_logic(from_server, to_server):
        successful_bans = 0
        errors = []
        
        try:
            async for ban_entry in from_server.bans():
                user = ban_entry.user
                reason = ban_entry.reason or "Transferred ban"
                
                try:
                    await to_server.ban(user, reason=reason)
                    successful_bans += 1
                except discord.Forbidden:
                    errors.append(f"Missing permissions to ban {user}")
                except discord.HTTPException as e:
                    errors.append(f"Failed to ban {user}: {str(e)}")
        
        except discord.Forbidden:
            errors.append(f"Missing permissions to view bans in {from_server.name}")
        except discord.HTTPException as e:
            errors.append(f"Failed to retrieve bans: {str(e)}")
        
        return successful_bans, errors

    tab = Tab(name="Ban Transfer", title="Ban Transfer Manager", icon="two_way")
    container = tab.create_container(type="columns", gap=10)
    
    source_card = container.create_card(height="auto", width="full", gap=8)
    dest_card = container.create_card(height="auto", width="full", gap=8)
    
    source_card.create_ui_element(UI.Text, content="Source Server", size="xl", weight="bold")
    source_select = source_card.create_ui_element(
        UI.Select,
        label="Select source server",
        full_width=True,
        items=[
            {
                "id": str(guild.id),
                "title": guild.name,
                "iconUrl": guild.icon.url if guild.icon else "https://cdn.discordapp.com/embed/avatars/0.png"
            }
            for guild in get_servers_with_admin()
        ],
        mode="single"
    )
    
    dest_card.create_ui_element(UI.Text, content="Destination Server", size="xl", weight="bold")
    dest_select = dest_card.create_ui_element(
        UI.Select,
        label="Select destination server",
        full_width=True,
        items=[
            {
                "id": str(guild.id),
                "title": guild.name,
                "iconUrl": guild.icon.url if guild.icon else "https://cdn.discordapp.com/embed/avatars/0.png"
            }
            for guild in get_servers_with_admin()
        ],
        mode="single"
    )
    
    control_card = container.create_card(height="auto", width="full", gap=8)
    status_text = control_card.create_ui_element(UI.Text, content="Status: Idle", color="var(--text-muted)")
    
    async def handle_transfer():
        from_id = source_select.selected_items[0] if source_select.selected_items else None
        to_id = dest_select.selected_items[0] if dest_select.selected_items else None
        
        if not from_id or not to_id:
            tab.toast(type="ERROR", title="Error", description="Please select both source and destination servers")
            return
        
        if from_id == to_id:
            tab.toast(type_="ERROR", title="Error", description="Cannot transfer bans to the same server")
            return

        from_server = bot.get_guild(int(from_id))
        to_server = bot.get_guild(int(to_id))
        
        if not from_server or not to_server:
            tab.toast(type="ERROR", title="Error", description="Invalid server selection")
            return
            
        if not has_admin_permissions(from_server) or not has_admin_permissions(to_server):
            tab.toast(type="ERROR", title="Error", description="Admin permissions required in both servers")
            return
            
        transfer_btn.loading = True
        status_text.content = "Status: Transferring bans..."
        
        successful_bans, errors = await transfer_bans_logic(from_server, to_server)
        
        transfer_btn.loading = False
        status_text.content = f"Status: Transferred {successful_bans} bans"
        
        if successful_bans > 0:
            tab.toast(type="SUCCESS", title="Success", description=f"Successfully transferred {successful_bans} bans")
        if errors:
            tab.toast(type="WARNING", title="Partial Errors", description=f"Completed with {len(errors)} errors")

    transfer_btn = control_card.create_ui_element(
        UI.Button,
        label="Transfer Bans",
        variant="cta",
        full_width=True,
        onClick=handle_transfer
    )
    
    @bot.command()
    async def transferbans(ctx, from_server_id: int, to_server_id: int):
        try:
            await ctx.message.delete()
        except discord.Forbidden:
            pass
        
        status_message = None
        
        async def update_status(content):
            nonlocal status_message
            try:
                if status_message:
                    await status_message.edit(content=content)
                else:
                    status_message = await ctx.send(content)
            except discord.NotFound:
                status_message = await ctx.send(content)
        
        await update_status("⌛ Initializing ban transfer...")
        
        try:
            if from_server_id == to_server_id:
                return await update_status("❌ Error: You cannot transfer bans to the same server")
            
            from_server = bot.get_guild(from_server_id)
            to_server = bot.get_guild(to_server_id)
            
            server_errors = []
            if not from_server: server_errors.append("Source server not found")
            if not to_server: server_errors.append("Destination server not found")
            if server_errors:
                return await update_status("❌ Errors:\n- " + "\n- ".join(server_errors))
            
            def check_permissions(guild):
                return (
                    guild.me.guild_permissions.administrator  
                    or guild.me.guild_permissions.ban_members  
                )
            
            permission_errors = []
            if not check_permissions(from_server):
                permission_errors.append(f"Source: {from_server.name} (Requires admin, or ban permissions)")
            if not check_permissions(to_server):
                permission_errors.append(f"Destination: {to_server.name} (Requires admin, or ban permissions)")
            
            if permission_errors:
                return await update_status("🔒 Insufficient permissions:\n- " + "\n- ".join(permission_errors))
            
            await update_status("⌛ Retrieving ban list...")
            try:
                bans = [entry async for entry in from_server.bans()]
            except discord.Forbidden:
                return await update_status("❌ No permission to view bans in the source server")
            except discord.HTTPException as e:
                return await update_status(f"❌ Error retrieving bans: {str(e)}")
            
            total_bans = len(bans)
            successful_bans = 0
            errors = []
            
            for index, ban_entry in enumerate(bans):
                if index % 10 == 0 or index == total_bans - 1:
                    progress = min(100, int((index / total_bans) * 100))
                    await update_status(f"⌛ Transferring bans... {progress}% ({index}/{total_bans})")
                
                user = ban_entry.user
                try:
                    await to_server.ban(user, reason=f"Transferred from {from_server.name} | {ban_entry.reason or 'No reason'}")
                    successful_bans += 1
                except discord.Forbidden:
                    errors.append(f"🔒 No permission to ban: {user}")
                except discord.HTTPException as e:
                    errors.append(f"⚠️ Error with {user}: {str(e)}")
            
            result = [
                f"✅ Transfer completed!",
                f"Successful bans: {successful_bans}/{total_bans}"
            ]
            
            if errors:
                result.append("\n🔻 Detected errors:")
                result.extend(errors[:5])
                if len(errors) > 5:
                    result.append(f"\n⚠️ And {len(errors) - 5} additional errors...")
            
            await update_status("\n".join(result))
            
        except Exception as e:
            await update_status(f"‼️ Critical error: {str(e)}")

    tab.render()

transfer_bans()