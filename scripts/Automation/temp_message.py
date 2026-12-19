@nightyScript(
    name="Temp Message",
    author="glowx",
    description="Send a temporary message that deletes itself after a specified duration",
    usage="[p]tempmsg <time><s/m> <message>"
)

def TempMessageScript():

    @bot.command()
    async def tempmsg(ctx, time: str = None, *, message: str = None):
        await ctx.message.delete()

        if not time:
            print("You must provide a time in the format <number>s or <number>m.")
            return

        if not re.match(r"^\d+[sm]$", time):
            print("Invalid time format! Use <number>s for seconds or <number>m for minutes.")
            return

        if not message:
            print("You must provide a message to send!")
            return

        try:
            duration, unit = re.match(r"(\d+)([sm])", time).groups()
            duration = int(duration)
            if unit == "m":
                duration *= 60

            temp_message = await ctx.send(message)
            await asyncio.sleep(duration)
            await temp_message.delete()

        except Exception as e:
            print(f"An error occurred: {e}")

TempMessageScript()
