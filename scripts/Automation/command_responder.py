# Hello, first of all Thank you for downloading this script!⭐
# This script responds to commands
# run by other users with a message chosen by you, 
# works in DM aswell.
# Useful for sharing info to everyone, also make secret
# commands that only your friends may know.

# To use it simply setup step by step:
# 1) Choose your prefix at line 27 (different than nighty)
# 2) Make your triggers and responses (check examples)

# Note: there are 2 types of triggers:
#  1) General triggers: works everywhere DM and Channels
#  2) DM Only triggers: works only in DM.


# 3) You're done! Test it with your friends and enjoy! 
# Made with ❤️ by Flixer

@nightyScript(
    name="Commands Responder",
    author="Flixer",
    description="Responds to commands run by other users (channel and dms) with a message chosen by you",
    usage="No commands, works in background (setup in the code to use)"
)
def trigger_responder():
    prefix = "f!"  # choose any prefix 
    """ 
    (recommended to be different than Nighty's prefix)
    """
    
  
    general_triggers = [
    #first part is the trigger, 2nd part is the msg to send
        ["greet", "Hello! How can I help you?"], 
        ["credits", "script made with ❤️ by Flixer"]
    ]

    #first part is the trigger, 2nd part is the msg to send
    dm_only_triggers = [
        ["flixer_is_cool", "Ye i know right 🍿"]
    ]

    @bot.listen("on_message")
    async def onTriggerMessage(message):
        try:
            if message.author != bot.user:
                content = message.content.strip()

                if content.startswith(prefix):
                    content = content[len(prefix):].strip()
                    is_dm = isinstance(message.channel, discord.DMChannel)
                    for trigger, response in general_triggers:
                        if content == trigger:
                            await message.channel.send(response)
                            break
                    if is_dm:
                        for trigger, response in dm_only_triggers:
                            if content == trigger:
                                await message.channel.send(response)
                                break

        except Exception:
            pass

trigger_responder()



















































# If you found this, you're smart!