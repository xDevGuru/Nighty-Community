@nightyScript(
    name="Cfx Finder",
    author="Polak",
    description="Fetch detailed FiveM server information and list players."
)
def cfxfinder():

    @bot.command(usage="<cfx.re/join/code> <show_discord: yes>", description="Fetch detailed FiveM server information.")
    async def cfx(ctx, cfx_link: str = None, show_discord: str = "no"):
        """Fetch detailed FiveM server information based on a provided cfx.re link."""
        await ctx.message.delete()

        def get_prefix():
            config_path = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "Nighty Selfbot", "nighty.config")
            try:
                with open(config_path, 'r', encoding='utf-8') as file:
                    content = file.read()

                import re
                match = re.search(r'"prefix":\s*"([^"]+)"', content)
                if match:
                    return match.group(1)

                return "!"

            except FileNotFoundError:
                return "The configuration source file (.config) was not found."
            except Exception as e:
                return f"An error occurred: {str(e)}"

        if not cfx_link:
            msg = await ctx.send("Error: You must specify a valid CFX link.\n"
                        f"Example: `{get_prefix()}cfx cfx.re/join/code`")
            await asyncio.sleep(10)
            await msg.delete()
            return

        if not cfx_link.startswith("cfx.re/join/"):
            msg = await ctx.send("Invalid link. Please enter a valid cfx.re link, such as cfx.re/join/code.\n"
                        f"Example: `{get_prefix()}cfx cfx.re/join/polak123`.")
            await asyncio.sleep(10)
            await msg.delete()
            return

        code = cfx_link.split("cfx.re/join/")[-1]

        try:
            response = requests.get(
                f'https://servers-frontend.fivem.net/api/servers/single/{code}',
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36",
                    "Accept": "application/json",
                    "Content-Type": "application/json"
                }
            )
            response.raise_for_status()

            json_data = response.json().get("Data")
            if not json_data:
                msg = await ctx.send("No data found for the provided code.")
                await asyncio.sleep(10)
                await msg.delete()
                return

            sv_projectName = json_data.get("vars", {}).get("sv_projectName", "N/A")
            gametype = json_data.get("gametype", "N/A")
            locale = json_data.get("vars", {}).get("locale", "N/A")
            endpoints = ', '.join(json_data.get("connectEndPoints", []))
            player_count = json_data.get("clients", 0)
            max_players = json_data.get("sv_maxclients", "Unbekannt")
            owner_name = json_data.get("ownerName", "N/A")
            owner_profile = json_data.get("ownerProfile", "N/A")

            discord_server = "N/A"
            discord_found = False

            for key, value in json_data.items():
                if isinstance(value, str) and "discord.gg/" in value.lower():
                    discord_code = value.lower().split("discord.gg/")[-1].split()[0]
                    discord_server = f"discord.gg/{discord_code}"
                    discord_found = True
                    break
                elif isinstance(value, dict):
                    for sub_value in value.values():
                        if isinstance(sub_value, str) and "discord.gg/" in sub_value.lower():
                            discord_code = sub_value.lower().split("discord.gg/")[-1].split()[0]
                            discord_server = f"discord.gg/{discord_code}"
                            discord_found = True
                            break

            server_info = f'''
**[CFX Server Information](https://servers-frontend.fivem.net/api/servers/single/{code})**

> **Servername**: [{sv_projectName}](<https://servers.fivem.net/servers/detail/{code}>)
> **Gametype**: {gametype}
> **Locale**: {locale}
> **Endpoints**: `{endpoints}`
> **Server Owner**: [{owner_name}](<{owner_profile}>)
> **Discord Server**: {discord_server if show_discord.lower() == "yes" else "A Discord server was found, but the display was suppressed. #automod" if discord_found else "No valid Discord server found."}
> **Players Online**: `{player_count}/{max_players}`

-# To see all currently playing players on the server, enter `{get_prefix()}cfxplayers cfx.re/join/{code}` `[msg/txt]`.
'''

            if show_discord.lower() != "yes":
                server_info += f"-# If you want to see the Discord server, type `{get_prefix()}cfx cfx.re/join/{code} yes.`"

            await ctx.send(server_info)

        except requests.exceptions.HTTPError as http_err:
            if response.status_code == 404:
                await ctx.send("Error 404: Server not found. Please check the code in the link.")
            elif response.status_code == 500:
                await ctx.send("Error 500: The server has encountered an internal error. Please try again later.")
            else:
                await ctx.send(f"HTTP Error: {http_err}. Please try again later.")
        except requests.exceptions.ConnectionError:
            await ctx.send("Connection error: Cannot connect to the FiveM API. Please check your internet connection.")
        except requests.exceptions.Timeout:
            await ctx.send("Timeout: The request took too long. Please try again.")
        except requests.exceptions.RequestException as e:
            await ctx.send(f"An unexpected error occurred: {str(e)}. Please try again later.")
        except Exception as e:
            await ctx.send("An unexpected error occurred. Please try again later.")

    @bot.command(usage="<cfx.re/join/code> <msg|txt>", description="Show players currently online on the specified server")
    async def cfxplayers(ctx, cfx_link: str = None, output_format: str = None):
        await ctx.message.delete()

        def get_prefix():
            config_path = os.path.join(os.path.expanduser("~"), "AppData", "Roaming", "Nighty Selfbot", "nighty.config")
            try:
                with open(config_path, 'r', encoding='utf-8') as file:
                    content = file.read()

                import re
                match = re.search(r'"prefix":\s*"([^"]+)"', content)
                if match:
                    return match.group(1)

                return "!"

            except FileNotFoundError:
                return "The configuration source file (.config) was not found."
            except Exception as e:
                return f"An error occurred: {str(e)}."

        if not cfx_link:
            msg = await ctx.send("Error: You must specify a valid CFX link.\n"
                        f"Example: `{get_prefix()}cfxplayers cfx.re/join/code msg`")
            await asyncio.sleep(10)
            await msg.delete()
            return

        if not cfx_link.startswith("cfx.re/join/"):
            msg= await ctx.send("Invalid link. Please enter a valid cfx.re link, such as cfx.re/join/code.\n"
                        f"Example: `{get_prefix()}cfxplayers cfx.re/join/polak123 txt`.")
            await asyncio.sleep(10)
            await msg.delete()
            return

        code = cfx_link.split("cfx.re/join/")[-1]

        if output_format is None or output_format.lower() not in ["msg", "txt"]:
            msg = await ctx.send(f"Invalid format. Please choose msg or txt.\n"
                        f"Example: `{get_prefix()}cfxplayers cfx.re/join/polak123 txt`.")
            await asyncio.sleep(10)
            await msg.delete()
            return

        try:
            response = requests.get(
                f'https://servers-frontend.fivem.net/api/servers/single/{code}',
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/109.0.0.0 Safari/537.36",
                    "Accept": "application/json",
                    "Content-Type": "application/json"
                }
            )
            response.raise_for_status()

            json_data = response.json().get("Data")
            if not json_data:
                msg = await ctx.send("No data found for the provided code.")
                await asyncio.sleep(10)
                await msg.delete()
                return

            async def send_long_message(ctx, message, max_length=2000):
                if len(message) > max_length:
                    for i in range(0, len(message), max_length):
                        part = message[i:i + max_length]
                        await ctx.send(part)
                else:
                    await ctx.send(message)

            players = json_data.get("players", [])
            if not players:
                await ctx.send("No players online.")
                return

            player_count = json_data.get("clients", 0)
            max_players = json_data.get("sv_maxclients", "Unknown")

            players_sorted = sorted(players, key=lambda x: x['id'])

            player_list_txt = "Players Online: {}\n\n| Player Name                | ID  |\n|----------------------------|-----|\n".format(f"{player_count}/{max_players}")

            for player in players_sorted:
                player_list_txt += "| {: <26} | {: <3} |\n".format(player['name'], player['id'])

            if output_format.lower() == "txt":
                with open("players.txt", "w", encoding="utf-8") as f:
                    f.write(player_list_txt)

                await ctx.send(f"**Here is the list of players on the server:**\n\n-# To get [server information](https://servers-frontend.fivem.net/api/servers/single/{code}) type `{get_prefix()}cfx cfx.re/join/{code}`", file=discord.File("players.txt"))

                os.remove("players.txt")
            else:
                players_sorted_msg = sorted(players, key=lambda x: x['id'])
                player_list_msg = "\n".join([f"• {player['name']} [{player['id']}]" for player in players_sorted_msg])
                await send_long_message(ctx, f"**Here is the list of players on the server: {player_count}/{max_players}**\n-# To get [server information](https://servers-frontend.fivem.net/api/servers/single/{code}) type `{get_prefix()}cfx cfx.re/join/{code}`\n\n{player_list_msg}")

        except requests.exceptions.HTTPError as http_err:
            if response.status_code == 404:
                await ctx.send("Error 404: Server not found. Please check the code in the link.")
            elif response.status_code == 500:
                await ctx.send("Error 500: The server has encountered an internal error. Please try again later.")
            else:
                await ctx.send(f"HTTP Error: {http_err}. Please try again later.")
        except requests.exceptions.ConnectionError:
            await ctx.send("Connection error: Cannot connect to the FiveM API. Please check your internet connection.")
        except requests.exceptions.Timeout:
            await ctx.send("Timeout: The request took too long. Please try again.")
        except requests.exceptions.RequestException as e:
            await ctx.send(f"An unexpected error occurred: {str(e)}. Please try again later.")
        except Exception as e:
            await ctx.send("An unexpected error occurred. Please try again later.")

cfxfinder()