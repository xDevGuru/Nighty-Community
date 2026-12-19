# very simple mass dm script, feel free to edit and change
@nightyScript(
    name="Mass DM",
    author="dani",
    description="Mass DMs every user from your friend list", 
    usage="UI Script"
)
def massDM():
    async def startClick():
        if not massInput.value:
            print("Please define a message")
            return

        massStart.loading = True
        massStart.label = "Please Wait..."

        mass.toast(type="INFO", title=f"Mass DM", description=f"Starting to dm friends...")

        await dmFriends()

        mass.toast(type="SUCCESS", title=f"Mass DM", description=f"Done!")

        massStart.loading = False
        massStart.label = "Start"

    def getTimeDetails():
        now = datetime.now()
        return {"text": now.strftime("%d %B %Y"), "subtext": now.strftime("at %H:%M:%S")}

    def insertRow(user_avatar, display_name, user_name):
        massLogs.insert_rows([
            {
                "id": str(uuid.uuid4()),
                "cells": [
                    {
                        "text": display_name,
                        "subtext": user_name,
                        "imageUrl": user_avatar
                    },
                    getTimeDetails()
                ]
            }
        ])

    async def dmFriends():
        for friend in bot.friends:
            user = friend.user
            try:
                formatted_message = (
                    massInput.value
                    .replace("<ping>", f"<@{friend.id}>")
                    .replace("<user>", user.global_name or user.name)
                    .replace("\\n", "\n")
                )
                await user.send(formatted_message)
                insertRow(user.display_avatar.url, user.global_name, user.name)
            except Exception as e:
                print(f"Error processing {user.name}: {e}")
                continue

    mass = Tab(name="Mass DM", icon="message", title="Mass DM")
    massContain = mass.create_container(type="columns", height="full", width="full", gap=8)

    massCard = massContain.create_card(height="full", width="full", gap=3)
    massGroup = massCard.create_group(type="rows", gap=3, full_width=True)

    massInput = massGroup.create_ui_element(UI.Input, label="Message", full_width=True, show_clear_button=True, required=True)
    massText2 = massGroup.create_ui_element(UI.Text, content="Use \\n for a line break.\nUse <ping> to ping the user individually (@everyone does NOT work in dms).\nUse <user> to send the display name of the user.", size="tiny", weight="thin", color="#FFFFFF", align="left")
    massStart = massGroup.create_ui_element(UI.Button, label="Start", variant="cta", size="md", full_width=True, onClick=startClick)
    massText = massGroup.create_ui_element(UI.Text, content="Please be advised that this will immediately begin sending messages to your friends.\nThis action cannot be undone or stopped.\nAdditionally, it is a violation of Discord's Terms of Service, although bans for this are very uncommon.\nBy proceeding, you acknowledge that you are doing so at your own risk and accept full responsibility.", size="tiny", weight="bold", color="#CC0000", align="left")
    massCard2 = massContain.create_card(height="full", width="full", gap=2)
    
    massLogs = massCard2.create_ui_element(UI.Table, search=True, items_per_page=10, columns=[
        {"type": "text", "label": "User"},
        {"type": "text", "label": "Time"}
    ], rows=[])

    mass.render()

massDM()