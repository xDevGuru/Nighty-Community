@nightyScript(
        name="Show DM", 
        author="nes", 
        description="Show DMs in a toast notification", 
        usage="As soon as enabled, this will get to work"
)
def showDMToast():
    @bot.listen('on_message')
    async def showDM(message):
        if message.author == bot.user or not message.content or message.guild:
            return
        showToast(f"{message.author.name}: {message.clean_content}", url=message.jump_url, title="Direct Message", message=message)


showDMToast()