#!/usr/bin/env python3
"""
Art Lead Hunter & Demand Analyzer (100% Free Stack)
Monitors Reddit, Bluesky, and RSS feeds for [Hiring] art commissions,
extracts budgets & anti-bot secret words, generates personalized replies
(via free Gemini/Groq API or smart context-aware template fallback),
and sends instant notifications to Telegram.
"""

import argparse
import datetime
import html
import json
import os
import re
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "artist_profile.json"
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "leads.db"
LATEST_REPORT_PATH = DATA_DIR / "latest_leads.md"
MARKET_REPORT_PATH = DATA_DIR / "market_analysis.md"

USER_AGENT = "linux:art.lead.watcher:v1.2 (by /u/xonar_artist_helper)"


def load_env(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_profile() -> Dict[str, Any]:
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(f"Config not found at {CONFIG_PATH}")
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def init_db() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS seen_leads (
            lead_id TEXT PRIMARY KEY,
            source TEXT,
            title TEXT,
            url TEXT,
            budget_text TEXT,
            budget_val INTEGER,
            score INTEGER,
            created_at TEXT
        )
        """
    )
    conn.commit()
    return conn


def is_seen(conn: sqlite3.Connection, lead_id: str) -> bool:
    cur = conn.execute("SELECT 1 FROM seen_leads WHERE lead_id = ?", (lead_id,))
    return cur.fetchone() is not None


def mark_seen(conn: sqlite3.Connection, lead: Dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO seen_leads
        (lead_id, source, title, url, budget_text, budget_val, score, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            lead["id"],
            lead["source"],
            lead["title"],
            lead["url"],
            lead.get("budget_text", ""),
            lead.get("budget_val", 0),
            lead.get("score", 0),
            datetime.datetime.now(datetime.timezone.utc).isoformat(),
        ),
    )
    conn.commit()


def http_get_json(url: str, timeout: int = 12) -> Optional[ Any ]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json, text/plain, */*",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception:
        return None


def http_get_text(url: str, timeout: int = 12) -> Optional[str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/rss+xml, application/xml, text/xml, */*",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception:
        return None


# ============================================================================
# PARSING & FILTERING LOGIC
# ============================================================================

HIRING_PATTERNS = [
    r"\[hiring\]",
    r"\(hiring\)",
    r"\[patron\]",
    r"\[request\]",
    r"\[paid\s*request\]",
    r"looking\s+for\s+(?:an?\s+)?(?:artist|illustrator|character\s+artist|2d\s+artist)",
    r"looking\s+to\s+commission",
    r"want\s+to\s+commission",
    r"hiring\s+(?:an?\s+)?(?:artist|illustrator|2d)",
    r"need\s+(?:an?\s+)?(?:artist|illustrator)",
]

FOR_HIRE_PATTERNS = [
    r"\[for\s*hire\]",
    r"\(for\s*hire\)",
    r"\[artist\s+for\s+hire\]",
    r"commissions?\s+(?:are\s+)?open",
    r"open\s+for\s+commissions",
    r"my\s+commissions\s+are\s+open",
    r"emergency\s+commissions",
    r"slots?\s+open",
    r"dm\s+me\s+if\s+interested\s+in\s+commissioning\s+me",
]

ARTIST_PROMO_SIGNALS = (
    r"(?:open\s+for\s+commissions|commission\s+price\s+list|price\s+list|here's\s+what\s+i\s+offer|"
    r"bring\s+your\s+.*?\s+to\s+life|i'm\s+a\s+(?:new\s+)?artist|i\s+am\s+(?:an?\s+)?(?:digital\s+)?artist|"
    r"feel\s+free\s+to\s+share\s+the\s+details\s+with\s+me|send\s+me\s+your\s+oc|drop\s+your\s+(?:ocs|refs)|"
    r"#artmoots|#commissionsopen|commissions\s+open|vgen\.co/|ko-fi\.com/|artistree\.io/|\[for\s*hire\]|\(for\s*hire\))"
)


def is_client_hiring_post(title: str, body: str, flair: str = "", source: str = "", allow_nsfw: bool = True) -> bool:
    t_low = title.strip().lower()
    b_low = body.strip().lower()

    # Ignore removed/deleted posts and anti-bot honeypot traps
    if "removed by moderator" in t_low or t_low in ("[removed]", "[deleted]", ""):
        return False
    if b_low in ("[removed]", "[deleted]") and len(t_low) < 25:
        return False

    combined = f"{flair} {title} {body}".lower()
    title_flair = f"{flair} {title}".lower()

    if re.search(r"\b(?:bot\s*trap|honeypot|do\s+not\s+respond|unless\s+you\s+are\s+a\s+bot|if\s+you\s+are\s+a\s+bot)\b", combined):
        return False

    # Strict 18+ / NSFW filter when allow_nsfw is false
    if not allow_nsfw:
        if re.search(r"\b(nsfw|18\+|r18|r-18|hentai|erotic|lewd|explicit|smut|porn|yiff|fetish)\b", combined):
            return False

    # Reject artist self-promotion posts anywhere in title or body
    for pat in FOR_HIRE_PATTERNS:
        if re.search(pat, title_flair):
            return False
    if re.search(ARTIST_PROMO_SIGNALS, combined):
        return False

    # On DrawForMe, exclude "Free Request" or "Offer"
    if "drawforme" in source.lower():
        if "free" in title_flair or "offer" in title_flair:
            return False

    # On Bluesky, require clear client-side intent (exclude "looking for an artist to bring your...")
    if source.lower() == "bluesky":
        bsky_intent = re.search(
            r"(?:i\s+am\s+looking\s+to\s+commission|i'm\s+looking\s+to\s+commission|"
            r"looking\s+to\s+commission\s+an?\s+artist|looking\s+for\s+an?\s+artist\s+(?:for\s+my|to\s+draw\s+my)|"
            r"anyone\s+open\s+for\s+commissions|anyone\s+know\s+an?\s+artist|want\s+to\s+commission\s+an?\s+artist|"
            r"hiring\s+an?\s+artist\s+for\s+my|need\s+an?\s+artist\s+for\s+my)",
            combined,
        )
        return bool(bsky_intent)

    for pat in HIRING_PATTERNS:
        if re.search(pat, combined):
            return True
    return False


def extract_budget(text: str) -> Tuple[str, int]:
    """Extracts budget string and max numeric USD estimate from text."""
    # Range e.g. $50-$150 or $50 - $150 or 50-100$
    m_range = re.search(
        r"(?:\$\s*(\d{2,4})\s*(?:[-–~to]+)\s*\$?\s*(\d{2,4}))|(?:(\d{2,4})\s*(?:[-–~to]+)\s*(\d{2,4})\s*(?:\$|usd|eur|€))",
        text,
        re.IGNORECASE,
    )
    if m_range:
        g = [x for x in m_range.groups() if x is not None]
        low, high = int(g[0]), int(g[1])
        if 10 <= high <= 5000:
            return f"${low}–${high}", high

    # Single dollar figure e.g. $100, 100 USD, budget: 80$
    matches = re.findall(
        r"(?:\$\s*(\d{2,4})\b|\b(\d{2,4})\s*(?:\$|usd|€|eur)\b|budget\s*(?:is|of|:)?\s*(?:around|about|up\s+to|~)?\s*\$?\s*(\d{2,4})\b)",
        text,
        re.IGNORECASE,
    )
    vals = []
    for tup in matches:
        for v in tup:
            if v and v.isdigit():
                val = int(v)
                if 15 <= val <= 5000 and val not in (2024, 2025, 2026):
                    vals.append(val)
    if vals:
        best = max(vals)
        return f"~${best}", best

    return "Не указан (договорной)", 0


def extract_secret_word(text: str) -> Optional[str]:
    """
    Clients on Reddit frequently include anti-bot checks like:
    'Include the word "banana" in your message' or 'put the word pineapple so I know you read this'.
    """
    patterns = [
        r"(?:include|put|write|mention|say|add|start\s+with|use)\s+(?:the\s+)?(?:word|phrase|code|password|keyword|fruit|color|animal)\s+[\"'\u201c\u201d`\*]?([a-zA-Z0-9_\-\s]{2,25}?)[\"'\u201c\u201d`\*]?(?:\s+in\s+your|\s+at\s+the|\s+so\s+i\s+know|\.|\,|$)",
        r"(?:secret\s+word|password|code\s*word)\s*(?:is|:)\s*[\"'\u201c\u201d`\*]?([a-zA-Z0-9_\-]{2,20})[\"'\u201c\u201d`\*]?",
        r"[\"'\u201c\u201d]([a-zA-Z]{3,18})[\"'\u201c\u201d]\s+so\s+i\s+know\s+you\s+(?:read|aren't\s+a\s+bot|are\s+human)",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            candidate = m.group(1).strip()
            if len(candidate) >= 2 and candidate.lower() not in ("your", "the", "this", "portfolio", "rates"):
                return candidate
    return None


def score_lead(title: str, body: str, budget_val: int, profile: Dict[str, Any]) -> Tuple[int, List[str]]:
    """Calculates a match score (0-100) and returns matched tags."""
    prefs = profile.get("styles_and_Preferences", {})
    good_kw = prefs.get("keywords_match", [])
    bad_kw = prefs.get("exclude_keywords", [])
    min_budget = profile.get("pricing", {}).get("min_budget_usd", 20)

    text = f"{title} {body}".lower()
    score = 50
    matched_tags = []

    for kw in good_kw:
        if kw.lower() in text:
            score += 8
            if kw not in matched_tags:
                matched_tags.append(kw)

    for kw in bad_kw:
        if kw.lower() in text:
            score -= 25

    if budget_val > 0:
        if budget_val >= min_budget:
            score += 15
        if budget_val >= 80:
            score += 10
        if budget_val < min_budget:
            score -= 20

    secret = extract_secret_word(f"{title}\n{body}")
    if secret:
        score += 5  # Real meticulous human client!

    return max(0, min(100, score)), matched_tags[:6]


# ============================================================================
# SOURCE FETCHERS (REDDIT JSON/RSS + BLUESKY PUBLIC API)
# ============================================================================

def fetch_reddit_subreddit(sub: str, limit: int = 75, search_hiring: bool = True, allow_nsfw: bool = True) -> List[Dict[str, Any]]:
    leads: List[Dict[str, Any]] = []
    seen_local = set()

    # Primary: ArcticShift Reddit Mirror API (fast, structured JSON, no 429 rate limits)
    arctic_urls = [
        f"https://arctic-shift.photon-reddit.com/api/posts/search?subreddit={sub}&limit={min(100, limit)}&sort=desc"
    ]
    if search_hiring and sub.lower() in ("hungryartists", "artcommissions", "commissions", "starvingartists"):
        arctic_urls.insert(
            0,
            f"https://arctic-shift.photon-reddit.com/api/posts/search?subreddit={sub}&link_flair_text=Hiring&limit={min(100, limit)}&sort=desc",
        )

    for url in arctic_urls:
        data = http_get_json(url, timeout=8)
        if not data or not isinstance(data, dict) or "data" not in data:
            continue

        posts = data.get("data", [])
        if not isinstance(posts, list):
            continue

        for post in posts:
            if not allow_nsfw and post.get("over_18"):
                continue
            raw_id = post.get("id", "")
            if not raw_id or raw_id in seen_local:
                continue
            seen_local.add(raw_id)

            post_id = f"reddit_{raw_id}"
            title = html.unescape(post.get("title") or "").strip()
            selftext = html.unescape(post.get("selftext") or "").strip()
            flair = str(post.get("link_flair_text") or "")
            author = str(post.get("author") or "unknown")
            permalink = post.get("permalink", "")
            post_url = f"https://www.reddit.com{permalink}" if permalink else post.get("url", "")
            created_utc = post.get("created_utc", time.time())

            if not is_client_hiring_post(title, selftext, flair, source=sub, allow_nsfw=allow_nsfw):
                continue

            leads.append(
                {
                    "id": post_id,
                    "source": f"r/{sub}",
                    "author": f"u/{author}",
                    "title": title,
                    "body": selftext[:1500],
                    "url": post_url,
                    "created_utc": created_utc,
                }
            )
    return leads


def fetch_bluesky_leads(queries: List[str], limit: int = 15, allow_nsfw: bool = True) -> List[Dict[str, Any]]:
    leads: List[Dict[str, Any]] = []
    for q in queries:
        encoded_q = urllib.parse.quote(q)
        url = f"https://api.bsky.app/xrpc/app.bsky.feed.searchPosts?q={encoded_q}&limit={limit}&sort=latest"
        data = http_get_json(url, timeout=8)
        if not data or "posts" not in data:
            continue

        for post in data["posts"]:
            uri = post.get("uri", "")
            author_info = post.get("author", {})
            handle = author_info.get("handle", "unknown")
            record = post.get("record", {})
            text = record.get("text", "").strip()
            if not text:
                continue

            if not is_client_hiring_post(text[:120], text, source="bluesky", allow_nsfw=allow_nsfw):
                continue

            rkey = uri.split("/")[-1] if "/" in uri else ""
            post_url = f"https://bsky.app/profile/{handle}/post/{rkey}" if rkey else f"https://bsky.app/profile/{handle}"

            leads.append(
                {
                    "id": f"bsky_{uri}",
                    "source": "Bluesky",
                    "author": f"@{handle}",
                    "title": text.splitlines()[0][:110],
                    "body": text,
                    "url": post_url,
                    "created_utc": time.time(),
                }
            )
    return leads


def fetch_rss_leads(feeds: List[Dict[str, str]], limit: int = 15, allow_nsfw: bool = True) -> List[Dict[str, Any]]:
    leads: List[Dict[str, Any]] = []
    for feed in feeds:
        name = feed.get("name", "RSS")
        url = feed.get("url", "")
        lang = feed.get("lang", "en")
        if not url:
            continue
        xml_text = http_get_text(url, timeout=8)
        if not xml_text:
            continue
        try:
            root = ET.fromstring(xml_text)
            items = root.findall(".//item")[:limit]
            for it in items:
                title = html.unescape(it.findtext("title") or "").strip()
                link = (it.findtext("link") or "").strip()
                guid = (it.findtext("guid") or link).strip()
                desc_raw = html.unescape(it.findtext("description") or "")
                body = re.sub(r"<[^>]+>", " ", desc_raw)
                body = re.sub(r"\s+", " ", body).strip()

                combined = f"{title} {body}".lower()
                if not allow_nsfw and re.search(r"\b(nsfw|18\+|эротик|порно)\b", combined):
                    continue
                # Skip unrelated purely technical/UI/motion/3D jobs on RU freelance feeds
                if lang == "ru" and re.search(r"\b(figma|ui/ux|веб-дизайн|баннер для wb|ozon|карточк|верстк|3d|blender|after effects|логотип)\b", combined):
                    continue

                leads.append(
                    {
                        "id": f"rss_{guid}",
                        "source": name,
                        "author": "Заказчик",
                        "title": title,
                        "body": body[:1500],
                        "url": link,
                        "lang": lang,
                        "created_utc": time.time(),
                    }
                )
        except Exception:
            continue
    return leads


# ============================================================================
# AI & SMART TEMPLATE REPLY GENERATOR
# ============================================================================

_GEMINI_SKIP_BATCH = False


def generate_reply_draft(lead: Dict[str, Any], profile: Dict[str, Any]) -> str:
    global _GEMINI_SKIP_BATCH
    artist = profile.get("artist", {})
    links = profile.get("links", {})
    pricing = profile.get("pricing", {})
    tiers = pricing.get("tiers", [])

    nickname = artist.get("nickname", "Artist")
    portfolio_url = links.get("portfolio_main", "https://your-portfolio-link.com")
    cara_url = links.get("cara", "")
    turnaround = artist.get("turnaround_days", "5–10 days")
    secret_word = lead.get("secret_word")
    matched_tags = lead.get("matched_tags", [])

    tier_summary = ", ".join(
        f"{t['name_en']}: ${t['prices_usd']['sketch']}–${t['prices_usd']['render']}"
        if "prices_usd" in t
        else f"{t['name_en']}: ${t['price_usd']}"
        for t in tiers[:3]
    )

    # 1. Try Free Gemini API if key is set (fast fallback across verified Flash models)
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    is_ru = lead.get("lang") == "ru" or bool(re.search(r"[а-яА-ЯёЁ]{4,}", lead.get("title", "")))
    if gemini_key and not _GEMINI_SKIP_BATCH:
        lang_hint = "in Russian" if is_ru else "in English"
        prompt = (
            f"You are writing a short, warm, authentic commission inquiry response on behalf of 2D digital artist '{nickname}'.\n"
            f"Client post title: {lead['title']}\n"
            f"Client post body: {lead['body'][:900]}\n"
            f"Detected secret anti-bot word (MUST include naturally if present): {secret_word or 'None'}\n"
            f"Artist portfolio: {portfolio_url} (Cara: {cara_url})\n"
            f"Artist base rates: {tier_summary} (Turnaround: {turnaround}). Payment via PayPal/Boosty/Kaspi.\n"
            "Write a concise 4-5 sentence reply " + lang_hint + " that directly references specific details from the client's request "
            "so they immediately see a real human read their post. Include the portfolio link and rates clearly. No cringe or robotic filler.\n"
            "STRICT RULE: NEVER invent or claim personal demographics, identity, gender, ethnicity, background, or credentials for the artist. "
            f"Include the EXACT full portfolio URL unchanged: {portfolio_url}. "
            "If the client asks for a specific personal identity or skill the artist doesn't explicitly have, stay honest or focus strictly on the artwork, style, rates, and portfolio."
        )
        payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        for model_name in ("gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3.8-flash"):
            req_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={gemini_key}"
            req = urllib.request.Request(req_url, data=payload, headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=6) as resp:
                    res_json = json.loads(resp.read().decode("utf-8"))
                    ai_text = res_json["candidates"][0]["content"]["parts"][0]["text"].strip()
                    if ai_text:
                        return ai_text
            except urllib.error.HTTPError as e:
                if e.code in (429, 503):
                    continue
                break
            except Exception:
                continue
        _GEMINI_SKIP_BATCH = True

    # 2. Smart Context-Aware Built-in Generator (Word-boundary accurate, EN & RU)
    if is_ru:
        return (
            f"Здравствуйте! Меня заинтересовал ваш заказ «{lead['title'][:70]}».\n\n"
            f"🎨 Портфолио и калькулятор цен: {portfolio_url}\n"
            f"💳 Оплата поэтапная (50% после утверждения скетча), срок работы {turnaround}.\n\n"
            f"Присылаю промежуточные этапы (скетч -> цвет -> финальный рендер), правки по скетчу бесплатные. "
            f"Буду рада обсудить детали в личке или на почте {artist.get('contact_email', '')}!"
        )

    secret_prefix = f"[{secret_word}] " if secret_word else ""
    topic_phrase = "your illustration project"
    body_lower = f"{lead['title']} {lead['body']}".lower()
    if re.search(r"\b(?:dnd|d&d|pathfinder|ttrpg|campaign|party)\b", body_lower):
        topic_phrase = "your DnD / TTRPG character illustration"
    elif re.search(r"\b(?:oc|ocs|original\s+character|fursona)\b", body_lower):
        topic_phrase = "your Original Character (OC)"
    elif re.search(r"\b(?:book\s+cover|cover\s+art|novel)\b", body_lower):
        topic_phrase = "your book cover illustration"
    elif re.search(r"\b(?:map|cartography)\b", body_lower):
        topic_phrase = "your illustrated map"
    elif re.search(r"\b(?:banner|pfp|avatar|icon|emblem|patreon)\b", body_lower):
        topic_phrase = "your profile art / banner set"
    elif re.search(r"\b(?:couple|wedding|anniversary|gift)\b", body_lower):
        topic_phrase = "your couple / gift illustration"
    elif re.search(r"\b(?:vtuber|pngtuber)\b", body_lower):
        topic_phrase = "your VTuber / streamer art"
    elif re.search(r"\b(?:furry|anthro|dragon|creature)\b", body_lower):
        topic_phrase = "your character / creature illustration"
    elif re.search(r"\b(?:portrait|headshot|bust)\b", body_lower):
        topic_phrase = "your portrait illustration"
    elif matched_tags:
        topic_phrase = f"your {matched_tags[0]} illustration"

    cara_line = f" | Cara: {cara_url}" if cara_url and "your-username" not in cara_url else ""
    contact_line = f"Discord ({artist.get('discord_username', nickname)}) or email ({artist.get('contact_email', '')})"

    draft = (
        f"{secret_prefix}Hi there! I just read through your post and would love to draw {topic_phrase} for you.\n\n"
        f"🎨 Portfolio & Examples: {portfolio_url}{cara_line}\n"
        f"💳 Rates (Sketch / Flat Color / Full Render): {tier_summary} | Turnaround: {turnaround}\n\n"
        f"I send regular WIP updates (sketch -> lineart -> color) so we can tweak any details along the way. "
        f"Feel free to DM me here, on {contact_line} if my style fits what you're envisioning!"
    )
    return draft


# ============================================================================
# TELEGRAM SENDER
# ============================================================================

def discover_telegram_chat_id(token: str) -> str:
    """Finds the latest chat ID from bot updates if TELEGRAM_CHAT_ID is not yet configured."""
    if not token:
        return ""
    data = http_get_json(f"https://api.telegram.org/bot{token}/getUpdates", timeout=8)
    if not data or not data.get("ok"):
        return ""
    for upd in reversed(data.get("result", [])):
        msg = upd.get("message") or upd.get("my_chat_member") or {}
        chat = msg.get("chat") or {}
        cid = chat.get("id")
        if cid is not None:
            cid_str = str(cid)
            os.environ["TELEGRAM_CHAT_ID"] = cid_str
            # Persist discovered chat_id into local .env if present
            env_path = BASE_DIR / ".env"
            if env_path.exists():
                txt = env_path.read_text(encoding="utf-8")
                if "TELEGRAM_CHAT_ID=\n" in txt or txt.endswith("TELEGRAM_CHAT_ID="):
                    env_path.write_text(txt.replace("TELEGRAM_CHAT_ID=", f"TELEGRAM_CHAT_ID={cid_str}", 1), encoding="utf-8")
            return cid_str
    return ""


def send_telegram_lead(lead: Dict[str, Any]) -> bool:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip() or discover_telegram_chat_id(token)
    if not token or not chat_id:
        return False

    secret_badge = (
        f"\n🔑 <b>АНТИ-БОТ СЛОВО (обязательно вставить!):</b> <code>{html.escape(lead['secret_word'])}</code>"
        if lead.get("secret_word")
        else ""
    )
    tags_str = ", ".join(lead.get("matched_tags", [])) or "general art"

    msg = (
        f"🎯 <b>Новый заказ [{html.escape(lead['source'])}]</b> (Матч: {lead['score']}%)\n"
        f"👤 <b>Автор:</b> {html.escape(lead['author'])}\n"
        f"💰 <b>Бюджет:</b> {html.escape(lead['budget_text'])}\n"
        f"🏷 <b>Теги:</b> {html.escape(tags_str)}"
        f"{secret_badge}\n\n"
        f"📌 <b>{html.escape(lead['title'][:200])}</b>\n"
        f"<i>{html.escape(lead['body'][:350])}{'...' if len(lead['body']) > 350 else ''}</i>\n\n"
        f"🔗 <a href=\"{html.escape(lead['url'])}\">Открыть пост заказчика</a>\n\n"
        f"✍️ <b>Готовый отклик (нажми, чтобы скопировать):</b>\n"
        f"<code>{html.escape(lead['reply_draft'])}</code>"
    )

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps(
        {
            "chat_id": chat_id,
            "text": msg,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }
    ).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status == 200
    except Exception as e:
        print(f"[!] Telegram send error: {e}", file=sys.stderr)
        return False


# ============================================================================
# DEMAND ANALYZER MODE (--analyze)
# ============================================================================

def run_market_analysis(profile: Dict[str, Any]) -> str:
    subs = profile.get("watcher_settings", {}).get("subreddits", ["HungryArtists", "artcommissions", "commissions"])
    allow_nsfw = profile.get("styles_and_Preferences", {}).get("allow_nsfw", True)
    print(f"🔍 Scanning live [Hiring] posts across {len(subs)} subreddits for market analysis (allow_nsfw={allow_nsfw})...")

    all_leads: List[Dict[str, Any]] = []
    seen_ids = set()

    for sub in subs:
        sub_leads = fetch_reddit_subreddit(sub, limit=50, allow_nsfw=allow_nsfw)
        for ld in sub_leads:
            if ld["id"] not in seen_ids:
                seen_ids.add(ld["id"])
                budget_text, budget_val = extract_budget(f"{ld['title']}\n{ld['body']}")
                ld["budget_text"] = budget_text
                ld["budget_val"] = budget_val
                all_leads.append(ld)

    category_keywords = {
        "DnD / Fantasy Characters": ["dnd", "d&d", "fantasy", "character", "pathfinder", "party", "elf", "tiefling"],
        "OC (Original Characters)": ["oc", "original character", "ref sheet", "reference sheet", "character sheet"],
        "Anime / Stylized": ["anime", "manga", "cel shaded", "chibi", "stylized", "genshin"],
        "Couples / Gifts / Portraits": ["couple", "portrait", "gift", "anniversary", "boyfriend", "girlfriend", "family", "pet"],
        "Book Covers / Steam Capsules / Games": ["book cover", "novel", "steam capsule", "capsule", "game", "card game", "board game"],
        "VTuber / Streaming Assets": ["vtuber", "pngtuber", "emotes", "twitch", "streamer", "overlay"],
        "Semi-Realism / Concept Art": ["semi-realistic", "semi-realism", "realistic", "concept art", "dark fantasy", "sci-fi"],
    }

    cat_counts: Counter = Counter()
    cat_budgets: Dict[str, List[int]] = {k: [] for k in category_keywords}
    budgets_all: List[int] = []
    secret_word_count = 0

    for ld in all_leads:
        text = f"{ld['title']} {ld['body']}".lower()
        bval = ld["budget_val"]
        if bval > 0:
            budgets_all.append(bval)
        if extract_secret_word(f"{ld['title']}\n{ld['body']}"):
            secret_word_count += 1

        for cat, kws in category_keywords.items():
            if any(kw in text for kw in kws):
                cat_counts[cat] += 1
                if bval > 0:
                    cat_budgets[cat].append(bval)

    avg_budget = int(sum(budgets_all) / len(budgets_all)) if budgets_all else 0
    sorted_budgets = sorted(budgets_all)
    median_budget = sorted_budgets[len(sorted_budgets) // 2] if sorted_budgets else 0

    lines = [
        "# 📊 Живая аналитика спроса на арт-заказы (Reddit Live Scan)",
        f"*Дата сканирования: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')} | Найдено активных заказов `[Hiring]`: **{len(all_leads)}***\n",
        "## 💰 Бюджеты реальных заказчиков прямо сейчас",
        f"- **Средний бюджет заказа:** `${avg_budget}`",
        f"- **Медианный бюджет (золотая середина):** `${median_budget}`",
        f"- **Диапазон бюджетов в выборке:** `${min(budgets_all) if budgets_all else 0}` – `${max(budgets_all) if budgets_all else 0}`",
        f"- **Постов со скрытым словом-проверкой от ботов:** `{secret_word_count}` из `{len(all_leads)}` ({int(secret_word_count * 100 / max(1, len(all_leads)))}%)\n",
        "## 🔥 Что заказывают чаще всего (Ниши и средний чек)",
        "| Категория / Ниша | Кол-во заказов | Средний бюджет ($) |",
        "| :--- | :---: | :---: |",
    ]

    for cat, count in cat_counts.most_common():
        b_list = cat_budgets[cat]
        avg_c = f"${int(sum(b_list) / len(b_list))}" if b_list else "~$50–$100"
        lines.append(f"| **{cat}** | {count} | {avg_c} |")

    lines.append("\n## 🎯 Топ-10 свежих реальных заказов прямо сейчас (для примера)")
    for idx, ld in enumerate(all_leads[:10], 1):
        sec = extract_secret_word(f"{ld['title']}\n{ld['body']}")
        sec_str = f" | 🔑 Секретное слово: `{sec}`" if sec else ""
        lines.append(
            f"{idx}. **[{ld['source']}]** [{ld['title'][:90]}]({ld['url']}) — **Бюджет: {ld['budget_text']}**{sec_str}"
        )

    report = "\n".join(lines) + "\n"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    MARKET_REPORT_PATH.write_text(report, encoding="utf-8")
    return report


# ============================================================================
# MAIN SCAN LOOP
# ============================================================================

def scan_once(
    profile: Dict[str, Any],
    conn: sqlite3.Connection,
    min_score: int = 45,
    save_db: bool = True,
) -> List[Dict[str, Any]]:
    settings = profile.get("watcher_settings", {})
    allow_nsfw = profile.get("styles_and_Preferences", {}).get("allow_nsfw", True)
    subs = settings.get("subreddits", ["HungryArtists", "artcommissions", "commissions"])
    bsky_queries = settings.get("bluesky_queries", ["looking to commission artist"])
    rss_feeds = settings.get("rss_feeds", [])

    raw_leads: List[Dict[str, Any]] = []
    for sub in subs:
        raw_leads.extend(fetch_reddit_subreddit(sub, limit=25, allow_nsfw=allow_nsfw))
    raw_leads.extend(fetch_bluesky_leads(bsky_queries, limit=12, allow_nsfw=allow_nsfw))
    if rss_feeds:
        raw_leads.extend(fetch_rss_leads(rss_feeds, limit=15, allow_nsfw=allow_nsfw))

    new_qualified: List[Dict[str, Any]] = []
    seen_in_batch = set()

    for lead in raw_leads:
        lid = lead["id"]
        if lid in seen_in_batch or (save_db and is_seen(conn, lid)):
            continue
        seen_in_batch.add(lid)

        full_text = f"{lead['title']}\n{lead['body']}"
        budget_text, budget_val = extract_budget(full_text)
        secret_word = extract_secret_word(full_text)
        score, matched_tags = score_lead(lead["title"], lead["body"], budget_val, profile)

        lead["budget_text"] = budget_text
        lead["budget_val"] = budget_val
        lead["secret_word"] = secret_word
        lead["score"] = score
        lead["matched_tags"] = matched_tags

        if save_db:
            mark_seen(conn, lead)

        if score >= min_score:
            lead["reply_draft"] = generate_reply_draft(lead, profile)
            new_qualified.append(lead)

    new_qualified.sort(key=lambda x: x["score"], reverse=True)
    return new_qualified


def save_latest_leads_markdown(leads: List[Dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 🎯 Найденные заказы (Lead Watcher)",
        f"*Обновлено: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Найдено подходящих заказов: {len(leads)}*\n",
    ]
    for idx, ld in enumerate(leads[:20], 1):
        sec = f"\n- 🔑 **Секретное слово (анти-бот проверка):** `{ld['secret_word']}`" if ld.get("secret_word") else ""
        tags = ", ".join(ld.get("matched_tags", [])) or "art"
        lines.extend(
            [
                f"## {idx}. [{ld['source']}] {ld['title']}",
                f"- **Матч:** `{ld['score']}%` | **Бюджет:** `{ld['budget_text']}` | **Автор:** `{ld['author']}` | **Теги:** `{tags}`{sec}",
                f"- **Ссылка:** {ld['url']}",
                f"- **Описание:** {ld['body'][:400]}{'...' if len(ld['body']) > 400 else ''}",
                "\n**Готовый отклик для копирования:**",
                "```text",
                ld["reply_draft"],
                "```\n---",
            ]
        )
    LATEST_REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    load_env(BASE_DIR / ".env")
    parser = argparse.ArgumentParser(description="Art Commission Watcher & Market Analyzer")
    parser.add_argument("--once", action="store_true", help="Run a single scan and exit")
    parser.add_argument("--analyze", action="store_true", help="Run live Reddit market demand analysis")
    parser.add_argument("--reset-db", action="store_true", help="Clear seen leads database before scanning")
    parser.add_argument("--dry-run", action="store_true", help="Scan & print leads without sending to Telegram or saving DB")
    parser.add_argument("--limit", type=int, default=10, help="Max leads to send/display per run")
    parser.add_argument("--min-score", type=int, default=45, help="Minimum match score (0-100)")
    args = parser.parse_args()

    profile = load_profile()

    if args.analyze:
        report = run_market_analysis(profile)
        print(report)
        print(f"\n✅ Полный отчет сохранен в: {MARKET_REPORT_PATH}")
        return

    if args.reset_db and not args.dry_run and DB_PATH.exists():
        DB_PATH.unlink()

    conn = init_db()
    interval = profile.get("watcher_settings", {}).get("poll_interval_seconds", 180)

    if args.once:
        print("🚀 Запуск сканирования заказов (Reddit + Bluesky + Habr RSS)...")
        leads = scan_once(profile, conn, min_score=args.min_score, save_db=not args.dry_run)
        print(f"✅ Найдено новых подходящих заказов: {len(leads)}")
        if leads:
            save_latest_leads_markdown(leads)
            print(f"📄 Карточки заказов с готовыми откликами сохранены в: {LATEST_REPORT_PATH}")
            if args.dry_run:
                print("🧪 Режим --dry-run (в Telegram не отправляется). Топ-3 найденных заказа:\n")
                for ld in leads[: min(3, args.limit)]:
                    sec = f" | 🔑 Секретное слово: '{ld['secret_word']}'" if ld.get("secret_word") else ""
                    print(f"• [{ld['source']}] ({ld['score']}%) {ld['title'][:80]}")
                    print(f"  💰 Бюджет: {ld['budget_text']}{sec}")
                    print(f"  🔗 {ld['url']}")
                    print(f"  ✍️ Черновик отклика:\n    {ld['reply_draft'].replace(chr(10), chr(10) + '    ')}\n")
                return

            sent_count = 0
            for ld in leads[: args.limit]:
                if send_telegram_lead(ld):
                    sent_count += 1
                    time.sleep(0.5)
            if sent_count:
                print(f"📲 Отправлено в Telegram: {sent_count} уведомлений.")
            else:
                print("ℹ️ Telegram токен/чат пока не задан — вывожу топ-3 заказа прямо сюда:\n")
                for ld in leads[:3]:
                    sec = f" | 🔑 Секретное слово: '{ld['secret_word']}'" if ld.get("secret_word") else ""
                    print(f"• [{ld['source']}] ({ld['score']}%) {ld['title'][:80]}")
                    print(f"  💰 Бюджет: {ld['budget_text']}{sec}")
                    print(f"  🔗 {ld['url']}")
                    print(f"  ✍️ Черновик отклика:\n    {ld['reply_draft'].replace(chr(10), chr(10) + '    ')}\n")
        return

    print(f"👁 Вотчер запущен в режиме 24/7 (интервал: {interval} сек). Нажмите Ctrl+C для остановки.")
    while True:
        try:
            leads = scan_once(profile, conn, min_score=args.min_score)
            if leads:
                save_latest_leads_markdown(leads)
                print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Найдено новых заказов: {len(leads)}")
                for ld in leads:
                    send_telegram_lead(ld)
                    time.sleep(0.5)
        except KeyboardInterrupt:
            print("\nОстановка вотчера.")
            break
        except Exception as e:
            print(f"[!] Ошибка цикла сканирования: {e}", file=sys.stderr)
        time.sleep(interval)


if __name__ == "__main__":
    main()
