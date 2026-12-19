#Need a secure line of communication with another Nighty user? or just want to mess with some server by sending secrete text amongst each other?
#Maybe you want to share a nitro code to a friend and no lame sniper steals it! Whatever the case maybe here it is.
#Ive spent awhile Trying to max out the security without using overcomlicated methods.
#Thus means its possible to decode the message (if your the fbi or sum)
#Overall not even a complicated decoder (from the average user) can figure out the message contents.
@nightyScript(
    name="SecretCipher UI",
    author="Boredom",
    description="Hide messages that only Nighty users can read with multi-layer encryption.",
    usage="<p>xhide <message>\n<p>xshow <message>\n<p>xid <message_id>\nOR use the UI tab"
)
def secretcipher_main():
    """
    SECRETCIPHER UI v1.5 
    ----------
    
    Hide and reveal secret messages. Only users with this script can decode messages.
    Version 1.5 - Enhanced encryption 
    
    COMMANDS:
    <p>xhide <message> - Hide a message
    <p>xshow <encoded_message> - Reveal a hidden message
    <p>xid <message_id> - Reveal a message using its Discord message ID
    
    UI:
    SecretCipher Tab - Access all functionality through Nighty's UI interface
    
    EXAMPLES:
    <p>xhide Hello, this is a secret message! 🔥👍
    <p>xshow SGVsbG8sIHRoaXMgaXMgYSBzZWNyZXQgbWVzc2FnZSEg8J+UpfCfkI8=
    <p>xid 1234567890123456
    """
    import json
    import base64
    import os
    from pathlib import Path
    import re
    import asyncio
    import random  
    
    # Constants
    CIPHER_PATH = Path(getScriptsPath()) / "json" / "secret_cipher.json"
    
    # Ensure the data directory exists
    CIPHER_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    # Helper functions for storage
    def save_message_data(message_id, ciphertext):
        """Save a message ID and its ciphertext for later decoding"""
        # Load existing data or create empty dict
        if CIPHER_PATH.exists():
            try:
                with open(CIPHER_PATH, "r") as f:
                    data = json.load(f)
            except json.JSONDecodeError:
                data = {}
        else:
            data = {}
        
        # Add new message
        data[message_id] = ciphertext
        
        # Save updated data
        with open(CIPHER_PATH, "w") as f:
            json.dump(data, f, indent=4)
    
    def get_message_data(message_id):
        """Get the ciphertext for a message ID"""
        if not CIPHER_PATH.exists():
            return None
        
        try:
            with open(CIPHER_PATH, "r") as f:
                data = json.load(f)
            return data.get(message_id)
        except (json.JSONDecodeError, FileNotFoundError):
            return None
    
    # Enhanced encryption/decryption functions with salt
    def encrypt_text(message):
        """
        Enhanced encryption with salt for better security.
        Each encryption now produces a different output even for the same message.
        """
        try:
            # Generate a random salt (8 characters)
            salt = ''.join(random.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789') for _ in range(8))
            
            # Combine salt with message
            salted_message = salt + message
            
            # Convert to bytes and Base64 encode
            message_bytes = salted_message.encode('utf-8')
            base64_bytes = base64.b64encode(message_bytes)
            base64_str = base64_bytes.decode('utf-8')
            
            # Simple obfuscation: replace standard Base64 characters
            # with other characters to make it look less like Base64
            result = base64_str.replace('+', '!').replace('/', '@').replace('=', '#')
            
            # Insert random-looking but predictable characters every 5 positions
            enhanced = ""
            for i, char in enumerate(result):
                enhanced += char
                if i > 0 and (i + 1) % 5 == 0 and i < len(result) - 1:
                    # Insert a symbol at every 5th position
                    symbols = "$%^&*()-_"
                    symbol_idx = (i // 5) % len(symbols)
                    enhanced += symbols[symbol_idx]
            
            # Reverse for additional obfuscation
            return enhanced[::-1]
        except Exception as e:
            print(f"Encryption error: {str(e)}", type_="ERROR")
            return None
    
    def decrypt_text(ciphertext):
        """
        Reverse the encryption process with support for salt and legacy formats
        """
        try:
            # Reverse the string
            reversed_str = ciphertext[::-1]
            
            # Remove the inserted symbols (every 6th char after reversal)
            symbols = "$%^&*()-_"
            clean_str = ""
            i = 0
            while i < len(reversed_str):
                clean_str += reversed_str[i]
                if (i + 1) % 6 == 0 and i < len(reversed_str) - 1:
                    # This is an inserted symbol position, check if it's one of our symbols
                    expected_symbol_idx = ((i + 1) // 6 - 1) % len(symbols)
                    expected_symbol = symbols[expected_symbol_idx]
                    
                    # If it's our expected symbol, skip it
                    if i + 1 < len(reversed_str) and reversed_str[i+1] == expected_symbol:
                        i += 1
                i += 1
            
            # Restore standard Base64 characters
            base64_str = clean_str.replace('!', '+').replace('@', '/').replace('#', '=')
            
            # Decode base64
            try:
                base64_bytes = base64_str.encode('utf-8')
                message_bytes = base64.b64decode(base64_bytes)
                message = message_bytes.decode('utf-8')
                
                # If the message is longer than 8 characters, assume it has a salt
                # Otherwise, it's probably a very short message or one without salt
                if len(message) > 8:
                    return message[8:]  # Remove the salt (first 8 characters)
                else:
                    return message
            except Exception as e:
                # If the first attempt fails, try again with original reverse-only approach
                try:
                    # Maybe it's an old-style encoded message without the extra symbols
                    simple_reversed = ciphertext[::-1]
                    simple_base64 = simple_reversed.replace('!', '+').replace('@', '/').replace('#', '=')
                    message_bytes = base64.b64decode(simple_base64.encode('utf-8'))
                    return message_bytes.decode('utf-8')
                except:
                    print(f"Base64 decoding failed: {str(e)}", type_="ERROR")
                    return None
        except Exception as e:
            print(f"Decryption error: {str(e)}", type_="ERROR")
            return None
    
    # UI Implementation
    def setup_ui():
        # Create a tab for SecretCipher
        sc_tab = Tab(name="SecretCipher", icon="lock")
        
        # Create a main container with columns layout
        main_container = sc_tab.create_container(type="columns", gap=8, width="full")
        
        #----------------------
        # ENCRYPTION SECTION
        #----------------------
        # Create a card to hold our encrypt UI elements
        encrypt_card = main_container.create_card(gap=6, width="full")
        encrypt_card.create_ui_element(UI.Text, content="Encrypt Message", size="xl", color="accent")
        encrypt_card.create_ui_element(UI.Text, content="Type your message below to encrypt it", size="sm")
        
        # Input field for the message to encrypt
        sc_encrypt_input = encrypt_card.create_ui_element(
            UI.Input, 
            label="Message to Encrypt", 
            placeholder="Type secret message here...",
            full_width=True
        )
        
        # Create encrypt button
        sc_encrypt_button = encrypt_card.create_ui_element(
            UI.Button, 
            label="Encrypt", 
            variant="cta"
        )
        
        # Result display
        sc_encrypt_result = encrypt_card.create_ui_element(
            UI.Input,
            label="Encrypted Result",
            placeholder="Encrypted text will appear here",
            readonly=True,
            full_width=True,
            visible=False
        )
        
        copy_and_clear_encrypt = encrypt_card.create_group(type="columns", gap=1)

        # Copy button
        sc_copy_encrypt_button = copy_and_clear_encrypt.create_ui_element(
            UI.Button,
            label="Copy to Clipboard",
            visible=False
        )

        # Clear button only
        sc_clear_encrypt_button = copy_and_clear_encrypt.create_ui_element(
            UI.Button,
            label="Clear Result",
            variant="bordered",
            visible=False
        )
        
        #----------------------
        # DECRYPTION SECTION
        #----------------------
        # Create right card for decryption
        decrypt_card = main_container.create_card(gap=6, width="full")
        decrypt_card.create_ui_element(UI.Text, content="Decrypt Message", size="xl", color="accent")
        
        # Tab group for different decryption methods
        decrypt_tabs_group = decrypt_card.create_group(type="rows", gap=4, full_width=True)
        
        # Buttons to switch between decryption methods
        method_buttons_group = decrypt_tabs_group.create_group(type="columns", gap=2, horizontal_align="center", full_width=True)
        
        sc_message_button = method_buttons_group.create_ui_element(
            UI.Button,
            label="Decrypt Message",
            variant="cta"
        )
        
        sc_id_button = method_buttons_group.create_ui_element(
            UI.Button,
            label="Decrypt by ID",
            variant="bordered"
        )
        
        # Container for message decryption
        sc_message_container = decrypt_tabs_group.create_group(type="rows", gap=4, full_width=True)
        
        sc_decrypt_input = sc_message_container.create_ui_element(
            UI.Input,
            label="Encrypted Message",
            placeholder="Paste encrypted text here",
            full_width=True
        )
        
        sc_decrypt_button = sc_message_container.create_ui_element(
            UI.Button,
            label="Decrypt",
            variant="cta"
        )
        
        # Container for ID decryption (initially hidden)
        sc_id_container = decrypt_tabs_group.create_group(type="rows", gap=4, full_width=True)
        sc_id_container.visible = False
        
        sc_id_input = sc_id_container.create_ui_element(
            UI.Input,
            label="Message ID",
            placeholder="Enter Discord message ID",
            full_width=True
        )
        
        sc_id_decrypt_button = sc_id_container.create_ui_element(
            UI.Button,
            label="Decode ID",
            variant="cta"
        )
        
        # Result for both decryption methods
        sc_decrypt_result = decrypt_card.create_ui_element(
            UI.Input,
            label="Decrypted Result",
            placeholder="Decoded message will appear here",
            readonly=True,
            full_width=True,
            visible=False
        )
        
        copy_and_clear_decrypt = decrypt_card.create_group(type="columns", gap=1)

        # Copy button
        sc_copy_decrypt_button = copy_and_clear_decrypt.create_ui_element(
            UI.Button,
            label="Copy to Clipboard",
            visible=False
        )

        # Clear button only
        sc_clear_decrypt_button = copy_and_clear_decrypt.create_ui_element(
            UI.Button,
            label="Clear Result",
            variant="bordered",
            visible=False
        )
        
        #----------------------
        # EVENT HANDLERS
        #----------------------
        
        # Encryption handler
        def sc_encrypt_handler():
            message = sc_encrypt_input.value
            if not message:
                sc_tab.toast("Error", "Please enter a message to encrypt", "ERROR")
                return
            
            # Clear previous result
            sc_encrypt_result.value = ""
                
            encrypted = encrypt_text(message)
            if encrypted:
                sc_encrypt_result.value = encrypted
                sc_encrypt_result.visible = True
                sc_clear_encrypt_button.visible = True
                sc_copy_encrypt_button.visible = True
                sc_tab.toast("Success", "Message encrypted successfully", "SUCCESS")
            else:
                sc_tab.toast("Error", "Failed to encrypt message", "ERROR")
        
        # Copy handlers
        def sc_copy_encrypt():
            pyperclip.copy(sc_encrypt_result.value)
            sc_tab.toast("Copied", "Encrypted text copied to clipboard", "INFO")
        
        def sc_copy_decrypt():
            pyperclip.copy(sc_decrypt_result.value)
            sc_tab.toast("Copied", "Decrypted text copied to clipboard", "INFO")

        # Clear handlers
        def sc_clear_encrypt():
            sc_encrypt_result.value = ""
            sc_encrypt_result.visible = False
            sc_clear_encrypt_button.visible = False
            sc_copy_encrypt_button.visible = False
            sc_tab.toast("Cleared", "Result cleared", "INFO")
        
        def sc_clear_decrypt():
            sc_decrypt_result.value = ""
            sc_decrypt_result.visible = False
            sc_clear_decrypt_button.visible = False
            sc_copy_decrypt_button.visible = False
            sc_tab.toast("Cleared", "Result cleared", "INFO")
        
        # Decryption handlers
        def sc_decrypt_handler():
            encrypted = sc_decrypt_input.value
            if not encrypted:
                sc_tab.toast("Error", "Please enter an encrypted message", "ERROR")
                return
            
            # Clear previous result
            sc_decrypt_result.value = ""
                
            decrypted = decrypt_text(encrypted)
            if decrypted:
                sc_decrypt_result.value = decrypted
                sc_decrypt_result.visible = True
                sc_clear_decrypt_button.visible = True
                sc_copy_decrypt_button.visible = True
                sc_tab.toast("Success", "Message decrypted successfully", "SUCCESS")
            else:
                sc_tab.toast("Error", "Failed to decrypt message. Make sure it's a valid SecretCipher message.", "ERROR")
        
        def sc_id_decrypt_handler():
            message_id = sc_id_input.value
            if not message_id:
                sc_tab.toast("Error", "Please enter a message ID", "ERROR")
                return
            
            # Clear previous result
            sc_decrypt_result.value = ""
                
            # Clean the ID (remove any non-digit characters)
            message_id = re.sub(r'\D', '', message_id)
            
            if not message_id:
                sc_tab.toast("Error", "Invalid message ID format", "ERROR")
                return
                
            # Get the ciphertext for this message ID
            ciphertext = get_message_data(message_id)
            
            if not ciphertext:
                sc_tab.toast("Error", "No encoded message found with that ID", "ERROR")
                return
                
            # Try to decrypt
            decrypted = decrypt_text(ciphertext)
            
            if decrypted:
                sc_decrypt_result.value = decrypted
                sc_decrypt_result.visible = True
                sc_clear_decrypt_button.visible = True
                sc_copy_decrypt_button.visible = True
                sc_tab.toast("Success", "Message decrypted successfully", "SUCCESS")
            else:
                sc_tab.toast("Error", "Failed to decrypt message", "ERROR")
        
        # Tab switching
        def sc_switch_to_message():
            sc_message_button.variant = "cta"
            sc_id_button.variant = "bordered"
            sc_message_container.visible = True
            sc_id_container.visible = False
        
        def sc_switch_to_id():
            sc_message_button.variant = "bordered"
            sc_id_button.variant = "cta"
            sc_message_container.visible = False
            sc_id_container.visible = True
        
        # Connect all event handlers - NO COPY BUTTONS IN THIS VERSION (i shall add evil copy button -nes)
        sc_encrypt_button.onClick = sc_encrypt_handler
        sc_clear_encrypt_button.onClick = sc_clear_encrypt
        sc_copy_encrypt_button.onClick = sc_copy_encrypt
        
        sc_decrypt_button.onClick = sc_decrypt_handler
        sc_id_decrypt_button.onClick = sc_id_decrypt_handler
        sc_clear_decrypt_button.onClick = sc_clear_decrypt
        sc_copy_decrypt_button.onClick = sc_copy_decrypt
        
        sc_message_button.onClick = sc_switch_to_message
        sc_id_button.onClick = sc_switch_to_id
        
        # Render the tab
        sc_tab.render()
    
    # Set up the UI
    setup_ui()
    
    # Command: Hide a message
    @bot.command(
        name="xhide",
        description="Hide a message that only users with this script can decode"
    )
    async def cmd_hide(ctx, *, message: str):
        await ctx.message.delete()
        
        if not message:
            temp_msg = await ctx.send("Please provide a message to hide.")
            await asyncio.sleep(3)
            await temp_msg.delete()
            return
        
        # Show "hiding..." message
        status_msg = await ctx.send("Hiding message...")
        
        # Encrypt the message
        encrypted = encrypt_text(message)
        
        if not encrypted:
            await status_msg.delete()
            temp_msg = await ctx.send("Error: Couldn't encrypt the message.")
            await asyncio.sleep(3)
            await temp_msg.delete()
            return
        
        # Delete status message
        await status_msg.delete()
        
        # Send the encrypted message
        sent_message = await ctx.send(encrypted)
        
        # Save the message ID and ciphertext for later decryption by ID
        save_message_data(str(sent_message.id), encrypted)
    
    # Command: Show a hidden message
    @bot.command(
        name="xshow",
        description="Reveal a hidden message"
    )
    async def cmd_show(ctx, *, encoded_message: str):
        await ctx.message.delete()
        
        if not encoded_message:
            temp_msg = await ctx.send("Please provide an encoded message to reveal.")
            await asyncio.sleep(3)
            await temp_msg.delete()
            return
        
        # Show "decoding..." message
        status_msg = await ctx.send("Revealing message...")
        
        # Try to decrypt
        decrypted = decrypt_text(encoded_message)
        
        # Delete status message
        await status_msg.delete()
        
        if decrypted:
            # Save current private setting
            current_private = getConfigData().get("private")
            # Temporarily disable private mode to ensure the embed is sent
            updateConfigData("private", False)
            
            await forwardEmbedMethod(
                channel_id=ctx.channel.id,
                content=decrypted,
                title="🔓 Decoded Message"
            )
            
            # Restore private setting
            updateConfigData("private", current_private)
        else:
            temp_msg = await ctx.send("Failed to decode. This might not be a message encoded with SecretCipher.")
            await asyncio.sleep(3)
            await temp_msg.delete()
    
    # Command: Show a message by ID
    @bot.command(
        name="xid",
        description="Reveal a message using its Discord message ID"
    )
    async def cmd_id(ctx, *, message_id: str):
        await ctx.message.delete()
        
        if not message_id:
            temp_msg = await ctx.send("Please provide a message ID to decode.")
            await asyncio.sleep(3)
            await temp_msg.delete()
            return
        
        # Clean the ID (remove any non-digit characters)
        message_id = re.sub(r'\D', '', message_id)
        
        if not message_id:
            temp_msg = await ctx.send("Invalid message ID format.")
            await asyncio.sleep(3)
            await temp_msg.delete()
            return
        
        # Show "looking up message..." notification
        status_msg = await ctx.send("Looking up message...")
        
        # Get the ciphertext for this message ID
        ciphertext = get_message_data(message_id)
        
        if not ciphertext:
            # Delete status message
            await status_msg.delete()
            
            temp_msg = await ctx.send("No encoded message found with that ID.")
            await asyncio.sleep(3)
            await temp_msg.delete()
            return
        
        # Update status
        await status_msg.edit(content="Decoding message...")
        
        # Try to decrypt
        decrypted = decrypt_text(ciphertext)
        
        # Delete status message
        await status_msg.delete()
        
        if decrypted:
            # Save current private setting
            current_private = getConfigData().get("private")
            # Temporarily disable private mode to ensure the embed is sent
            updateConfigData("private", False)
            
            # Send as embed for better formatting
            await forwardEmbedMethod(
                channel_id=ctx.channel.id,
                content=decrypted,
                title="🔓 Decoded Message (by ID)"
            )
            
            # Restore private setting
            updateConfigData("private", current_private)
        else:
            temp_msg = await ctx.send("Failed to decode message.")
            await asyncio.sleep(3)
            await temp_msg.delete()

# Don't forget to call the main function to activate the script
secretcipher_main()
#Im aware of the x clear buttons arnt working for the buttom most functions, please use the clear functions below instead.
#Im also planning on adding a auto decode for channels that you texted wihin a certain time.
#If yall have any errors, need help, or suggestions you can send me a DM 😉 Discord: boredom420