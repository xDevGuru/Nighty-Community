import requests
import random

@nightyScript(
    name="Random Cats",
    author="Aestoris",
    description="Sends a random cat picture or GIF when you use the .cat command. You can also add custom text to the image.",
    usage="cat [text] /gif"
)
def CatScript():
    # API endpoints
    CAT_IMAGE_URL = "https://api.thecatapi.com/v1/images/search"
    CAT_GIF_URL = "https://api.thecatapi.com/v1/images/search?mime_types=gif"
    
    @bot.command()
    async def cat(ctx, *args):
        """Sends a random cat image or GIF. You can add custom text for images."""
        try:
            await ctx.message.delete()

            # If the user wants a GIF
            if args and args[0].lower() == "gif":
                # Fetch random cat GIF
                response = requests.get(CAT_GIF_URL)
                gif_data = response.json()
                cat_url = gif_data[0]['url']

                # Send the GIF URL
                await ctx.send(cat_url)

            else:
                # Otherwise, send a random cat image
                response = requests.get(CAT_IMAGE_URL)
                image_data = response.json()
                cat_url = image_data[0]['url']
                
                # If the user provided custom text
                text = " ".join(args) if args else None
                if text:
                    text = text[:50]  # Limit text to 50 characters
                    # Generate a custom image with text
                    cat_url = f"https://cataas.com/cat/says/{text}?{random.randint(1, 10000)}"

                # Send the image URL
                await ctx.send(cat_url)

        except Exception as e:
            # Handle any errors gracefully
            await ctx.send("Oops! Something went wrong while fetching the cat picture or GIF. 😿")
            print(f"Error fetching cat image or GIF: {e}")

CatScript()
