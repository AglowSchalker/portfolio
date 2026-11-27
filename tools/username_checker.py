#!/usr/bin/env python3
"""
Artist Username Availability Checker & Platform Registration Checklist Generator
Checks primary nickname AND unified backup handles across major art/commission platforms
and generates a step-by-step registration checklist with direct links.
"""

import argparse
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "artist_profile.json"
DATA_DIR = BASE_DIR / "data"
CHECKLIST_PATH = DATA_DIR / "platform_checklist.md"

USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36"


def check_url_status(url: str, not_found_strings: List[str] = None, timeout: int = 7) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read(20000).decode("utf-8", errors="replace").lower()
            if not_found_strings and any(s.lower() in body for s in not_found_strings):
                return "✅ Свободен"
            return "❌ Занят"
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return "✅ Свободен"
        return f"⚠️ Проверить ({e.code})"
    except Exception:
        return "⚠️ Проверить"


def check_bluesky_handle(username: str) -> str:
    handle = f"{username.lower()}.bsky.social"
    url = f"https://api.bsky.app/xrpc/com.atproto.identity.resolveHandle?handle={urllib.parse.quote(handle)}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            if resp.status == 200:
                return "❌ Занят"
    except urllib.error.HTTPError as e:
        if e.code in (400, 404):
            return "✅ Свободен"
    except Exception:
        pass
    return "⚠️ Проверить"


