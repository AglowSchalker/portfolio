#!/usr/bin/env python3
"""
Artist Profile Kit & Website Config Synchronizer
Reads config/artist_profile.json and generates:
1. data/profile_kit.md — Ready-to-copy bios (EN/RU), full Sketch/Flat/Render price matrix,
   pinned Reddit [For Hire] post, and Terms of Service (ToS).
2. site/profile_data.js — Synchronizes artist profile data directly into the portfolio website.
"""

import json
from pathlib import Path
from typing import Any, Dict

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "artist_profile.json"
DATA_DIR = BASE_DIR / "data"
SITE_DIR = BASE_DIR / "site"
PROFILE_KIT_PATH = DATA_DIR / "profile_kit.md"
SITE_DATA_JS_PATH = SITE_DIR / "profile_data.js"


def format_tier_en(t: Dict[str, Any]) -> str:
    if "prices_usd" in t:
        p = t["prices_usd"]
        return f"- **{t['name_en']}:** Sketch `${p['sketch']}` | Flat Color `${p['flat']}` | Full Render `${p['render']}` — {t['description_en']}"
    return f"- **{t['name_en']}:** `${t['price_usd']}` — {t['description_en']}"


def format_tier_ru(t: Dict[str, Any]) -> str:
    if "prices_usd" in t:
        p = t["prices_usd"]
        return (
            f"- **{t['name_ru']}:** Скетч `${p['sketch']}` (~{p['sketch']*92} ₽) | "
            f"Плоский цвет `${p['flat']}` (~{p['flat']*92} ₽) | "
            f"Полный рендер `${p['render']}` (~{p['render']*92} ₽)"
        )
    return f"- **{t['name_ru']}:** {t['price_rub']} ₽ (`${t['price_usd']}`)"


