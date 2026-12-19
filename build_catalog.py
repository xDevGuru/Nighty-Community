#!/usr/bin/env python3
"""Validate scripts & themes and build manifest.json + scripts/index.json for Nighty-Community."""
import argparse
import ast
import datetime
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
INDEX_PATH = os.path.join(SCRIPTS_DIR, "index.json")
THEMES_PATH = os.path.join(ROOT, "themes", "themes.json")
MANIFEST_PATH = os.path.join(ROOT, "manifest.json")

WEBHOOK_RE = re.compile(r"https?://(?:canary\.|ptb\.)?discord(?:app)?\.com/api/webhooks/\d{15,22}/[A-Za-z0-9_\-]{20,}")


def extract_metadata(filename: str, category: str, code: str) -> dict:
    meta = {
        "name": os.path.splitext(filename)[0],
        "author": "Nighty Community",
        "description": f"{category} community script",
        "usage": "",
    }
    try:
        tree = ast.parse(code, filename=filename)
    except SyntaxError as e:
        raise RuntimeError(f"SyntaxError in {category}/{filename}: {e}") from e

    # Look for @nightyScript(...)
    commands_found = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                if isinstance(dec, ast.Call):
                    func_name = ""
                    if isinstance(dec.func, ast.Name):
                        func_name = dec.func.id
                    elif isinstance(dec.func, ast.Attribute):
                        func_name = dec.func.attr
                    if func_name == "nightyScript":
                        for kw in dec.keywords:
                            if kw.arg in ("name", "author", "description", "usage"):
                                try:
                                    val = ast.literal_eval(kw.value)
                                    if isinstance(val, str) and val.strip():
                                        meta[kw.arg] = val.strip()
                                except Exception:
                                    pass
                    elif func_name == "command":
                        cname = node.name
                        desc = ""
                        usage = ""
                        for kw in dec.keywords:
                            try:
                                val = ast.literal_eval(kw.value)
                            except Exception:
                                continue
                            if kw.arg == "name" and isinstance(val, str):
                                cname = val
                            elif kw.arg == "description" and isinstance(val, str):
                                desc = val
                            elif kw.arg == "usage" and isinstance(val, str):
                                usage = val
                        commands_found.append((cname, desc, usage))

    if not meta["usage"] and commands_found:
        usages = [f"<p>{c} {u}".strip() for c, _, u in commands_found[:4]]
        meta["usage"] = ", ".join(usages)
    if meta["description"] == f"{category} community script" and commands_found:
        descs = [d for _, d, _ in commands_found if d]
        if descs:
            meta["description"] = descs[0]
        else:
            meta["description"] = f"{category} command(s): " + ", ".join(f"<p>{c}" for c, _, _ in commands_found[:5])

    return meta


def main():
    parser = argparse.ArgumentParser(description="Build & validate Nighty-Community catalog.")
    parser.add_argument("--strip-nsfw", action="store_true", help="Exclude scripts/NSFW from generated index.json & manifest.json")
    args = parser.parse_args()

    existing_by_key = {}
    if os.path.isfile(INDEX_PATH):
        try:
            with open(INDEX_PATH, "r", encoding="utf-8") as f:
                for item in json.load(f):
                    if isinstance(item, dict) and item.get("name"):
                        existing_by_key[item["name"].lower()] = item
        except Exception:
            pass

    now_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    now_ts = int(datetime.datetime.now(datetime.timezone.utc).timestamp())

    errors = []
    entries = []
    categories = {}

    for cat in sorted(os.listdir(SCRIPTS_DIR), key=str.lower):
        cat_dir = os.path.join(SCRIPTS_DIR, cat)
        if not os.path.isdir(cat_dir):
            continue
        if args.strip_nsfw and cat.lower() == "nsfw":
            continue
        cat_count = 0
        for fn in sorted(os.listdir(cat_dir), key=str.lower):
            if not fn.endswith(".py"):
                continue
            fpath = os.path.join(cat_dir, fn)
            rel_path = f"scripts/{cat}/{fn}"
            with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                code = f.read()

            if WEBHOOK_RE.search(code):
                errors.append(f"SECURITY: Hardcoded Discord webhook URL in {rel_path}")
            try:
                meta = extract_metadata(fn, cat, code)
            except RuntimeError as exc:
                errors.append(str(exc))
                continue

            prev = existing_by_key.get(fn.lower(), {})
            created_at = prev.get("created_at") or now_iso
            created_at_ts = int(prev.get("created_at_ts") or now_ts)
            sha256 = hashlib.sha256(code.encode("utf-8")).hexdigest()

            entries.append({
                "name": fn,
                "category": cat,
                "path": rel_path,
                "sha256": sha256,
                "created_at": created_at,
                "created_at_ts": created_at_ts,
                "metadata": {
                    "name": meta["name"],
                    "author": meta["author"],
                    "description": meta["description"],
                    "usage": meta["usage"],
                },
                "featured": bool(prev.get("featured", False)),
                "rating": prev.get("rating") if isinstance(prev.get("rating"), dict) and "score" in prev.get("rating", {}) else {"score": 0, "rates": 0, "userRating": None},
                "downloads": int(prev.get("downloads", 0)),
            })
            cat_count += 1
        if cat_count:
            categories[cat] = cat_count

    if errors:
        for err in errors:
            print(err, file=sys.stderr)
        sys.exit(1)

    themes_count = 0
    if os.path.isfile(THEMES_PATH):
        with open(THEMES_PATH, "r", encoding="utf-8") as f:
            themes_data = json.load(f)
        if not isinstance(themes_data, list):
            print("ERROR: themes/themes.json must be a JSON array", file=sys.stderr)
            sys.exit(1)
        themes_count = len(themes_data)

    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)

    manifest = {
        "name": "Nighty Community",
        "repository": "xDevGuru/Nighty-Community",
        "version": datetime.datetime.now(datetime.timezone.utc).strftime("%Y.%m.%d.%H%M%S"),
        "updated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "themes_file": "themes/themes.json",
        "themes_count": themes_count,
        "scripts_index": "scripts/index.json",
        "scripts_count": len(entries),
        "categories": categories,
    }
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)

    print(f"OK: Built manifest.json & scripts/index.json ({len(entries)} scripts across {len(categories)} categories, {themes_count} themes).")


if __name__ == "__main__":
    main()
