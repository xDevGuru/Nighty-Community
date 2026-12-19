# this script extracts text from an image you provide.  
# to use it, get a free API key from https://ocr.space/ocrapi/freekey and enter it below (line 19)

import asyncio
import discord
import requests
from discord.ext import commands
from io import BytesIO


@nightyScript(
    name="Image to Text (i2t) Converter",
    author="zorex",
    description="Extracts text from an image or link",
    usage="i2t <link/attachment>"
)

def ImageToTextScript():
    OCR_API_KEY = "your_key_here"  # replace with your actual API key

    
    @bot.command(usage="<link/attachment>", aliases=["imagetotext", "imgtotext", "imgtotxt", "image2text"], description="Extract text from an image or link.")
    async def img2txt(ctx, link_or_attachment: str = None):
        await ctx.message.delete()

        if link_or_attachment is None:
            if len(ctx.message.attachments) == 0:
                message = await ctx.send("Please provide an image to extract text from.")
                await asyncio.sleep(60)
                await message.delete()
                return
            image_url = ctx.message.attachments[0].url
        else:
            image_url = link_or_attachment
        
        await extract_text_from_image(ctx, image_url)

    async def extract_text_from_image(ctx, image_url: str):
        try:
            image_data = download_image(image_url)
            
            extracted_text = ocr_api_request(image_data)

            if extracted_text:
                await ctx.send(f"**Extracted Text:**")
                await ctx.send(extracted_text)
            else:
                message = await ctx.send("No text could be extracted from the image.")
                await asyncio.sleep(60)
                await message.delete()
        except Exception as e:
            print(f"An error occurred: {e}")
            message = await ctx.send("An error occurred while processing the image.")
            await asyncio.sleep(60)
            await message.delete()

    def download_image(image_url: str):
        response = requests.get(image_url)
        if response.status_code == 200:
            return response.content
        else:
            raise Exception("Failed to download image.")

    def ocr_api_request(image_bytes):
        api_url = "https://api.ocr.space/parse/image"
        files = {"file": ("image.png", image_bytes)}
        payload = {
            "apikey": OCR_API_KEY,
            "language": "eng",
            "isOverlayRequired": False,
        }
        response = requests.post(api_url, files=files, data=payload)
        result = response.json()

        if result.get("ParsedResults"):
            return result["ParsedResults"][0]["ParsedText"]
        return None

ImageToTextScript()
