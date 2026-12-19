@nightyScript(
    name="Keyword Auto-Reply",
    author="thedorekaczynski",
    description="Automatically replies to messages containing specific keywords",
    usage="<p>autoreply add <keyword> | <response> [--channel <channel_id>] [--user <user_id>] [--server <server_id>]\n<p>autoreply remove <keyword> [--channel <channel_id>] [--user <user_id>] [--server <server_id>]\n<p>autoreply list\n<p>autoreply toggle"
)
def KeywordAutoReply():
    """
    Keyword Auto-Reply script for Nighty

    This script monitors messages for keywords and automatically responds with custom messages.
    Features:
    - Add/remove keyword triggers with custom responses
    - Channel-specific keyword triggers
    - User-specific keyword triggers
    - Server-wide keyword triggers
    - Enable/disable the auto-reply system
    - List all configured keyword triggers
    - Console logging of trigger events
    - Error handling for all operations

    Commands:
    - autoreply add <keyword> | <response> [--channel <channel_id>] [--user <user_id>] [--server <server_id>]: Add a keyword trigger
    - autoreply remove <keyword> [--channel <channel_id>] [--user <user_id>] [--server]: Remove a keyword trigger
    - autoreply list: List all configured keyword triggers
    - autoreply toggle: Enable/disable the auto-reply system

    Examples:
    <p>autoreply add Hello | Hi! (global)
    <p>autoreply add Hello | Hi! --server 1053816317129527336
    <p>autoreply add Hello | Hi! --channel 1080528297919774871
    <p>autoreply add Hello | Hi! --user 1278428821418409999
    <p>autoreply remove Hello | Hi! (global)
    <p>autoreply remove Hello | Hi! --user 1278428821418409999
    <p>autoreply remove Hello | Hi! --server 1053816317129527336
    <p>autoreply remove Hello | Hi! --channel 1080528297919774871
    """
    import re
    import json
    import aiohttp
    import asyncio
    from datetime import datetime

    # Configuration keys
    CONFIG_ENABLED = "autoreply_enabled"
    CONFIG_KEYWORDS = "autoreply_keywords"

    # Helper functions
    def get_keywords():
        """Get the saved keywords dictionary from config"""
        try:
            keywords = getConfigData().get(CONFIG_KEYWORDS, {})
            if not keywords:
                keywords = {}
                updateConfigData(CONFIG_KEYWORDS, keywords)
            return keywords
        except Exception as e:
            print(f"Error getting keywords: {str(e)}", type_="ERROR")
            return {}

    def is_enabled():
        """Check if auto-reply is enabled"""
        try:
            return getConfigData().get(CONFIG_ENABLED, False)
        except Exception as e:
            print(f"Error checking enabled status: {str(e)}", type_="ERROR")
            return False

    def log_event(event_type, details):
        """Log events to console with timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [AUTOREPLY] [{event_type}] {details}", type_="DEBUG")

    # Commands
    @bot.command(name="autoreply", description="Manage keyword auto-replies")
    async def autoreply_command(ctx, *, args: str = ""):
        """Main command for managing auto-replies"""
        await ctx.message.delete()

        try:
            args = args.strip()

            if not args:
                await ctx.send("Usage: `autoreply add <keyword> | <response> [--channel <channel_id>] [--user <user_id>] [--server]`\n"
                              "`autoreply remove <keyword> [--channel <channel_id>] [--user <user_id>] [--server]`\n"
                              "`autoreply list`\n"
                              "`autoreply toggle`")
                return

            cmd_parts = args.split(" ", 1)
            subcommand = cmd_parts[0].lower()
            subargs = cmd_parts[1] if len(cmd_parts) > 1 else ""

            if subcommand == "add":
                await add_keyword(ctx, subargs)
            elif subcommand == "remove":
                await remove_keyword(ctx, subargs)
            elif subcommand == "list":
                await list_keywords(ctx)
            elif subcommand == "toggle":
                await toggle_autoreply(ctx)
            else:
                await ctx.send(f"Unknown subcommand: `{subcommand}`")
        except Exception as e:
            print(f"Error in autoreply command: {str(e)}", type_="ERROR")
            await ctx.send(f"Error: {str(e)}")

    async def add_keyword(ctx, args):
        """Add a keyword trigger and response"""
        try:
            # Check for channel, user, and server flags
            channel_id = None
            user_id = None
            server_wide = False
            channel_match = re.search(r"--channel\s+(\d+)", args)
            user_match = re.search(r"--user\s+(\d+)", args)
            server_match = re.search(r"--server", args)

            if channel_match:
                channel_id = channel_match.group(1)
                args = args.replace(channel_match.group(0), "").strip()
            if user_match:
                user_id = user_match.group(1)
                args = args.replace(user_match.group(0), "").strip()
            if server_match:
                server_wide = True
                args = args.replace(server_match.group(0), "").strip()

            if server_wide and channel_id:
                await ctx.send("Error: Cannot use both --server and --channel flags together.")
                return
            
            # Check if the command was sent in a server
            if server_wide and ctx.guild is None:
                await ctx.send("Error: --server flag can only be used in a server.")
                return


            # Split keyword and response
            if "|" not in args:
                await ctx.send("Error: Please use format `<keyword> | <response>`")
                return

            keyword, response = args.split("|", 1)
            keyword = keyword.strip().lower()
            response = response.strip()

            if not keyword or not response:
                await ctx.send("Error: Keyword and response cannot be empty")
                return


            # Save the keyword trigger
            keywords = get_keywords()

            # Build key based on flags
            trigger_key = "global"
            if channel_id:
                trigger_key = f"channel:{channel_id}"
            if user_id:
                trigger_key = f"{trigger_key}:user:{user_id}" if trigger_key != "global" else f"user:{user_id}"
            if server_wide:
                trigger_key = f"server:{ctx.guild.id}"  # Use ctx.guild.id here

            if trigger_key not in keywords:
                keywords[trigger_key] = {}
            keywords[trigger_key][keyword] = response


            channel_info = f" in channel {channel_id}" if channel_id else ""
            user_info = f" for user {user_id}" if user_id else ""
            server_info = " server-wide" if server_wide else ""

            updateConfigData(CONFIG_KEYWORDS, keywords)

            log_event("ADD", f"Added keyword trigger '{keyword}'{channel_info}{user_info}{server_info}")
            await ctx.send(f"Added auto-reply for keyword `{keyword}`{channel_info}{user_info}{server_info}")

        except Exception as e:
            print(f"Error adding keyword: {str(e)}", type_="ERROR")
            await ctx.send(f"Error adding keyword: {str(e)}")

    async def remove_keyword(ctx, args):
        """Remove a keyword trigger"""
        try:
            # Check for channel, user and server flags
            channel_id = None
            user_id = None
            server_wide = False
            channel_match = re.search(r"--channel\s+(\d+)", args)
            user_match = re.search(r"--user\s+(\d+)", args)
            server_match = re.search(r"--server", args)

            if channel_match:
                channel_id = channel_match.group(1)
                args = args.replace(channel_match.group(0), "").strip()
            if user_match:
                user_id = user_match.group(1)
                args = args.replace(user_match.group(0), "").strip()
            if server_match:
                server_wide = True
                args = args.replace(server_match.group(0), "").strip()
            
            # Check if the command was sent in a server
            if server_wide and ctx.guild is None:
                await ctx.send("Error: --server flag can only be used in a server.")
                return

            keyword = args.strip().lower()

            if not keyword:
                await ctx.send("Error: Please specify a keyword to remove")
                return

            # Remove the keyword
            keywords = get_keywords()

            trigger_key = "global"
            if channel_id:
                trigger_key = f"channel:{channel_id}"
            if user_id:
                trigger_key = f"{trigger_key}:user:{user_id}" if trigger_key != "global" else f"user:{user_id}"
            if server_wide:
                trigger_key = f"server:{ctx.guild.id}" # Use ctx.guild.id here


            if trigger_key not in keywords or keyword not in keywords[trigger_key]:
                channel_info = f" in channel {channel_id}" if channel_id else ""
                user_info = f" for user {user_id}" if user_id else ""
                server_info = " server-wide" if server_wide else ""

                if channel_id and user_id:
                    await ctx.send(f"Error: Keyword `{keyword}` not found in channel {channel_id} for user {user_id}")
                elif channel_id:
                    await ctx.send(f"Error: Keyword `{keyword}` not found in channel {channel_id}")
                elif user_id:
                    await ctx.send(f"Error: Keyword `{keyword}` not found for user {user_id}")
                elif server_wide:
                    await ctx.send(f"Error: Keyword '{keyword}' not found server-wide")
                else:
                    await ctx.send(f"Error: Keyword `{keyword}` not found in global triggers")
                return

            del keywords[trigger_key][keyword]

            # Clean up empty entries
            if not keywords[trigger_key]:
                del keywords[trigger_key]

            updateConfigData(CONFIG_KEYWORDS, keywords)

            channel_info = f" from channel {channel_id}" if channel_id else ""
            user_info = f" from user {user_id}" if user_id else ""
            server_info = " server-wide" if server_wide else ""
            trigger_location = " from global triggers"
            if channel_info or user_info or server_info:
                trigger_location = ""
            log_event("REMOVE", f"Removed keyword trigger '{keyword}'{channel_info}{user_info}{server_info}{trigger_location}")
            await ctx.send(f"Removed auto-reply for keyword `{keyword}`{channel_info}{user_info}{server_info}{trigger_location}")
        except Exception as e:
            print(f"Error removing keyword: {str(e)}", type_="ERROR")
            await ctx.send(f"Error removing keyword: {str(e)}")

    async def list_keywords(ctx):
        """List all configured keyword triggers"""
        try:
            keywords = get_keywords()

            if not keywords:
                await ctx.send("No auto-reply keywords configured")
                return

            status = "ENABLED" if is_enabled() else "DISABLED"
            message_content = f"**Auto-Reply System: {status}**\n\n"

            for trigger_key, trigger_data in keywords.items():
                if not trigger_data:
                    continue

                if trigger_key == "global":
                    message_content += "**Global Triggers**\n"
                else:
                    parts = trigger_key.split(":")
                    channel_info = ""
                    user_info = ""
                    server_info = ""

                    if "channel" in parts:
                        channel_index = parts.index("channel") + 1
                        if channel_index < len(parts):
                            channel_info = f"Channel: {parts[channel_index]}"
                    if "user" in parts:
                        user_index = parts.index("user") + 1
                        if user_index < len(parts):
                            user_info = f"User: {parts[user_index]}"
                    if "server" in parts:
                        server_index = parts.index("server") + 1
                        if server_index < len(parts):
                            server_info = f"Server: {parts[server_index]}"

                    if channel_info and user_info:
                         message_content += f"**{channel_info} & {user_info}**\n"
                    elif channel_info and server_info:
                        message_content += f"**{channel_info} & {server_info}**\n"
                    elif server_info and user_info:
                        message_content += f"**{server_info} & {user_info}**\n"
                    elif channel_info:
                        message_content += f"**{channel_info}**\n"
                    elif user_info:
                        message_content += f"**{user_info}**\n"
                    elif server_info:
                        message_content += f"**{server_info}**\n"



                for keyword, response in trigger_data.items():
                    message_content += f"• `{keyword}` → {response}\n"

                message_content += "\n"

            await ctx.send(message_content)
            log_event("LIST", "Listed all keyword triggers")

        except Exception as e:
            print(f"Error listing keywords: {str(e)}", type_="ERROR")
            await ctx.send(f"Error listing keywords: {str(e)}")

    async def toggle_autoreply(ctx):
        """Toggle the auto-reply system on/off"""
        try:
            current_status = is_enabled()
            new_status = not current_status

            updateConfigData(CONFIG_ENABLED, new_status)

            status_text = "enabled" if new_status else "disabled"
            log_event("TOGGLE", f"Auto-reply system {status_text}")
            await ctx.send(f"Auto-reply system is now **{status_text}**")
        except Exception as e:
            print(f"Error toggling auto-reply: {str(e)}", type_="ERROR")
            await ctx.send(f"Error toggling auto-reply: {str(e)}")

    # Message listener
    @bot.listen("on_message")
    async def message_handler(message):
        """Handle incoming messages and check for keyword triggers"""
        if not is_enabled():
            return

        try:
            # Don't respond to our own messages
            if message.author.id == bot.user.id:
                return

            keywords = get_keywords()
            if not keywords:
                return

            channel_id = str(message.channel.id)
            user_id = str(message.author.id)
            server_id = str(message.guild.id) if message.guild else None # Safely get server ID
            content = message.content.lower()

            # Check global keywords
            if "global" in keywords:
                for keyword, response in keywords["global"].items():
                    if keyword in content:
                        log_event("TRIGGER", f"Global keyword '{keyword}' triggered in {channel_id}")
                        await message.channel.send(response)
                        return  # Stop after first match

            # Check server-wide keywords (only if in a guild)
            if server_id:
                server_key = f"server:{server_id}"
                if server_key in keywords:
                    for keyword, response in keywords[server_key].items():
                        if keyword in content:
                            log_event("TRIGGER", f"Server-wide keyword '{keyword}' triggered in {channel_id}")
                            await message.channel.send(response)
                            return

            # Check channel-specific keywords
            channel_key = f"channel:{channel_id}"
            if channel_key in keywords:
                for keyword, response in keywords[channel_key].items():
                    if keyword in content:
                        log_event("TRIGGER", f"Channel keyword '{keyword}' triggered in {channel_id}")
                        await message.channel.send(response)
                        return

            # Check user-specific global keywords
            user_key = f"user:{user_id}"
            if user_key in keywords:
                for keyword, response in keywords[user_key].items():
                    if keyword in content:
                        log_event("TRIGGER", f"User keyword '{keyword}' triggered by {user_id} in {channel_id}")
                        await message.channel.send(response)
                        return

            #Check channel and user specific
            channel_user_key = f"channel:{channel_id}:user:{user_id}"
            if channel_user_key in keywords:
              for keyword, response in keywords[channel_user_key].items():
                if keyword in content:
                    log_event("TRIGGER", f"Channel and User keyword '{keyword}' triggered by {user_id} in {channel_id}")
                    await message.channel.send(response)
                    return

        except Exception as e:
            print(f"Error in message handler: {str(e)}", type_="ERROR")

    # Initialize configuration
    try:
        if not getConfigData().get(CONFIG_ENABLED):
            updateConfigData(CONFIG_ENABLED, False)

        if not getConfigData().get(CONFIG_KEYWORDS):
            updateConfigData(CONFIG_KEYWORDS, {})

        print("Keyword Auto-Reply script initialized", type_="DEBUG")
    except Exception as e:
        print(f"Error initializing configuration: {str(e)}", type_="ERROR")

# Execute the script
KeywordAutoReply()