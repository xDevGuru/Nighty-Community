# UPDATE BY LUXED

# Change Log v1.4.3:
# --- New Features ---
# - Added Thread Dumping. The thread ID can now be entered into the "Channel/Thread ID" input field.
# - Added HTML support for Server Dumps. If enabled, it now creates a separate HTML file for each channel.

# --- Fixes & Improvements ---
# - Fixed a critical bug where the attachment type filter only worked if the "Attachments Only" toggle was also active. This has been corrected for all dump modes.
# - Minor stability improvements to the dump process.

# --- Coming Soon (v1.4.4) ---
# - Support for dumping stickers and reactions.
# - Automatic Dumps (as a new, separate script).

@nightyScript(
    name="Reworked Dump UI",
    author="Luxed",
    description="Dumps a whole channel, DM or entire server to txt files with filtering options and optional HTML output",
    usage="UI Script"
)
def dump():
    
    def build_html_header(title, guild_info, channel_info):
        header = f"""<!DOCTYPE html>
    <html lang="en">
    <head>
    <meta charset="UTF-8">
    <title>{title}</title>
    <style>
        body {{
        background-color: #2C2F33;
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        color: #FFFFFF;
        margin: 0;
        padding: 20px;
        line-height: 1.6;
        }}
        .container {{
        max-width: 900px;
        margin: 0 auto;
        background-color: #23272A;
        border-radius: 10px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.5);
        overflow: hidden;
        }}
        .header {{
        background-color: #202225;
        padding: 20px;
        text-align: center;
        border-bottom: 1px solid #2C2F33;
        }}
        .header h1 {{
        margin: 0;
        font-size: 2em;
        color: #7289DA;
        }}
        .header p {{
        margin: 8px 0 0 0;
        font-size: 0.95em;
        color: #99AAB5;
        }}
        .search-container {{
        margin: 15px auto;
        max-width: 500px;
        text-align: center;
        position: fixed;
        top: 20px;
        left: 50%;
        transform: translateX(-50%);
        z-index: 1000;
        display: flex;
        align-items: center;
        justify-content: center;
        background-color: #23272A;
        border-radius: 8px;
        padding: 10px;
        box-shadow: 0 4px 8px rgba(0, 0, 0, 0.3);
        }}
        #searchInput {{
        width: 90%;
        padding: 8px;
        border-radius: 4px;
        border: none;
        outline: none;
        font-size: 1em;
        background-color: #2C2F33;
        color: #FFFFFF;
        }}
        .search-navigation {{
        display: flex;
        align-items: center;
        position: absolute;
        right: 10px;
        top: 50%;
        transform: translateY(-50%);
        }}
        .search-count {{
        font-size: 0.8em;
        color: #99AAB5;
        margin-right: 8px;
        }}
        .nav-button {{
        background: #4f545c;
        border: none;
        border-radius: 4px;
        color: white;
        width: 24px;
        height: 24px;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        margin: 0 2px;
        }}
        .nav-button:hover {{
        background: #7289DA;
        }}
        .nav-button:disabled {{
        background: #36393f;
        color: #72767d;
        cursor: not-allowed;
        }}
        .messages {{
        padding: 20px;
        }}
        .message {{
        background-color: #2C2F33;
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 15px;
        display: flex;
        align-items: flex-start;
        }}
        .message:nth-child(even) {{
        background-color: #2E3338;
        }}
        .avatar {{
        width: 40px;
        height: 40px;
        border-radius: 50%;
        margin-right: 10px;
        flex-shrink: 0;
        }}
        .msg-content {{
        flex: 1;
        }}
        .meta {{
        font-size: 0.85em;
        margin-bottom: 8px;
        color: #99AAB5;
        }}
        .meta strong {{
        color: #7289DA;
        }}
        .content {{
        font-size: 1em;
        white-space: pre-wrap;
        word-wrap: break-word;
        margin-bottom: 10px;
        }}
        .reply {{
        background-color: #36393F;
        border-left: 4px solid #43B581;
        padding: 10px;
        margin: 10px 0;
        font-size: 0.9em;
        border-radius: 5px;
        }}
        .attachments {{
        margin-top: 10px;
        padding: 10px;
        background-color: #36393F;
        border-radius: 5px;
        }}
        .attachment {{
        margin: 10px 0;
        }}
        .attachment img, .attachment video, .attachment audio {{
        border-radius: 5px;
        margin-top: 5px;
        max-width: 100%;
        display: block;
        }}
        .attachment a {{
        color: #7289DA;
        text-decoration: none;
        }}
        .attachment a:hover {{
        text-decoration: underline;
        }}
        .footer {{
        background-color: #202225;
        padding: 15px;
        text-align: center;
        font-size: 0.9em;
        color: #99AAB5;
        }}
        a {{
        color: #00B0F4;
        }}

        .emoji {{
            width: 1.375em;
            height: 1.375em;
            margin: 0 0.05em;
            vertical-align: -0.4em;
        }}
        .embed {{
            background-color: #2f3136;
            border-left: 4px solid #4f545c; 
            border-radius: 4px;
            display: flex;
            gap: 16px;
            padding: 8px 16px;
            margin-top: 8px;
        }}
        .embed-content {{
            display: flex;
            flex-direction: column;
            gap: 8px;
            flex: 1;
            min-width: 0; 
        }}
        .embed-author {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.875em;
            font-weight: 500;
        }}
        .embed-author img {{
            width: 24px;
            height: 24px;
            border-radius: 50%;
        }}
        .embed-author a {{
            color: #ffffff;
            font-weight: 600;
            text-decoration: none;
        }}
        .embed-author a:hover {{
            text-decoration: underline;
        }}
        .embed-title {{
            font-weight: 700;
            color: #ffffff;
        }}
        .embed-title a {{
            color: #00a8fc;
            text-decoration: none;
            font-weight: 700;
        }}
        .embed-title a:hover {{
            text-decoration: underline;
        }}
        .embed-description {{
            font-size: 0.9em;
            color: #dcddde; 
            white-space: pre-wrap;
            word-wrap: break-word;
        }}
        .embed-fields {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 8px;
        }}
        .embed-field {{
            font-size: 0.9em;
        }}
        .embed-field:not(.embed-field-inline) {{
            grid-column: 1 / -1;
        }}
        .embed-field-name {{
            font-weight: 700;
            color: #ffffff;
            margin-bottom: 2px;
        }}
        .embed-field-value {{
            color: #dcddde;
            white-space: pre-wrap;
            word-wrap: break-word;
        }}
        .embed-thumbnail {{
            flex-shrink: 0;
            align-self: flex-start;
            width: 80px;
            height: 80px;
            object-fit: cover;
            border-radius: 4px;
            margin-top: 8px;
        }}
        .embed-image-container {{
            margin-top: 8px;
        }}
        .embed-image {{
            max-width: 100%;
            height: auto;
            border-radius: 4px;
        }}
        .embed-footer {{
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.75em;
            color: #c7c9c8;
        }}
        .embed-footer img {{
            width: 20px;
            height: 20px;
            border-radius: 50%;
        }}
    </style>
    </head>
    <body>
    <div class="container">
        <div class="header">
        <h1>{title}</h1>
        <p>{guild_info}</p>
        <p>{channel_info}</p>
        <p>Dumped at: {datetime.now()}</p>
        </div>
        <div class="search-container">
        <input type="text" id="searchInput" onkeyup="searchMessages()" placeholder="Search messages...">
        <div class="search-navigation">
            <span id="searchCount" class="search-count">0 of 0</span>
            <button id="prevButton" class="nav-button" onclick="prevMatch()" disabled>▲</button>
            <button id="nextButton" class="nav-button" onclick="nextMatch()" disabled>▼</button>
        </div>
        </div>
        <div class="messages">
    """
        return header

    def build_html_footer(processed, dumped):
        footer = f"""
        </div>
        <div class="footer">
        <p>Dump Complete - Processed: {processed} | Dumped: {dumped}</p>
        <p><a href="#top">Back to Top</a></p>
        </div>
    </div>

    <script>
        var currentMatchIndex = 0;
        var foundMessages = [];
        var isSearching = false;

        function updateSearchPosition() {{
        var searchContainer = document.querySelector('.search-container');
        var searchInput = document.getElementById('searchInput');
        if (searchInput.value.trim() !== "") {{
            searchContainer.style.position = "fixed";
            searchContainer.style.top = "20px";
            isSearching = true;
        }} else {{
            searchContainer.style.position = "relative";
            searchContainer.style.top = "auto";
            searchContainer.style.transform = "none";
            searchContainer.style.left = "auto";
            isSearching = false;
        }}
        }}

        function updateSearchCount(current, total) {{
        var countElement = document.getElementById('searchCount');
        var prevButton = document.getElementById('prevButton');
        var nextButton = document.getElementById('nextButton');
        countElement.textContent = total > 0 ? current + " de " + total : "0 de 0";
        prevButton.disabled = total === 0 || current <= 1;
        nextButton.disabled = total === 0 || current >= total;
        }}

        function searchMessages() {{
        var input = document.getElementById('searchInput');
        var filter = input.value.toLowerCase();
        var messages = document.getElementsByClassName('message');
        foundMessages = [];
        currentMatchIndex = 0;
        updateSearchPosition();

        for (var i = 0; i < messages.length; i++) {{
            messages[i].style.display = "";
            messages[i].style.backgroundColor = "";
            messages[i].style.boxShadow = "";
        }}

        if (filter.trim() === "") {{
            updateSearchCount(0, 0);
            return;
        }}

        for (var i = 0; i < messages.length; i++) {{
            var contentElement = messages[i].querySelector('.content');
            var attachmentElement = messages[i].querySelector('.attachments');
            var replyElement = messages[i].querySelector('.reply');
            var replyText = "";

            if (replyElement) {{
            var replyContent = replyElement.textContent || replyElement.innerText;
            var replyMatch = replyContent.match(/Replying to [^\\n]+(\\n|$)/);
            if (replyMatch) {{
                replyText = replyContent.substring(replyMatch[0].length).trim();
            }} else {{
                replyText = replyContent;
            }}
            }}

            var contentText = contentElement ? contentElement.textContent || contentElement.innerText : "";
            var attachmentText = attachmentElement ? attachmentElement.textContent || attachmentElement.innerText : "";
            var searchableText = contentText + " " + replyText + " " + attachmentText;

            if (searchableText.toLowerCase().indexOf(filter) > -1) {{
            messages[i].style.backgroundColor = "#3b4048";
            messages[i].style.boxShadow = "0 0 8px rgba(114, 137, 218, 0.7)";
            foundMessages.push(messages[i]);
            }}
        }}

        updateSearchCount(currentMatchIndex + 1, foundMessages.length);
        navigateToMatch(0);
        }}

        function navigateToMatch(index) {{
        if (foundMessages.length === 0) return;
        if (index < 0) index = 0;
        if (index >= foundMessages.length) index = foundMessages.length - 1;
        currentMatchIndex = index;

        for (var i = 0; i < foundMessages.length; i++) {{
            foundMessages[i].style.backgroundColor = "#3b4048";
        }}

        foundMessages[currentMatchIndex].style.backgroundColor = "#4f545c";
        foundMessages[currentMatchIndex].scrollIntoView({{ behavior: 'smooth', block: 'center' }});
        updateSearchCount(currentMatchIndex + 1, foundMessages.length);
        }}

        function nextMatch() {{
        if (currentMatchIndex < foundMessages.length - 1) {{
            navigateToMatch(currentMatchIndex + 1);
        }}
        }}

        function prevMatch() {{
        if (currentMatchIndex > 0) {{
            navigateToMatch(currentMatchIndex - 1);
        }}
        }}

        document.addEventListener('DOMContentLoaded', function () {{
        updateSearchPosition();
        }});
    </script>
    </body>
    </html>
    """
        return footer

    selected_attachment_filters = []

    # ---- UI Implementation ----
    def validate_id(new_value, current_input):
        if not new_value.strip():
            current_input.invalid = False
            current_input.error_message = None
            return True
        
        if not new_value.isdigit():
            current_input.invalid = True
            current_input.error_message = "ID must be a number"
            return False
        
        current_input.invalid = False
        current_input.error_message = None
        return True
    
    def validate_limit(new_value, current_input):
        if not new_value.strip():
            current_input.invalid = False
            current_input.error_message = None
            return True
        
        if not new_value.isdigit():
            current_input.invalid = True
            current_input.error_message = "Limit must be a number"
            return False
        
        current_input.invalid = False
        current_input.error_message = None
        return True

    def check_server_id(new_value):
        validate_id(new_value, server_id_input)
        update_dump_button_state()
        update_serverdump_button_state()
    
    def check_channel_id(event):
        dump_button.disabled = True
        
        if not channel_id_input.value:
            channel_id_input.invalid = False
            channel_id_input.error_message = None
            return
            
        try:
            if not channel_id_input.value.isdigit():
                channel_id_input.invalid = True
                channel_id_input.error_message = "Channel ID must be a number"
                return
                
            channel_id_input.invalid = False
            channel_id_input.error_message = None
            dump_button.disabled = False
                
        except Exception as e:
            channel_id_input.invalid = True
            channel_id_input.error_message = f"Invalid channel ID: {str(e)}"
    
    def check_user_id(new_value):
        validate_id(new_value, user_id_input)
        update_dmdump_button_state()
    
    def check_limit(new_value):
        validate_limit(new_value, limit_input)
    
    def update_dump_button_state():
        if (not server_id_input.invalid and server_id_input.value and 
            not channel_id_input.invalid and channel_id_input.value):
            dump_button.disabled = False
        else:
            dump_button.disabled = True
    
    def update_dmdump_button_state():
        if not user_id_input.invalid and user_id_input.value:
            dmdump_button.disabled = False
        else:
            dmdump_button.disabled = True
    
    def update_serverdump_button_state():
        if not server_id_input.invalid and server_id_input.value:
            serverdump_button.disabled = False
        else:
            serverdump_button.disabled = True

    def process_mentions(content, message):
        if not content:
            return content
            
        user_mentions = re.findall(r'<@!?(\d+)>', content)
        for user_id in user_mentions:
            user = None
            for mentioned_user in message.mentions:
                if str(mentioned_user.id) == user_id:
                    user = mentioned_user
                    break
                    
            if not user:
                user = bot.get_user(int(user_id))
                
            if user:
                content = content.replace(f'<@{user_id}>', f'@{user.display_name}')
                content = content.replace(f'<@!{user_id}>', f'@{user.display_name}')
            
        role_mentions = re.findall(r'<@&(\d+)>', content)
        for role_id in role_mentions:
            role = None
            for mentioned_role in getattr(message, 'role_mentions', []):
                if str(mentioned_role.id) == role_id:
                    role = mentioned_role
                    break
                    
            if not role and hasattr(message.channel, 'guild') and message.channel.guild:
                role = message.channel.guild.get_role(int(role_id))
                
            if role:
                content = content.replace(f'<@&{role_id}>', f'@{role.name}')
            
        channel_mentions = re.findall(r'<#(\d+)>', content)
        for channel_id in channel_mentions:
            channel = None
            for mentioned_channel in getattr(message, 'channel_mentions', []):
                if str(mentioned_channel.id) == channel_id:
                    channel = mentioned_channel
                    break
                    
            if not channel:
                channel = bot.get_channel(int(channel_id))
                
            if channel:
                content = content.replace(f'<#{channel_id}>', f'#{channel.name}')
                
        return content
    
    def process_text_for_html(text, message):
        if not isinstance(text, str):
            return ''
        
        processed_text = process_mentions(text, message)

        processed_text = processed_text.replace("<", "&lt;").replace(">", "&gt;")

        processed_text = re.sub(r'&lt;a:(\w+):(\d+)&gt;', 
                              lambda m: f'<img src="https://cdn.discordapp.com/emojis/{m.group(2)}.gif" alt=":{m.group(1)}:" class="emoji">', 
                              processed_text)
        processed_text = re.sub(r'&lt;:(\w+):(\d+)&gt;', 
                              lambda m: f'<img src="https://cdn.discordapp.com/emojis/{m.group(2)}.png" alt=":{m.group(1)}:" class="emoji">', 
                              processed_text)
        
        return processed_text

    def process_embeds(message):
        if not message.embeds:
            return None, None
            
        text_embeds = []
        html_embeds = []
        
        for embed in message.embeds:
            text_embed = "Embed:\n"
            if embed.title: text_embed += f"    Title: {embed.title}\n"
            if embed.description: text_embed += f"    Description: {embed.description}\n"
            text_embeds.append(text_embed)
            
            embed_color = f"#{embed.color.value:06x}" if embed.color else "#4f545c"
            html_embed = f'<div class="embed" style="border-left-color: {embed_color};">'
            
            html_embed += '<div class="embed-content">'
            
            if embed.author:
                html_embed += '<div class="embed-author">'
                if embed.author.icon_url:
                    html_embed += f'<img src="{embed.author.icon_url}" alt="author icon">'
                author_name = process_text_for_html(embed.author.name, message)
                if embed.author.url:
                    html_embed += f'<a href="{embed.author.url}" target="_blank">{author_name}</a>'
                else:
                    html_embed += f'<span>{author_name}</span>'
                html_embed += '</div>'

            if embed.title:
                title_text = process_text_for_html(embed.title, message)
                if embed.url:
                    html_embed += f'<div class="embed-title"><a href="{embed.url}" target="_blank">{title_text}</a></div>'
                else:
                    html_embed += f'<div class="embed-title">{title_text}</div>'

            if embed.description:
                desc_text = process_text_for_html(embed.description, message).replace("\n", "<br>")
                html_embed += f'<div class="embed-description">{desc_text}</div>'
            
            if embed.fields:
                html_embed += '<div class="embed-fields">'
                for field in embed.fields:
                    field_name = process_text_for_html(field.name, message).replace("\n", "<br>")
                    field_value = process_text_for_html(field.value, message).replace("\n", "<br>")
                    field_classes = "embed-field embed-field-inline" if field.inline else "embed-field"
                    html_embed += f'<div class="{field_classes}">'
                    html_embed += f'<div class="embed-field-name">{field_name}</div>'
                    html_embed += f'<div class="embed-field-value">{field_value}</div>'
                    html_embed += '</div>'
                html_embed += '</div>'
            
            if embed.image and embed.image.url:
                html_embed += f'<div class="embed-image-container"><img src="{embed.image.url}" alt="embed image" class="embed-image"></div>'
            
            if embed.footer or embed.timestamp:
                html_embed += '<div class="embed-footer">'
                if embed.footer and embed.footer.icon_url:
                    html_embed += f'<img src="{embed.footer.icon_url}" alt="footer icon">'
                
                footer_text_processed = ""
                if embed.footer and embed.footer.text:
                    footer_text_processed = process_text_for_html(embed.footer.text, message)

                if embed.timestamp:
                    if footer_text_processed:
                        footer_text_processed += f' • {embed.timestamp}'
                    else:
                        footer_text_processed = str(embed.timestamp)

                html_embed += f'<span>{footer_text_processed}</span>'
                html_embed += '</div>'
            
            html_embed += '</div>'

            if embed.thumbnail and embed.thumbnail.url:
                html_embed += f'<img src="{embed.thumbnail.url}" alt="thumbnail" class="embed-thumbnail">'
            
            html_embed += '</div>'
            html_embeds.append(html_embed)
            
        return "\n".join(text_embeds), "\n".join(html_embeds)

    async def execute_dump():
        dump_button.loading = True
        status_text.content = "Status: Validating channel..."

        try:
            if not server_id_input.value:
                status_text.content = "Status: Error - No server ID provided"
                dump_tab.toast(type="ERROR", title="Error", description="Please enter a server ID")
                return

            if not channel_id_input.value:
                status_text.content = "Status: Error - No channel ID provided"
                dump_tab.toast(type="ERROR", title="Error", description="Please enter a channel ID")
                return

            server_id = int(server_id_input.value)
            channel_id = int(channel_id_input.value)
            limit_val = int(limit_input.value) if limit_input.value else None

            await dump(None, server_id, channel_id, create_html_toggle.checked,
                      limit_val, attachments_only_toggle.checked, save_attachments_toggle.checked)
        except ValueError:
            status_text.content = "Status: Error - Invalid ID format"
            dump_tab.toast(type="ERROR", title="Error", description="Invalid server or channel ID format")
        except Exception as e:
            status_text.content = f"Status: Error - {str(e)}"
            dump_tab.toast(type="ERROR", title="Error", description=str(e))
        finally:
            dump_button.loading = False

    async def execute_dmdump():
        dmdump_button.loading = True
        status_text.content = "Status: Dumping DM/Group chat..."

        try:
            if not user_id_input.value:
                status_text.content = "Status: Error - No user/group ID provided"
                dump_tab.toast(type="ERROR", title="Error", description="Please enter a user or group ID")
                dmdump_button.loading = False
                return

            user_id = int(user_id_input.value)
            limit_val = int(limit_input.value) if limit_input.value else None

            is_group = False
            is_user = False
            channel = bot.get_channel(user_id)
            
            if channel and isinstance(channel, discord.GroupChannel):
                is_group = True
            elif channel and isinstance(channel, discord.DMChannel):
                 is_user = True
            else:
                try:
                    user = await bot.fetch_user(user_id)
                    if user:
                        is_user = True
                except (discord.NotFound, discord.HTTPException):
                    pass


            if is_group:
                await groupdump(None, user_id, create_html_toggle.checked,
                        limit_val, attachments_only_toggle.checked, save_attachments_toggle.checked)
            elif is_user:
                await dmdump(None, user_id, create_html_toggle.checked,
                            limit_val, attachments_only_toggle.checked, save_attachments_toggle.checked)
            else:
                status_text.content = "Status: User or group chat not found"
                dump_tab.toast(type="ERROR", title="Error", description="User or group chat not found")

        except Exception as e:
            status_text.content = f"Status: Error - {str(e)}"
            dump_tab.toast(type="ERROR", title="Error", description=str(e))
        finally:
            dmdump_button.loading = False
    
    async def execute_serverdump():
        serverdump_button.loading = True
        status_text.content = "Status: Dumping server..."

        try:
            if not server_id_input.value:
                status_text.content = "Status: Error - No server ID provided"
                dump_tab.toast(type="ERROR", title="Error", description="Please enter a server ID")
                return

            server_id = int(server_id_input.value)
            limit_val = int(limit_input.value) if limit_input.value else None

            await serverdump(None, server_id, limit_val,
                           attachments_only_toggle.checked, save_attachments_toggle.checked, create_html_toggle.checked)
        except ValueError:
            status_text.content = "Status: Error - Invalid server ID"
            dump_tab.toast(type="ERROR", title="Error", description="Invalid server ID format")
        except Exception as e:
            status_text.content = f"Status: Error - {str(e)}"
            dump_tab.toast(type="ERROR", title="Error", description=str(e))
        finally:
            serverdump_button.loading = False
    
    def create_dump_folders():
        base_dir = getDataPath() if callable(globals().get("getDataPath")) else os.path.dirname(sys.executable)
        dumps_dir = os.path.join(base_dir, "dumps")
        
        if not os.path.exists(dumps_dir):
            os.makedirs(dumps_dir)
            
        servers_dir = os.path.join(dumps_dir, "servers")
        dms_dir = os.path.join(dumps_dir, "dms")
        groups_dir = os.path.join(dumps_dir, "groups")
        
        for folder in [servers_dir, dms_dir, groups_dir]:
            if not os.path.exists(folder):
                os.makedirs(folder)
                
        return {
            "main": dumps_dir,
            "servers": servers_dir,
            "dms": dms_dir,
            "groups": groups_dir
        }

    def fix_filename(name):
        invalid_chars = ['<', '>', ':', '"', '/', '\\', '|', '?', '*']
        
        for char in invalid_chars:
            name = name.replace(char, '_')
            
        fix = ""
        for char in name:
            if ord(char) < 32 or ord(char) > 126:
                fix += '_'
            else:
                fix += char
                
        fix = fix.strip('. ')
        
        if not fix:
            fix = "unnamed"
            
        return fix

    def open_dumps_folder():
        try:
            folders = create_dump_folders()
            dumps_dir = folders["main"]
            
            if os.path.exists(dumps_dir):
                os.startfile(dumps_dir)
                dump_tab.toast(type="INFO", title="Folder Opened", description=f"Dumps folder opened: {dumps_dir}")
            else:
                dump_tab.toast(type="ERROR", title="Error", description=f"Dumps folder does not exist: {dumps_dir}")
        except Exception as e:
            dump_tab.toast(type="ERROR", title="Error", description=f"Could not open dumps folder: {str(e)}")

    # ---- Create UI elements ----
    dump_tab = Tab(name="Reworked Dump", title="Reworked Dump", icon="cloud")
    container = dump_tab.create_container(type="rows")
    
    # ---- Main card ----
    main_card = container.create_card(height="full", width="full", gap=4)
    main_card.create_ui_element(UI.Text, content="Reworked Dump", size="xl", weight="bold")
    
    # ---- Server and channel inputs ----
    server_channel_group = main_card.create_group(type="columns", gap=3, full_width=True)
    server_items = []
    for guild in bot.guilds:
        server_items.append({
            "id": str(guild.id),
            "title": f"{guild.name} ({guild.id})"
        })
    
    server_id_input = server_channel_group.create_ui_element(
        UI.Input,
        label="Server ID",
        placeholder="Enter server ID",
        show_clear_button=True,
        onInput=check_server_id,
        full_width=True
    )
    
    channel_id_input = server_channel_group.create_ui_element(
        UI.Input,
        label="Channel ID (for channel dump)",
        placeholder="Enter channel or thread ID",
        show_clear_button=True,
        onInput=check_channel_id,
        full_width=True
    )       
    # ---- User input for DM dump ----
    user_group = main_card.create_group(type="columns", gap=3, full_width=True)
    user_id_input = user_group.create_ui_element(
        UI.Input, 
        label="User/Group ID (for DM or Group chat dump)", 
        placeholder="Enter user ID or group chat ID", 
        show_clear_button=True,
        onInput=check_user_id,
        full_width=True
    )
    
    limit_input = user_group.create_ui_element(
        UI.Input, 
        label="Message Limit (optional)", 
        placeholder="Number of messages to fetch", 
        show_clear_button=True,
        onInput=check_limit,
        full_width=True
    )
    
    options_group = main_card.create_group(type="columns", gap=3, full_width=True)
    
    create_html_toggle = options_group.create_ui_element(
        UI.Toggle, 
        label="Create HTML Output", 
        checked=False
    )
    
    attachments_only_toggle = options_group.create_ui_element(
        UI.Toggle, 
        label="Attachments Only", 
        checked=False
    )

    save_attachments_toggle = options_group.create_ui_element(
        UI.Toggle,
        label="Save Attachments",
        checked=False
    )
    
    attachment_types = [
        {"id": "image", "title": "Images"},
        {"id": "video", "title": "Videos"},
        {"id": "audio", "title": "Audio"},
        {"id": "text", "title": "Text Files"},
        {"id": "application", "title": "Applications/Documents"},
        {"id": "rar", "title": "RAR Files"},
        {"id": "zip", "title": "ZIP Files"}
    ]
    
    def update_attachment_filter_selection(selected: list):
        nonlocal selected_attachment_filters
        selected_attachment_filters = selected


    attachment_type_select = options_group.create_ui_element(
        UI.Select,
        label="Attachment Filter",
        items=attachment_types,
        mode="multiple",  
        onChange=update_attachment_filter_selection,
        full_width=True
    )
    
    buttons_group = main_card.create_group(type="columns", gap=3, full_width=True)
    
    dump_button = buttons_group.create_ui_element(
        UI.Button, 
        label="Dump Channel", 
        disabled=True, 
        full_width=False, 
        color="primary",
        onClick=execute_dump
    )
    
    dmdump_button = buttons_group.create_ui_element(
        UI.Button, 
        label="Dump DM/Group", 
        disabled=True, 
        full_width=False, 
        color="primary",
        onClick=execute_dmdump
    )
    
    serverdump_button = buttons_group.create_ui_element(
        UI.Button, 
        label="Dump Server", 
        disabled=True, 
        full_width=False, 
        color="primary",
        onClick=execute_serverdump
    )
    
    open_folder_button = buttons_group.create_ui_element(
        UI.Button,
        label="Open Dumps Folder",
        disabled=False,
        full_width=False,
        color="primary",
        onClick=open_dumps_folder
    )

    status_text = main_card.create_ui_element(
        UI.Text,
        content="Status: Ready",
        color="var(--text-muted)"
    )

    # ---- Original Command Functions (Modified for UI) ----
    async def dump(ctx, server_id: int, channel_id: int, create_html: bool = False, limit: int = None, attachments_only: bool = False, save_attachments: bool = False):
        guild = bot.get_guild(server_id)
        if not guild:
            status_text.content = "Status: Server not found"
            dump_tab.toast(type="ERROR", title="Error", description="Server not found")
            return

        channel = guild.get_channel(channel_id)
        if not channel:
            try:
                channel = await bot.fetch_channel(channel_id)
            except (discord.NotFound, discord.Forbidden):
                channel = None
        

        if not channel or channel.guild.id != guild.id or not isinstance(channel, (discord.TextChannel, discord.Thread)):
            status_text.content = "Status: Channel/Thread not found"
            dump_tab.toast(type="ERROR", title="Error", description="Could not find a valid text channel or thread with that ID in the specified server.")
            return

        type_extensions = {
            "image": ["png", "jpg", "jpeg", "gif", "webp", "bmp", "tiff"],
            "video": ["mp4", "webm", "mov", "avi", "mkv", "flv", "wmv", "m4v"],
            "audio": ["mp3", "wav", "ogg", "flac", "m4a", "aac"],
            "text": ["txt", "md", "log", "json", "xml", "csv", "html", "css", "js"],
            "application": ["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "pub", "odt","ods", "odp", "rtf",
            "py", "pyw", "mjs", "cjs", "java", "class", "jar", "c", "cpp", "cc", "cxx", "h", "cs", "rb", "php", "phtml", "go",
            "ts", "tsx", "htm", "jsx", "sql", "db"],
            "rar": ["rar"],
            "zip": ["zip", "7z", "gz", "tar"]
        }

        folders = create_dump_folders()
        safe_server_name = fix_filename(guild.name)
        safe_channel_name = fix_filename(channel.name)
        
        server_folder = os.path.join(folders["servers"], f"{safe_server_name} ({guild.id})")
        if not os.path.exists(server_folder):
            os.makedirs(server_folder)
        
        attachments_folder = os.path.join(server_folder, "attachments")
        if save_attachments and not os.path.exists(attachments_folder):
            os.makedirs(attachments_folder)
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        log_filename = f"{safe_channel_name}_{channel.id}_{timestamp}.txt"
        log_file_path = os.path.join(server_folder, log_filename)
        
        try:
            log_file = open(log_file_path, "w", encoding="utf-8")
        except Exception as e:
            status_text.content = f"Status: Error creating log file: {e}"
            dump_tab.toast(type="ERROR", title="Error", description=f"Error creating log file: {e}")
            return

        header_text = (
            f"{'='*60}\n"
            f"Chat Dump\n"
            f"{'='*60}\n"
            f"Server    : {guild.name} (ID: {guild.id})\n"
            f"Channel   : {channel.name} (ID: {channel.id})\n"
            f"Timestamp : {datetime.now()}\n"
            f"Filters   : Attachments Only = {attachments_only}, Attachment Type = {selected_attachment_filters}, Limit = {limit}, Save Attachments = {save_attachments}\n"
            f"{'-'*60}\n\n"
        )
        log_file.write(header_text)
        log_file.flush()

        html_content = []
        html_messages = []

        if create_html:
            html_filename = f"{safe_channel_name}_{channel.id}_{timestamp}.html"
            html_file_path = os.path.join(server_folder, html_filename)
            html_header = build_html_header(
                title=f"Chat Dump - {channel.name}",
                guild_info=f"Server: {guild.name} (ID: {guild.id})",
                channel_info=f"Channel: {channel.name} (ID: {channel.id})"
            )
            html_content = [html_header]
            html_messages = []

        processed = 0
        dumped = 0

        try:
            async for message in channel.history(limit=limit, oldest_first=False):
                processed += 1
                
                if selected_attachment_filters:
                    if not message.attachments:
                        continue
                    
                    has_matching_attachment = any(
                        any(f in type_extensions and os.path.splitext(att.filename.lower())[1][1:] in type_extensions.get(f, [])
                            for f in selected_attachment_filters)
                        for att in message.attachments
                    )
                    
                    if not has_matching_attachment:
                        continue

                elif attachments_only and not message.attachments:
                    continue
                
                processed_content = process_mentions(message.content, message)
                text_embeds, html_embeds = process_embeds(message)

                msg_block = (
                    f"Message ID : {message.id}\n"
                    f"Time       : {message.created_at}\n"
                    f"Author     : {message.author} (ID: {message.author.id})\n"
                    f"Content    :\n\n"
                    f"{processed_content if processed_content else ''}\n\n"
                )
                
                if message.reference:
                    reply_info = ""
                    try:
                        if message.reference.resolved:
                            replied = message.reference.resolved
                        else:
                            replied = await dm_channel.fetch_message(message.reference.message_id)
                        
                        replied_content = process_mentions(replied.content, replied)
                        
                        reply_info += "Replying to:\n"
                        reply_info += f"    Message ID : {replied.id}\n"
                        reply_info += f"    Author     : {replied.author} (ID: {replied.author.id})\n"
                        reply_info += f"    Content    :\n"
                        reply_info += f"        {replied_content if replied_content else ''}\n"
                    except Exception:
                        reply_info += "Replying to: [Could not fetch referenced message]\n"
                    msg_block += reply_info
                
                if message.attachments:
                    att_block = "Attachments:\n"
                    for att in message.attachments:
                        should_process_att = True
                        if selected_attachment_filters:
                            file_ext = os.path.splitext(att.filename.lower())[1][1:]
                            is_match = any(
                                f in type_extensions and file_ext in type_extensions.get(f, []) 
                                for f in selected_attachment_filters
                            )
                            if not is_match:
                                should_process_att = False

                        if should_process_att:
                            att_block += f"    - {att.filename}: {att.url}\n"
                            if save_attachments:
                                try:
                                    _ , ext = os.path.splitext(att.filename)
                                    new_filename = f"{uuid.uuid4()}{ext}"
                                    file_path = os.path.join(attachments_folder, new_filename)
                                    await att.save(file_path)
                                except Exception as e:
                                    error_msg = f"Failed to save {att.filename}: {e}"
                                    att_block += f"      [ERROR: {error_msg}]\n"
                                    status_text.content = f"Status: Error - {error_msg}"
                                    dump_tab.toast(type="ERROR", title="Attachment Error", description=error_msg)
                    
                    msg_block += att_block
                else:
                    msg_block += "Attachments: [None]\n"
                
                if text_embeds:
                    msg_block += text_embeds + "\n"

                msg_block += f"\n{'-'*60}\n\n"
                log_file.write(msg_block)
                log_file.flush()
                dumped += 1

                if create_html:
                    try:
                        avatar_url = message.author.avatar.url
                    except Exception:
                        avatar_url = "https://cdn.discordapp.com/embed/avatars/0.png"
                    
                    html_content_text = process_text_for_html(message.content, message).replace("\n", "<br>")
                    
                    html_msg = f"""<div class="message">
            <img src="{avatar_url}" alt="avatar" class="avatar">
            <div class="msg-content">
                <div class="meta">
                <strong>{process_text_for_html(message.author.display_name, message)}</strong> <span>({message.author.id})</span> • {message.created_at} • ID: {message.id}
                </div>
                <div class="content">{html_content_text if html_content_text.strip() else ''}</div>
            """
                    if message.reference:
                        reply_html = "<div class=\"reply\">"
                        try:
                            replied = message.reference.resolved or await channel.fetch_message(message.reference.message_id)
                            replied_content_processed = process_text_for_html(replied.content, replied).replace("\n", "<br>")

                            reply_html += (
                                f"<strong>Replying to {process_text_for_html(replied.author.display_name, replied)} (ID: {replied.author.id}):</strong><br>"
                                f"{replied_content_processed if replied_content_processed.strip() else ''}"
                            )
                        except Exception:
                            reply_html += "<em>Could not fetch referenced message</em>"
                        reply_html += "</div>"
                        html_msg += reply_html
                    
                    if html_embeds:
                        html_msg += "".join(html_embeds)

                    if message.attachments:
                        att_html = "<div class=\"attachments\"><strong>Attachments:</strong><br>"
                        for att in message.attachments:
                            should_process_att_html = True
                            if selected_attachment_filters:
                                file_ext = os.path.splitext(att.filename.lower())[1][1:]
                                is_match = any(
                                    f in type_extensions and file_ext in type_extensions[f] 
                                    for f in selected_attachment_filters
                                )
                                if not is_match:
                                    should_process_att_html = False
                            
                            if should_process_att_html:
                                content_type = getattr(att, 'content_type', '').lower()

                                if content_type.startswith('image/'):
                                    att_html += f'''<div class="attachment">
                                        <a href="{att.url}" target="_blank" title="Click to open full image: {att.filename}">
                                            <img src="{att.url}" alt="{att.filename}" style="max-width: 500px; max-height: 400px; border-radius: 5px;">
                                        </a>
                                    </div>'''
                                elif content_type.startswith('video/'):
                                    att_html += f'''<div class="attachment">
                                        <video controls style="max-width: 500px;">
                                            <source src="{att.url}" type="{content_type}">
                                            Your browser does not support the video tag.
                                        </video>
                                        <div><a href="{att.url}" target="_blank">{att.filename}</a></div>
                                    </div>'''
                                elif content_type.startswith('audio/'):
                                    att_html += f'''<div class="attachment">
                                        <audio controls style="width: 100%; max-width: 500px;">
                                            <source src="{att.url}" type="{content_type}">
                                            Your browser does not support the audio tag.
                                        </audio>
                                        <div><a href="{att.url}" target="_blank">{att.filename}</a></div>
                                    </div>'''
                                else:
                                    att_html += f'''<div class="attachment">
                                        <a href="{att.url}" target="_blank">{att.filename}</a>
                                    </div>'''
                        att_html += "</div>"
                        html_msg += att_html
                    
                    html_msg += "</div></div>"
                    html_messages.append(html_msg)

        except Exception as e:
            log_file.write(f"\nERROR processing messages: {e}\n")
            log_file.flush()
            status_text.content = f"Status: Error - {e}"
            dump_tab.toast(type="ERROR", title="Error", description=str(e))
            log_file.close()
            return

        footer_text = (
            f"\n{'='*60}\n"
            f"Dump Complete\n"
            f"Total messages processed: {processed}\n"
            f"Total messages dumped   : {dumped}\n"
            f"{'='*60}\n"
        )
        log_file.write(footer_text)
        log_file.flush()
        log_file.close()

        if create_html:
            html_content.extend(reversed(html_messages))
            html_content.append(build_html_footer(processed, dumped))
            html_full = "\n".join(html_content)
            try:
                with open(html_file_path, "w", encoding="utf-8") as html_file:
                    html_file.write(html_full)
            except Exception as e:
                status_text.content = f"Status: Error creating HTML dump: {e}"
                dump_tab.toast(type="ERROR", title="Error", description=f"Error creating HTML dump: {e}")
                return
            dump_tab.toast(type="SUCCESS", title="Dump Complete", description="Text and HTML dumps saved successfully")
            status_text.content = "Text and HTML dumps saved successfully"
        else:
            dump_tab.toast(type="SUCCESS", title="Dump Complete", description="Text dump saved successfully")
            status_text.content = "Text dump saved successfully"

    # ---- DM Dump ----
    async def dmdump(ctx, user_id: int, create_html: bool = False, limit: int = None, attachments_only: bool = False, save_attachments: bool = False):
        try:
            user = await bot.fetch_user(user_id)
            if not user:
                status_text.content = "Status: User not found"
                dump_tab.toast(type="ERROR", title="Error", description="User not found")
                return
            dm_channel = user.dm_channel or await user.create_dm()
        except Exception as e:
            status_text.content = f"Status: Error opening DM channel: {e}"
            dump_tab.toast(type="ERROR", title="Error", description=f"Error opening DM channel: {e}")
            return

        folders = create_dump_folders()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        safe_username = fix_filename(user.display_name)
        
        user_folder = os.path.join(folders["dms"], f"{safe_username} ({user.id})")
        if not os.path.exists(user_folder):
            os.makedirs(user_folder)

        attachments_folder = os.path.join(user_folder, "attachments")
        if save_attachments and not os.path.exists(attachments_folder):
            os.makedirs(attachments_folder)
            
        log_file_path = os.path.join(user_folder, f"{safe_username}_{user.id}_{timestamp}.txt")
        
        try:
            log_file = open(log_file_path, "w", encoding="utf-8")
        except Exception as e:
            status_text.content = f"Status: Error creating log file: {e}"
            return

        header_text = (
            f"{'='*60}\n"
            f"DM Chat Dump\n"
            f"{'='*60}\n"
            f"User      : {user} (ID: {user.id})\n"
            f"Timestamp : {datetime.now()}\n"
            f"Filters   : Attachments Only = {attachments_only}, Save Attachments = {save_attachments}\n"
            f"{'-'*60}\n\n"
        )
        log_file.write(header_text)
        log_file.flush()

        html_content = []
        html_messages = []
        if create_html:
            html_file_path = os.path.join(user_folder, f"{safe_username}_{user.id}_{timestamp}.html")
            html_header = build_html_header(
                title=f"DM Chat Dump - {user.display_name}",
                guild_info=f"User: {user} (ID: {user.id})",
                channel_info="Direct Message"
            )
            html_content.append(html_header)

        type_extensions = {
            "image": ["png", "jpg", "jpeg", "gif", "webp", "bmp", "tiff"],
            "video": ["mp4", "webm", "mov", "avi", "mkv", "flv", "wmv", "m4v"],
            "audio": ["mp3", "wav", "ogg", "flac", "m4a", "aac"],
            "text": ["txt", "md", "log", "json", "xml", "csv", "html", "css", "js"],
            "application": ["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "pub", "odt","ods", "odp", "rtf",
            "py", "pyw", "mjs", "cjs", "java", "class", "jar", "c", "cpp", "cc", "cxx", "h", "cs", "rb", "php", "phtml", "go",
            "ts", "tsx", "htm", "jsx", "sql", "db"],
            "rar": ["rar"],
            "zip": ["zip", "7z", "gz", "tar"]
        }
        
        processed = 0
        dumped = 0

        try:
            async for message in dm_channel.history(limit=limit, oldest_first=False):
                processed += 1
                
                if selected_attachment_filters:
                    if not message.attachments:
                        continue
                    if not any(any(f in type_extensions and os.path.splitext(att.filename.lower())[1][1:] in type_extensions.get(f, []) for f in selected_attachment_filters) for att in message.attachments):
                        continue
                elif attachments_only and not message.attachments:
                    continue
                
                processed_content_for_txt = process_mentions(message.content, message)
                text_embeds, html_embeds = process_embeds(message)

                msg_block = (
                    f"Message ID : {message.id}\n"
                    f"Time       : {message.created_at}\n"
                    f"Author     : {message.author} (ID: {message.author.id})\n"
                    f"Content    :\n{processed_content_for_txt if processed_content_for_txt else ''}\n\n"
                )
                log_file.write(msg_block)
                dumped += 1

                if create_html:
                    try:
                        avatar_url = message.author.avatar.url
                    except:
                        avatar_url = "https://cdn.discordapp.com/embed/avatars/0.png"
                    
                    html_content_text = process_text_for_html(message.content, message).replace("\n", "<br>")
                    
                    html_msg = f"""<div class="message">
                        <img src="{avatar_url}" alt="avatar" class="avatar">
                        <div class="msg-content">
                            <div class="meta">
                            <strong>{process_text_for_html(message.author.display_name, message)}</strong> <span>({message.author.id})</span> • {message.created_at} • ID: {message.id}
                            </div>
                            <div class="content">{html_content_text if html_content_text.strip('<br>') else ''}</div>
                    """
                    if message.reference and message.reference.message_id:
                        reply_html = "<div class=\"reply\">"
                        try:
                            replied = message.reference.resolved or await dm_channel.fetch_message(message.reference.message_id)
                            replied_content_processed = process_text_for_html(replied.content, replied).replace("\n", "<br>")
                            reply_html += (
                                f"<strong>Replying to {process_text_for_html(replied.author.display_name, replied)} (ID: {replied.author.id}):</strong><br>"
                                f"{replied_content_processed if replied_content_processed.strip('<br>') else ''}"
                            )
                        except Exception:
                            reply_html += "<em>Could not fetch referenced message</em>"
                        reply_html += "</div>"
                        html_msg += reply_html
                    
                    if html_embeds:
                        html_msg += "".join(html_embeds)

                    if message.attachments:
                        att_html = "<div class=\"attachments\"><strong>Attachments:</strong><br>"
                        for att in message.attachments:
                            should_process_att_html = False
                            if not selected_attachment_filters:
                                should_process_att_html = True
                            else:
                                file_ext = os.path.splitext(att.filename.lower())[1][1:]
                                if any(f in type_extensions and file_ext in type_extensions.get(f, []) for f in selected_attachment_filters):
                                    should_process_att_html = True
                            
                            if should_process_att_html:
                                content_type = getattr(att, 'content_type', '').lower()
                                if content_type.startswith('image/'):
                                    att_html += f'''<div class="attachment"><a href="{att.url}" target="_blank" title="Click to open full image: {att.filename}"><img src="{att.url}" alt="{att.filename}" style="max-width: 500px; max-height: 400px; border-radius: 5px;"></a></div>'''
                                elif content_type.startswith('video/'):
                                    att_html += f'''<div class="attachment"><video controls style="max-width: 500px;"><source src="{att.url}" type="{content_type}">Your browser does not support the video tag.</video><div><a href="{att.url}" target="_blank">{att.filename}</a></div></div>'''
                                elif content_type.startswith('audio/'):
                                    att_html += f'''<div class="attachment"><audio controls style="width: 100%; max-width: 500px;"><source src="{att.url}" type="{content_type}">Your browser does not support the audio tag.</audio><div><a href="{att.url}" target="_blank">{att.filename}</a></div></div>'''
                                else:
                                    att_html += f'''<div class="attachment"><a href="{att.url}" target="_blank">{att.filename}</a></div>'''
                        att_html += "</div>"
                        html_msg += att_html
                    
                    html_msg += "</div></div>"
                    html_messages.append(html_msg)

        except Exception as e:
            log_file.write(f"\nERROR processing messages: {e}\n")
        finally:
            log_file.close()

        if create_html:
            html_content.extend(reversed(html_messages))
            html_content.append(build_html_footer(processed, dumped))
            with open(html_file_path, "w", encoding="utf-8") as f:
                f.write("\n".join(html_content))

        status_text.content = "DM dump complete."
        dump_tab.toast(type="SUCCESS", title="DM Dump Complete", description="Dump saved successfully.")

    # ---- Group Chat Dump ----
    async def groupdump(ctx, group_id: int, create_html: bool = False, limit: int = None, attachments_only: bool = False, save_attachments: bool = False):
        try:
            channel = await bot.fetch_channel(group_id)
            if not hasattr(channel, 'recipients'):
                status_text.content = "Status: ID does not belong to a group chat."
                return
        except Exception as e:
            status_text.content = f"Status: Error fetching group chat: {e}"
            return

        folders = create_dump_folders()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        group_name = channel.name if channel.name else f"Group_{channel.id}"
        safe_group_name = fix_filename(group_name)
        
        group_folder = os.path.join(folders["groups"], f"{safe_group_name} ({channel.id})")
        if not os.path.exists(group_folder): os.makedirs(group_folder)

        attachments_folder = os.path.join(group_folder, "attachments")
        if save_attachments and not os.path.exists(attachments_folder): os.makedirs(attachments_folder)
            
        log_file_path = os.path.join(group_folder, f"{safe_group_name}_{channel.id}_{timestamp}.txt")
        log_file = open(log_file_path, "w", encoding="utf-8")
            
        recipients_str = ", ".join([f"{user.display_name}" for user in channel.recipients])
        header_text = (
            f"{'='*60}\n"
            f"Group Chat Dump\n"
            f"{'='*60}\n"
            f"Group     : {group_name} (ID: {channel.id})\n"
            f"Members   : {recipients_str}\n"
            f"Timestamp : {datetime.now()}\n"
            f"{'-'*60}\n\n"
        )
        log_file.write(header_text)

        html_content, html_messages = [], []
        if create_html:
            html_file_path = os.path.join(group_folder, f"{safe_group_name}_{channel.id}_{timestamp}.html")
            html_header = build_html_header(
                title=f"Group Chat Dump - {group_name}",
                guild_info=f"Group ID: {channel.id}",
                channel_info=f"Members: {recipients_str}"
            )
            html_content.append(html_header)

        type_extensions = {
            "image": ["png", "jpg", "jpeg", "gif", "webp"], "video": ["mp4", "webm", "mov"],
            "audio": ["mp3", "wav", "ogg"], "text": ["txt", "md", "log"],
            "application": ["pdf", "doc", "docx"], "rar": ["rar"], "zip": ["zip"]
        }
        
        processed, dumped = 0, 0
        try:
            async for message in channel.history(limit=limit, oldest_first=False):
                processed += 1

                if selected_attachment_filters:
                    if not message.attachments:
                        continue
                    if not any(any(f in type_extensions and os.path.splitext(att.filename.lower())[1][1:] in type_extensions.get(f, []) for f in selected_attachment_filters) for att in message.attachments):
                        continue
                elif attachments_only and not message.attachments:
                    continue

                processed_content_for_txt = process_mentions(message.content, message)
                text_embeds, html_embeds = process_embeds(message)
                
                msg_block = (
                    f"Message ID : {message.id}\n"
                    f"Time       : {message.created_at}\n"
                    f"Author     : {message.author} (ID: {message.author.id})\n"
                    f"Content    :\n{processed_content_for_txt if processed_content_for_txt else ''}\n\n"
                )
                log_file.write(msg_block)
                dumped += 1

                if create_html:
                    try:
                        avatar_url = message.author.avatar.url
                    except:
                        avatar_url = "https://cdn.discordapp.com/embed/avatars/0.png"
                    
                    html_content_text = process_text_for_html(message.content, message).replace("\n", "<br>")
                    
                    html_msg = f"""<div class="message">
                        <img src="{avatar_url}" alt="avatar" class="avatar">
                        <div class="msg-content">
                            <div class="meta">
                            <strong>{process_text_for_html(message.author.display_name, message)}</strong> <span>({message.author.id})</span> • {message.created_at} • ID: {message.id}
                            </div>
                            <div class="content">{html_content_text if html_content_text.strip('<br>') else ''}</div>
                    """
                    if message.reference and message.reference.message_id:
                        reply_html = "<div class=\"reply\">"
                        try:
                            replied = message.reference.resolved or await dm_channel.fetch_message(message.reference.message_id)
                            replied_content_processed = process_text_for_html(replied.content, replied).replace("\n", "<br>")
                            reply_html += (
                                f"<strong>Replying to {process_text_for_html(replied.author.display_name, replied)} (ID: {replied.author.id}):</strong><br>"
                                f"{replied_content_processed if replied_content_processed.strip('<br>') else ''}"
                            )
                        except Exception:
                            reply_html += "<em>Could not fetch referenced message</em>"
                        reply_html += "</div>"
                        html_msg += reply_html
                    
                    if html_embeds:
                        html_msg += "".join(html_embeds)

                    if message.attachments:
                        att_html = "<div class=\"attachments\"><strong>Attachments:</strong><br>"
                        for att in message.attachments:
                            should_process_att_html = False
                            if not selected_attachment_filters:
                                should_process_att_html = True
                            else:
                                file_ext = os.path.splitext(att.filename.lower())[1][1:]
                                if any(f in type_extensions and file_ext in type_extensions.get(f, []) for f in selected_attachment_filters):
                                    should_process_att_html = True
                            
                            if should_process_att_html:
                                content_type = getattr(att, 'content_type', '').lower()
                                if content_type.startswith('image/'):
                                    att_html += f'''<div class="attachment"><a href="{att.url}" target="_blank" title="Click to open full image: {att.filename}"><img src="{att.url}" alt="{att.filename}" style="max-width: 500px; max-height: 400px; border-radius: 5px;"></a></div>'''
                                elif content_type.startswith('video/'):
                                    att_html += f'''<div class="attachment"><video controls style="max-width: 500px;"><source src="{att.url}" type="{content_type}">Your browser does not support the video tag.</video><div><a href="{att.url}" target="_blank">{att.filename}</a></div></div>'''
                                elif content_type.startswith('audio/'):
                                    att_html += f'''<div class="attachment"><audio controls style="width: 100%; max-width: 500px;"><source src="{att.url}" type="{content_type}">Your browser does not support the audio tag.</audio><div><a href="{att.url}" target="_blank">{att.filename}</a></div></div>'''
                                else:
                                    att_html += f'''<div class="attachment"><a href="{att.url}" target="_blank">{att.filename}</a></div>'''
                        att_html += "</div>"
                        html_msg += att_html
                    
                    html_msg += "</div></div>"
                    html_messages.append(html_msg)

        except Exception as e:
            log_file.write(f"\nERROR: {e}\n")
        finally:
            log_file.close()

        if create_html:
            html_content.extend(reversed(html_messages))
            html_content.append(build_html_footer(processed, dumped))
            with open(html_file_path, "w", encoding="utf-8") as f:
                f.write("\n".join(html_content))

        status_text.content = "Group dump complete."
        dump_tab.toast(type="SUCCESS", title="Group Dump Complete", description="Dump saved successfully.")

    # ---- Dump for Servers ----
    async def serverdump(ctx, server_id: int, limit: int = None, attachments_only: bool = False, save_attachments: bool = False, create_html: bool = False):
        guild = bot.get_guild(server_id)
        if not guild:
            status_text.content = "Status: Server not found"
            dump_tab.toast(type="ERROR", title="Error", description="Server not found")
            return


        folders = create_dump_folders()
        safe_server_name = fix_filename(guild.name)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        server_dump_folder = os.path.join(folders["servers"], f"{safe_server_name}_{guild.id}_{timestamp}")
        os.makedirs(server_dump_folder, exist_ok=True)

        type_extensions = {
            "image": ["png", "jpg", "jpeg", "gif", "webp", "bmp", "tiff"],
            "video": ["mp4", "webm", "mov", "avi", "mkv", "flv", "wmv", "m4v"],
            "audio": ["mp3", "wav", "ogg", "flac", "m4a", "aac"],
            "text": ["txt", "md", "log", "json", "xml", "csv", "html", "css", "js"],
            "application": ["pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "pub", "odt","ods", "odp", "rtf",
            "py", "pyw", "mjs", "cjs", "java", "class", "jar", "c", "cpp", "cc", "cxx", "h", "cs", "rb", "php", "phtml", "go",
            "ts", "tsx", "htm", "jsx", "sql", "db"],
            "rar": ["rar"],
            "zip": ["zip", "7z", "gz", "tar"]
        }
        
        status_text.content = f"Dumping server {guild.name}... this may take a while."
        
        for channel in guild.text_channels:
            status_text.content = f"Dumping channel: #{channel.name}"
            try:
                channel_log_path = os.path.join(server_dump_folder, f"#{fix_filename(channel.name)}.txt")
                
                html_file_path = None
                html_content = []
                html_messages = []
                processed_count, dumped_count = 0, 0
                
                if create_html:
                    html_filename = f"#{fix_filename(channel.name)}.html"
                    html_file_path = os.path.join(server_dump_folder, html_filename)
                    html_header = build_html_header(
                        title=f"Chat Dump - {channel.name}",
                        guild_info=f"Server: {guild.name} (ID: {guild.id})",
                        channel_info=f"Channel: {channel.name} (ID: {channel.id})"
                    )
                    html_content.append(html_header)

                with open(channel_log_path, "w", encoding="utf-8") as log_file:
                    log_file.write(f"--- DUMP OF CHANNEL: #{channel.name} (ID: {channel.id}) ---\n\n")
                    
                    async for message in channel.history(limit=limit, oldest_first=False):
                        processed_count += 1
                        
                        if selected_attachment_filters:
                            if not message.attachments:
                                continue
                            if not any(any(f in type_extensions and os.path.splitext(att.filename.lower())[1][1:] in type_extensions.get(f, []) for f in selected_attachment_filters) for att in message.attachments):
                                continue
                        elif attachments_only and not message.attachments:
                            continue
                        
                        dumped_count += 1
                        processed_content = process_mentions(message.content, message)
                        msg_block = (
                            f"[{message.created_at.strftime('%Y-%m-%d %H:%M:%S')}] {message.author} ({message.author.id}):\n"
                            f"{processed_content if processed_content else '[No Content]'}\n"
                        )
                        
                        if message.attachments:
                            att_list = []
                            for att in message.attachments:
                                should_add = not selected_attachment_filters or any(f in type_extensions and os.path.splitext(att.filename.lower())[1][1:] in type_extensions.get(f, []) for f in selected_attachment_filters)
                                if should_add:
                                    att_list.append(f"  > Attachment: {att.filename} ({att.url})")
                            if att_list:
                                msg_block += "\n".join(att_list) + "\n"

                        msg_block += "-"*60 + "\n"
                        log_file.write(msg_block)

                        if create_html:
                            avatar_url = message.author.display_avatar.url
                            html_content_text = process_text_for_html(message.content, message).replace("\n", "<br>")
                            _, html_embeds = process_embeds(message)
                            
                            html_msg = f"""<div class="message">
                                <img src="{avatar_url}" alt="avatar" class="avatar">
                                <div class="msg-content">
                                    <div class="meta">
                                    <strong>{process_text_for_html(message.author.display_name, message)}</strong> <span>({message.author.id})</span> • {message.created_at} • ID: {message.id}
                                    </div>
                                    <div class="content">{html_content_text if html_content_text.strip() else ''}</div>"""

                            if html_embeds:
                                html_msg += "".join(html_embeds)
                            
                            if message.attachments:
                                att_html = "<div class=\"attachments\"><strong>Attachments:</strong><br>"
                                for att in message.attachments:
                                     if not selected_attachment_filters or any(f in type_extensions and os.path.splitext(att.filename.lower())[1][1:] in type_extensions.get(f, []) for f in selected_attachment_filters):
                                        content_type = getattr(att, 'content_type', '').lower()
                                        if content_type.startswith('image/'):
                                            att_html += f'''<div class="attachment"><a href="{att.url}" target="_blank"><img src="{att.url}" alt="{att.filename}" style="max-width: 500px; border-radius: 5px;"></a></div>'''
                                        elif content_type.startswith('video/'):
                                            att_html += f'''<div class="attachment"><video controls style="max-width: 500px;"><source src="{att.url}" type="{content_type}"></video><div><a href="{att.url}" target="_blank">{att.filename}</a></div></div>'''
                                        elif content_type.startswith('audio/'):
                                            att_html += f'''<div class="attachment"><audio controls style="width: 100%;"><source src="{att.url}" type="{content_type}"></audio><div><a href="{att.url}" target="_blank">{att.filename}</a></div></div>'''
                                        else:
                                            att_html += f'''<div class="attachment"><a href="{att.url}" target="_blank">{att.filename}</a></div>'''
                                att_html += "</div>"
                                html_msg += att_html

                            html_msg += "</div></div>"
                            html_messages.append(html_msg)

                if create_html and html_file_path:
                    html_content.extend(reversed(html_messages))
                    html_content.append(build_html_footer(processed_count, dumped_count))
                    with open(html_file_path, "w", encoding="utf-8") as html_file:
                        html_file.write("\n".join(html_content))

            except discord.Forbidden:
                with open(os.path.join(server_dump_folder, "_errors.txt"), "a", encoding="utf-8") as error_log:
                    error_log.write(f"Skipped channel {channel.name} (ID: {channel.id}) - No permissions\n")
                continue
            except Exception as e:
                with open(os.path.join(server_dump_folder, "_errors.txt"), "a", encoding="utf-8") as error_log:
                    error_log.write(f"Failed to dump channel {channel.name}: {e}\n")
                continue
                
        status_text.content = "Server dump complete."
        dump_tab.toast(type="SUCCESS", title="Server Dump Complete", description=f"All accessible channels from {guild.name} have been dumped.")

    dump_tab.render()
dump()