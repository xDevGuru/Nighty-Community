"""" 
First of all Thank you for downloading this script!


Commands:
- sm <channel> <delay> <message> | Start a sticky message 
in a channel.
- smlist | List all running sticky messages.
- smstop <ID> | Stop a specific sticky message by ID.
- smreset | Stop all sticky messages even 
not listed.  [EMERGENCY ONLY]

Note: use smreset only if a sticky notes havent stopped for 
any issue. If the issue persist just restart Nighty

DO NOT CHANGE THE CODE! Unless you know what you're doing.

Made with ❤️ by Flixer
"""

import asyncio
import discord
from discord.ext import commands

@nightyScript(
    name="Sticky Messages",
    author="Flixer",
    description="Send sticky messages to specific channels, ensuring they remain at the top.",
    usage="sm <channel> <delay> <message>"
)
def sticky_messages():
    sticky_tasks = {}
    task_id_counter = 1

    @bot.command(usage="<channel> <delay> <message>", description="Start a sticky message in a channel.")
    async def sm(ctx, channel: discord.TextChannel, delay: int, *, message: str):
        nonlocal task_id_counter

        if delay < 10:
            await ctx.send("⚠️ The delay must be at least 10 seconds to ensure safe use.")
            return

        task_id = task_id_counter
        task_id_counter += 1

        async def sticky_task():
            last_message = None
            message_count = 0
            while True:
                try:
                    async for msg in channel.history(limit=1):
                        if msg.author == bot.user and msg.content == message:
                            last_message = msg
                            break

                    async for msg in channel.history(limit=1):
                        if msg.author != bot.user:
                            message_count += 1
                            break

                    if message_count > 0:
                        if last_message:
                            await last_message.delete()
                        last_message = await channel.send(message)
                        message_count = 0

                    await asyncio.sleep(delay)
                except discord.Forbidden:
                    await ctx.send(f"⚠️ Missing permissions to send messages in {channel.mention}. Stopping task {task_id}.")
                    del sticky_tasks[task_id]
                    break
                except Exception as e:
                    await ctx.send(f"⚠️ An error occurred in task {task_id}: {e}. Stopping the task.")
                    del sticky_tasks[task_id]
                    break

        sticky_tasks[task_id] = bot.loop.create_task(sticky_task())
        await ctx.send(f"✅ Sticky message started in {channel.mention} with ID {task_id}.")

    @bot.command(description="List all active sticky messages.")
    async def smlist(ctx):
        if not sticky_tasks:
            await ctx.send("ℹ️ No active sticky messages.")
            return

        message = "**Active Sticky Messages:**\n"
        for task_id, task in sticky_tasks.items():
            channel = task.get_coro().cr_frame.f_locals['channel']
            message += f"- **ID:** {task_id}, **Channel:** {channel.mention}\n"
        
        await ctx.send(message)

    @bot.command(usage="<ID>", description="Stop a specific sticky message by ID.")
    async def smstop(ctx, task_id: int):
        if task_id not in sticky_tasks:
            await ctx.send(f"⚠️ No sticky message found with ID {task_id}.")
            return

        sticky_tasks[task_id].cancel()
        del sticky_tasks[task_id]
        await ctx.send(f"✅ Sticky message with ID {task_id} has been stopped.")

    @bot.command(description="Stop all sticky messages, even if not listed.")
    async def smreset(ctx):
        nonlocal sticky_tasks
        for task_id, task in list(sticky_tasks.items()):
            task.cancel()
            del sticky_tasks[task_id]
        await ctx.send("✅ All sticky messages have been stopped.")

sticky_messages()
