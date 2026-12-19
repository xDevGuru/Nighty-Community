@nightyScript(
    name="Auto Hide on Startup", 
    author="nes",
    description="Hide nighty on startup", 
    usage="To be enabled through the Auto Hide tab."
)
def autoHide():
    os.makedirs(f'{getScriptsPath()}/scriptData', exist_ok=True)
    script_config_path = f"{getScriptsPath()}/scriptData/autoHideStartup.json"


    def updateSetting(key, value):
        settings = json.load(open(script_config_path, 'r', encoding="utf-8", errors="ignore")) if os.path.exists(script_config_path) else {}
        settings[key] = value
        json.dump(settings, open(script_config_path, 'w', encoding="utf-8", errors="ignore"), indent=2)

    def getSetting(key=None):
        if os.path.exists(script_config_path):
            with open(script_config_path, 'r', encoding="utf-8", errors="ignore") as f:
                settings = json.load(f)
            return settings.get(key) if key else settings
        return None if key else {}
    
    if getSetting("hide"):
        main_api.hide()
        showToast(title="Auto Hide", text="Nighty has been hidden to system tray, to stop this, disable it from the 'Auto Hide' tab.")
        updateSetting("hide", False)
        return
    elif getSetting("hide") is None:
        updateSetting("hide", False)

    
    if getSetting("auto_hide") is None:
        updateSetting("auto_hide", False)

    close = main_api.close
    def hideNighty():
        updateSetting("hide", True)
        close()
    def showNighty():
        updateSetting("hide", False)
        close()

    main_api.close = hideNighty if getSetting("auto_hide") else showNighty
    def toggleAutoHide(checked):
        updateSetting("auto_hide", checked)
        main_api.close = hideNighty if checked else showNighty
        ahs_tab.toast(type="INFO", title="Auto Hide", description=f"Enabled: {checked}")

    ahs_tab = Tab(name='Auto Hide', title="Auto Hide Nighty on Startup", icon="power")
    ahs_container = ahs_tab.create_container(type="rows")
    ahs_card = ahs_container.create_card(height="auto", width="auto", gap=3)
    ahs_card.create_ui_element(UI.Text, content="When enabled, Nighty will automatically hide itself to the system tray on the next startup.", size="sm")
    ahs_toggle = ahs_card.create_ui_element(UI.Toggle, label="Auto Hide Nighty on next Startup", checked=getSetting("auto_hide"), onChange=toggleAutoHide)
    
    ahs_tab.render()

autoHide()
