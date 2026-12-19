@nightyScript(
    name="Spam File",
    author=".yuhki",
    description="Reads a .txt file and sends each line as a separate message.",
    usage="(prefix)spamfile <filename> | make sure to include the file in the same directory/folder as where Nighty.exe is located."
)
def spamFile():
    @bot.command()
    async def spamfile(ctx, filename: str):
        await ctx.message.delete()
        try:
            with open(filename, 'r') as file:
                lines = file.readlines()

            print("SpamFile | Starting to send lines from the file...")
            for line in lines:
                if line.strip():
                    await ctx.send(line.strip())

        except FileNotFoundError:
            print(f"SpamFile | File `{filename}` not found. Please check the filename and try again.", type_="ERROR")
        except Exception as e:
            print(f"SpamFile | An error occurred: {str(e)}", type_="ERROR")

spamFile()