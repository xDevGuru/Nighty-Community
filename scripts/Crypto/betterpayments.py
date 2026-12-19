from pathlib import Path
import json
import asyncio
import re

@nightyScript(
    name="Better Payments",
    author="m1nx",
    description="Native message forwarding for payment embeds across channels and DMs.",
    usage="<p>createpayment <name> <message_id_or_link> | <p>deletepayment <name> | <p>payments"
)
def payment_manager():
    """
    PAYMENT MANAGER SCRIPT
    ----------------------
    Save embed messages as payment commands (e.g. <p>ltc, .ltc) and natively
    forward the exact original embed to any channel or DM.

    COMMANDS:
    <p>createpayment <name> <message_id_or_link> - Save an embed message as a payment command
    <p>deletepayment <name>                      - Delete a saved payment command
    <p>payments                                  - List all configured payment commands
    <p><name>                                    - Natively forward the payment embed (e.g. <p>ltc or .ltc)
    """

    # === CONSTANTS & PATHS ===
    SCRIPT_NAME = "PaymentManager"
    BASE_DIR = Path(getScriptsPath()) / "json"
    DATA_FILE = BASE_DIR / "payment_methods.json"
    BASE_DIR.mkdir(parents=True, exist_ok=True)

    # === DATA HELPERS ===
    def load_payments() -> dict:
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def save_payments(data: dict) -> bool:
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"[{SCRIPT_NAME}] Save error: {e}", type_="ERROR")
            return False

    if not DATA_FILE.exists():
        save_payments({})

    # === MESSAGE LOCATOR & FORWARDERS ===
    async def locate_target_message(ctx, target_str: str):
        """Finds the target message by ID or Discord Message Link and returns (msg, channel_id, message_id)."""
        target_str = target_str.strip()

        # Parse Discord Message Link: https://discord.com/channels/{guild|@me}/{channel_id}/{message_id}
        link_match = re.search(r"discord\.com/channels/(?:@me|\d+)/(\d+)/(\d+)", target_str)
        if link_match:
            ch_id = int(link_match.group(1))
            msg_id = int(link_match.group(2))
            try:
                ch = bot.get_channel(ch_id) or await bot.fetch_channel(ch_id)
                if ch:
                    msg = await ch.fetch_message(msg_id)
                    return msg, ch_id, msg_id
            except Exception as e:
                print(f"[{SCRIPT_NAME}] Link fetch error: {e}", type_="ERROR")
                return None, ch_id, msg_id

        # Parse pure Message ID
        if target_str.isdigit():
            msg_id = int(target_str)
            # Try current channel
            try:
                msg = await ctx.channel.fetch_message(msg_id)
                return msg, ctx.channel.id, msg_id
            except Exception:
                pass

            # Search across all accessible server channels
            for guild in bot.guilds:
                for ch in guild.text_channels:
                    try:
                        msg = await ch.fetch_message(msg_id)
                        return msg, ch.id, msg_id
                    except Exception:
                        continue

        return None, None, None

    async def forward_payment_natively(ctx, p_info: dict):
        """Natively forwards the original message using Discord's official Message Forward API."""
        ch_id = p_info.get("channel_id")
        msg_id = p_info.get("message_id")

        forwarded = False

        # Method 1: Discord Native Forwarding (message_reference with type 1)
        if ch_id and msg_id:
            try:
                route = discord.http.Route("POST", f"/channels/{ctx.channel.id}/messages")
                payload = {
                    "message_reference": {
                        "type": 1,  # Type 1 = FORWARD in Discord API
                        "channel_id": str(ch_id),
                        "message_id": str(msg_id)
                    }
                }
                await bot.http.request(route, json=payload)
                forwarded = True
            except Exception as e:
                print(f"[{SCRIPT_NAME}] Native forward failed ({e}), attempting embed payload fallback...", type_="INFO")

        # Method 2: Send stored raw embed JSON directly via REST API
        if not forwarded:
            raw_embeds = p_info.get("embeds", [])
            content = p_info.get("content", "")
            if raw_embeds or content:
                try:
                    route = discord.http.Route("POST", f"/channels/{ctx.channel.id}/messages")
                    payload = {}
                    if raw_embeds:
                        payload["embeds"] = raw_embeds
                    if content:
                        payload["content"] = content
                    await bot.http.request(route, json=payload)
                    forwarded = True
                except Exception as e:
                    print(f"[{SCRIPT_NAME}] Raw embed send failed ({e})", type_="ERROR")

        # Method 3: Final fallback to ctx.send formatted text
        if not forwarded:
            title = p_info.get("title", "")
            content = p_info.get("content", "")
            image = p_info.get("image")

            msg_text = ""
            if title:
                msg_text += f"**{title}**\n\n"
            if content:
                msg_text += f"{content}\n"
            if image:
                msg_text += f"\n{image}"

            if msg_text.strip():
                await ctx.send(msg_text.strip())
            else:
                await ctx.send("❌ Error: Payment message could not be forwarded.")

    # === DYNAMIC COMMAND REGISTRATION ===
    def register_payment_command(cmd_name: str):
        """Dynamically registers the payment command with @bot.command."""
        cmd_name = cmd_name.lower().strip()

        if bot.get_command(cmd_name):
            bot.remove_command(cmd_name)

        @bot.command(name=cmd_name, description=f"Forward {cmd_name.upper()} payment embed.")
        async def dynamic_cmd(ctx, *, args: str = ""):
            try:
                await ctx.message.delete()
            except Exception:
                pass

            data = load_payments()
            p_info = data.get(cmd_name)
            if not p_info:
                await ctx.send(f"❌ Payment command `{cmd_name}` not found.")
                return

            await forward_payment_natively(ctx, p_info)

    # Register saved payment commands on script load
    saved_data = load_payments()
    for name in saved_data.keys():
        register_payment_command(name)

    # === COMMANDS ===

    @bot.command(
        name="createpayment",
        aliases=["addpayment", "cp"],
        description="Create a payment command from an embed message ID or message link."
    )
    async def create_payment(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        if not args.strip():
            await ctx.send(
                "⚠️ **Usage:** `<p>createpayment <command_name> <message_id_or_link>`\n"
                "*Examples:*\n"
                "• `<p>createpayment ltc 123456789012345678`\n"
                "• `<p>createpayment ltc https://discord.com/channels/123/456/789`"
            )
            return

        parts = args.strip().split()
        cmd_name = parts[0].lower().replace("<p>", "").replace(".", "").strip()
        target_str = parts[1] if len(parts) > 1 else ""

        msg, ch_id, msg_id = await locate_target_message(ctx, target_str)
        if not msg_id:
            await ctx.send("❌ Please provide a valid message ID or Discord message link.")
            return

        # Prepare payload store
        embeds_data = [e.to_dict() for e in msg.embeds] if (msg and msg.embeds) else []
        content_data = msg.content if msg else ""
        title_data = msg.embeds[0].title if (msg and msg.embeds and msg.embeds[0].title) else ""
        image_data = msg.embeds[0].image.url if (msg and msg.embeds and msg.embeds[0].image) else None

        payment_entry = {
            "channel_id": ch_id,
            "message_id": msg_id,
            "embeds": embeds_data,
            "content": content_data,
            "title": title_data,
            "image": image_data
        }

        # Save to JSON
        data = load_payments()
        data[cmd_name] = payment_entry

        if save_payments(data):
            register_payment_command(cmd_name)
            await ctx.send(f"✅ Payment command `<p>{cmd_name}` created! Uses native Discord forwarding.")
            print(f"[{SCRIPT_NAME}] Created payment command '{cmd_name}'", type_="SUCCESS")
        else:
            await ctx.send("❌ Failed to save payment command to disk.")

    @bot.command(
        name="deletepayment",
        aliases=[".deletepayment", "delpayment", "dp", "removepayment"],
        description="Delete a saved payment command."
    )
    async def delete_payment(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        cmd_name = args.strip().lower().replace("<p>", "").replace(".", "")
        if not cmd_name:
            await ctx.send("⚠️ **Usage:** `<p>deletepayment <command_name>`")
            return

        data = load_payments()
        if cmd_name in data:
            del data[cmd_name]
            save_payments(data)

            if bot.get_command(cmd_name):
                bot.remove_command(cmd_name)

            await ctx.send(f"✅ Payment command `<p>{cmd_name}` deleted.")
            print(f"[{SCRIPT_NAME}] Deleted payment command '{cmd_name}'", type_="SUCCESS")
        else:
            await ctx.send(f"❌ Payment command `<p>{cmd_name}` does not exist.")

    @bot.command(
        name="payments",
        aliases=["paymentlist", "paylist"],
        description="List all active payment commands."
    )
    async def list_payments(ctx, *, args: str = ""):
        try:
            await ctx.message.delete()
        except Exception:
            pass

        data = load_payments()
        if not data:
            await ctx.send("ℹ️ No payment commands configured yet. Use `<p>createpayment <name> <message_id_or_link>`.")
            return

        formatted_list = "\n".join(f"• `<p>{name}`" for name in data.keys())
        await ctx.send(f"💳 **Configured Payment Commands:**\n{formatted_list}")

# REQUIRED - Execute script function
payment_manager()