def generate_profile_kit(profile: Dict[str, Any]) -> str:
    artist = profile.get("artist", {})
    prefs = profile.get("styles_and_Preferences", {})
    pricing = profile.get("pricing", {})
    links = profile.get("links", {})

    nick = artist.get("nickname", "Schalker")
    display = artist.get("display_name", f"{nick} | 2D Digital Artist")
    tagline_en = artist.get("tagline_en", "2D Character Illustrator")
    tagline_ru = artist.get("tagline_ru", "2D Художник-иллюстратор")
    status = artist.get("status", "OPEN")
    slots = artist.get("slots_available", 4)
    turnaround = artist.get("turnaround_days", "3–10 days")
    email = artist.get("contact_email", "schalker.work@gmail.com")
    discord = artist.get("discord_username", nick.lower())
    portfolio_url = links.get("portfolio_main", "https://schalkerart.github.io/portfolio")

    tiers = pricing.get("tiers", [])
    addons = pricing.get("addons", [])
    will_draw = prefs.get("will_draw", [])
    wont_draw = prefs.get("wont_draw", [])
    payments = links.get("payment_methods", ["PayPal", "Boosty"])

    tiers_en_lines = "\n".join(format_tier_en(t) for t in tiers)
    tiers_ru_lines = "\n".join(format_tier_ru(t) for t in tiers)
    addons_en_lines = "\n".join(
        f"- **{a['name_en']}:** {('+$' + str(a['price_usd'])) if a['price_usd'] else a['note']}" for a in addons
    )

    will_en = "\n".join(f"✅ {w}" for w in will_draw)
    wont_en = "\n".join(f"❌ {w}" for w in wont_draw)
    pay_str = " / ".join(payments)
    min_price = tiers[0]["prices_usd"]["sketch"] if tiers and "prices_usd" in tiers[0] else 5

    md = f"""# 🎨 Готовый набор оформления профилей (`{nick}`)
*Сгенерировано автоматически из `config/artist_profile.json` под стиль, прайс (`прайс.png`) и почту `{email}`.*

---

## 1. Короткое Bio (до 160 символов — для Bluesky, X/Twitter, Cara, Instagram)

### 🇬🇧 English (Западные площадки):
```text
🎨 {tagline_en}
✨ Commissions: {status} ({slots} slots) | SFW Only | No AI 🚫🤖
✉️ {email} | Discord: {discord}
🔗 Portfolio & Price Calculator: {portfolio_url}
```

### 🇷🇺 Русский (Telegram, Boosty, VK, Kwork):
```text
🎨 {tagline_ru}
✨ Заказы: {status} (свободно {slots} слота) | Без 18+
✉️ {email} | 🔗 Портфолио и калькулятор: {portfolio_url}
```

---

## 2. Полное описание для портфолио (ArtStation, Cara Summary, Reddit Profile, VGen)

### 🇬🇧 English Version:
```text
Hi! I'm {nick}, a 2D digital illustrator specializing in semi-realistic & stylized character art, DnD/fantasy heroes, original characters (OCs), anthro/furry characters, and expressive narrative scenes.

🌟 Why work with me:
• 100% Human-Made Art (Sketch -> Flat Color -> Full Render WIP updates at every stage)
• Flexible formats: Sketch ($5–$30), Flat Color ($10–$60), and Full Render ($25–$75)
• Fast & clear communication (Turnaround time: {turnaround})
• High-resolution 300 DPI PNG ready for avatars, character sheets, prints & gifts

💳 Payment Methods: {pay_str}
📫 Contact: {email} | Discord: {discord} | Reddit DM
🔗 Interactive Price Calculator & Gallery: {portfolio_url}
```

---

## 3. Закреплённый пост с прайсом (Pinned Commission Post / `[For Hire]` на Reddit)

### Заголовок для постов `[For Hire]` на Reddit (`r/HungryArtists`, `r/commissions`, `r/artcommissions`):
```text
[FOR HIRE] {nick} — 2D Character & Fantasy Artist! DnD, OCs, Anthro & Portraits (Sketch from ${min_price} | Full Render $25–$75 | {turnaround})
```

### Текст поста / комментария под постом:
```markdown
Hi everyone! I'm **{nick}** and my commissions are currently **{status}** ({slots} slots available)!

🔗 **Portfolio & Interactive Price Calculator:** {portfolio_url}

### 💰 Price Matrix (Sketch / Flat Color / Full Render):
{tiers_en_lines}

### ➕ Add-ons & Extras:
{addons_en_lines}

### ✅ Will Draw:
{will_en}

### ❌ Won't Draw:
{wont_en}

### 🛠 Process & Payment:
1. Send your character references & idea via DM, email (`{email}`), Discord (`{discord}`), or my website calculator.
2. We confirm the price and I create a rough sketch (up to 3 free revisions at the sketch stage).
3. Payment via **{pay_str}** (50% upfront / 50% after sketch approval, or 100% upfront for sketches).
4. You receive regular WIP updates (sketch -> lineart/flat color -> final shading) and the high-res 300 DPI PNG within **{turnaround}**!
```

---

## 4. Прайс-лист и описание кворков на русском (для Boosty / Kwork / ВК)

```markdown
Привет! Меня зовут {nick}, я 2D-художник и открыта для заказов (Commissions {status}) ✨
Рисую оригинальных персонажей (OC), фэнтези и DnD-героев, портреты, пары/сюжетные сцены, а также антро/фурри и референс-листы (строго SFW, без 18+).

### 💰 Прайс-лист:
{tiers_ru_lines}

### Что входит в каждый заказ:
- Поэтапное согласование: скетч (бесплатные правки позы и деталей) -> базовый цвет -> финальный рендер.
- Срок выполнения: **{turnaround}**.
- Готовый файл в высоком разрешении (PNG 300 DPI).

📩 Связь: `{email}` | 🔗 **Портфолио и калькулятор стоимости:** {portfolio_url}
```

---

## 5. Официальные Terms of Service (Условия работы — защищают художника)

```markdown
### 📜 TERMS OF SERVICE (ToS) — {display}

1. **General & Anti-AI / SFW Policy**
   - All artwork is 100% hand-drawn by me. I provide work-in-progress (WIP) screenshots (sketch, flat colors, render) for every commission.
   - I do NOT draw 18+ / NSFW explicit content.
   - My artwork may NOT be used for NFTs, blockchain, or training AI/machine learning models.

2. **Payment & Refunds**
   - Accepted methods: {pay_str}.
   - Payment plan: 50% upfront before starting the sketch + 50% after sketch approval (or 100% upfront for orders under $30).
   - Once the final artwork is completed, refunds are not available. If I am unable to complete your commission for any reason, a 100% full refund will be issued immediately.

3. **Revisions & Process**
   - **Sketch stage:** Up to 3 major revisions (pose, outfit, expression) are included for free.
   - **Color/Render stage:** Minor color/lighting adjustments are free. Major redraws of already approved lineart may incur a small fee ($10–$20).
   - **Turnaround time:** Typically {turnaround} depending on complexity.

4. **Usage Rights**
   - Base prices are for **Personal Use** (social media avatars, tabletop character sheets, personal prints, gifts).
   - **Commercial Use** (books, Steam capsules, monetized streams, merchandise) requires a Commercial License add-on.
```
"""
    return md


def sync_site_profile_js(profile: Dict[str, Any]) -> None:
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    js_content = (
        "// Auto-generated from config/artist_profile.json by tools/profile_generator.py\n"
        f"window.ARTIST_PROFILE = {json.dumps(profile, indent=2, ensure_ascii=False)};\n"
    )
    SITE_DATA_JS_PATH.write_text(js_content, encoding="utf-8")


def main() -> None:
    profile = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    md = generate_profile_kit(profile)
    PROFILE_KIT_PATH.write_text(md, encoding="utf-8")
    sync_site_profile_js(profile)

    print(f"✅ Готовый набор текстов для всех платформ создан: {PROFILE_KIT_PATH}")
    print(f"✅ Данные синхронизированы с сайтом-портфолио: {SITE_DATA_JS_PATH}")


if __name__ == "__main__":
    main()
