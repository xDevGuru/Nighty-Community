"""
🎰 Slots v2 Guide 🎰

This script will bankrupt you.... 💸  

🔥 HOW TO PLAY:
→ <p>slots 420       Bet 420 coins (any number > 0 works)
→ <p>slots all       Get broke fast
→ <p>slots bal       Check your debt

💸 BANK RULES:
→ Start with 5000 free coins
→ Get 5000 ONLY if balance ≤ 0

📝 NOTE:
Your balance resets to 5000 coins ONLY if you're broke AF
(thanks f_a_x for the betting system idea)
"""

@nightyScript(
    name="Slots v2",
    author="_fxd.",
    description="Slots Game with Betting System",
    usage="slots <bet: number|'all'|'balance'|'bal'>"
)

def SlotsScript():
    import random
    import asyncio
    import json
    from pathlib import Path


    # Set up bank
    json_folder = Path(getScriptsPath()) / "json"
    json_folder.mkdir(exist_ok=True)
    bank_file = json_folder / "slots.json"

    def init_bank():
        if not bank_file.exists():
            with open(bank_file, "w") as f:
                json.dump({"balance": 5000}, f)
        else:
            try:
                with open(bank_file, "r") as f:
                    data = json.load(f)
                    current_balance = data.get("balance", 0)

                if current_balance <= 0:
                    with open(bank_file, "w") as f:
                        json.dump({"balance": 5000}, f)

            except (FileNotFoundError, json.JSONDecodeError):
                with open(bank_file, "w") as f:
                    json.dump({"balance": 5000}, f)

    def load_bank():
        try:
            with open(bank_file, "r") as f:
                data = json.load(f)
                return data.get("balance", 5000)
        except (FileNotFoundError, json.JSONDecodeError):
            return 5000

    def save_bank(balance):
        with open(bank_file, "w") as f:
            json.dump({"balance": balance}, f, indent=4)


    # most important part

    @bot.command()
    async def slots(ctx, arg: str = None):
        await ctx.message.delete()
        init_bank()
        bal = load_bank()

        if arg is None:
            await ctx.send("Usage: `.slots <amount|all|balance|bal>`", delete_after=10)
            return

        if arg.lower() == "balance" or arg.lower() == "bal":
            await ctx.send(f"💰 **Your balance: {bal}**", delete_after=10)
            return

        try:
            bet = bal if arg.lower() == "all" else int(arg)
            if bet <= 0:
                await ctx.send("❌ **Bet must be positive!**", delete_after=5)
                return
            if bet > bal:
                await ctx.send(f"❌ **Not enough funds! Your balance: {bal}**", delete_after=5)
                return
        except ValueError:
            await ctx.send("❌ **Invalid bet! Use a number or 'all'**", delete_after=5)
            return

        bal -= bet
        save_bank(bal)

        symbols = ["⭐", "💎", "🔥"]
        current_icons = ["❔", "❔", "❔"]

        info_line = f"│ 💵 Bet: {bet} │ Balance: {bal} │\n"
        
        msg = await ctx.send(
            f"╭───────────────╮\n"
            f"│ 🎰 **SLOTS** 🎰 │\n"
            f"├───────────────┤\n"
            f"│ {' | '.join(current_icons)} │\n"
            f"├───────────────┤\n"
            f"{info_line}"
            f"│ ⏳ *Spinning...* │\n"
            f"╰───────────────╯"
        )


        for i in range(3):
            await asyncio.sleep(1)
            current_icons[i] = random.choice(symbols)
            info_line = f"│ 💵 Bet: {bet} │ Balance: {bal} │\n"
            await msg.edit(content=(
                f"╭───────────────╮\n"
                f"│ 🎰 **SLOTS** 🎰 │\n"
                f"├───────────────┤\n"
                f"│ {' | '.join(current_icons)} │\n"
                f"├───────────────┤\n"
                f"{info_line}"
                f"│ ⏳ *Spinning...* │\n"
                f"╰───────────────╯"
            ))


        # Final result
        s1, s2, s3 = current_icons
        win = (s1 == s2 == s3)
        payout = bet * 10 if win else 0
        bal += payout
        save_bank(bal)

        result_msg = f"💰 **JACKPOT! +{payout}**" if win else "❌ **Lost!**"
        
        
        # Credits ChatGPT (Win/Loss Roasts)

        win_comments = [
            "💵 Time to quit your job!",
            "🎉 Drinks on you tonight!",
            "😎 Maybe Vegas is calling?",
            "🏆 Tell your friends you’re rich now!",
            "🔥 This must be your lucky day!",
            "💎 Welcome to the high-roller club!",
            "🤑 Bet you won’t cash out!",
            "📞 IRS is on the line...",
            "🚀 Straight to the moon, baby!",
            "🎲 Double or nothing?",
            "🎰 This machine must be broken!",
            "🤩 Jackpot? Or just pure skill?",
            "💼 Time to make gambling your career!",
            "🌟 A star is born… in the casino!",
            "💰 Somebody’s buying dinner tonight!",
            "🎩 Rich people problems incoming...",
            "👑 Bow down to the slot king/queen!",
            "💸 Just don’t tell your accountant.",
            "🥂 Pop the champagne, you did it!",
            "🤞 Hope you bet the rent money on this!",
            "💌 This win stamped 'Approved by f_a_x'"
        ]

        lose_comments = [
            "💀 Just like your bank account...",
            "🎭 Maybe try crying? It helps.",
            "🃏 House always wins, buddy.",
            "🥶 Cold streak or skill issue?",
            "📉 Investments looking similar?",
            "🏚️ Homeless speedrun any%",
            "🤡 Gambling addiction is real...",
            "🎭 How’s that 0% win rate feeling?",
            "🪦 RIP your imaginary savings.",
            "🚫 Ever thought about getting a job?",
            "🎯 Just aim for better luck next time!",
            "🕳️ Deeper into the financial void you go!",
            "🔄 One more spin? Yeah, that’s the spirit...",
            "📞 Bank just called… they’re concerned.",
            "🧊 This luck is colder than Antarctica.",
            "💸 Your wallet is now officially crying.",
            "🌪️ Your money just got Thanos snapped.",
            "🔪 That loss cut deeper than expected...",
            "🍽️ Dinner tonight: instant noodles.",
            "🐀 The rats in your walls are laughing at you.",
            "💸 This loss sponsored by _fxd. Casino™",
            "🥷 f_a_x stole your money..."
        ]

        comment = random.choice(win_comments if win else lose_comments)

        final_msg = (
            f"╭───────────────╮\n"
            f"│ 🎰 **SLOTS** 🎰 │\n"
            f"├───────────────┤\n"
            f"│ {s1} | {s2} | {s3} │\n"
            f"├───────────────┤\n"
            f"│ {result_msg} │\n"
            f"├───────────────┤\n"
            f"│ 💵 Bet: {bet} │ Payout: {payout} │\n"
            f"│ 💰 Balance: {bal} │\n"
            f"╰───────────────╯\n"
            f"{comment}\n"
            f"||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||||​||​||​||||​||||​||||​||||​||||​||||​||||​|||| https://tenor.com/view/casino-oldpeople-oldpeopleonslots-slots-vegas-gif-27586086")

        await msg.edit(content=final_msg)

SlotsScript()