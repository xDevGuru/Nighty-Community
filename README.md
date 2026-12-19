# Nighty Community

Official public community repository for **Nighty 2.4.3** themes and categorized scripts, maintained under [`xDevGuru/Nighty-Community`](https://github.com/xDevGuru/Nighty-Community).

## Repository Layout

```text
Nighty-Community/
├── manifest.json         # Generated catalog manifest (version, counts, categories)
├── build_catalog.py      # AST + security validator and index/manifest generator
├── themes/
│   └── themes.json       # Community themes catalog (282 themes)
└── scripts/
    ├── index.json        # Generated metadata index consumed by Nighty Dashboard
    ├── Anime/
    ├── Automation/
    ├── Crypto/
    ├── Discord/
    ├── Encryption/
    ├── Fun/
    ├── Image/
    ├── Logging/
    ├── Lookup/
    ├── Nighty/
    ├── NSFW/
    ├── Scraping/
    ├── Tools/
    ├── Voice/
    └── Webhook/
```

## Contributing or Updating Scripts

1. Add or edit raw `.py` files inside `scripts/<Category>/`.
2. Include a standard `@nightyScript(name=..., author=..., description=..., usage=...)` block (for scripts without one, `build_catalog.py` extracts `@bot.command` metadata automatically).
3. Regenerate and validate the index & manifest before committing:

```bash
python build_catalog.py
```

`build_catalog.py` checks Python syntax across all scripts, rejects hardcoded Discord webhook URLs, and updates `scripts/index.json` + `manifest.json`.

To build a SFW release index excluding `scripts/NSFW/`:

```bash
python build_catalog.py --strip-nsfw
```
