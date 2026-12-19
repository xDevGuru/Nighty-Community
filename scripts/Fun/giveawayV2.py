# v1 Was made by "DeFirestarRX", updated with flexible argument order parsing.
import asyncio
import random
import re
import discord
from discord.ext import commands
import time

@nightyScript(
    name="Giveaway creator v2!",
    author="InstantName",
    description="Create your own giveaways! Supports <time> <winners> <prize> or <prize> <time> <winners>.",
    usage="giveaway <duration> <winners> <prize>"
)
def GiveawayScript():
    if bot.get_command("giveaway"):
        bot.remove_command("giveaway")
    if bot.get_command("endgiveaway"):
        bot.remove_command("endgiveaway")

    active_giveaways = {}
    giveaway_tasks = {}

    def _parse_giveaway_args(tokens):
        dur_pat = re.compile(r"^(\d+)([smhd])$", re.I)
        # 1. <duration> <winners> <prize...>
        if dur_pat.match(tokens[0]) and tokens[1].isdigit() and len(tokens) >= 3:
            return tokens[0], int(tokens[1]), " ".join(tokens[2:])
        # 2. <prize...> <duration> <winners>
        if dur_pat.match(tokens[-2]) and tokens[-1].isdigit() and len(tokens) >= 3:
            return tokens[-2], int(tokens[-1]), " ".join(tokens[:-2])
        # 3. <prize...> <winners> <duration>
        if tokens[-2].isdigit() and dur_pat.match(tokens[-1]) and len(tokens) >= 3:
            return tokens[-1], int(tokens[-2]), " ".join(tokens[:-2])
        return None, None, None

    @bot.command(usage="<duration> <winners> <prize>", description="Create a giveaway")
    async def giveaway(ctx, *, args: str):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        tokens = args.split()
        if len(tokens) < 3:
            await ctx.send("Usage: `giveaway <duration> <winners> <prize>` (e.g. `giveaway 15s 1 Nitro`)")
            return

        end, winners, prize = _parse_giveaway_args(tokens)
        if end is None or not prize:
            await ctx.send("Invalid format! Example: `giveaway 15s 1 Nitro` or `giveaway Nitro 15s 1`.")
            return

        if winners < 1:
            await ctx.send("There has to be at least one winner!")
            return

        match = re.fullmatch(r"(\d+)([smhd])", end.strip(), re.I)
        duration_val, unit = int(match.group(1)), match.group(2).lower()
        mult = {"s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
        duration = duration_val * mult
        if duration < 5:
            await ctx.send("Duration must be at least 5 seconds.")
            return

        end_time_unix = round(time.time()) + duration
        formatted_date = f"<t:{end_time_unix}:R> (<t:{end_time_unix}:f>)"
        message = await ctx.send(
            f"🎉 **Giveaway** 🎉\n\nPrize: {prize}\nEnds in: {formatted_date}\nHosted by: <@{ctx.author.id}>\nWinners: {winners}"
        )
        try:
            await message.add_reaction("🎉")
        except Exception:
            pass

        active_giveaways[message.id] = (prize, winners, ctx, ctx.author)
        giveaway_tasks[message.id] = asyncio.create_task(giveaway_timer(duration, message.id, ctx))

    async def giveaway_timer(duration, message_id, ctx):
        try:
            await asyncio.sleep(duration)
            if message_id in active_giveaways:
                await end_giveaway(message_id, ctx)
        except asyncio.CancelledError:
            return

    async def end_giveaway(message_id, ctx):
        if message_id not in active_giveaways:
            await ctx.send("This message ID is not an active giveaway!")
            return

        prize, winners, ctx, host = active_giveaways.pop(message_id)
        task = giveaway_tasks.pop(message_id, None)
        if task and task is not asyncio.current_task() and not task.done():
            task.cancel()

        try:
            message = await ctx.channel.fetch_message(message_id)
        except discord.NotFound:
            await ctx.send("Giveaway message not found!")
            return

        reaction = discord.utils.get(message.reactions, emoji="🎉")
        if reaction:
            users = []
            async for user in reaction.users():
                if not getattr(user, "bot", False) and user.id != getattr(host, "id", None):
                    users.append(user)

            if len(users) < winners:
                await ctx.send("There were not enough participants to draw the winner(s)!")
                return

            winners_list = random.sample(users, winners)
            winner_mentions = ", ".join(winner.mention for winner in winners_list)
            await ctx.send(f"🎉 **Giveaway Ended!** 🎉\n\nCongratulations!\nWinner(s): {winner_mentions}\nYou won: {prize}")
        else:
            await ctx.send("No reactions found for this giveaway!")

    @bot.command(usage="<message_id>", description="End a giveaway early by message ID and draw winners")
    async def endgiveaway(ctx, message_id: int):
        try:
            await ctx.message.delete()
        except Exception:
            pass
        if message_id not in active_giveaways:
            await ctx.send("No active giveaway found with this message ID!")
            return
        await end_giveaway(message_id, ctx)

GiveawayScript()
