import discord
import requests
import json

@nightyScript(
    name="Advanced Invite Lookup",
    author="windowsed",
    description="Fetches comprehensive Discord server invite information with detailed analysis including boost data",
    usage="<p>invlook <invite_code>"
)
def advancedInviteLookupScript():
    @bot.command(
        name="invlook",
        description="Fetches comprehensive Discord server invite information",
        usage="<p>invlook <invite_code>"
    )
    async def inviteLookupHandler(ctx, *, invite: str):
        try:
            try:
                await ctx.message.delete()
            except Exception:
                pass

            invite_code = invite.strip().replace("https://", "").replace("http://", "")
            invite_code = invite_code.replace("discord.gg/", "").replace("discord.com/invite/", "")
            invite_code = invite_code.split("/")[-1].split("?")[0].strip()

            api_url = f"https://discord.com/api/v10/invites/{invite_code}"
            params = {"with_counts": "true", "with_expiration": "true"}
            headers = {"User-Agent": "DiscordBot (Advanced Invite Lookup, 1.0)"}

            response = await asyncio.to_thread(requests.get, api_url, params=params, headers=headers, timeout=10)

            if response.status_code == 200:
                data = response.json()
                guild_data = data.get("guild", {}) or {}
                inviter_data = data.get("inviter", {}) or {}
                channel_data = data.get("channel", {}) or {}

                server_name = guild_data.get("name", "Unknown Server")
                server_id = guild_data.get("id", "N/A")
                server_description = guild_data.get("description") or "No description available"
                server_icon = guild_data.get("icon")
                verification_level = guild_data.get("verification_level", 0)
                nsfw_level = guild_data.get("nsfw_level", 0)
                server_features = guild_data.get("features", []) or []

                premium_subscription_count = guild_data.get("premium_subscription_count", 0)
                premium_tier = guild_data.get("premium_tier", 0)

                inviter_username = inviter_data.get("username", "Unknown")
                inviter_discriminator = inviter_data.get("discriminator", "0000")
                inviter_id = inviter_data.get("id", "N/A")

                channel_name = channel_data.get("name", "Unknown Channel")
                channel_id = channel_data.get("id", "N/A")
                channel_type = channel_data.get("type", 0)

                online_members = data.get("approximate_presence_count", 0) or 0
                total_members = data.get("approximate_member_count", 0) or 0

                invite_code_clean = data.get("code", invite_code)
                invite_uses = data.get("uses", "N/A")
                invite_max_uses = data.get("max_uses", "N/A")
                invite_temporary = data.get("temporary", False)
                invite_expires_at = data.get("expires_at") or "Never"

                verification_levels = {
                    0: "None", 1: "Low", 2: "Medium", 3: "High", 4: "Very High"
                }
                nsfw_levels = {0: "Default", 1: "Explicit", 2: "Safe", 3: "Age Restricted"}
                channel_types = {
                    0: "Text Channel", 1: "DM", 2: "Voice Channel", 3: "Group DM",
                    4: "Category", 5: "News Channel", 10: "News Thread",
                    11: "Public Thread", 12: "Private Thread", 13: "Stage Channel",
                    14: "Directory", 15: "Forum"
                }
                boost_level_names = {0: "No Level", 1: "Level 1", 2: "Level 2", 3: "Level 3"}
                boost_emoji = {0: "🔹", 1: "✨", 2: "💎", 3: "👑"}.get(premium_tier, "🔹")
                activity_ratio = (online_members / total_members * 100) if total_members > 0 else 0
                inviter_display = f"{inviter_username}#{inviter_discriminator}" if inviter_discriminator not in ("0", "0000") else inviter_username

                server_icon_url = f"https://cdn.discordapp.com/icons/{server_id}/{server_icon}.png?size=256" if server_icon else None
                features_text = ", ".join(server_features) if server_features else "No special features enabled"

                message_content = f"""**{server_name}**
*{server_description}*

**🏢 Server Details**
- **Server ID:** `{server_id}`
- **Verification:** {verification_levels.get(verification_level, 'Unknown')} | **NSFW:** {nsfw_levels.get(nsfw_level, 'Unknown')}

**👥 Member Statistics**
- **Members:** {total_members:,} total / {online_members:,} online ({activity_ratio:.1f}% active)

**{boost_emoji} Boost Information**
- **Boosts:** {premium_subscription_count} boosts ({boost_level_names.get(premium_tier, 'Unknown')}, Tier {premium_tier}/3)

**📺 Channel & Invite**
- **Channel:** #{channel_name} (`{channel_id}`, {channel_types.get(channel_type, 'Unknown')})
- **Inviter:** {inviter_display} (`{inviter_id}`)
- **Code:** `{invite_code_clean}` | **Uses:** {invite_uses}/{invite_max_uses if invite_max_uses != 0 else '∞'} | **Expires:** {invite_expires_at} | **Temp:** {'Yes' if invite_temporary else 'No'}

**⭐ Server Features ({len(server_features)})**
```
{features_text}
```"""

                if "GUILD_TAGS" in server_features and data.get("profile"):
                    profile_tag = data["profile"].get("tag", "No tag available")
                    message_content += f"\n**🏷️ Server Tag:** {profile_tag}"

                await forwardEmbedMethod(
                    channel_id=ctx.channel.id,
                    content=message_content,
                    title=f"Discord Invite Analysis - {server_name}",
                    image=server_icon_url
                )
            elif response.status_code == 404:
                await forwardEmbedMethod(
                    channel_id=ctx.channel.id,
                    content=f"The invite code `{invite_code}` could not be found or has expired.",
                    title="Error: Invite Not Found"
                )
            elif response.status_code == 429:
                await forwardEmbedMethod(
                    channel_id=ctx.channel.id,
                    content="Too many requests made to Discord's API. Try again shortly.",
                    title="Rate Limit Exceeded"
                )
            else:
                await forwardEmbedMethod(
                    channel_id=ctx.channel.id,
                    content=f"Discord API returned status **{response.status_code}**.",
                    title="API Error"
                )
        except Exception as err:
            await ctx.send(f"❌ Invite lookup failed: `{err}`")

advancedInviteLookupScript()
