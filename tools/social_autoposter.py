#!/usr/bin/env python3
"""
Social Auto-Poster (Bluesky ATProto + Telegram Channel)
Publishes curated watermarked artworks from site/assets/gallery/ with
clickable links, hashtags, and alt-text, tracking posted works in
data/posted_history.json so nothing is ever posted twice.
Safe by default: pass --dry-run (or omit --publish) to preview posts without sending.
"""

import argparse
import datetime
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "artist_profile.json"
HISTORY_PATH = BASE_DIR / "data" / "posted_history.json"
SITE_DIR = BASE_DIR / "site"


def load_env(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_history() -> Dict[str, List[str]]:
    if not HISTORY_PATH.exists():
        return {"bluesky": [], "telegram": []}
    return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))


def save_history(hist: Dict[str, List[str]]) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(json.dumps(hist, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build_post_caption(item: Dict[str, Any], profile: Dict[str, Any], lang: str = "en") -> str:
    artist = profile.get("artist", {})
    links = profile.get("links", {})
    nick = artist.get("nickname", "AglowSchalker")
    slots = artist.get("slots_available", 4)
    portfolio = links.get("portfolio_main", "https://aglowschalker.github.io/portfolio")
    title = item.get("title", "Character Illustration")
    cat = item.get("category", "art")

    extra_tags = ""
    low = title.lower()
    if "anthro" in low or "dragon" in low:
        extra_tags = " #furryart #anthro"
    elif "drow" in low or "elven" in low or "elf" in low or "vampire" in low:
        extra_tags = " #dndart #fantasyart"
    elif cat == "wip":
        extra_tags = " #wip #artprocess"

    if lang == "ru":
        return (
            f"✨ {title} — {nick}\n\n"
            f"Заказы открыты ({slots} слота) | Скетч от $5 / Полный рендер $25–$75 (SFW, без ИИ)\n"
            f"🎨 Портфолио и калькулятор: {portfolio}\n\n"
            f"#арт #диджиталарт #комишки #иллюстрация #персонаж"
        )

    return (
        f"✨ {title} ✨\n\n"
        f"Commissions OPEN ({slots} slots)! Sketch $5–$30 | Flat $10–$60 | Full Render $25–$75\n"
        f"🎨 Portfolio & Price Calculator: {portfolio}\n"
        f"🚫 100% Hand-drawn (No AI, SFW)\n\n"
        f"#art #digitalart #commissionsopen #characterart #oc #humanartist{extra_tags}"
    )


def build_bluesky_facets(text: str) -> List[Dict[str, Any]]:
    """Builds ATProto byte-offset facets so URLs and #hashtags are clickable on Bluesky."""
    facets: List[Dict[str, Any]] = []
    text_bytes = text.encode("utf-8")

    # URL facets
    for m in re.finditer(rb"https?://[^\s]+", text_bytes):
        facets.append(
            {
                "index": {"byteStart": m.start(), "byteEnd": m.end()},
                "features": [{"$type": "app.bsky.richtext.facet#link", "uri": m.group(0).decode("utf-8")}],
            }
        )

    # Hashtag facets
    for m in re.finditer(rb"#([a-zA-Z0-9_]+)", text_bytes):
        facets.append(
            {
                "index": {"byteStart": m.start(), "byteEnd": m.end()},
                "features": [{"$type": "app.bsky.richtext.facet#tag", "tag": m.group(1).decode("utf-8")}],
            }
        )
    return facets


def post_to_bluesky(item: Dict[str, Any], caption: str, handle: str, app_password: str) -> str:
    # 1. Authenticate session
    session_req = urllib.request.Request(
        "https://bsky.social/xrpc/com.atproto.server.createSession",
        data=json.dumps({"identifier": handle, "password": app_password}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(session_req, timeout=12) as resp:
        session = json.loads(resp.read().decode("utf-8"))
    jwt = session["accessJwt"]
    did = session["did"]

    # 2. Upload image blob
    img_path = SITE_DIR / item["file"]
    img_bytes = img_path.read_bytes()
    upload_req = urllib.request.Request(
        "https://bsky.social/xrpc/com.atproto.repo.uploadBlob",
        data=img_bytes,
        headers={"Content-Type": "image/jpeg", "Authorization": f"Bearer {jwt}"},
    )
    with urllib.request.urlopen(upload_req, timeout=20) as resp:
        blob = json.loads(resp.read().decode("utf-8"))["blob"]

    # 3. Create post record
    record = {
        "$type": "app.bsky.feed.post",
        "text": caption,
        "facets": build_bluesky_facets(caption),
        "createdAt": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
        "embed": {
            "$type": "app.bsky.embed.images",
            "images": [
                {
                    "alt": f"{item.get('title', 'Artwork')} — 2D digital illustration by AglowSchalker (human-made, no AI).",
                    "image": blob,
                }
            ],
        },
    }
    post_req = urllib.request.Request(
        "https://bsky.social/xrpc/com.atproto.repo.createRecord",
        data=json.dumps({"repo": did, "collection": "app.bsky.feed.post", "record": record}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {jwt}"},
    )
    with urllib.request.urlopen(post_req, timeout=12) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        return res.get("uri", "")


def post_to_telegram_channel(item: Dict[str, Any], caption: str, token: str, channel_id: str) -> bool:
    img_path = SITE_DIR / item["file"]
    boundary = "----AglowSchalkerBoundary7MA4YWxkTrZu0gW"
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"chat_id\"\r\n\r\n{channel_id}\r\n".encode("utf-8"),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"caption\"\r\n\r\n{caption}\r\n".encode("utf-8"),
        (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"{img_path.name}\"\r\n"
            "Content-Type: image/jpeg\r\n\r\n"
        ).encode("utf-8")
        + img_path.read_bytes()
        + b"\r\n",
        f"--{boundary}--\r\n".encode("utf-8"),
    ]
    body = b"".join(parts)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendPhoto",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status == 200


def main() -> None:
    load_env(BASE_DIR / ".env")
    parser = argparse.ArgumentParser(description="Publish portfolio works to Bluesky / Telegram channel")
    parser.add_argument("--platform", choices=["bluesky", "telegram", "all"], default="bluesky")
    parser.add_argument("--limit", type=int, default=1, help="Number of unposted artworks to publish per run")
    parser.add_argument("--publish", action="store_true", help="Actually publish (without this flag runs in safe dry-run mode)")
    args = parser.parse_args()

    profile = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    gallery = profile.get("gallery", [])
    history = load_history()

    platforms = ["bluesky", "telegram"] if args.platform == "all" else [args.platform]
    mode_label = "LIVE PUBLISH" if args.publish else "DRY-RUN PREVIEW (без публикации)"
    print(f"📣 Режим: {mode_label} | Платформы: {', '.join(platforms)} | Лимит за запуск: {args.limit}\n")

    for plat in platforms:
        already = set(history.get(plat, []))
        pending = [g for g in gallery if g["file"] not in already][: args.limit]
        if not pending:
            print(f"ℹ️ [{plat}] Все {len(gallery)} артов уже опубликованы!")
            continue

        for item in pending:
            lang = "ru" if plat == "telegram" else "en"
            caption = build_post_caption(item, profile, lang=lang)
            print(f"--- [{plat.upper()}] {item['title']} ({item['file']}) ---")
            print(caption)
            print()

            if not args.publish:
                continue

            if plat == "bluesky":
                handle = os.environ.get("BLUESKY_HANDLE", "").strip()
                app_pw = os.environ.get("BLUESKY_APP_PASSWORD", "").strip()
                if not handle or not app_pw:
                    print("[!] Укажите BLUESKY_HANDLE и BLUESKY_APP_PASSWORD в .env для авто-постинга в Bluesky.")
                    continue
                uri = post_to_bluesky(item, caption, handle, app_pw)
                print(f"✅ Опубликовано в Bluesky: {uri}")
                history.setdefault("bluesky", []).append(item["file"])
            elif plat == "telegram":
                tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
                chan = os.environ.get("TELEGRAM_CHANNEL_ID", "").strip()
                if not tok or not chan:
                    print("[!] Укажите TELEGRAM_CHANNEL_ID (например, @aglowschalker_art) в .env для постинга в канал.")
                    continue
                if post_to_telegram_channel(item, caption, tok, chan):
                    print(f"✅ Опубликовано в Telegram-канал {chan}: {item['title']}")
                    history.setdefault("telegram", []).append(item["file"])

    if args.publish:
        save_history(history)


if __name__ == "__main__":
    main()
