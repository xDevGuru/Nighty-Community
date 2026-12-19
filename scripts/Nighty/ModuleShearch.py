import sys

@nightyScript(
    name="Module Viewer",
    author="feketefh",
    description="For Nighty Scripters | UI script to displays and search in imported modules",
    usage=" "
)
def create_module_viewer_tab():
    tab = Tab(name="Module Viewer", icon="search")
    container = tab.create_container(type="columns", height="full", width="full", gap=8)
    
    left_card = container.create_card()
    right_card = container.create_card()
    
    module_texts = []
    result_texts = []
    
    def update_results(value):
        query = value.lower()
        
        for text_element in result_texts:
            text_element.visible = query in text_element.content.lower()
    
    search_input = left_card.create_ui_element(
        UI.Input,
        label="Search Modules",
        placeholder="Enter module name...",
        onInput=update_results
    )
    
    result_group = left_card.create_group(type="rows")


    all_modules_group = right_card.create_group(type="rows")
    for module in sorted(sys.modules):
        text_element = all_modules_group.create_ui_element(UI.Text, content=module, size="sm")
        module_texts.append(text_element)
        
        result_text = result_group.create_ui_element(UI.Text, content=module, size="sm", visible=False)
        result_texts.append(result_text)
    
    tab.render()

create_module_viewer_tab()