# Thank you for downloading this script!
# Edit line 13 with your message and you're ready to go!
# Made with ❤️ by FLixer

@nightyScript(
    name="Watermark Adder",
    author="Flixer",
    description="Adds a watermark at the end of your message",
    usage="This script works automatically after being loaded."
)
def message_editor():
    os.makedirs(f'{getScriptsPath()}/scriptData', exist_ok=True)
    script_config_path = f"{getScriptsPath()}/scriptData/watermarkAdder.json"
    
    def updateSetting(key, value):
        json.dump({**(json.load(open(script_config_path, 'r', encoding="utf-8", errors="ignore")) if os.path.exists(script_config_path) else {}), key: value}, open(script_config_path, 'w', encoding="utf-8", errors="ignore"), indent=2)

    def getSetting(key=None):
        return (lambda p: (settings := json.load(open(p, 'r', encoding="utf-8", errors="ignore"))) and settings.get(key) if key else settings)(script_config_path) if os.path.exists(script_config_path) else (None if key else {})

    def updateInputState(input, invalid=False, error_message=None):
        input.invalid = invalid
        input.error_message = error_message

    def setWatermarkSuffix(value):
        updateInputState(wa_input, False, None)
        updateSetting("watermark", value)

    def setWatermarkState(checked):
        updateSetting("state", checked)

    wa_tab = Tab(name='Watermark Adder', title="Watermark Adder", icon="magic")
    wa_container = wa_tab.create_container(type="rows")
    wa_card = wa_container.create_card(height="full", width="full", gap=3)
    wa_toggle = wa_card.create_ui_element(UI.Toggle, label="Watermark", onChange=setWatermarkState, checked=getSetting("state") if getSetting("state") else False)
    wa_input = wa_card.create_ui_element(UI.Input, label="Custom suffix", full_width=True, required=True, onInput=setWatermarkSuffix, placeholder=str(getSetting("watermark")))



    custom_suffix = "It's me Flixer"  # Change it to whatever u want

    @bot.listen("on_message")
    async def addWatermark(message):
        try:
            if message.author != bot.user or not getSetting("state"):
                return
            custom_suffix = getSetting("watermark")
            edited_content = f"{message.content}\n-# {custom_suffix}"
            await message.edit(content=edited_content)

        except discord.Forbidden:
            pass
        except discord.HTTPException:
            pass
        except Exception:
            pass
        
    wa_tab.render()
message_editor()
