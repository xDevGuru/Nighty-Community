@nightyScript(
    name="Slash API",
    author="m1nx.fr",
    description="Framework for building Discord slash commands in NightyScripts",
    usage="<p>slashapi <status|sync|list|clear|prune>"
)
def slash_api():
    """
    SLASH API
    ---------
    A drop-in framework for defining real Discord slash commands from a Nighty Script.

    Copy the block between the SLASH API START / END markers into your own script and
    you get an object called `slash`:

        @slash.command(description="Say hello")
        async def hello(ctx, name: str = "world"):
            await ctx.send_embed(
                author="Hello Command",
                description=f"Hello, **{name}**!"
            )

    API MANAGEMENT COMMANDS:
    <p>slashapi status - Check if definitions are in sync with Discord
    <p>slashapi sync   - Force-publish commands to Discord immediately
    <p>slashapi list   - Show all registered commands
    <p>slashapi clear  - Unregister this script's commands, then sync
    <p>slashapi prune  - Purge orphaned commands left over from disabled scripts

    NOTES:
    - Requires a Legally purchased Nighty build that exposes `bot_app` and `app_commands`.
    - Verification command: `/slashapi` in Discord.
    """

    # ══════════════════════════════════════════════════════════════════════════
    # ✮✮ SLASH API START ✮✮  - copy from here …
    #
    # Nighty runs a bot application alongside the selfbot and exposes its
    # application-command tree as `bot_app.tree`. This wraps that tree in an API
    # that is pleasant, robust, theme-aware, and safe to write against.
    #
    # Do not edit inside this block; define your custom commands below it.
    # ══════════════════════════════════════════════════════════════════════════

    import asyncio
    import functools
    import hashlib
    import inspect
    import json
    import os
    import sys
    import time
    import traceback
    from pathlib import Path
    import discord

    # Safe app_commands extraction
    app_commands = getattr(discord, "app_commands", None) or globals().get("app_commands", None)

    class SlashUnavailable(Exception):
        """Raised when the running Nighty build has no application-command tree."""

    # -- Path and Environment Helpers -------------------------------------

    def _get_base_scripts_dir():
        """Safely determine the active scripts or data directory."""
        get_scripts = globals().get("getScriptsPath", None)
        if callable(get_scripts):
            try:
                res = get_scripts()
                if res:
                    return Path(res)
            except Exception:
                pass

        get_data = globals().get("getDataPath", None)
        if callable(get_data):
            try:
                res = get_data()
                if res:
                    return Path(res) / "scripts"
            except Exception:
                pass

        if os.getenv("APPDATA"):
            return Path(os.getenv("APPDATA")) / "Nighty Selfbot" / "data" / "scripts"
        return Path.cwd() / "scripts"

    def _safe_print(msg, level="INFO"):
        """Print log message safely across custom and standard Python runtimes."""
        try:
            print(msg, type_=level)
        except TypeError:
            print(f"[{level}] {msg}")
        except Exception:
            try:
                print(msg)
            except Exception:
                pass

    # -- Authentic Nighty Theme Extraction --------------------------------

    _theme_cache = {"data": None, "ts": 0.0}
    THEME_CACHE_TTL = 15.0

    def get_theme_profile():
        """Extracts the 6 Nighty theme components: color, title, author_icon, image, large_image, footer."""
        now = time.time()
        if _theme_cache["data"] and (now - _theme_cache["ts"]) < THEME_CACHE_TTL:
            return _theme_cache["data"]

        profile = {
            "name": "Default",
            "title": "Nighty",
            "color": 0x5865F2,
            "author_icon": None,
            "image": None,         # Thumbnail (top right)
            "large_image": None,   # Large banner (bottom)
            "footer": "Nighty",
            "footer_icon": None
        }

        theme_name = "Default"
        try:
            get_cfg = globals().get("getConfigData", None)
            if callable(get_cfg):
                theme_name = get_cfg().get("theme") or "Default"
        except Exception:
            pass

        profile["name"] = theme_name
        profile["title"] = theme_name
        profile["footer"] = theme_name if theme_name != "Default" else "Nighty"

        theme_data = {}
        try:
            get_theme = globals().get("getThemeData", None)
            if callable(get_theme) and theme_name != "Default":
                t_data = get_theme(theme_name=theme_name)
                if isinstance(t_data, dict):
                    theme_data.update(t_data)
        except Exception:
            pass

        try:
            base_dir = None
            get_data_path = globals().get("getDataPath", None)
            if callable(get_data_path):
                base_dir = Path(get_data_path())
            elif os.getenv("APPDATA"):
                base_dir = Path(os.getenv("APPDATA")) / "Nighty Selfbot" / "data"

            if base_dir and theme_name != "Default":
                theme_file = base_dir / "themes" / f"{theme_name}.json"
                if theme_file.exists():
                    file_data = json.loads(theme_file.read_text(encoding="utf-8"))
                    if isinstance(file_data, dict):
                        for k, v in file_data.items():
                            if k not in theme_data or not theme_data[k]:
                                theme_data[k] = v
        except Exception:
            pass

        hex_str = theme_data.get("color")
        if hex_str and isinstance(hex_str, str):
            try:
                profile["color"] = int(hex_str.lstrip("#"), 16)
            except ValueError:
                pass

        if theme_data.get("title"):
            profile["title"] = str(theme_data["title"])
        if theme_data.get("author_icon"):
            profile["author_icon"] = str(theme_data["author_icon"])
        if theme_data.get("image"):
            profile["image"] = str(theme_data["image"])
        if theme_data.get("large_image"):
            profile["large_image"] = str(theme_data["large_image"])
        if theme_data.get("footer"):
            profile["footer"] = str(theme_data["footer"])
        if theme_data.get("footer_icon"):
            profile["footer_icon"] = str(theme_data["footer_icon"])

        _theme_cache["data"] = profile
        _theme_cache["ts"] = now
        return profile

    def get_theme_color():
        """Returns the active Nighty theme accent color integer."""
        return get_theme_profile()["color"]

    def create_theme_embed(
        title=None,
        description=None,
        color=None,
        fields=None,
        footer=None,
        footer_icon=None,
        thumbnail=None,
        image=None,
        author=None,
        author_icon=None,
        use_theme=True,
        timestamp=None
    ):
        """Creates a Discord Embed formatted with Nighty's active theme styling."""
        theme = get_theme_profile() if use_theme else None

        if color is not None:
            final_color = color
        elif theme and theme["color"] is not None:
            final_color = theme["color"]
        else:
            final_color = 0x5865F2

        final_title = title if title is not None else (theme["title"] if theme else None)

        embed = discord.Embed(
            title=final_title,
            description=description,
            color=final_color,
            timestamp=timestamp
        )

        if fields:
            for f in fields:
                if isinstance(f, dict):
                    embed.add_field(
                        name=f.get("name", "\u200b"),
                        value=f.get("value", "\u200b"),
                        inline=f.get("inline", False)
                    )
                elif isinstance(f, (list, tuple)) and len(f) >= 2:
                    name = str(f[0])
                    val = str(f[1])
                    inline = bool(f[2]) if len(f) > 2 else False
                    embed.add_field(name=name, value=val, inline=inline)

        final_author_name = None
        final_author_icon = None
        if author:
            if isinstance(author, dict):
                final_author_name = author.get("name")
                final_author_icon = author.get("icon_url")
            else:
                final_author_name = str(author)

        if author_icon:
            final_author_icon = author_icon
        elif not final_author_icon and theme and theme["author_icon"]:
            final_author_icon = theme["author_icon"]

        if final_author_name or final_author_icon:
            embed.set_author(
                name=final_author_name or (theme["title"] if theme else "Command"),
                icon_url=final_author_icon
            )

        final_thumb = thumbnail if thumbnail is not None else (theme["image"] if theme else None)
        if final_thumb:
            embed.set_thumbnail(url=final_thumb)

        final_large_img = image if image is not None else (theme["large_image"] if theme else None)
        if final_large_img:
            embed.set_image(url=final_large_img)

        final_footer_text = None
        final_footer_icon = None
        if footer:
            if isinstance(footer, dict):
                final_footer_text = footer.get("text")
                final_footer_icon = footer.get("icon_url")
            else:
                final_footer_text = str(footer)
        elif theme and theme["footer"]:
            final_footer_text = theme["footer"]

        if footer_icon:
            final_footer_icon = footer_icon
        elif not final_footer_icon and theme and theme["footer_icon"]:
            final_footer_icon = theme["footer_icon"]

        if final_footer_text or final_footer_icon:
            embed.set_footer(
                text=final_footer_text or "Nighty",
                icon_url=final_footer_icon
            )

        return embed

    class Ctx:
        """Wraps a Discord Interaction with context properties and response helpers."""

        __slots__ = ("interaction", "_done", "_ephemeral")

        def __init__(self, interaction):
            self.interaction = interaction
            self._done = False
            self._ephemeral = False

        @property
        def user(self):
            return getattr(self.interaction, "user", None)

        @property
        def guild(self):
            return getattr(self.interaction, "guild", None)

        @property
        def channel(self):
            return getattr(self.interaction, "channel", None)

        @property
        def guild_id(self):
            return getattr(self.interaction, "guild_id", None)

        @property
        def selfbot_guild(self):
            gid = self.guild_id
            bot_obj = globals().get("bot")
            return bot_obj.get_guild(int(gid)) if (bot_obj and gid) else None

        @property
        def theme(self):
            return get_theme_profile()

        @property
        def theme_color(self):
            return get_theme_color()

        async def send(self, content=None, ephemeral=None, **kwargs):
            """Reply to the interaction. Must happen within 3 seconds unless deferred."""
            if ephemeral is None:
                ephemeral = self._ephemeral
            try:
                if self._done or self.interaction.response.is_done():
                    self._done = True
                    return await self.interaction.followup.send(
                        content, ephemeral=ephemeral, **kwargs
                    )
                self._done = True
                self._ephemeral = ephemeral
                return await self.interaction.response.send_message(
                    content, ephemeral=ephemeral, **kwargs
                )
            except discord.InteractionResponded:
                self._done = True
                return await self.interaction.followup.send(
                    content, ephemeral=ephemeral, **kwargs
                )
            except Exception as e:
                # Privacy safeguard: Never leak ephemeral responses to public channels!
                if not ephemeral and self.channel and hasattr(self.channel, "send"):
                    try:
                        fallback_content = content if content is not None else ""
                        return await self.channel.send(f"(Interaction Fallback) {fallback_content}".strip(), **kwargs)
                    except Exception:
                        pass
                raise e

        async def send_embed(
            self,
            title=None,
            description=None,
            fields=None,
            footer=None,
            footer_icon=None,
            thumbnail=None,
            image=None,
            author=None,
            author_icon=None,
            color=None,
            use_theme=True,
            ephemeral=None,
            **kwargs
        ):
            """Constructs and sends an embed formatted with active Nighty theme assets."""
            embed = create_theme_embed(
                title=title,
                description=description,
                color=color,
                fields=fields,
                footer=footer,
                footer_icon=footer_icon,
                thumbnail=thumbnail,
                image=image,
                author=author,
                author_icon=author_icon,
                use_theme=use_theme
            )
            return await self.send(embed=embed, ephemeral=ephemeral, **kwargs)

        def create_embed(self, title=None, description=None, use_theme=True, **kwargs):
            return create_theme_embed(title=title, description=description, use_theme=use_theme, **kwargs)

        async def defer(self, ephemeral=False):
            """Acknowledge the interaction to buy up to 15 minutes of processing time."""
            if self._done or self.interaction.response.is_done():
                return
            self._done = True
            self._ephemeral = ephemeral
            try:
                await self.interaction.response.defer(ephemeral=ephemeral)
            except discord.InteractionResponded:
                pass

        async def edit(self, content=None, **kwargs):
            return await self.interaction.edit_original_response(content=content, **kwargs)

        async def error(self, message):
            await self.send(f"⚠️ {message}", ephemeral=True)

        def __repr__(self):
            return f"<Ctx user={self.user} guild={self.guild}>"

    class SlashAPI:
        """Registry and manager over Nighty's application-command tree."""

        def __init__(self, label="SlashAPI"):
            self.label = label
            self.registered = []          # Command names this instance owns
            self._guild_map = {}          # cmd_name -> guild
            self._groups = {}             # name -> _GroupWrapper
            self._error_handler = None
            self._shapes = []             # Definition fingerprints for autosync
            self._autosync_task = None
            self._protected = set()       # Names clear() must not remove
            self._session_synced = False

            # Register globally in bot state
            bot_obj = globals().get("bot")
            if bot_obj:
                if not hasattr(bot_obj, "_nighty_slash_active_instances"):
                    bot_obj._nighty_slash_active_instances = {}
                bot_obj._nighty_slash_active_instances[self.label] = self

            self._hook_tree_errors()

        @property
        def available(self):
            return self._tree() is not None

        def _tree(self):
            app = globals().get("bot_app")
            return getattr(app, "tree", None) if app is not None else None

        def _require_tree(self):
            tree = self._tree()
            if tree is None:
                raise SlashUnavailable(
                    "This Nighty build does not expose `bot_app` — slash commands are "
                    "unavailable. Update Nighty or use prefix @bot.command instead."
                )
            return tree

        def log(self, message, level="INFO"):
            _safe_print(f"[{self.label}] {message}", level=level)

        def _hook_tree_errors(self):
            """Attach global error catcher to bot_app.tree without stacking handlers."""
            tree = self._tree()
            if tree is None or getattr(tree, "_slashapi_hooked", False):
                return

            original_on_error = getattr(tree, "on_error", None)

            async def tree_error_dispatcher(interaction, error):
                data = getattr(interaction, "data", {})
                cmd_name = data.get("name") if isinstance(data, dict) else None
                bot_obj = globals().get("bot")
                active_instances = getattr(bot_obj, "_nighty_slash_active_instances", {}) if bot_obj else {}
                handled = False

                if cmd_name:
                    for instance in active_instances.values():
                        if cmd_name in instance.registered:
                            ctx = Ctx(interaction)
                            await instance._handle_error(ctx, error, cmd_name)
                            handled = True
                            break

                if not handled:
                    ctx = Ctx(interaction)
                    await self._handle_error(ctx, error, cmd_name or "unknown")

                if callable(original_on_error) and original_on_error != tree_error_dispatcher:
                    try:
                        await original_on_error(interaction, error)
                    except Exception:
                        pass

            try:
                tree.on_error = tree_error_dispatcher
                tree._slashapi_hooked = True
            except Exception:
                pass

        def _get_target_type(self, target):
            if str(target).lower() == "message":
                return getattr(discord, "Message", None)
            return getattr(discord, "User", None)

        def command(self, name=None, description="No description", *,
                    describe=None, guild=None, raw=False, protected=False):
            """Register a top-level slash command: /command."""
            def decorator(func):
                cmd_name = (name or func.__name__).lower().replace("_", "-")
                tree = self._require_tree()

                handler = func if raw else self._wrap(func)
                handler = self._apply(handler, describe)
                try:
                    tree.remove_command(cmd_name, **({"guild": guild} if guild is not None else {}))
                except Exception:
                    pass

                try:
                    decorated = tree.command(
                        name=cmd_name,
                        description=description[:100],
                        **({"guild": guild} if guild is not None else {})
                    )(handler)
                except Exception as e:
                    self.log(f"Could not register /{cmd_name}: {e}", "ERROR")
                    return func

                self._remember(cmd_name, guild=guild)
                if protected:
                    self._protected.add(cmd_name)
                self._record("command", cmd_name, description, func, describe=describe, guild=guild)
                return decorated
            return decorator

        def group(self, name, description="No description", *, guild=None, protected=False):
            """Create a subcommand group: /parent child."""
            tree = self._require_tree()
            name = name.lower()
            if name in self._groups:
                return self._groups[name]

            if app_commands is None:
                raise SlashUnavailable("app_commands is not available on this build.")

            try:
                group_obj = app_commands.Group(name=name, description=description[:100])
            except Exception as e:
                raise SlashUnavailable(f"Groups unsupported on this build: {e}")

            try:
                tree.remove_command(name, **({"guild": guild} if guild is not None else {}))
            except Exception:
                pass

            try:
                tree.add_command(group_obj, **({"guild": guild} if guild is not None else {}))
            except Exception as e:
                self.log(f"Could not add group /{name}: {e}", "ERROR")
                raise e

            self._remember(name, guild=guild)
            if protected:
                self._protected.add(name)
            self._record("group", name, description, guild=guild)

            wrapper = _GroupWrapper(self, group_obj)
            self._groups[name] = wrapper
            return wrapper

        def menu(self, name, target="message", *, guild=None, raw=False):
            """Register a context menu."""
            def decorator(func):
                tree = self._require_tree()
                target_type = self._get_target_type(target)
                handler = func if raw else self._wrap_menu(func, target_type)
                handler = self._apply(handler, None)
                try:
                    tree.remove_command(name, **({"guild": guild} if guild is not None else {}))
                except Exception:
                    pass
                try:
                    decorated = tree.context_menu(
                        name=name,
                        **({"guild": guild} if guild is not None else {})
                    )(handler)
                except Exception as e:
                    self.log(f"Could not register menu '{name}': {e}", "ERROR")
                    return func
                self._remember(name, guild=guild)
                self._record("menu", name, str(target), guild=guild)
                return decorated
            return decorator

        def autocomplete(self, parameter):
            """Attach dynamic autocomplete choices to a parameter."""
            def decorator(func):
                if app_commands is None:
                    return func

                async def bridge(interaction, current):
                    result = await func(Ctx(interaction), current)
                    out = []
                    for item in (result or [])[:25]:
                        if isinstance(item, str):
                            out.append(app_commands.Choice(name=item, value=item))
                        elif isinstance(item, (list, tuple)) and len(item) >= 2:
                            out.append(app_commands.Choice(name=str(item[0]), value=str(item[1])))
                        else:
                            out.append(item)
                    return out
                return app_commands.autocomplete(**{parameter: bridge})
            return decorator

        def error(self, func):
            self._error_handler = func
            return func

        async def sync(self, guild=None):
            """Publish application commands to Discord."""
            try:
                tree = self._require_tree()
            except SlashUnavailable as e:
                return False, str(e)
            try:
                synced = await tree.sync(**({"guild": guild} if guild else {}))
                self._session_synced = True
                return True, f"Synced — Discord now lists {len(synced)} application command(s)."
            except Exception as e:
                return False, f"Sync failed: {e}"

        async def clear(self, include_protected=False):
            """Unregister all commands owned by this instance and sync changes."""
            tree = self._tree()
            if tree is None:
                return False, "No command tree available."

            removed, kept = 0, []
            for cmd_name in list(self.registered):
                if not include_protected and cmd_name in self._protected:
                    kept.append(cmd_name)
                    continue
                try:
                    guild = self._guild_map.get(cmd_name)
                    if tree.remove_command(cmd_name, **({"guild": guild} if guild is not None else {})) is not None:
                        removed += 1
                except Exception as e:
                    self.log(f"Could not remove {cmd_name}: {e}", "ERROR")
                self.registered.remove(cmd_name)
                self._guild_map.pop(cmd_name, None)
                self._groups.pop(cmd_name, None)
                self._shapes = [
                    s for s in self._shapes
                    if s["name"] != cmd_name and s.get("parent") != cmd_name
                ]

            ok, detail = await self.sync()
            if ok:
                state = self._read_state()
                state.pop(self.label, None)
                self._write_state(state)
            note = f" Kept {len(kept)} protected ({', '.join(kept)})." if kept else ""
            return ok, f"Removed {removed} command(s).{note} {detail}"

        async def reconcile_orphans(self, purge_all_inactive=False):
            """Scans Discord tree and deletes ghost commands."""
            tree = self._tree()
            if tree is None:
                return 0

            state = self._read_state()
            bot_obj = globals().get("bot")
            active_instances = getattr(bot_obj, "_nighty_slash_active_instances", {}) if bot_obj else {}

            pruned_count = 0
            state_changed = False

            # 1. Clean self-orphans (commands from this script modified/removed)
            if self.label in state:
                prev_cmds = list(state[self.label].get("commands", []))
                for saved_cmd in prev_cmds:
                    if saved_cmd not in self.registered:
                        try:
                            guild = self._guild_map.get(saved_cmd)
                            if tree.remove_command(saved_cmd, **({"guild": guild} if guild is not None else {})) is not None:
                                pruned_count += 1
                                self.log(f"Pruned removed command: /{saved_cmd}", "INFO")
                        except Exception:
                            pass
                        state[self.label]["commands"].remove(saved_cmd)
                        state_changed = True

            # 2. Multi-script orphan purging: ONLY run when explicitly requested via prune command
            if purge_all_inactive:
                for saved_label in list(state.keys()):
                    if saved_label not in active_instances:
                        stale_cmds = state[saved_label].get("commands", [])
                        for stale_cmd in stale_cmds:
                            try:
                                if tree.remove_command(stale_cmd) is not None:
                                    pruned_count += 1
                                    self.log(f"Pruned disabled script command: /{stale_cmd}", "INFO")
                            except Exception:
                                pass
                        state.pop(saved_label, None)
                        state_changed = True

            if state_changed:
                self._write_state(state)

            return pruned_count

        def _remember(self, name, guild=None):
            if name not in self.registered:
                self.registered.append(name)
            self._guild_map[name] = guild

        def _record(self, kind, name, description, func=None, parent=None, describe=None, guild=None):
            self._shapes = [
                s for s in self._shapes
                if not (s["name"] == name and s.get("parent") == parent)
            ]
            options = []
            if func is not None:
                try:
                    params = list(inspect.signature(func).parameters.values())[1:]
                    for p in params:
                        ann = p.annotation
                        type_str = getattr(ann, "__name__", str(ann)) if ann is not inspect.Parameter.empty else "str"
                        options.append({
                            "name": p.name,
                            "type": type_str,
                            "required": p.default is inspect.Parameter.empty,
                            "describe": (describe or {}).get(p.name, ""),
                        })
                except (TypeError, ValueError):
                    pass
            self._shapes.append({
                "kind": kind, "name": name, "parent": parent,
                "description": description, "options": options,
                "guild_id": getattr(guild, "id", guild) if guild is not None else None
            })

        def fingerprint(self):
            payload = json.dumps(
                sorted(self._shapes, key=lambda s: (s.get("parent") or "", s["name"])),
                sort_keys=True
            )
            return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

        def _state_file(self):
            path = _get_base_scripts_dir() / "json" / "slashapi_state.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            return path

        def _read_state(self):
            try:
                return json.loads(self._state_file().read_text(encoding="utf-8"))
            except (FileNotFoundError, json.JSONDecodeError, OSError):
                return {}

        def _write_state(self, state):
            try:
                self._state_file().write_text(json.dumps(state, indent=2), encoding="utf-8")
            except OSError as e:
                self.log(f"Could not save sync state: {e}", "ERROR")

        def autosync(self, force=False):
            if not self.available:
                return

            current = self.fingerprint()
            state = self._read_state()
            previous = state.get(self.label, {}).get("fingerprint")
            bot_obj = globals().get("bot")

            async def runner():
                waiter = getattr(bot_obj, "wait_until_ready", None)
                if waiter is not None:
                    try:
                        await waiter()
                    except Exception:
                        pass
                await asyncio.sleep(3)

                pruned = 0
                try:
                    pruned = await self.reconcile_orphans(purge_all_inactive=False)
                except Exception as e:
                    self.log(f"Reconciliation error: {e}", "ERROR")

                # Single atomic sync check
                if previous != current or not self._session_synced or force or pruned > 0:
                    ok, detail = await self.sync()
                    if ok:
                        fresh_state = self._read_state()
                        fresh_state.setdefault(self.label, {})["fingerprint"] = current
                        fresh_state[self.label]["commands"] = list(self.registered)
                        self._write_state(fresh_state)
                        self.log(f"Auto-synced ({current}). {detail}", "SUCCESS")
                    else:
                        self.log(f"Auto-sync failed: {detail}", "ERROR")
                else:
                    self.log(f"Definitions active ({current}).", "INFO")

            try:
                loop = getattr(bot_obj, "loop", None)
                if loop is None or not loop.is_running():
                    try:
                        loop = asyncio.get_running_loop()
                    except RuntimeError:
                        loop = asyncio.get_event_loop()
                self._autosync_task = loop.create_task(runner())
            except Exception as e:
                self.log(f"Could not schedule autosync: {e}. Run `<p>slashapi sync` manually.", "ERROR")

        def _apply(self, handler, describe):
            if app_commands is None:
                return handler

            if describe:
                try:
                    handler = app_commands.describe(**describe)(handler)
                except Exception as e:
                    self.log(f"describe() ignored: {e}", "ERROR")

            allowed_ctx = getattr(app_commands, "allowed_contexts", None)
            if callable(allowed_ctx):
                try:
                    handler = allowed_ctx(guilds=True, dms=True, private_channels=True)(handler)
                except Exception:
                    pass

            allowed_inst = getattr(app_commands, "allowed_installs", None)
            if callable(allowed_inst):
                try:
                    handler = allowed_inst(guilds=True, users=True)(handler)
                except Exception:
                    pass
            else:
                user_inst = getattr(app_commands, "user_install", None)
                if callable(user_inst):
                    try:
                        handler = user_inst()(handler)
                    except Exception:
                        pass
            return handler

        def _wrap(self, func):
            @functools.wraps(func)
            async def wrapper(interaction, *args, **kwargs):
                ctx = Ctx(interaction)
                try:
                    return await func(ctx, *args, **kwargs)
                except Exception as exc:
                    await self._handle_error(ctx, exc, func.__name__)

            try:
                sig = inspect.signature(func)
                params = list(sig.parameters.values())
                interaction_cls = getattr(discord, "Interaction", None)
                new_params = [
                    inspect.Parameter("interaction", inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=interaction_cls)
                ] + params[1:]
                wrapper.__signature__ = sig.replace(parameters=new_params)
            except (TypeError, ValueError):
                pass
            return wrapper

        def _wrap_menu(self, func, target_type):
            @functools.wraps(func)
            async def wrapper(interaction, item):
                ctx = Ctx(interaction)
                try:
                    return await func(ctx, item)
                except Exception as exc:
                    await self._handle_error(ctx, exc, func.__name__)

            try:
                sig = inspect.signature(func)
                params = list(sig.parameters.values())
                param_name = (
                    params[1].name if len(params) > 1
                    else ("message" if "Message" in getattr(target_type, "__name__", "") else "user")
                )
                interaction_cls = getattr(discord, "Interaction", None)

                wrapper.__signature__ = inspect.Signature(
                    parameters=[
                        inspect.Parameter("interaction", inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=interaction_cls),
                        inspect.Parameter(param_name, inspect.Parameter.POSITIONAL_OR_KEYWORD, annotation=target_type),
                    ]
                )
            except Exception:
                pass
            return wrapper

        async def _handle_error(self, ctx, exc, where):
            """Advanced error interceptor and categorizer."""
            root_exc = getattr(exc, "original", exc)
            exc_type = type(root_exc).__name__
            error_msg = str(root_exc) or "Unknown error occurred"

            self.log(f"Error in /{where} [{exc_type}]: {error_msg}", "ERROR")

            if self._error_handler:
                try:
                    await self._error_handler(ctx, root_exc)
                    return
                except Exception as e:
                    self.log(f"Custom error handler failed: {e}", "ERROR")

            is_unknown_interaction = (
                isinstance(root_exc, discord.NotFound) and getattr(root_exc, "code", None) == 10062
            ) or ("Unknown interaction" in error_msg)

            if isinstance(root_exc, discord.Forbidden) or "Missing Permissions" in error_msg:
                user_facing_msg = "⛔ **Permission Denied:** The bot lacks permissions to perform this action."
            elif is_unknown_interaction:
                user_facing_msg = "⏳ **Interaction Expired:** The command took longer than 3 seconds without `ctx.defer()`."
            elif "CommandOnCooldown" in exc_type:
                retry_after = getattr(root_exc, "retry_after", 0)
                user_facing_msg = f"⏱️ **Cooldown Active:** Please wait `{retry_after:.1f}s`."
            elif "TransformerError" in exc_type or "BadArgument" in exc_type or isinstance(root_exc, (ValueError, TypeError)):
                user_facing_msg = f"⚙️ **Invalid Argument:** `{error_msg}`"
            elif isinstance(root_exc, ZeroDivisionError):
                user_facing_msg = "📐 **Math Error:** Division by zero is undefined."
            elif isinstance(root_exc, discord.HTTPException):
                user_facing_msg = f"🌐 **Discord API Error ({root_exc.status}):** {root_exc.text}"
            else:
                user_facing_msg = f"⚠️ **Command Error in `/{where}`:**\n`{exc_type}: {error_msg}`"

            if not is_unknown_interaction:
                try:
                    await ctx.send(user_facing_msg, ephemeral=True)
                except Exception as send_err:
                    self.log(f"Could not deliver error message: {send_err}", "ERROR")
            else:
                self.log(f"Cannot deliver error response: interaction /{where} has expired (10062).", "WARNING")

    class _GroupWrapper:
        """Subcommand group wrapper returned by slash.group()."""

        def __init__(self, api, group_obj):
            self._api = api
            self.group = group_obj

        def command(self, name=None, description="No description", *,
                    describe=None, raw=False):
            def decorator(func):
                cmd_name = (name or func.__name__).lower().replace("_", "-")
                handler = func if raw else self._api._wrap(func)
                handler = self._api._apply(handler, describe)
                try:
                    result = self.group.command(
                        name=cmd_name, description=description[:100]
                    )(handler)
                    self._api._record(
                        "subcommand", cmd_name, description, func,
                        parent=self.group.name, describe=describe
                    )
                    return result
                except Exception as e:
                    self._api.log(f"Could not register /{self.group.name} {cmd_name}: {e}", "ERROR")
                    return func
            return decorator

    slash = SlashAPI(label="SlashAPI")
    Choice = getattr(app_commands, "Choice", None) if app_commands else None

    # ══════════════════════════════════════════════════════════════════════════
    # ✮✮ SLASH API END ✮✮  - … to here.
    # ══════════════════════════════════════════════════════════════════════════

    if not slash.available:
        _safe_print(
            "[SlashAPI] This Nighty build has no `bot_app`; slash commands are "
            "unavailable. Traditional commands and listeners still work.",
            level="ERROR"
        )
        return

    # ──────────────────────────────────────────────────────────────────────────
    # YOUR CUSTOM COMMANDS
    # ──────────────────────────────────────────────────────────────────────────

    @slash.command(
        name="slashapi",
        description="Verify that the Nighty Slash API framework is working properly."
    )
    async def slashapi_status_cmd(ctx):
        """Single verification command demonstrating authentic Nighty theme styling."""
        app = globals().get("bot_app")
        app_user = getattr(app, "user", None)
        app_name = getattr(app_user, "name", "Nighty Bot Application")
        app_id = getattr(app_user, "id", "Unknown")

        theme = ctx.theme
        color_hex = f"#{theme['color']:06X}" if isinstance(theme.get("color"), int) else "#5865F2"

        fields = [
            {"name": "/slashapi » Status", "value": "```Operational & Synced```", "inline": False},
            {"name": "Active Theme", "value": f"**{theme['name']}** (`{color_hex}`)", "inline": True},
            {"name": "Registered Commands", "value": f"`{len(slash.registered)}` active", "inline": True},
            {"name": "Bot Application", "value": f"`{app_name}` (`{app_id}`)", "inline": False},
            {"name": "Location", "value": "Direct Message (DM)" if not ctx.guild else f"**{ctx.guild.name}**", "inline": True},
            {"name": "Fingerprint", "value": f"`{slash.fingerprint()}`", "inline": True}
        ]

        await ctx.send_embed(
            author="Nighty Slash Framework",
            description="The Slash API framework is operational and formatted with your active Nighty theme styling.",
            fields=fields,
            ephemeral=True
        )

    # ──────────────────────────────────────────────────────────────────────────
    # PREFIX MANAGEMENT COMMAND: <p>slashapi <status|sync|list|clear|prune>
    # ──────────────────────────────────────────────────────────────────────────

    bot_obj = globals().get("bot")
    if bot_obj:
        # Prevent reload duplicate registrations
        try:
            bot_obj.remove_command("slashapi")
        except Exception:
            pass

        @bot_obj.command(
            name="slashapi",
            usage="<status|sync|list|clear|prune>",
            description="Manage this script's slash commands",
            extras={"category": "Tools"}
        )
        async def slashapi_prefix_cmd(ctx, *, args=""):
            try:
                await ctx.message.delete()
            except (discord.Forbidden, discord.NotFound, discord.HTTPException, AttributeError):
                pass

            sub = (args.strip().split() or [""])[0].lower()

            if sub == "sync":
                msg = await ctx.send("⏳ Syncing commands to Discord...")
                ok, detail = await slash.sync()
                if ok:
                    state = slash._read_state()
                    state.setdefault(slash.label, {})["fingerprint"] = slash.fingerprint()
                    state[slash.label]["commands"] = list(slash.registered)
                    slash._write_state(state)
                await msg.edit(content=f"**Sync Result:** {detail}")

            elif sub == "status":
                saved = slash._read_state().get(slash.label, {}).get("fingerprint")
                current = slash.fingerprint()
                in_sync = "✅ Yes" if saved == current and slash._session_synced else "⚠️ Needs Sync / Reloading"
                theme = get_theme_profile()
                color_hex = f"#{theme['color']:06X}" if isinstance(theme.get("color"), int) else "#5865F2"
                await ctx.send(
                    f"**Slash API Status**\n"
                    f"- Active Theme: **{theme['name']}** (`{color_hex}`)\n"
                    f"- Commands defined: `{len(slash.registered)}`\n"
                    f"- Definition fingerprint: `{current}`\n"
                    f"- Last synced fingerprint: `{saved or 'never'}`\n"
                    f"- In Sync: {in_sync}"
                )

            elif sub == "list":
                if not slash.registered:
                    await ctx.send("No slash commands currently registered.")
                    return
                rows = [f"- `/{name}`" for name in slash.registered]
                await ctx.send("**Commands registered by this script:**\n" + "\n".join(rows))

            elif sub == "clear":
                msg = await ctx.send("⏳ Clearing registered slash commands from Discord...")
                ok, detail = await slash.clear(include_protected=True)
                await msg.edit(content=f"**Clear Result:** {detail}")

            elif sub == "prune":
                msg = await ctx.send("⏳ Pruning orphaned commands from disabled scripts...")
                pruned = await slash.reconcile_orphans(purge_all_inactive=True)
                if pruned > 0:
                    await slash.sync()
                await msg.edit(content=f"**Prune Result:** Pruned `{pruned}` ghost command(s) from Discord.")

            else:
                await ctx.send(
                    "**Slash API Management Commands:**\n"
                    "`<p>slashapi status` — Check if definitions are in sync\n"
                    "`<p>slashapi sync`   — Force-publish commands to Discord\n"
                    "`<p>slashapi list`   — List all registered commands\n"
                    "`<p>slashapi clear`  — Unregister commands and sync\n"
                    "`<p>slashapi prune`  — Purge ghost commands from disabled scripts"
                )

    # Schedule non-blocking auto-sync
    slash.autosync()

    slash.log(f"Ready — {len(slash.registered)} command(s) active: "
              f"{', '.join('/' + n for n in slash.registered)}.", "SUCCESS")


# REQUIRED: call the script entry point
slash_api()