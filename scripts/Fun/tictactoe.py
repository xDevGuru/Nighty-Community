""" 
Hello! thank you for downloading this script!
This a Tic Tac Toe script with advanced checks to 
ensure a fair gameplay! 

NOTE: to NOT have the match message deleted mid match 
i recommend turning your nighty auto message delete to 
90s.

Start playing with: (prefix)ttt {user_to_play_against}

Made with ❤️ by Flixer
Tester: @gx_intel

"""

@nightyScript(
    name="Tic Tac Toe",
    author="Flixer",
    description="Play Tic Tac Toe with another user using reactions and messages.",
    usage="ttt <user_to_play_against>"
)
def tictactoe():
    @bot.command(usage="<user_to_play_against>", description="Play Tic Tac Toe with another user.")
    async def ttt(ctx, opponent: discord.User):
        if opponent.bot:
            await ctx.send("⚠️ You cannot play Tic Tac Toe with a bot.")
            return

        board = [":white_large_square:" for _ in range(9)]
        symbols = {ctx.author: ":x:", opponent: ":o:"}
        message = None

        current_player = random.choice([ctx.author, opponent])
        opponent_player = opponent if current_player == ctx.author else ctx.author

        def format_board():
            return (
                f"\n1️⃣ {board[0]} 2️⃣ {board[1]} 3️⃣ {board[2]}\n"
                f"4️⃣ {board[3]} 5️⃣ {board[4]} 6️⃣ {board[5]}\n"
                f"7️⃣ {board[6]} 8️⃣ {board[7]} 9️⃣ {board[8]}"
            )

        async def resend_message():
            nonlocal message
            message = await ctx.send(f"**Tic Tac Toe**\n{format_board()}\nReact with the numbers or type `1-9` to play (type `stop` / `end` to end match)!\n**Current turn:** {current_player.mention}")
            for emoji in ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]:
                await message.add_reaction(emoji)

        async def check_winner():
            winning_combinations = [
                (0, 1, 2), (3, 4, 5), (6, 7, 8),
                (0, 3, 6), (1, 4, 7), (2, 5, 8),
                (0, 4, 8), (2, 4, 6)
            ]

            for combo in winning_combinations:
                if board[combo[0]] == board[combo[1]] == board[combo[2]] and board[combo[0]] != ":white_large_square:":
                    return board[combo[0]]

            if all(square != ":white_large_square:" for square in board):
                return "Draw"

            return None

        async def handle_turn(player, position):
            nonlocal current_player, opponent_player
            if player != current_player:
                await ctx.send(f"⚠️ It's not your turn, {player.mention}!")
                return False

            if board[position] != ":white_large_square:":
                await ctx.send(f"⚠️ That spot is already taken. Choose a different number.")
                return False

            board[position] = symbols[player]
            winner = await check_winner()
            if winner:
                if winner == "Draw":
                    await ctx.send(f"**Game Over: It's a Draw!**\n{format_board()}")
                else:
                    winner_user = ctx.author if symbols[ctx.author] == winner else opponent
                    await ctx.send(f"**Game Over: {winner_user.mention} wins!**\n{format_board()}")

                return True

            current_player, opponent_player = opponent_player, current_player
            return False

        instructions = (
            "Welcome to **Tic Tac Toe**!\n\n"
            "**How to play:**\n"
            "1. Player 1 (the one who started the game) types the number (1-9) to place their X.\n"
            "2. Player 2 reacts with the corresponding emoji (1️⃣ to 9️⃣) to place their O.\n\n"
            "The game will start in 5 seconds!"
        )
        instruction_message = await ctx.send(instructions)
        await asyncio.sleep(5)
        await instruction_message.delete()

        await resend_message()

        def check_reaction(reaction, user):
            return user == current_player and str(reaction.emoji) in ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"] and reaction.message.id == message.id

        stop_words = {"stop", "end", "cancel", "forfeit", "quit"}

        def check_message(m):
            if m.channel.id != ctx.channel.id:
                return False
            c = m.content.strip().lower()
            if m.author in (ctx.author, opponent) and c in stop_words:
                return True
            return m.author == current_player and c.isdigit() and 1 <= int(c) <= 9

        while True:
            try:
                if current_player == ctx.author:
                    msg = await bot.wait_for("message", check=check_message, timeout=30)
                    c = msg.content.strip().lower()
                    try:
                        await msg.delete()
                    except Exception:
                        pass
                    if c in stop_words:
                        await ctx.send(f"🛑 Tic Tac Toe match ended by {msg.author.mention}.")
                        break
                    position = int(c) - 1
                else:
                    def _check_stop_any(m):
                        return m.channel.id == ctx.channel.id and m.author in (ctx.author, opponent) and m.content.strip().lower() in stop_words
                    react_task = asyncio.create_task(bot.wait_for("reaction_add", check=check_reaction, timeout=30))
                    stop_task = asyncio.create_task(bot.wait_for("message", check=_check_stop_any, timeout=30))
                    done, pending = await asyncio.wait({react_task, stop_task}, return_when=asyncio.FIRST_COMPLETED)
                    for pt in pending:
                        pt.cancel()
                    res = next(iter(done)).result()
                    if isinstance(res, discord.Message):
                        try:
                            await res.delete()
                        except Exception:
                            pass
                        await ctx.send(f"🛑 Tic Tac Toe match ended by {res.author.mention}.")
                        break
                    reaction, user = res
                    position = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"].index(str(reaction.emoji))

                game_over = await handle_turn(current_player, position)

                if not game_over:
                    try:
                        await message.edit(content=f"**Tic Tac Toe**\n{format_board()}\n**Current turn:** {current_player.mention}")
                    except discord.NotFound:
                        await resend_message()

                if game_over:
                    break

            except asyncio.TimeoutError:
                await ctx.send(f"⚠️ {current_player.mention} took too long! Ending the game.")
                break

tictactoe()
