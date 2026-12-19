@nightyScript(
    name="Webhook deleter",
    author=".frxd.",
    description="Delete a webhook with the link.", 
    usage="delwebhook <webhook_url>"
)

def Delwh():
    import requests
    import asyncio

    @bot.command(usage="<webhook_url>", description="Delete a Discord Webhook")
    async def delwebhook(ctx, webhook_url: str = None):
        if not webhook_url:
            await ctx.message.delete()
            showToast(
                text=f"Please provide a webhook URL.", 
                type_="ERROR", 
                title="NO URL FOUND"
            )
            return

        try:
            response = requests.delete(webhook_url)
            response.raise_for_status()
            showToast(
                text=f"Webhook successfully deleted.", 
                type_="SUCCESS", 
                title="Webhook deleted"
            )
        except requests.exceptions.RequestException:
            showToast(
                text=f"Error deleting the webhook.", 
                type_="ERROR", 
                title="ERROR"
            )
        finally:
            await ctx.message.delete()

Delwh()