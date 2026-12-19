@nightyScript(
    name="Roblox User Info",
    author="Dexy",
    description="Roblox Username Info Script",
    usage=".roblox <username>"
)
def robloxInfo():

    @bot.command(name="roblox", usage="<username>", description="Roblox user info")
    async def roblox(ctx, username: str):
        await ctx.message.delete()
        msg = await ctx.send("Getting information, please wait...")
        current_private = getConfigData().get("private")
        updateConfig("private", False)
        try:
            response = requests.post("https://users.roblox.com/v1/usernames/users", json={
                "usernames": [username],
                "excludeBannedUsers": "true"
            })

            data = response.json()

            if 'data' in data and data['data']:
                user_id = data['data'][0]['id']
                response = requests.get(f"https://users.roblox.com/v1/users/{user_id}")
                api = response.json()
                created_at = datetime.strptime(api.get('created', None), "%Y-%m-%dT%H:%M:%S.%fZ").strftime("%d %B %Y, at %H:%M:%S")
                
                await forwardEmbedMethod(
                    channel_id=ctx.channel.id, 
                    content=f"""Username: **{api.get('name', None)}**
ID: **{api.get('id', None)}**
Display name: **{api.get('displayName', None)}**
Description: **{api.get('description', None)}**
Created: **{created_at}**
Banned: **{api.get('isBanned', None)}**
External name: **{api.get('externalAppDisplayName', None)}**
Verified badge: **{api.get('hasVerifiedBadge', None)}**""", 
                    title="Roblox User Information"
                )
            else:
                await forwardEmbedMethod(
                    channel_id=ctx.channel.id, 
                    content="User not found", 
                    title="Roblox User Information"
                )
            updateConfig("private", current_private)
            await msg.delete()
        except Exception as e:
            print(str(e), type_="ERROR")

robloxInfo()