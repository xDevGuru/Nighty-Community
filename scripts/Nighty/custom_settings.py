@nightyScript(
    name="Custom settings", 
    author="nighty.one",
    description="UI Script | Change basic nighty settings through the user interface, this serves as example for our new ui scripting system", 
    usage="UI Script"
)
def customSettings():
    ## helper functions
    def isValidPrefix(prefix):
        return bool(re.fullmatch(r"[^\s]{1,10}", prefix))

    def isValidUrl(string):
        regex = re.compile(r'^(https?)://[^\s/$.?#].[^\s]*$', re.IGNORECASE)
        return bool(regex.match(string)) or not string
    def isValidUsername(string):
        return 2 <= len(string) <= 32 or not string
    
    def restartNighty():
        os.execv(sys.executable, ["python"] + sys.argv)

    def reloadNighty():
        ui.reload()

    def validatePrefix(new_value, current_input):
        if not isValidPrefix(new_value):
            current_input.invalid = True
            current_input.error_message = "A prefix must be 1 to 10 characters long and cannot contain spaces or invisible characters."
            return False
        current_input.invalid = False
        current_input.error_message = None
        return True
    def validateDeleteTimer(new_value, current_input):
        if not new_value.isdigit():
            current_input.invalid = True
            current_input.error_message = "The delete timer must be a valid number."
            return False
        current_input.invalid = False
        current_input.error_message = None
        return True
    def validateAppName(new_value, current_input):
        if not isValidUsername(new_value):
            current_input.invalid = True
            current_input.error_message = "Invalid name. Usernames must be between 2 and 32 characters in length."
            return
        current_input.invalid = False
        current_input.error_message = None

    def validateAppUrl(new_value, current_input):
        if not isValidUrl(new_value):
            current_input.invalid = True
            current_input.error_message = "Invalid URL"
            return
        current_input.invalid = False
        current_input.error_message = None


    ## ui functions
    # app
    def checkAppNameInput(new_value):
        validateAppName(new_value, app_name_input)
    def checkAppAvatarInput(new_value):
        validateAppUrl(new_value, app_avatar_input)
    def checkAppBannerInput(new_value):
        validateAppUrl(new_value, app_banner_input)
    async def applyAppEdits():
        app_button.loading = True
        result = await editNightyApp(name=app_name_input.value, avatar_url=app_avatar_input.value, banner_url=app_banner_input.value)
        app_button.loading = False
        if result["status"] == "success": 
            settings_tab.toast(type="SUCCESS", title=f"App edit applied", description=f"The application has been successfully edited.")
            app_name_input.placeholder, app_avatar_input.placeholder, app_banner_input.placeholder = getAppData()
        else:
            settings_tab.toast(type="ERROR", title=f"App edit failed", description=result["message"])

    # nighty (bot)
    def setNightyPrefix(new_prefix):
        if validatePrefix(new_prefix, prefix_input):
            updateConfig("prefix", new_prefix)
    def setNightyDeleteTimer(new_value):
        if validateDeleteTimer(new_value, deletetimer_input):
            updateConfig("deletetimer", int(new_value))
    def toggleNitroSniper(checked):
        updateConfig("nitrosniper", checked)
        toggle = "on" if checked else "off"
        settings_tab.toast(type="INFO", title=f"Nitro sniper", description=f"Turned {toggle}")
    def setNightySession(new_value):
        updateConfig("session", new_value[0])
        settings_tab.toast(type="INFO", title=f"Changed session to {new_value[0]}", description="Applies on next restart")


    ## Actual Tab
    settings_tab = Tab(name="Custom settings", title="Custom settings", icon="preferences")
    s_container = settings_tab.create_container(type="columns")
    sr_container = settings_tab.create_container(type="rows")
    bot_card = s_container.create_card(height="full", width="full", gap=4)

    ## Bot section
    bot_card.create_ui_element(UI.Text, content="Bot", size="xl", weight="bold")

    prefix_n_deletetimer = bot_card.create_group(type="columns", gap=3, full_width=True)

    prefix_input = prefix_n_deletetimer.create_ui_element(UI.Input, label="Prefix (message commands)", placeholder=bot.command_prefix, onInput=setNightyPrefix, full_width=True)
    deletetimer_input = prefix_n_deletetimer.create_ui_element(UI.Input, label="Delete timer", placeholder=getConfigData()["deletetimer"], onInput=setNightyDeleteTimer, full_width=True)

    
    session_select = bot_card.create_ui_element(UI.Select, full_width=True, label="Nighty's session", onChange=setNightySession, selected_items=[getConfigData()["session"]], items=[
        {
            "id": "windows",
            "title": "Windows",
            "iconUrl": "https://img.icons8.com/color/512/windows-11.png"
        },
        {
            "id": "linux",
            "title": "Linux",
            "iconUrl": "https://freepngdesign.com/content/uploads/images/linux-7599.png"
        },
        {
            "id": "ios",
            "title": "iOS",
            "iconUrl": "https://img.icons8.com/ios_filled/512/FFFFFF/ios-logo.png"
        },
        {
            "id": "android",
            "title": "Android",
            "iconUrl": "https://cdn-icons-png.flaticon.com/512/174/174836.png"
        },
        {
            "id": "ps5",
            "title": "PS5",
            "iconUrl": "https://img.icons8.com/?size=512&id=r9EIEnFX727Q&format=png"
        },
    ])
    nitrosniper_toggle = bot_card.create_ui_element(UI.Toggle, label="Nitro sniper", checked=getConfigData()["nitrosniper"], onChange=toggleNitroSniper)

    ## App section
    app_card = sr_container.create_card(height="full", width="full", gap=4)

    app_card.create_ui_element(UI.Text, content="Application", size="xl", weight="bold")
    app_group = app_card.create_group(type="columns", gap=3, full_width=True)
    app_bannner_group = app_card.create_group(type="columns", gap=3, full_width=True)
    current_app_name, current_app_avatar, current_app_banner = getAppData()
    app_name_input = app_group.create_ui_element(UI.Input, label="Name", placeholder=current_app_name, show_clear_button=True, onInput=checkAppNameInput, full_width=True)
    app_avatar_input = app_group.create_ui_element(UI.Input, label="Avatar URL", placeholder=current_app_avatar, show_clear_button=True, onInput=checkAppAvatarInput, full_width=True)
    app_banner_input = app_bannner_group.create_ui_element(UI.Input, label="Banner URL", placeholder=current_app_banner, show_clear_button=True, onInput=checkAppBannerInput, full_width=True)
    app_button = app_card.create_ui_element(UI.Button, label='Apply', disabled=False, full_width=True, onClick=applyAppEdits)


    ## misc
    misc_card = s_container.create_card(height="full", width="full", gap=5, horizontal_align="center")
    misc_card.create_ui_element(UI.Text, content="Misc", size="xl", weight="bold")
    reload_button = misc_card.create_ui_element(UI.Button, label='Reload UI', disabled=False, full_width=True, onClick=reloadNighty)
    reload_scripts_button = misc_card.create_ui_element(UI.Button, label='Reload Scripts', disabled=False, full_width=True, onClick=reloadScripts)
    restart_button = misc_card.create_ui_element(UI.Button, label='Restart Nighty', disabled=False, full_width=True, onClick=restartNighty)


    settings_tab.render()

customSettings()
