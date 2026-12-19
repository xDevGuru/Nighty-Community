import asyncio

@bot.command(name="reminder", usage='<minutes> <"text">', description="Send a reminder in the current channel")
async def reminder(ctx, minutes: int, *, text: str):
    await ctx.message.delete()
    await forwardEmbedMethod(channel_id=ctx.channel.id, content=f'Reminder set! I will remind you about `{text}` in `{minutes}` minute(s)!', title='Reminder')
    await asyncio.sleep(max(0, minutes) * 60)
    await forwardEmbedMethod(channel_id=ctx.channel.id, content=text, title='Reminder')
