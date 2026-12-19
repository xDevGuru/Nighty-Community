@nightyScript(
    name="whatplatform",
    author="jagob",
    description="Script to find what platform a given user is on.", 
    usage=".whatplatform <user - if blank then yourself>"
)
def whatplatformcommand():
    def get_status_emoji(status):
        if status == discord.Status.online:
            return "🟢"  
        elif status == discord.Status.idle:
            return "🟠" 
        elif status == discord.Status.dnd:
            return "🔴" 
        elif status == discord.Status.invisible or status == discord.Status.offline:
            return "⚫" 
        else:
            return "⚪"  
    
    @bot.command()
    async def whatplatform(ctx, member: discord.Member = None):
        member = member or ctx.author
        
        if hasattr(member, 'status') and member.status != discord.Status.offline:
            platform_info = []
            
            if hasattr(member, 'desktop_status') and member.desktop_status != discord.Status.offline:
                emoji = get_status_emoji(member.desktop_status)
                platform_info.append(f"📟 Desktop: {emoji} {member.desktop_status}")
                
            if hasattr(member, 'web_status') and member.web_status != discord.Status.offline:
                emoji = get_status_emoji(member.web_status)
                platform_info.append(f"🌐 Web: {emoji} {member.web_status}")
                
            if hasattr(member, 'mobile_status') and member.mobile_status != discord.Status.offline:
                emoji = get_status_emoji(member.mobile_status)
                platform_info.append(f"📱 Mobile: {emoji} {member.mobile_status}")

            if platform_info:
                message = f"**{member.display_name}'s Platform Status**\n"
                message += "```\n"
                message += "\n".join(platform_info)
                message += "\n```"
            else:
                message = f"**{member.display_name}** is online but I can't determine their platform."
        else:
            message = f"**{member.display_name}** is offline. ⚫"
        
        await ctx.send(message)

        
whatplatformcommand()