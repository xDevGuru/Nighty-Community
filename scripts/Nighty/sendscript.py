@nightyScript(
    name="Send Script",
    author="Luxed",
    description="Sends a specific script to a user or current channel. Use [p]scripts to list installed scripts.",
    usage="Use [p]sendscript {id or mention} {script name}, or use [p]scripts to see your scripts"
)
def sendscript():
    def _chunk_lines(header, lines_list, limit=1900):
        chunks = []
        current = header
        for line in lines_list:
            candidate = f"{current}\n{line}" if current else line
            if len(candidate) > limit:
                if current:
                    chunks.append(current)
                current = line
            else:
                current = candidate
        if current:
            chunks.append(current)
        return chunks

    @bot.command()
    async def sendscript(ctx, user: discord.User, script_name: str):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        scripts_path = getScriptsPath()
        if not os.path.exists(scripts_path):
            msg = f"The scripts folder does not exist."
            showToast(text=msg, type_="ERROR", title="SendScript Error")
            await ctx.send(f"❌ {msg}")
            return

        if script_name.endswith('.py'):
            script_name = script_name[:-3]

        script_path = os.path.join(scripts_path, f"{script_name}.py")
        if not os.path.exists(script_path):
            available_scripts = sorted(f for f in os.listdir(scripts_path) if f.endswith('.py'))
            similar_scripts = [s[:-3] for s in available_scripts if script_name.lower() in s.lower()]
            if similar_scripts:
                similar_scripts_str = ", ".join(f"`{s}`" for s in similar_scripts[:10])
                err = f"Script `{script_name}` not found. Did you mean: {similar_scripts_str}?"
            else:
                err = f"Script `{script_name}` not found in installed scripts."
            await ctx.send(err)
            showToast(text=err, type_="ERROR", title="SendScript Error")
            return

        try:
            with open(script_path, 'r', encoding='utf-8', errors='ignore') as script_file:
                script_content = script_file.read()
        except Exception as e:
            err = f"Failed to read script `{script_name}`: `{e}`"
            await ctx.send(f"❌ {err}")
            showToast(text=err, type_="ERROR", title="SendScript Error")
            return

        is_self_target = getattr(bot.user, "id", None) == getattr(user, "id", None)
        dest_send = ctx.send if is_self_target else user.send

        try:
            if len(script_content) <= 1900:
                message = f"**Script `{script_name}.py`**\n```py\n{script_content}\n```"
                await dest_send(message)
            else:
                await dest_send(
                    content=f"**Script `{script_name}.py`**",
                    file=discord.File(script_path, f"{script_name}.py")
                )
            if not is_self_target:
                await ctx.send(f"✅ Sent `{script_name}.py` to **{user.name}**.")
            showToast(text=f"Script `{script_name}` sent to {user.name}.", type_="SUCCESS", title="SendScript Success")
        except discord.Forbidden:
            err = f"Cannot DM {user.name} (DMs disabled or blocked)."
            await ctx.send(f"❌ {err}")
            showToast(text=err, type_="ERROR", title="SendScript Error")
        except discord.HTTPException as e:
            err = f"Failed to send script due to `{e}`."
            await ctx.send(f"❌ {err}")
            showToast(text=err, type_="ERROR", title="SendScript Error")

    @bot.command()
    async def scripts(ctx):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        scripts_path = getScriptsPath()
        if not os.path.exists(scripts_path):
            msg = "The scripts folder does not exist."
            showToast(text=msg, type_="ERROR", title="List Scripts Error")
            await ctx.send(f"❌ {msg}")
            return

        script_files = sorted(f for f in os.listdir(scripts_path) if f.endswith('.py'))
        if not script_files:
            showToast(text="No scripts found in the scripts folder.", type_="INFO", title="List Scripts Info")
            await ctx.send("No scripts found in the scripts folder.")
            return

        script_list = []
        for script_file in script_files:
            sp = os.path.join(scripts_path, script_file)
            script_size = os.path.getsize(sp) / 1024
            script_list.append(f"`{script_file}` - {script_size:.2f} KB")

        chunks = _chunk_lines(f"**Available Scripts ({len(script_list)}):**", script_list, limit=1900)
        try:
            for chunk in chunks:
                await ctx.send(chunk)
            showToast(text="Script list sent successfully.", type_="SUCCESS", title="List Scripts Success")
        except discord.HTTPException as e:
            showToast(text=f"Failed to send script list due to `{e}`.", type_="ERROR", title="List Scripts Error")

sendscript()
