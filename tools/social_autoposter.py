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

    caption = (
        f"✨ {title} ✨\n\n"
        f"Commissions OPEN ({slots} slots)! Sketch $5–$30 | Flat $10–$60 | Render $25–$75\n"
        f"🎨 Portfolio & Calc: {portfolio}\n"
        f"🚫 100% Hand-drawn (No AI, SFW)\n\n"
        f"#art #digitalart #commissionsopen #oc #humanartist{extra_tags}"
    )
    if len(caption) > 290:
        caption = (
            f"✨ {title} ✨\n\n"
            f"Commissions OPEN! Sketch $5–$30 | Full Render $25–$75\n"
            f"🎨 {portfolio}\n"
            f"#art #digitalart #commissionsopen #oc #humanartist{extra_tags}"
        )[:295]
    return caption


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


def bsky_login(handle: str, app_password: str) -> Dict[str, str]:
    session_req = urllib.request.Request(
        "https://bsky.social/xrpc/com.atproto.server.createSession",
        data=json.dumps({"identifier": handle, "password": app_password}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(session_req, timeout=12) as resp:
        session = json.loads(resp.read().decode("utf-8"))
    return {"jwt": session["accessJwt"], "did": session["did"]}


def bsky_upload_blob(img_path: Path, jwt: str, mime: str = "image/jpeg") -> Dict[str, Any]:
    upload_req = urllib.request.Request(
        "https://bsky.social/xrpc/com.atproto.repo.uploadBlob",
        data=img_path.read_bytes(),
        headers={"Content-Type": mime, "Authorization": f"Bearer {jwt}"},
    )
    with urllib.request.urlopen(upload_req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))["blob"]


def bsky_create_post(
    jwt: str,
    did: str,
    caption: str,
    images: List[Dict[str, Any]],
) -> Dict[str, str]:
    record = {
        "$type": "app.bsky.feed.post",
        "text": caption,
        "facets": build_bluesky_facets(caption),
        "createdAt": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
        "embed": {
            "$type": "app.bsky.embed.images",
            "images": images,
        },
    }
    post_req = urllib.request.Request(
        "https://bsky.social/xrpc/com.atproto.repo.createRecord",
        data=json.dumps({"repo": did, "collection": "app.bsky.feed.post", "record": record}).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {jwt}"},
    )
    try:
        with urllib.request.urlopen(post_req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Bluesky createRecord {e.code}: {e.read().decode('utf-8', errors='replace')}") from e


def setup_bluesky_profile_and_pin(profile: Dict[str, Any], handle: str, app_password: str) -> None:
    """Uploads avatar, banner, bio, and publishes + pins the official Commission Sheet post."""
    artist = profile.get("artist", {})
    links = profile.get("links", {})
    nick = artist.get("nickname", "AglowSchalker")
    slots = artist.get("slots_available", 4)
    email = artist.get("contact_email", "schalker.work@gmail.com")
    discord = artist.get("discord_username", "schalkerr")
    portfolio = links.get("portfolio_main", "https://aglowschalker.github.io/portfolio")

    auth = bsky_login(handle, app_password)
    jwt, did = auth["jwt"], auth["did"]

    avatar_path = BASE_DIR / "assets" / "export" / "avatar_pfp.png"
    banner_path = BASE_DIR / "assets" / "export" / "banner_1500x500.jpg"
    sheet_path = BASE_DIR / "assets" / "export" / "commission_sheet.jpg"
    collage_path = BASE_DIR / "assets" / "export" / "reddit_for_hire_collage.jpg"

    # 1. Publish pinned commission sheet + collage post (strictly <= 300 graphemes)
    pin_caption = (
        f"📌 COMMISSIONS OPEN ({slots} slots) — {nick}!\n"
        f"Sketch $5–$30 | Flat $10–$60 | Full Render $25–$75\n"
        f"🎨 Portfolio & Calc: {portfolio}\n"
        f"📩 Discord: {discord} | {email}\n\n"
        f"#commissionsopen #dndart #characterart #furryart #humanartist #noai"
    )[:295]
    pin_images = []
    if sheet_path.exists():
        pin_images.append(
            {
                "alt": f"{nick} Official Commission Price Sheet (Sketch / Flat Color / Full Render)",
                "image": bsky_upload_blob(sheet_path, jwt, "image/jpeg"),
            }
        )
    if collage_path.exists():
        pin_images.append(
            {
                "alt": f"{nick} Character & Fantasy Illustration Portfolio Collage",
                "image": bsky_upload_blob(collage_path, jwt, "image/jpeg"),
            }
        )
    pin_res = bsky_create_post(jwt, did, pin_caption, pin_images)
    print(f"✅ Закреплённый пост с прайсом опубликован: {pin_res.get('uri', '')}")

    # 2. Update Bluesky profile (description maxGraphemes = 256)
    bio_text = (
        f"🎨 2D Character Artist • Fantasy, DnD, OCs & Anthro\n"
        f"✨ Commissions OPEN | SFW | No AI 🚫🤖\n"
        f"💬 Discord: {discord} | ✉️ {email}\n"
        f"🔗 {portfolio}"
    )[:250]
    profile_record: Dict[str, Any] = {
        "$type": "app.bsky.actor.profile",
        "displayName": nick,
        "description": bio_text,
    }
    if avatar_path.exists():
        profile_record["avatar"] = bsky_upload_blob(avatar_path, jwt, "image/png")
    if banner_path.exists():
        profile_record["banner"] = bsky_upload_blob(banner_path, jwt, "image/jpeg")
    if pin_res.get("uri") and pin_res.get("cid"):
        profile_record["pinnedPost"] = {"uri": pin_res["uri"], "cid": pin_res["cid"]}

    put_req = urllib.request.Request(
        "https://bsky.social/xrpc/com.atproto.repo.putRecord",
        data=json.dumps(
            {
                "repo": did,
                "collection": "app.bsky.actor.profile",
                "rkey": "self",
                "record": profile_record,
            }
        ).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {jwt}"},
    )
    try:
        with urllib.request.urlopen(put_req, timeout=15) as resp:
            if resp.status == 200:
                print(f"✅ Профиль Bluesky ({handle}) оформлен: аватарка, баннер, Bio и закреп поставлены!")
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Bluesky putRecord {e.code}: {e.read().decode('utf-8', errors='replace')}") from e


def post_to_bluesky(item: Dict[str, Any], caption: str, handle: str, app_password: str) -> str:
    auth = bsky_login(handle, app_password)
    jwt, did = auth["jwt"], auth["did"]
    img_path = SITE_DIR / item["file"]
    blob = bsky_upload_blob(img_path, jwt, "image/jpeg")
    res = bsky_create_post(
        jwt,
        did,
        caption,
        [
            {
                "alt": f"{item.get('title', 'Artwork')} — 2D digital illustration by AglowSchalker (human-made, no AI).",
                "image": blob,
            }
        ],
    )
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


def interleave_by_category(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Orders artworks across categories (headshot, fullbody, wip, refsheet, halfbody) for feed variety."""
    buckets: Dict[str, List[Dict[str, Any]]] = {}
    order = ["headshot", "fullbody", "wip", "refsheet", "halfbody"]
    for it in items:
        cat = it.get("category", "other")
        buckets.setdefault(cat, []).append(it)
    result: List[Dict[str, Any]] = []
    remaining = True
    while remaining:
        remaining = False
        for cat in order + [c for c in buckets if c not in order]:
            if buckets.get(cat):
                result.append(buckets[cat].pop(0))
                remaining = True
    return result


def main() -> None:
    load_env(BASE_DIR / ".env")
    parser = argparse.ArgumentParser(description="Publish portfolio works to Bluesky / Telegram channel")
    parser.add_argument("--platform", choices=["bluesky", "telegram", "all"], default="bluesky")
    parser.add_argument("--limit", type=int, default=1, help="Number of unposted artworks to publish per run")
    parser.add_argument("--setup-bluesky", action="store_true", help="Setup Bluesky avatar, banner, bio & pinned price sheet")
    parser.add_argument("--publish", action="store_true", help="Actually publish (without this flag runs in safe dry-run mode)")
    args = parser.parse_args()

    profile = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    gallery = profile.get("gallery", [])
    history = load_history()

    if args.setup_bluesky:
        if not args.publish:
            print("🧪 [DRY-RUN] --setup-bluesky загрузит avatar_pfp.png, banner_1500x500.jpg, Bio и закрепит пост с commission_sheet.jpg + reddit_for_hire_collage.jpg. Добавь --publish после ввода BLUESKY_APP_PASSWORD в .env.")
        else:
            handle = os.environ.get("BLUESKY_HANDLE", "").strip()
            app_pw = os.environ.get("BLUESKY_APP_PASSWORD", "").strip()
            if not handle or not app_pw:
                print("[!] Укажите BLUESKY_HANDLE и BLUESKY_APP_PASSWORD в .env.")
            else:
                setup_bluesky_profile_and_pin(profile, handle, app_pw)

    platforms = ["bluesky", "telegram"] if args.platform == "all" else [args.platform]
    mode_label = "LIVE PUBLISH" if args.publish else "DRY-RUN PREVIEW (без публикации)"
    print(f"📣 Режим: {mode_label} | Платформы: {', '.join(platforms)} | Лимит за запуск: {args.limit}\n")

    for plat in platforms:
        already = set(history.get(plat, []))
        pending_all = interleave_by_category([g for g in gallery if g["file"] not in already])
        pending = pending_all[: args.limit]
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
                save_history(history)
            elif plat == "telegram":
                tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
                chan = os.environ.get("TELEGRAM_CHANNEL_ID", "").strip()
                if not tok or not chan:
                    print("[!] Укажите TELEGRAM_CHANNEL_ID (например, @aglowschalker_art) в .env для постинга в канал.")
                    continue
                if post_to_telegram_channel(item, caption, tok, chan):
                    print(f"✅ Опубликовано в Telegram-канал {chan}: {item['title']}")
                    history.setdefault("telegram", []).append(item["file"])
                    save_history(history)

    if args.publish:
        save_history(history)


if __name__ == "__main__":
    main()
