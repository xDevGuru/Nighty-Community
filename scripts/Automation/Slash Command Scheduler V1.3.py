#WARNING: iffu run commands that have ratelimits and you dont properly set for it
#WARNING: the script through testing has a HIGH CHANCE TO SPAM!
#WARNING: to stop the script USE THE KILL COMMAND this is because of the scripts nature it likes to run seperate from the bot! meaning if you simply turn off the script IT WONT WORK!
@nightyScript(
    name="Slash Command Scheduler V1.3", #Added help and Kill command
    author="Boredom", 
    description="Schedule automatic slash commands with configurable delays, with new kill command",
    usage="""<p>cmdadd <bot_id> <command> <delay_minutes> [args...]
<p>cmdstatus - View all active scheduled commands
<p>cmdstop [id] - Stop a specific command or all commands
<p>cmdstats - View usage statistics
<p>cmdhelp - Show detailed help information  # <------HELPCMD--------
<p>cmdkill - Emergency stop the entire scheduler"""
)
def slash_command_scheduler():
    import json
    import time
    import asyncio
    from datetime import datetime
    from pathlib import Path
    
    # --- Setup storage paths ---
    BASE_DIR = Path(getScriptsPath()) / "json"
    COMMANDS_FILE = BASE_DIR / "scheduled_commands.json"
    STATS_FILE = BASE_DIR / "command_stats.json"
    BASE_DIR.mkdir(parents=True, exist_ok=True)
    
    # --- Initialize files if they don't exist ---
    if not COMMANDS_FILE.exists():
        with open(COMMANDS_FILE, "w") as f:
            json.dump([], f, indent=4)
    
    if not STATS_FILE.exists():
        with open(STATS_FILE, "w") as f:
            json.dump({
                "total_commands_sent": 0,
                "start_time": time.time()
            }, f, indent=4)
    
    # --- Global state variables ---
    EMERGENCY_KILL = False  # Flag for emergency kill switch
    
    # --- Helper functions ---
    def load_commands():
        try:
            with open(COMMANDS_FILE, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return []
    
    def save_commands(commands):
        with open(COMMANDS_FILE, "w") as f:
            json.dump(commands, f, indent=4)
    
    def load_stats():
        try:
            with open(STATS_FILE, "r") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            stats = {"total_commands_sent": 0, "start_time": time.time()}
            save_stats(stats)
            return stats
    
    def save_stats(stats):
        with open(STATS_FILE, "w") as f:
            json.dump(stats, f, indent=4)
    
    def update_command_count():
        stats = load_stats()
        stats["total_commands_sent"] += 1
        save_stats(stats)
    
    # Helper to auto-delete messages after a delay
    async def send_temp_message(ctx, content, delete_after=5):
        msg = await ctx.send(content)
        try:
            await asyncio.sleep(delete_after)
            await msg.delete()
        except:
            pass  # Ignore errors if message already deleted
    
    # --- NEW: Help command ---
    @bot.command(name="cmdhelp", description="Show detailed help for the Slash Command Scheduler")
    async def cmd_help(ctx):
        await ctx.message.delete()
        
        help_text = """
**Slash Command Scheduler - Help Guide**

This script lets you schedule slash commands to run automatically at regular intervals.

**Available Commands:**

__Adding a Command__
`<p>cmdadd <bot_id> <command> <delay_minutes> [args...]`

- `<bot_id>` - The ID of the bot that has the slash command (e.g., 294882584201003009 for Giveaway Bot)
- `<command>` - The name of the slash command without the / (e.g., "gstart")
- `<delay_minutes>` - Time in minutes between each execution (can be decimal, e.g., 0.5 for 30 seconds)
- `[args...]` - Optional parameters in key=value format for the slash command

Example for Giveaway Bot:
`<p>cmdadd 294882584201003009 gstart 60 duration=1m winners=1 prize=hourly giveaway`

__Checking Status__
`<p>cmdstatus` - Shows all active commands with next run time and run count

__Stopping Commands__
`<p>cmdstop` - Stops all active commands
`<p>cmdstop <id>` - Stops a specific command using its ID (get IDs from cmdstatus)

__Statistics__
`<p>cmdstats` - Shows usage statistics including uptime and total commands sent

__Emergency Kill Switch__
`<p>cmdkill` - Completely stops the scheduler loop (use if script is malfunctioning)
`<p>cmdrestart` - Restarts the scheduler after using cmdkill

**Notes:**
- Commands run in the channel where you set them up
- First execution happens immediately
- Commands persist even if Nighty is restarted
- The script prevents duplicate executions that might occur from connection drops
- For number parameters (like winners), use whole numbers when possible
        """
        
        # Help command stays visible for 60 seconds
        await send_temp_message(ctx, help_text, delete_after=60)
    
    # --- Command for scheduling slash commands ---
    @bot.command(name="cmdadd", description="Schedule a slash command to run repeatedly")
    async def schedule_slash_command(ctx, *, args: str):
        await ctx.message.delete()
        
        # Check if emergency kill is active
        if EMERGENCY_KILL:
            await send_temp_message(ctx, "⚠️ Emergency kill active! Use `<p>cmdrestart` to re-enable the scheduler.")
            return
        
        # Parse arguments
        args_parts = args.split()
        if len(args_parts) < 3:
            await send_temp_message(ctx, "Usage: `<p>cmdadd <bot_id> <command> <delay_minutes> [args...]`")
            return
        
        try:
            bot_id = int(args_parts[0])
            command_name = args_parts[1]
            delay_minutes = float(args_parts[2])
            
            # Join remaining args if any
            command_args = {}
            for arg in args_parts[3:]:
                if '=' in arg:
                    key, value = arg.split('=', 1)
                    command_args[key] = value
        except ValueError:
            await send_temp_message(ctx, "Error: Bot ID must be a number and delay must be a number in minutes")
            return
        
        # Create command entry with uniqueness check
        base_command_id = str(int(time.time()))
        command_id = base_command_id
        
        # Check if ID already exists (unlikely but possible)
        commands = load_commands()
        existing_ids = [cmd["id"] for cmd in commands]
        
        # Add a suffix if needed to ensure uniqueness
        suffix = 0
        while command_id in existing_ids:
            suffix += 1
            command_id = f"{base_command_id}_{suffix}"
        command_entry = {
            "id": command_id,
            "bot_id": bot_id,
            "command_name": command_name,
            "delay_minutes": delay_minutes,
            "args": command_args,
            "channel_id": ctx.channel.id,
            "guild_id": ctx.guild.id if ctx.guild else None,
            "guild_name": ctx.guild.name if ctx.guild else "DM",
            "start_time": time.time(),
            "next_run": time.time(),
            "times_run": 0,
            "active": True
        }
        
        # Save to commands list
        commands.append(command_entry)
        save_commands(commands)
        
        await send_temp_message(ctx, f"Scheduled slash command `/{command_name}` to run every {delay_minutes} minutes. ID: `{command_id}`")
        
        # Start the command loop if it's not already running
        ensure_command_loop.start()
    
    # --- Command to check status of scheduled commands ---
    @bot.command(name="cmdstatus", description="Check status of scheduled commands")
    async def check_status(ctx):
        await ctx.message.delete()
        
        # Check emergency kill status
        if EMERGENCY_KILL:
            await send_temp_message(ctx, "⚠️ Command scheduler is DISABLED (emergency kill active). Use `<p>cmdrestart` to re-enable.")
            return
        
        commands = load_commands()
        active_commands = [cmd for cmd in commands if cmd.get("active", True)]
        
        if not active_commands:
            await send_temp_message(ctx, "No active scheduled commands.")
            return
        
        current_time = time.time()
        status_message = "**Active Scheduled Commands:**\n"
        
        for cmd in active_commands:
            next_run_in = max(0, cmd["next_run"] - current_time)
            next_run_mins = int(next_run_in // 60)
            next_run_secs = int(next_run_in % 60)
            
            status_message += f"• ID: `{cmd['id']}` - `/{cmd['command_name']}` in {cmd['guild_name']}\n"
            status_message += f"  Next run: {next_run_mins}m {next_run_secs}s | Run count: {cmd['times_run']}\n"
        
        await send_temp_message(ctx, status_message, delete_after=10)  # Longer timeout for status message
    
    # --- Command to stop scheduled commands ---
    @bot.command(name="cmdstop", description="Stop a specific command or all commands")
    async def stop_command(ctx, *, args: str = ""):
        await ctx.message.delete()
        
        command_id = args.strip()
        commands = load_commands()
        
        if not command_id:
            # Stop all commands
            for cmd in commands:
                cmd["active"] = False
            save_commands(commands)
            await send_temp_message(ctx, "Stopped all scheduled commands.")
            return
        
        # Stop specific command
        command_found = False
        for cmd in commands:
            if cmd["id"] == command_id:
                cmd["active"] = False
                command_found = True
                break
        
        if command_found:
            save_commands(commands)
            await send_temp_message(ctx, f"Stopped command with ID: `{command_id}`")
        else:
            await send_temp_message(ctx, f"No command found with ID: `{command_id}`")
    
    # --- NEW: Emergency kill command ---
    @bot.command(name="cmdkill", description="Emergency stop for the entire scheduler")
    async def kill_scheduler(ctx):
        await ctx.message.delete()
        
        nonlocal EMERGENCY_KILL
        EMERGENCY_KILL = True
        
        # Cancel the running task if it exists
        if ensure_command_loop.task and not ensure_command_loop.task.done():
            ensure_command_loop.task.cancel()
        
        ensure_command_loop.running = False
        
        await send_temp_message(ctx, "⚠️ EMERGENCY KILL ACTIVATED! All command scheduling has been stopped. Use `<p>cmdrestart` to re-enable the scheduler.", delete_after=10)
    
    # --- Restart command (to undo emergency kill) ---
    @bot.command(name="cmdrestart", description="Restart the scheduler after emergency kill")
    async def restart_scheduler(ctx):
        await ctx.message.delete()
        
        nonlocal EMERGENCY_KILL
        
        if not EMERGENCY_KILL and ensure_command_loop.running:
            await send_temp_message(ctx, "Scheduler is already running.")
            return
        
        # Reset the emergency kill flag
        EMERGENCY_KILL = False
        
        # Check if there are active commands to run
        commands = load_commands()
        active_commands = [cmd for cmd in commands if cmd.get("active", True)]
        
        if active_commands:
            ensure_command_loop.start()
            await send_temp_message(ctx, f"✅ Scheduler restarted with {len(active_commands)} active commands.")
        else:
            await send_temp_message(ctx, "✅ Scheduler restarted, but no active commands to run.")
    
    # --- Command to show statistics ---
    @bot.command(name="cmdstats", description="Show slash command statistics")
    async def show_stats(ctx):
        await ctx.message.delete()
        
        stats = load_stats()
        commands = load_commands()
        active_commands = [cmd for cmd in commands if cmd.get("active", True)]
        
        # Calculate uptime
        uptime_seconds = time.time() - stats["start_time"]
        days = int(uptime_seconds // 86400)
        hours = int((uptime_seconds % 86400) // 3600)
        minutes = int((uptime_seconds % 3600) // 60)
        
        stats_message = "**Slash Command Scheduler Stats:**\n"
        stats_message += f"• Active commands: {len(active_commands)}\n"
        stats_message += f"• Command loop running: {ensure_command_loop.running}\n"
        stats_message += f"• Emergency kill active: {EMERGENCY_KILL}\n"
        stats_message += f"• Total commands sent: {stats['total_commands_sent']}\n"
        stats_message += f"• Uptime: {days}d {hours}h {minutes}m\n"
        
        # Add active channels/servers
        if active_commands:
            active_channels = set()
            active_servers = set()
            
            for cmd in active_commands:
                active_channels.add(cmd["channel_id"])
                if cmd["guild_id"]:
                    active_servers.add(cmd["guild_id"])
            
            stats_message += f"• Active in {len(active_channels)} channels across {len(active_servers)} servers\n"
        
        await send_temp_message(ctx, stats_message)
    
    # --- Background task to run commands ---
    class CommandLoop:
        def __init__(self):
            self.running = False
            self.task = None
        
        def start(self):
            if not self.running and not EMERGENCY_KILL:
                self.running = True
                self.task = asyncio.create_task(self.run_loop())
                print("Command loop started", type_="DEBUG")
            else:
                if EMERGENCY_KILL:
                    print("Cannot start command loop: Emergency kill is active", type_="WARNING")
                else:
                    print("Command loop already running, not starting another", type_="DEBUG")
        
        async def run_loop(self):
            try:
                print("Command loop started running", type_="DEBUG")
                # Add a timestamp to track each loop iteration for debugging
                last_iteration = time.time()
                
                while not EMERGENCY_KILL:  # Check for emergency kill flag
                    current_time = time.time()
                    iteration_time = current_time - last_iteration
                    last_iteration = current_time
                    
                    # If an iteration is taking unusually long, log it
                    if iteration_time > 10:
                        print(f"Warning: Command loop iteration took {iteration_time:.2f} seconds", type_="WARNING")
                        
                    commands = load_commands()
                    active_commands = [cmd for cmd in commands if cmd.get("active", True)]
                    
                    # Track if any commands were executed
                    commands_updated = False
                    
                    for active_cmd in active_commands:
                        if current_time >= active_cmd["next_run"]:
                            # Time to execute the command
                            try:
                                # Find the command in the full commands list by ID
                                cmd_id = active_cmd["id"]
                                cmd_index = None
                                for i, cmd in enumerate(commands):
                                    if cmd["id"] == cmd_id:
                                        cmd_index = i
                                        break
                                
                                if cmd_index is None:
                                    print(f"Command with ID {cmd_id} not found in full command list", type_="ERROR")
                                    continue
                                
                                # Check if we're within 2 seconds of the last execution to prevent double-runs
                                last_run_time = current_time - active_cmd["next_run"] + (active_cmd["delay_minutes"] * 60)
                                if last_run_time < 2:  # Less than 2 seconds since theoretical last run
                                    print(f"Skipping command {cmd_id} - appears to be a double execution attempt", type_="WARNING")
                                    commands[cmd_index]["next_run"] = current_time + (active_cmd["delay_minutes"] * 60)
                                    commands_updated = True
                                    continue
                                
                                channel = await bot.fetch_channel(active_cmd["channel_id"])
                                # Ensure bot_id is an integer by truncating any decimal part
                                bot_id = int(float(active_cmd["bot_id"]))
                                slash_cmd = await fetchSlashCommand(channel, bot_id, active_cmd["command_name"])
                                
                                # Execute the command with args
                                await execSlashCommand(channel, slash_cmd, **active_cmd["args"])
                                
                                # Update command data in the full commands list
                                commands[cmd_index]["times_run"] += 1
                                commands[cmd_index]["next_run"] = current_time + (active_cmd["delay_minutes"] * 60)
                                update_command_count()
                                commands_updated = True
                                
                                print(f"Executed scheduled command: /{active_cmd['command_name']}", type_="DEBUG")
                            except Exception as e:
                                # Still update the next_run time on failure to prevent immediate retries
                                commands[cmd_index]["next_run"] = current_time + (active_cmd["delay_minutes"] * 60)
                                commands_updated = True
                                print(f"Error executing command {active_cmd['id']}: {str(e)} - Will retry at next scheduled time", type_="ERROR")
                    
                    # Save updated commands only if changes were made
                    if commands_updated:
                        save_commands(commands)
                    
                    # Sleep for a bit to avoid high CPU usage
                    await asyncio.sleep(5)
                    
                    # Check for emergency kill after sleep
                    if EMERGENCY_KILL:
                        print("Emergency kill detected, stopping command loop", type_="WARNING")
                        break
                        
            except asyncio.CancelledError:
                print("Command loop was cancelled", type_="WARNING")
            except Exception as e:
                print(f"Command loop error: {str(e)}", type_="ERROR")
            finally:
                self.running = False
                print("Command loop stopped", type_="DEBUG")
    
    # Create instance of command loop
    ensure_command_loop = CommandLoop()
    
    # Initialize the command loop when the bot is ready (has an event loop)
    @bot.listen('on_ready')
    async def initialize_command_loop():
        try:
            # Check if emergency kill is active
            if EMERGENCY_KILL:
                print("Emergency kill is active, not starting command loop", type_="WARNING")
                return
                
            # Check if we already have started the command loop
            if ensure_command_loop.running:
                print("Command loop already running, skipping initialization", type_="DEBUG")
                return
                
            # Check for commands that should run immediately
            commands = load_commands()
            if any(cmd.get("active", True) for cmd in commands):
                ensure_command_loop.start()
                print("Command loop started successfully", type_="DEBUG")
        except Exception as e:
            print(f"Error initializing command loop: {str(e)}", type_="ERROR")
    
    print("Slash Command Scheduler initialized", type_="DEBUG")

# Execute the script function to initialize
slash_command_scheduler()

#ello there mate, script updated for suggestions from- lordibord
#If yall have any errors, need help, or suggestions you can send me a DM 😉 Discord: boredom420
#SCRIPT RUNS ON HOPES AND DREAMS... so please pray!