@nightyScript(
    name="Payment Settings V2",
    author="rico x Wraith",
    description="UI Script | Configure payment information display through a user interface",
    usage="UI Script"
)
def paymentSettings():
    os.makedirs(f'{getScriptsPath()}/scriptData', exist_ok=True)
    script_config_path = f"{getScriptsPath()}/scriptData/payments.json"
    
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

    ## helper functions
    def isValidCashtag(cashtag):
        return bool(re.fullmatch(r"\$[a-zA-Z0-9]{1,15}", cashtag)) or not cashtag

    def isValidCryptoAddress(address):
        return bool(re.fullmatch(r"[LM][a-km-zA-HJ-NP-Z1-9]{25,34}", address)) or not address

    def isValidPaypal(email):
        return bool(re.fullmatch(r"[^@]+@[^@]+\.[^@]+", email)) or not email

    def isValidVenmo(venmo):
        return bool(re.fullmatch(r"@[a-zA-Z0-9_]+", venmo)) or not venmo

    def validateCashtag(new_value, current_input):
        if not isValidCashtag(new_value):
            current_input.invalid = True
            current_input.error_message = "Invalid CashApp tag. Must start with $ and be 1-15 alphanumeric characters."
            return False
        current_input.invalid = False
        current_input.error_message = None
        updateSetting("cashapp", new_value)
        return True

    def validateLtcAddress(new_value, current_input):
        if not isValidCryptoAddress(new_value):
            current_input.invalid = True
            current_input.error_message = "Invalid Litecoin address format."
            return False
        current_input.invalid = False
        current_input.error_message = None
        updateSetting("litecoin", new_value)
        return True

    def validatePaypal(new_value, current_input):
        if not isValidPaypal(new_value):
            current_input.invalid = True
            current_input.error_message = "Invalid PayPal email format."
            return False
        current_input.invalid = False
        current_input.error_message = None
        updateSetting("paypal", new_value)
        return True

    def validateVenmo(new_value, current_input):
        if not isValidVenmo(new_value):
            current_input.invalid = True
            current_input.error_message = "Invalid Venmo handle. Must start with '@' and contain alphanumeric characters or underscores."
            return False
        current_input.invalid = False
        current_input.error_message = None
        updateSetting("venmo", new_value)
        return True

    ## ui functions
    def checkPaypalInput(new_value):
        validatePaypal(new_value, paypal_input)

    def checkCashtagInput(new_value):
        validateCashtag(new_value, cashtag_input)

    def checkLtcInput(new_value):
        validateLtcAddress(new_value, ltc_input)

    def checkVenmoInput(new_value):
        validateVenmo(new_value, venmo_input)

    ## Actual Tab
    payment_tab = Tab(name="Payment Settings", title="Payment Settings", icon="calc")
    p_container = payment_tab.create_container(type="columns")
    payment_card = p_container.create_card(height="full", width="full", gap=4)

    ## Payment section
    payment_card.create_ui_element(UI.Text, content="Payment Methods", size="xl", weight="bold")
    
    payment_card.create_ui_element(UI.Text, content=f"To send your payment methods, use the {bot.command_prefix}payments command.", size="base", weight="bold", margin="mt-2")

    # Create a group for the input fields
    payment_group = payment_card.create_group(type="columns", gap=3, full_width=True)

    # PayPal Input
    paypal_input = payment_group.create_ui_element(
        UI.Input,
        label="PayPal Email (leave blank to exclude)",
        placeholder=getSetting("paypal") or "PAYPAL EMAIL HERE",
        show_clear_button=True,
        onInput=checkPaypalInput,
        full_width=True
    )

    # CashApp Input
    cashtag_input = payment_group.create_ui_element(
        UI.Input,
        label="CashApp Tag (leave blank to exclude)",
        placeholder=getSetting("cashapp") or "CASHTAG HERE",
        show_clear_button=True,
        onInput=checkCashtagInput,
        full_width=True
    )

    # Litecoin Input
    ltc_input = payment_card.create_ui_element(
        UI.Input,
        label="Litecoin Address (leave blank to exclude)",
        placeholder=getSetting("litecoin") or "LTC ADDY HERE",
        show_clear_button=True,
        onInput=checkLtcInput,
        full_width=True
    )

    # Venmo Input
    venmo_input = payment_group.create_ui_element(
        UI.Input,
        label="Venmo Handle (leave blank to exclude)",
        placeholder=getSetting("venmo") or "@VENMO HANDLE HERE",
        show_clear_button=True,
        onInput=checkVenmoInput,
        full_width=True
    )

    @bot.command()
    async def payment(ctx):
        await ctx.message.delete()
        payments = {
            "PayPal": getSetting("paypal"),
            "CashApp": getSetting("cashapp"),
            "Litecoin": getSetting("litecoin"),
            "Venmo": getSetting("venmo"),
        }
        valid_payments = [f"> {name}: **{value}**" for name, value in payments.items() if value]
        if valid_payments:
            instructions = (
                "**💳 Payment Instructions 💳**\n\n"
                "1️⃣ Ensure the transaction is completed successfully.\n"
                "2️⃣ Provide a screenshot of the transaction details as proof of payment.\n"
                "3️⃣ Make sure the screenshot is **clear** and **uncropped**.\n\n"
                "**⚠️ Rules for Payment ⚠️**\n"
                "- Payments must be sent as **Friends & Family (F&F)**.\n"
                "- Double-check the address before sending funds.\n"
                "- **All payments are non-refundable** in case of errors or incorrect transactions.\n"
                "- Do **NOT** include any notes or memos with the transaction.\n\n"
                "### Accepted Payment Methods ###\n"
                + "\n".join(valid_payments)
            )
            await ctx.send(instructions)
        else:
            await ctx.send("> No payment methods have been set up.")

    payment_tab.render()

paymentSettings()
