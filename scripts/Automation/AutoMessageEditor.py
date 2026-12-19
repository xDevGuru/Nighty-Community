@nightyScript(
    name="Auto Message Editer",
    author="Polak",
    description="Auto edits messages with specific keywords"
)
def AutoMessageEditor():
    os.makedirs(f'{getScriptsPath()}/scriptData', exist_ok=True)
    script_config_path = f"{getScriptsPath()}/scriptData/autoMessageEditer.json"
    
    def updateSetting(key, value):
        json.dump({**(json.load(open(script_config_path, 'r', encoding="utf-8", errors="ignore")) if os.path.exists(script_config_path) else {}), key: value}, open(script_config_path, 'w', encoding="utf-8", errors="ignore"), indent=2)

    def getSetting(key=None):
        if not os.path.exists(script_config_path):
            return None if key else {}
        with open(script_config_path, 'r', encoding="utf-8", errors="ignore") as f:
            settings = json.load(f)
        return settings.get(key) if key else settings
    
    def removeSetting(key):
        settings = getSetting()
        if key in settings:
            del settings[key]
            with open(script_config_path, 'w', encoding="utf-8", errors="ignore") as f:
                json.dump(settings, f, indent=2)

    shorten_entries = []

    def insertEntry(shorten, replacement, extras={}):
        ame_entries_table.insert_rows([{
            "id": str(uuid.uuid4()),
            "cells": [
                {
                    "text": shorten
                },
                {
                    "text": replacement
                },
                extras
            ]
        }])

    def getRowEntry(row_id):
        return next((entry for entry in ame_entries_table.rows if entry["id"] == row_id), None)

    def deleteEntry(row_id):
        row = getRowEntry(row_id)
        extras = row['cells'][-1]
        if "key" in extras:
            removeSetting(extras["key"])
            ame_entries_table.delete_rows([row_id])
            ame_tab.toast(type="INFO", title="Entry Deleted", description=f"{extras['key']} has been deleted.")

    def addEntry():
        for entry in shorten_entries:
            for key, value in entry.items():
                if key.value and value.value:
                    updateSetting(key.value, value.value)
                    insertEntry(key.value, value.value, {"key": key.value})
                    ame_tab.toast(type="SUCCESS", title="Entry Added", description=f"{key.value} will get edited to {value.value}.")
    ame_tab = Tab(name='Auto Editer', title="Auto Message Editer", icon="convert")
    ame_container = ame_tab.create_container(type="rows")
    ame_card = ame_container.create_card(height="full", width="full", gap=3)
    ame_card.create_ui_element(UI.Text,
        content="Words you want to edit",
        size="sm",
        weight="bold",
        color="#FFFFFF",
        align="left"
    )
    ame_entry_group = ame_card.create_group(type="columns", gap=3, full_width=True)
    ame_shorten_input = ame_entry_group.create_ui_element(UI.Input, label="Shorten", show_clear_button=True, full_width=True, required=True, placeholder="dc")
    ame_replacement_input = ame_entry_group.create_ui_element(UI.Input, label="Replacement", show_clear_button=True, full_width=True, required=True, placeholder="Discord")
    shorten_entries.append({ame_shorten_input: ame_replacement_input})
    ame_entry_group.create_ui_element(
        UI.Button,
        label="Add",
        onClick=addEntry
    )

    ame_entries_table = ame_card.create_ui_element(UI.Table, selectable=False, search=True, items_per_page=5, columns=[
            { "type": "text", "label": "Shorten" },
            { "type": "text", "label": "Replacement" },
            { "type": "button", "label": "Actions", "buttons": [
                { "label": "Delete", "color": "danger", "onClick": deleteEntry },
            ] },
        ],
        rows=[]
    )

    settings = getSetting()
    for shorten, replacement in settings.items():
        insertEntry(shorten, replacement, {"key": shorten})

    @bot.listen("on_message")
    async def on_message(message):
        if message.author.id == bot.user.id and not message.author.bot:
            settings = getSetting()
            if any(re.search(r"\b{}\b".format(re.escape(keyword)), message.content, re.IGNORECASE) for keyword in settings):
                replaced_message = message.content

                for keyword, replacement in settings.items():
                    if keyword and replacement:
                        replaced_message = re.sub(r"\b{}\b".format(re.escape(keyword)), replacement, replaced_message, flags=re.IGNORECASE)

                if replaced_message != message.content:
                    await message.edit(content=replaced_message)

    ame_tab.render()
AutoMessageEditor()