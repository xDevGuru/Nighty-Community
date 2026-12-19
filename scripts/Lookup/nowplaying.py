@nightyScript(
    name="Last.fm | Now Playing",
    author="angelminecraft2009",
    description="Displays current/recent track with album art",
    usage="<p>fm [username], <p>fmset <api_key> [username]"
)
def lastfm():
    import json
    from pathlib import Path
    import aiohttp
    import asyncio
    from urllib.parse import quote
    from discord import Embed

    BASE_DIR = Path(getScriptsPath()) / "json"
    CONFIG_FILE = BASE_DIR / "lastfm_config.json"
    BASE_DIR.mkdir(parents=True, exist_ok=True)

    # reads the config from disk if it exists
    def load_config():
        try:
            if CONFIG_FILE.exists():
                with open(CONFIG_FILE, "r") as f:
                    return json.load(f)
            return {}
        except Exception as e:
            print(f"Config error: {e}", type_="ERROR")  # good luck debugging this
            return {}

    def save_config(config):
        try:
            with open(CONFIG_FILE, "w") as f:
                json.dump(config, f, indent=4)
            return True
        except Exception as e:
            print(f"Config error: {e}", type_="ERROR")
            return False

    async def fetch_track_data(api_key, username):
        url = f"http://ws.audioscrobbler.com/2.0/?method=user.getrecenttracks&user={username}&api_key={api_key}&format=json&limit=1"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        if not data.get('recenttracks', {}).get('track'):
                            return None  # skill issue

                        track = data['recenttracks']['track'][0]

                        # get largest image (cope if none exists)
                        image_url = next(
                            (img['#text'] for img in reversed(track.get('image', [])) if img['#text']),
                            None
                        )
                        return {
                            'artist': track['artist']['#text'],
                            'track': track['name'],
                            'album': track.get('album', {}).get('#text', ''),
                            'now_playing': '@attr' in track and track['@attr'].get('nowplaying') == 'true',
                            'image_url': image_url,
                            'url': track.get('url', f'https://www.last.fm/user/{username}')
                        }
        except Exception as e:
            print(f"API error: {e}", type_="ERROR")  # rip
            return None

    # embeds the info into Discord, plain text is ass
    async def send_embed(ctx, track_data, username):
        status = "NOW PLAYING" if track_data['now_playing'] else "LAST PLAYED"
        title = f"{status} | {username}'s Last.fm"
        youtube_query = quote(f"{track_data['artist']} {track_data['track']}")

        content = (
            f"**Artist:** [{track_data['artist']}](https://www.last.fm/music/{quote(track_data['artist'])})\n"
            f"**Track:** {track_data['track']}\n"
            f"**Album:** {track_data['album']}\n\n"
            f"[Profile]({track_data['url']}) | "
            f"[YouTube Search](https://youtube.com/results?search_query={youtube_query})"
        )

        current_private = getConfigData().get("private", False)
        updateConfigData("private", False)
        try:
            await forwardEmbedMethod(
                channel_id=ctx.channel.id,
                content=content,
                title=title,
                image=track_data['image_url']
            )
        finally:
            updateConfigData("private", current_private)

    @bot.command(
        name="fm",
        aliases=["np"],
        usage="[username]",
        description="Show current/last track"
    )
    async def now_playing(ctx, *, args=""):
        await ctx.message.delete()

        config = load_config()
        if not config.get('api_key'):
            return await ctx.send("❌ API key not set. Use `<p>fmset API_KEY USERNAME`")  # read the docs bro

        username = args.strip() or config.get('username')
        if not username:
            return await ctx.send("❌ No username set. Use `<p>fmset API_KEY USERNAME`")

        msg = await ctx.send(f"🔍 Fetching data for {username}...")  # the illusion of progress
        track_data = await fetch_track_data(config['api_key'], username)

        if track_data:
            await msg.delete()
            await send_embed(ctx, track_data, username)
        else:
            await msg.edit(content="❌ Failed to fetch track data")

    @bot.command(
        name="fmset",
        usage="<api_key> <username>",
        description="Set Last.fm credentials"
    )
    async def set_config(ctx, *, args):
        await ctx.message.delete()
        parts = args.strip().split(maxsplit=1)

        if len(parts) < 2:
            # so stupid people understand
            return await ctx.send("Usage: `<p>fmset API_KEY USERNAME`")
        config = {
            'api_key': parts[0],
            'username': parts[1]
        }

        if save_config(config):
            await ctx.send(f"✅ Configured for @{parts[1]}")
        else:
            await ctx.send("❌ Failed to save config")  # skill issue

lastfm()
