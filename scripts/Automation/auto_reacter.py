# Hello, first of all Thank you for downloading this script!⭐
# This script automatically reacts to messages containing 
# specific keywords with an emoji of your choice.
# Works in both servers and DMs.

# To use it simply setup step by step:
# 1) Choose your keywords and corresponding emojis (check examples)

# 2) Add server IDs to 'allowed_servers' to restrict 
# reactions to specific servers (line 38)

# 3) Set 'enable_dm' to True or False to allow or 
#  block reactions in DMs (line 39)

# 4) Run the script and enjoy! 
# Made with ❤️ by Flixer

import discord
import re

@nightyScript(
    name="Auto Reacter",
    author="Flixer",
    description="Automatically reacts to messages containing specific keywords with an emoji",
    usage="No commands, works in background (setup in the code to use)"
)
def auto_reacter():
    keyword_reactions = {
        "hello": "👋",  # Reacts with 👋 when "hello" is found in a message
        "nighty": "🌙",  
        "cool": "😎",  
        "duck": "<a:DuckShaker:1190305277048787134>",  # Custom  emoji supported
    }
    # Add server IDs where the bot should react
    allowed_servers = [123456789012345678, 9876543210987654321]  
    enable_dm = False  # Set to False to disable reactions in DMs

    @bot.listen("on_message")
    async def onAutoReacter(message):
        try:
            is_dm = message.guild is None
            if message.author != bot.user and ((is_dm and enable_dm) or (not is_dm and message.guild.id in allowed_servers)):
                content = message.content.lower()
                for keyword, emoji in keyword_reactions.items():
                    if keyword in content:
                        custom_emoji_match = re.match(r"<a?:\w+:(\d+)>", emoji)
                        if custom_emoji_match:
                            emoji_id = int(custom_emoji_match.group(1))
                            emoji = bot.get_emoji(emoji_id)
                        await message.add_reaction(emoji)
                        break 
        except Exception:
            pass

auto_reacter()