def check_reddit_username(username: str) -> str:
    for kind in ("posts", "comments"):
        url = f"https://arctic-shift.photon-reddit.com/api/{kind}/search?author={urllib.parse.quote(username)}&limit=1"
        req = urllib.request.Request(url, headers={"User-Agent": "ArtistLeadHelper/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                items = data.get("data", [])
                if items and items[0].get("author", "").lower() == username.lower():
                    return "❌ Занят"
        except Exception:
            return "⚠️ Проверить"
    return "✅ Вероятно свободен"


def check_all_platforms(username: str) -> List[Dict[str, str]]:
    clean = re.sub(r"[^a-zA-Z0-9_\-]", "", username)
    clean_no_dash = clean.replace("-", "_")

    return [
        {
            "name": "Bluesky",
            "category": "Соцсеть + Заказы (Must-Have)",
            "profile_url": f"https://bsky.app/profile/{clean.lower()}.bsky.social",
            "signup_url": "https://bsky.app/",
            "status": check_bluesky_handle(clean),
        },
        {
            "name": "Reddit",
            "category": "Биржа заказов #1 (Must-Have)",
            "profile_url": f"https://www.reddit.com/user/{clean_no_dash}",
            "signup_url": "https://www.reddit.com/register/",
            "status": check_reddit_username(clean_no_dash),
        },
        {
            "name": "ArtStation",
            "category": "Портфолио (Must-Have)",
            "profile_url": f"https://www.artstation.com/{clean.lower()}",
            "signup_url": "https://www.artstation.com/users/sign_up",
            "status": check_url_status(f"https://www.artstation.com/{clean.lower()}"),
        },
        {
            "name": "Cara.app",
            "category": "Анти-ИИ Портфолио + Соцсеть",
            "profile_url": f"https://cara.app/{clean.lower()}",
            "signup_url": "https://cara.app/signup",
            "status": check_url_status(f"https://cara.app/{clean.lower()}", ["page not found", "404"]),
        },
        {
            "name": "GitHub (бесплатный сайт)",
            "category": "Хостинг сайта-портфолио ($0)",
            "profile_url": f"https://github.com/{clean.lower()}",
            "signup_url": "https://github.com/signup",
            "status": check_url_status(f"https://github.com/{clean.lower()}"),
        },
        {
            "name": "DeviantArt",
            "category": "Арт-галерея и Adoptables/YCH",
            "profile_url": f"https://www.deviantart.com/{clean.lower()}",
            "signup_url": "https://www.deviantart.com/join",
            "status": check_url_status(f"https://www.deviantart.com/{clean.lower()}"),
        },
        {
            "name": "VGen",
            "category": "Витрина комишек #1",
            "profile_url": f"https://vgen.co/{clean.lower()}",
            "signup_url": "https://vgen.co/",
            "status": check_url_status(f"https://vgen.co/{clean.lower()}", ["not found", "404"]),
        },
        {
            "name": "Boosty",
            "category": "Приём оплаты (Мир + КЗ + РФ)",
            "profile_url": f"https://boosty.to/{clean.lower()}",
            "signup_url": "https://boosty.to/",
            "status": check_url_status(f"https://boosty.to/{clean.lower()}", ["404", "не найден"]),
        },
        {
            "name": "Hipolink",
            "category": "Визитка + Оплата зарубеж/РФ",
            "profile_url": f"https://hipolink.net/{clean.lower()}",
            "signup_url": "https://hipolink.net/",
            "status": check_url_status(f"https://hipolink.net/{clean.lower()}"),
        },
        {
            "name": "Ko-fi",
            "category": "Комишки + Донаты (PayPal/Stripe)",
            "profile_url": f"https://ko-fi.com/{clean.lower()}",
            "signup_url": "https://ko-fi.com/account/register",
            "status": check_url_status(f"https://ko-fi.com/{clean.lower()}"),
        },
        {
            "name": "Artistree",
            "category": "Витрина комишек (без инвайта)",
            "profile_url": f"https://artistree.io/{clean.lower()}",
            "signup_url": "https://artistree.io/",
            "status": check_url_status(f"https://artistree.io/{clean.lower()}"),
        },
        {
            "name": "Itch.io",
            "category": "Ассеты / Иллюстрации для инди-игр",
            "profile_url": f"https://{clean.lower()}.itch.io/",
            "signup_url": "https://itch.io/register",
            "status": check_url_status(f"https://{clean.lower()}.itch.io/"),
        },
    ]


def generate_checklist_md(
    display_name: str,
    primary: str,
    backup: str,
    email: str,
    primary_results: List[Dict[str, str]],
    backup_results: List[Dict[str, str]],
) -> str:
    same_handle = primary.lower() == backup.lower()
    if same_handle:
        lines = [
            f"# 🌐 Чек-лист регистрации никнейма `{display_name}` (`@{primary.lower()}`)",
            f"**Рабочая почта для всех регистраций:** `{email}`\n",
            "## 📊 Статус по площадкам",
            "| Платформа | Роль | Статус | Целевой URL | Регистрация |",
            "| :--- | :--- | :---: | :--- | :--- |",
        ]
        for r1 in primary_results:
            note = " (уже есть её аккаунт ✅)" if r1["name"] == "DeviantArt" and "Занят" in r1["status"] else ""
            lines.append(
                f"| **{r1['name']}** | {r1['category']} | {r1['status']}{note} | `{r1['profile_url']}` | [Регистрация]({r1['signup_url']}) |"
            )
    else:
        lines = [
            f"# 🌐 Проверка никнейма `{primary}` (и единого запасного `{backup}`) + чек-лист регистрации",
            f"**Рабочая почта для всех регистраций:** `{email}`\n",
            f"## 📊 Сравнение доступности: `{primary}` vs `{backup}`",
            f"| Платформа | Роль | `{primary}` | `{backup}` | Ссылка на регистрацию |",
            "| :--- | :--- | :---: | :---: | :--- |",
        ]
        for r1, r2 in zip(primary_results, backup_results):
            lines.append(
                f"| **{r1['name']}** | {r1['category']} | {r1['status']} | {r2['status']} | [Регистрация]({r1['signup_url']}) |"
            )

    lines.extend(
        [
            "",
            "## 💡 Единый брендинг",
            f"- Отображаемое имя (Display Name) и хэндл везде ставим **`{display_name}`**.",
            "- Это идеально склеивает все ссылки (`aglowschalker.bsky.social`, `cara.app/aglowschalker`, `vgen.co/aglowschalker`, `deviantart.com/aglowschalker`, `aglowschalker.github.io`).",
            "",
            "## 🚀 Пошаговый алгоритм регистрации (всё готово для копипаста)",
            f"1. **Почта:** Заходите под `{email}`.",
            "2. **Картинки для профилей уже подготовлены в папке `assets/export/`:**",
            "   - Аватарка: `assets/export/avatar_pfp.png`",
            "   - Шапка (баннер 1500×500): `assets/export/banner_1500x500.jpg`",
            "   - Прайс-лист: `assets/export/commission_sheet.jpg`",
            "   - Коллаж для первого поста на Reddit: `assets/export/reddit_for_hire_collage.jpg`",
            "3. **Тексты Bio, Прайса и Terms of Service:** всё уже сгенерировано на EN и RU в `data/profile_kit.md` — просто копируй и вставляй!",
            "4. **Прогрев Reddit-аккаунта (ВАЖНО!):**",
            "   - В `r/HungryArtists` есть фильтр от спамеров: аккаунту нужно несколько дней возраста и ~15–20 кармы.",
            "   - Выложи 2–3 готовых поста из `data/social_posts_queue.md` в `r/DnD`, `r/Illustration`, `r/characterdrawing`, `r/furry` и оставь пару комментариев другим художникам.",
            "   - Пока набирается карма, откликайся на заказы напрямую в личку (DM / Chat) или Discord заказчика!",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Check artist nickname availability across platforms")
    parser.add_argument("username", nargs="?", help="Primary desired nickname")
    args = parser.parse_args()

    profile = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    artist = profile.get("artist", {})
    display_name = artist.get("nickname", "AglowSchalker")
    primary = args.username or artist.get("handle_primary") or display_name
    email = artist.get("contact_email", "schalker.work@gmail.com")
    base = re.sub(r"(draws|art|arts|_art|_draws)$", "", primary, flags=re.IGNORECASE).strip("_-") or primary
    backup = artist.get("handle_recommended") or f"{base}art"

    print(f"🔎 Проверяю ник '{primary}'...")
    primary_results = check_all_platforms(primary)
    backup_results = primary_results if primary.lower() == backup.lower() else check_all_platforms(backup)

    for r1, r2 in zip(primary_results, backup_results):
        if primary.lower() == backup.lower():
            print(f"  • {r1['name']:28s} -> {r1['status']} ({r1['profile_url']})")
        else:
            print(f"  • {r1['name']:28s} | {primary}: {r1['status']:18s} | {backup}: {r2['status']}")

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    md = generate_checklist_md(display_name, primary, backup, email, primary_results, backup_results)
    CHECKLIST_PATH.write_text(md, encoding="utf-8")
    print(f"\n✅ Готовый чек-лист со всеми ссылками сохранен в: {CHECKLIST_PATH}")


if __name__ == "__main__":
    main()
