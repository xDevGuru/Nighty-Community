# Replica of .nshout's giveaway script, made by yours truly.
# Enjoy! Made with love 💖
import asyncio
import random
import re
import discord
from discord.ext import commands
import time

@nightyScript(
    name="Giveaway Creator!",
    author="DeFirestarRX",
    description="Creates a giveaway! The time can range from seconds(s), minutes(m), or hours(h)!", 
    usage="giveaway <prize> <end> <winners>"
)

def GiveawayScript():

    # Remove the existing command if it exists
    if bot.get_command("giveaway"):
        bot.remove_command("giveaway")

    @bot.command(usage="<prize> <end> <winners>", description="Starts a giveaway")
    async def giveaway(ctx, prize: str, end: str, winners: int):
        await ctx.message.delete()

        if not prize:  # Check if prize is empty
            await ctx.send("You need to have a prize!")
            return
        
        if winners < 1:
            await ctx.send("There has to be at least one winner!")
            return

        match = re.match(r"(\d+)([smh])", end)
        if not match:
            await ctx.send("Invalid time format! Please specify the end time in seconds (s), minutes (m), or hours (h).")
            return
        
        duration, unit = match.groups()
        duration = int(duration)
        if unit == "m":
            duration *= 60
        elif unit == "h":
            duration *= 3600
        if duration < 5: #check if duration is less than 5 seconds
            await ctx.send("Increase the time! 5 seconds is too little...")
            return
        formatted_endtime = f"{duration} seconds" if unit == "s" else f"{duration // 60} minutes" if unit == "m" else f"{duration // 3600} hours"
        
        end_time_unix = int(time.time() + duration)
        formatted_date = f"<t:{end_time_unix}:f>"

        message = await ctx.send(f"## **Giveaway** \n\n Prize: {prize} \n\n ends in: {formatted_endtime} ({formatted_date}) \n Hosted by: <@{ctx.author.id}> \n Winners: {winners}")
        await message.add_reaction("✅")

        await asyncio.sleep(duration)

        # Fetching users who reacted with the specific emoji
        message = await ctx.channel.fetch_message(message.id)
        users = []
        async for user in message.reactions[0].users():
            if user != ctx.author and not user.bot: #added bot check
                users.append(user)
        if len(users) < winners:
            await ctx.send("Not enough participants to draw the winners!")
            return

        winners_list = random.sample(users, winners)

        winner_mentions = ", ".join(winner.mention for winner in winners_list) #creates a string of winner mentions

        await ctx.send(f"{winner_mentions} You've won {prize}! DM me to claim it. If it's not claimed in 1 hour, I will reroll the winner.")

        for winner in winners_list: #loops through each winner to handle claims.
            def check(dm):
                return dm.author == winner and isinstance(dm.channel, discord.DMChannel)

            try:
                await bot.wait_for('message', check=check, timeout=3600)
                await ctx.send(f"{winner.mention} has claimed the prize!")
            except asyncio.TimeoutError:
                await ctx.send(f"{winner.mention} did not claim the prize in time. Rerolling...")
                users.remove(winner)
                if len(users) < winners:
                    await ctx.send("Not enough participants to reroll the winners!")
                    return
                new_winner = random.choice(users)
                await ctx.send(f"{new_winner.mention} You've won {prize}! DM me to claim it. If it's not claimed in 1 hour, I will reroll the winner.")

GiveawayScript()