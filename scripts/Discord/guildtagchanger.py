@nightyScript(
    name="Guild tag changer - Linux",
    author="Linux,Claude AI, GPT 4o",
    description="This script automatically changes your Discord guild tags at regular intervals.",
    usage=""
)
def guildTagChanger():
    """
    ===== DISCORD GUILD TAG CHANGER - USER GUIDE =====
    
    This script automatically changes your Discord guild tags at regular intervals.
    
    === HOW TO SET UP ===
    1. Find the "CONFIGURATION SECTION" below
    2. Change EXACT_TAG_TIME to your preferred duration (in seconds)
    3. Add your own guild tags to the "TAG LIST" section:
       - Each tag needs the server ID and a name
       - To get a server ID: Enable Developer Mode in Discord settings,
         right-click a server and select "Copy ID"
       - Format: {"id": "SERVER_ID", "name": "TAG_NAME"},
    
    === OPTIONS ===
    - EXACT_TAG_TIME: How long each tag stays active (in seconds)
    - SHOW_START_MESSAGE: Set to False for completely silent operation
    
    === MAKING CHANGES ===
    - You can add as many tags as you want
    - To remove a tag, delete its line or add # at the beginning to comment it out
    - Make sure there's a comma after each tag line (except the last one)
    
    Need help? Contact: Linux.re
    """
    try:
        import asyncio
        import time
    except ImportError:
        pass
    
    async def tagChangerLoop():
        # ===== CONFIGURATION SECTION =====
        # Change these values to customize the script
        
        # How long each tag stays active (in seconds)
        EXACT_TAG_TIME = 50
        
        # Show a message when the script starts? (True/False)
        SHOW_START_MESSAGE = True
        
        # ===== TAG LIST =====
        # Add, remove or edit your tags here
        # Format: {"id": "SERVER_ID", "name": "TAG_NAME"},
        guild_tags = [
            {"id": "543652415870730240", "name": "CYBR"},
            {"id": "349243932447604736", "name": "IOS"},
            {"id": "267735321695748096", "name": "OWO"},
            {"id": "844285068275875890", "name": "BRUH"},
            {"id": "547906569489350657", "name": "DEV"},
            {"id": "247434867527122945", "name": "TIT"},
            {"id": "986691543102529546", "name": "EZ"},
            {"id": "427067963137589258", "name": "MEOW"},
            {"id": "1350807682520711199", "name": "VALC"},
            {"id": "1044698006395555960", "name": "STAR"},
            {"id": "710871326557995079", "name": "VIP"},
            {"id": "294005213763993601", "name": "cute"},
            {"id": "804032421678153819", "name": "RAWR"},
            {"id": "223070469148901376", "name": "PRO"},
            {"id": "893209079021981718", "name": "POLR"}
            # Add more tags here in the same format
            # {"id": "YOUR_SERVER_ID", "name": "YOUR_TAG_NAME"},
        ]
        
        # ===== DO NOT MODIFY BELOW THIS LINE =====
        # (Unless you know what you're doing)
        
        # Initial confirmation
        if SHOW_START_MESSAGE:
            print(f"Tag Changer started with {len(guild_tags)} tags.")
            print(f"Tags will change every {EXACT_TAG_TIME} seconds.")
        
        # Function to change tag
        async def change_to_tag(tag_id, tag_name):
            try:
                await bot.http.request(
                    discord.http.Route('PUT', "/users/@me/clan"),
                    json={"identity_guild_id": tag_id, "identity_enabled": True},
                    headers={"Content-Type": "application/json"}
                )
                return True
            except Exception:
                return False
        
        # Main loop with strict timing
        index = 0
        start_time = time.time()
        next_change_time = start_time + EXACT_TAG_TIME
        
        # First tag
        current = guild_tags[index]
        await change_to_tag(current["id"], current["name"])
        
        while True:
            try:
                # Calculate time until next change
                now = time.time()
                time_to_next_change = next_change_time - now
                
                if time_to_next_change > 0:
                    await asyncio.sleep(min(time_to_next_change, 1))
                else:
                    # Time to change tag!
                    index = (index + 1) % len(guild_tags)
                    current = guild_tags[index]
                    
                    # Mark exact time before change
                    exact_change_time = time.time()
                    
                    # Try to change the tag (up to 3 quick attempts)
                    for attempt in range(1, 4):
                        success = await change_to_tag(current["id"], current["name"])
                        if success:
                            break
                        await asyncio.sleep(0.5)
                    
                    # Schedule next change exactly EXACT_TAG_TIME seconds later
                    next_change_time = exact_change_time + EXACT_TAG_TIME
            
            except Exception:
                await asyncio.sleep(5)
    
    # Launch the task
    try:
        bot.loop.create_task(tagChangerLoop())
    except Exception:
        pass

# Execute the function
guildTagChanger()