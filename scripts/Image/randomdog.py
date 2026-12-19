import requests
import random

@nightyScript(
    name="Random Dogs",
    author="Cloud",
    description="Sends a random dog picture or GIF when you use the .dog command.",
    usage="dog [text] /gif"
)
def dogScript():
    # API endpoints
    DOG_IMAGE_URL = "https://api.thedogapi.com/v1/images/search"
    DOG_GIF_URL = "https://api.thedogapi.com/v1/images/search?mime_types=gif"
    
    @bot.command()
    async def dog(ctx, *args):
        """Sends a random dog image or GIF."""
        try:
            await ctx.message.delete()

            # If the user wants a GIF
            if args and args[0].lower() == "gif":
                # Fetch random dog GIF
                response = requests.get(DOG_GIF_URL)
                gif_data = response.json()
                dog_url = gif_data[0]['url']

                # Send the GIF URL
                await ctx.send(dog_url)

            else:
                # Otherwise, send a random dog image
                response = requests.get(DOG_IMAGE_URL)
                image_data = response.json()
                dog_url = image_data[0]['url']

                # Send the image URL
                await ctx.send(dog_url)

        except Exception as e:
            # Handle any errors gracefully
            await ctx.send("Oops! Something went wrong while fetching the dog picture or GIF.")
            print(f"Error fetching dog image or GIF: {e}")

dogScript()
