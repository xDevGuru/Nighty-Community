@nightyScript(
    name="Generate Minecraft Achievement",
    author="Polak",
    description="Generates a custom Minecraft achievement image.",
    usage="mc <message>"
)
def mcachiev():
    import tempfile

    @bot.command(usage="<message>", description="Generate a Minecraft Achievement")
    async def mc(ctx, *, achievement_text: str = None):
        if not achievement_text:
            await ctx.message.delete()
            msg = await ctx.send("⚠️ Please provide an achievement text.")
            await asyncio.sleep(10)
            await msg.delete()
            return

        if len(achievement_text) > 25:
            await ctx.message.delete()
            msg = await ctx.send("⚠️ Achievement text must be 25 characters or less.")
            await asyncio.sleep(10)
            await msg.delete()
            return

        achievement_text = achievement_text.replace(" ", "+")
        random_number = random.randint(1, 39)
        mc_achievement_url = f'https://skinmc.net/achievement/{random_number}/Achievement+Unlocked!/{achievement_text}'

        try:
            response = requests.get(mc_achievement_url)
            response.raise_for_status()

            with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as temp_file:
                temp_file.write(response.content)
                temp_file_path = temp_file.name

            await ctx.send(file=discord.File(temp_file_path))

            os.remove(temp_file_path)
        except requests.exceptions.RequestException:
            msg = await ctx.send("❌ Error generating Minecraft achievement.")
            await asyncio.sleep(10)
            await msg.delete()
        finally:
            await ctx.message.delete()

mcachiev()
