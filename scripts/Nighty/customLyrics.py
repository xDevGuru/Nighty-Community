@nightyScript(
    name="Lyrics Manager", 
    author="nes",
    description=r"Dynamic value {custom_lyrics} that cycles through the lyrics of your selected song on Spotify or YouTube.",
    usage="Custom UI"
)
def customLyricsManager():
    
    state = {"current_lyric": ""}

    def getLyric():
        return state["current_lyric"]
    
    addDRPCValue("custom_lyrics", getLyric)

    current_lyrics_task = None
    lyrics_progress_task = None
    lyrics_loop = True
    current_progress = 0
    current_song = None
    selected_service = "spotify"

    def startSongSearch():
        nonlocal selected_service
        sfv_searchbtn.loading = True
        if sfv_song_input.value:
            if selected_service == "spotify":
                songs = asyncio.run(spotifySongSearch(sfv_song_input.value, limit=10))
                if songs:
                    if songs.get("tracks"):
                        found_songs = [{"id": "select_song", "title": "Select song"}]
                        for song in songs["tracks"]["items"]:
                            found_songs.append({
                                "id": song["id"], 
                                "title": f'{song["artists"][0]["name"]} - {song["name"]}',
                                "name": song["name"],
                                "artist": song["artists"][0]["name"],
                                "album": song["album"]["name"],
                                "duration": song["duration_ms"] / 1000.0,
                                "iconUrl": song["album"]["images"][0]["url"],
                                "service": "spotify"
                            })
                    else:
                        if songs.get("status") == "error":
                            sfv_tab.toast(type="ERROR", title="Lyrics", description=songs.get("text"))
            elif selected_service == "youtube":
                video_search = SearchVideos(sfv_song_input.value, offset=1, mode="json", max_results=10)
                videos = json.loads(video_search.result())
                if videos.get("search_result"):
                    found_songs = [{"id": "select_song", "title": "Select song"}]
                    for video in videos["search_result"]:
                        found_songs.append({
                            "id": video["id"], 
                            "title": video["title"],
                            "name": f'{video["title"]} - {video["channel"]}',
                            "artist": video["channel"],
                            "album": " ",
                            "duration": video["duration"],
                            "iconUrl": video["thumbnails"][0],
                            "service": "youtube"
                        })
                else:
                    sfv_tab.toast(type="ERROR", title="Lyrics", description="No results found.")
            sfv_searchbtn.loading = False
            sfv_foundsongs.items = found_songs
            sfv_foundsongs.visible = True
        else:
            sfv_foundsongs.visible = False
            sfv_searchbtn.loading = False
            sfv_song_input.error_message = "Please enter a song."
            sfv_song_input.invalid = True

    def songInput(value):
        if value:
            sfv_song_input.invalid = False
    
    def updateSelectedSong(selected):
        nonlocal current_song
        selected = selected[0]
        current_song = selected
        sfv_start_lyrics_btn.visible = True
        sfv_loop_toggle.visible = True
        sfv_text.visible = True
        song_item = next((item for item in sfv_foundsongs.items if item.get("id") == selected), None)
        if song_item:
            if song_item["service"] == "spotify":
                current_song_name.content = song_item["name"]
            else:
                current_song_name.content = song_item["title"]
            current_artist_name.content = song_item["artist"]
            current_album_name.content = song_item["album"]
            current_song_cover.url = song_item["iconUrl"]

            current_song_name.visible = True
            current_artist_name.visible = True
            current_album_name.visible = True
            current_song_cover.visible = True

    async def lyricsProgressUpdater():
        nonlocal current_progress, lyrics_loop
        song_duration_ms = bot.config.get("current_fixed_song_duration", 0) * 1000
        increment_per_second = song_duration_ms / (45 * 1000)
        
        while True:
            await asyncio.sleep(0.1)
            current_progress += increment_per_second * 10
            # logging.info(f"Progress | {current_progress=}")
            if current_progress >= song_duration_ms:
                if lyrics_loop:
                    current_progress = 0
                else:
                    stopLyricsLoop()
                    break
    
    async def animateLyric(target, text):
        for char in text:
            target.content += char
            await asyncio.sleep(0.03)
        target.content += "\n"
    
    async def updateLyrics(lyrics):
        song_id = bot.config["current_fixed_song_id"]
        last_lyric = None

        # logging.info("Lyrics | Loop started")
        while bot.config["current_fixed_song_id"] == song_id:
            lyric = getLyricFromProgress(lyrics, current_progress)
            if lyric and lyric.strip() and lyric != last_lyric:
                # logging.info(f"Lyrics | Updated lyric: {lyric}")
                state["current_lyric"] = lyric
                await animateLyric(current_lyric_preview, lyric)
                # current_lyric_preview.content += lyric + "\n"
                last_lyric = lyric
            await asyncio.sleep(0.01)
        # logging.info("Lyrics | Loop stopped")
        state["current_lyric"] = None
        current_lyric_preview.visible = False

    async def startLyricsLoop():
        nonlocal current_lyrics_task, current_progress, lyrics_progress_task, current_song
        if current_lyrics_task:
            current_lyrics_task.cancel()
        if lyrics_progress_task:
            lyrics_progress_task.cancel()
            
        if not current_song:
            return
            
        song_item = next((item for item in sfv_foundsongs.items if item.get("id") == current_song), None)
        if not song_item:
            return
        
        try:
            found_lyrics = getSongLyrics(song_item)
        except Exception as e:
            if "404 Not Found" in str(e):
                sfv_tab.toast(type="ERROR", title="Lyrics", description="Lyrics not found for this song.")
                return
            sfv_tab.toast(type="ERROR", title="Lyrics", description=e)
            return
        
        current_progress = 0
        
        if found_lyrics:
            lyrics_progress_task = asyncio.create_task(lyricsProgressUpdater())
            current_lyrics_task = asyncio.create_task(updateLyrics(found_lyrics))
            sfv_tab.toast(type="SUCCESS", title="Lyrics", description="Started looping through lyrics.")
            sfv_start_lyrics_btn.loading = False
            sfv_start_lyrics_btn.label = "Stop Lyrics"
            sfv_start_lyrics_btn.variant = "solid"
            sfv_start_lyrics_btn.color = "danger"
            sfv_start_lyrics_btn.onClick = stopLyricsLoop
            current_lyric_preview.content = " "
            current_lyric_preview.visible = True
        else:
            sfv_start_lyrics_btn.loading = False
            sfv_tab.toast(type="ERROR", title="Lyrics", description="No lyrics found for this song.")


    def stopLyricsLoop():
        nonlocal current_lyrics_task, lyrics_progress_task, current_progress
        if current_lyrics_task:
            current_lyrics_task.cancel()
            current_lyrics_task = None
        if lyrics_progress_task:
            lyrics_progress_task.cancel()
            lyrics_progress_task = None
        current_progress = 0
        current_lyric_preview.visible = False
        state["current_lyric"] = None
        sfv_tab.toast(type="INFO", title="Lyrics", description="Stopped looping through lyrics.")
        sfv_start_lyrics_btn.label = "Start Lyrics"
        sfv_start_lyrics_btn.variant = "cta"
        sfv_start_lyrics_btn.color = "primary"
        sfv_start_lyrics_btn.onClick = startLyricsLoop

    def toggleLoop(value):
        nonlocal lyrics_loop
        lyrics_loop = value
    
    def spotifySelected():
        nonlocal selected_service
        selected_service = "spotify"
        sfv_platform_spotify_btn.variant = "solid"
        sfv_platform_youtube_btn.variant = "bordered"
        sfv_searchbtn.label = "Search Spotify"
        sfv_searchbtn.color = "success"
    
    def youtubeSelected():
        nonlocal selected_service
        selected_service = "youtube"
        sfv_platform_youtube_btn.variant = "solid"
        sfv_platform_spotify_btn.variant = "bordered"
        sfv_searchbtn.label = "Search YouTube"
        sfv_searchbtn.color = "danger"
    
    sfv_tab = Tab(name='Lyrics Manager', title="Lyrics Manager", icon="music")
    sfv_container = sfv_tab.create_container(type="columns", gap=2)
    song_container = sfv_container.create_container(type="rows", gap=2)
    
    lyrics_container = sfv_container.create_container(type="columns", gap=2)
    sfv_card = song_container.create_card(height="auto", width="full", gap=3)
    
    sfv_platform_selector = sfv_card.create_group(type="columns", gap=5, full_width=True, horizontal_align="center")
    sfv_platform_spotify_btn = sfv_platform_selector.create_ui_element(UI.Button, label="Spotify", onClick=spotifySelected, variant="solid", color="success")
    sfv_platform_youtube_btn = sfv_platform_selector.create_ui_element(UI.Button, label="YouTube", onClick=youtubeSelected, variant="bordered", color="danger")

    sfv_song_input = sfv_card.create_ui_element(UI.Input, label="Search", show_clear_button=True, full_width=True, required=True, onInput=songInput)
    sfv_searchbtn = sfv_card.create_ui_element(UI.Button, label="Search Spotify", full_width=True, onClick=startSongSearch, color="success")
    sfv_foundsongs = sfv_card.create_ui_element(UI.Select, label="Select song", visible=False, full_width=True, disabled_items=['select_song'], mode="single", items=[{"id": "select_song", "title": "Select song"}], onChange=updateSelectedSong)
    
    sfv_controls = sfv_card.create_group(type="columns", gap=2, full_width=True)
    sfv_start_lyrics_btn = sfv_controls.create_ui_element(UI.Button, label="Start Lyrics", onClick=startLyricsLoop, visible=False, variant="cta")
    sfv_loop_toggle = sfv_controls.create_ui_element(UI.Checkbox, label="Repeat", checked=True, onChange=toggleLoop, visible=False)

    currentsong_card = song_container.create_card(height="auto", width="auto", gap=2)
    currentsong_group = currentsong_card.create_group(type="columns", gap=2, full_width=True)
    current_song_cover = currentsong_group.create_ui_element(UI.Image, url="https://nighty.one/img/nighty2.png", width="150px", height="100%", fill_type="cover", visible=False)

    currentsongdetails_group = currentsong_group.create_group(type="rows", gap=0, full_width=True)
    current_song_name = currentsongdetails_group.create_ui_element(UI.Text, content=" ", size="xl", weight="medium", color="#FFFFFF", align="left", visible=False, margin="ml-3")
    current_artist_name = currentsongdetails_group.create_ui_element(UI.Text, content=" ", size="sm", weight="normal", color="#FFFFFF", align="left", visible=False, margin="ml-3")
    current_album_name = currentsongdetails_group.create_ui_element(UI.Text, content=" ", size="sm", weight="normal", color="#FFFFFF", align="left", visible=False, margin="ml-3")
    
    lyrics_card = lyrics_container.create_card(height="full", width="full", gap=2)
    lyrics_title = lyrics_card.create_ui_element(UI.Text, content="Lyrics", size="2xl", weight="bold", color="#FFFFFF", align="center")
    sfv_text = lyrics_card.create_ui_element(UI.Text, content=r"You can use the {custom_lyrics} dynamic value to use the lyrics of this song.", size="tiny", weight="normal", color="#FFFFFF", align="left", visible=False)
    lyrical_bar = lyrics_card.create_ui_element(UI.Text, content="______________________________________________________________", size="tiny", weight="normal", color="#FFFFFF", align="left")
    current_lyric_preview = lyrics_card.create_ui_element(UI.Text, content=" ", size="base", weight="normal", color="#FFFFFF", align="left", visible=False)

    sfv_tab.render()

customLyricsManager()