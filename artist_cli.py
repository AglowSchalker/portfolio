#!/usr/bin/env python3
"""
Единый пульт управления продвижением художника (AglowSchalker Automation CLI)
Запуск: python3 artist_cli.py [команда]
"""

import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def load_env(env_path: Path) -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def run_step(title: str, cmd: list[str]) -> None:
    print(f"\n{'=' * 70}\n🚀 {title}\n{'=' * 70}")
    subprocess.run(cmd, cwd=BASE_DIR, check=False)


def run_doctor() -> None:
    """Silent full-stack verification without spamming Telegram."""
    load_env(BASE_DIR / ".env")
    print("🩺 Полная диагностика системы AglowSchalker (тихий режим, без спама в ТГ)...\n")
    ok = True

    # 1. Config & site assets
    cfg_path = BASE_DIR / "config" / "artist_profile.json"
    profile = json.loads(cfg_path.read_text(encoding="utf-8"))
    gallery = profile.get("gallery", [])
    missing_files = [g["file"] for g in gallery if not (BASE_DIR / "site" / g["file"]).exists()]
    for req_asset in ("assets/avatar.png", "assets/banner.jpg", "assets/commission_sheet.jpg", "profile_data.js"):
        if not (BASE_DIR / "site" / req_asset).exists():
            missing_files.append(req_asset)
    if missing_files:
        print(f"  ❌ Файлы сайта отсутствуют: {missing_files}")
        ok = False
    else:
        print(f"  ✅ Конфиг и локальные ассеты сайта: OK ({len(gallery)} артов + avatar + banner + sheet)")

    # 2. Live GitHub Pages site
    live_url = profile.get("links", {}).get("portfolio_main", "").rstrip("/") + "/"
    try:
        req = urllib.request.Request(live_url, headers={"User-Agent": "AglowDoctor/1.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            print(f"  ✅ Живой сайт ({live_url}): HTTP {r.status}")
    except Exception as e:
        print(f"  ❌ Живой сайт ({live_url}): ERR {e}")
        ok = False

    # 3. Gemini API
    gem_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if gem_key:
        gem_ok = False
        for model in ("gemini-flash-lite-latest", "gemini-3.5-flash-lite", "gemini-3.8-flash"):
            try:
                u = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gem_key}"
                req = urllib.request.Request(
                    u,
                    data=json.dumps({"contents": [{"parts": [{"text": "OK"}]}]}).encode(),
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req, timeout=6) as r:
                    if r.status == 200:
                        print(f"  ✅ Gemini AI ({model}): OK")
                        gem_ok = True
                        break
            except Exception:
                continue
        if not gem_ok:
            print("  ⚠️ Gemini AI временно перегружен (сработает встроенный генератор откликов)")
    else:
        print("  ⚠️ GEMINI_API_KEY не задан")

    # 4. Telegram Bot + Group (silent getChat check)
    tg_tok = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    tg_cid = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if tg_tok and tg_cid:
        try:
            with urllib.request.urlopen(f"https://api.telegram.org/bot{tg_tok}/getChat?chat_id={tg_cid}", timeout=8) as r:
                info = json.loads(r.read().decode()).get("result", {})
                print(f"  ✅ Telegram бот и чат подключены: '{info.get('title', info.get('username', tg_cid))}' ({tg_cid})")
        except Exception as e:
            print(f"  ❌ Ошибка проверки Telegram-чата: {e}")
            ok = False
    else:
        print("  ⚠️ Telegram токен или Chat ID не заданы в .env")

    # 5. Dry-run Lead Watcher (no Telegram send, no DB write)
    print("\n🔍 Тестовый прогон парсера заказов (dry-run, без отправки в Telegram)...")
    res = subprocess.run(
        [sys.executable, "watcher/lead_watcher.py", "--once", "--dry-run", "--limit", "5"],
        cwd=BASE_DIR,
        capture_output=True,
        text=True,
        check=False,
    )
    print(res.stdout.strip())
    if res.returncode != 0:
        print(res.stderr.strip())
        ok = False

    print("\n" + ("🎉 ДИАГНОСТИКА ПРОЙДЕНА: все узлы исправны!" if ok else "⚠️ Есть замечания — см. выше."))


def main() -> None:
    if len(sys.argv) < 2:
        print(
            """
🎨 ПУЛЬТ УПРАВЛЕНИЯ ПРОДВИЖЕНИЕМ ХУДОЖНИКА (AglowSchalker • 100% Free Stack)
Использование:
  python3 artist_cli.py doctor       — Полная тихая проверка всех модулей (сайт, ИИ, ТГ, вотчер) БЕЗ отправки в ТГ
  python3 artist_cli.py setup        — Прогнать ВСЁ разом (арты, тексты, чекер ника, скан заказов)
  python3 artist_cli.py check <nick> — Проверить свободен ли никнейм на всех арт-платформах
  python3 artist_cli.py art          — Обработать арты из assets/raw_art/ (вотермарка + ресайз + сайт)
  python3 artist_cli.py profile      — Сгенерировать готовые тексты Bio (EN/RU), прайс и ToS
  python3 artist_cli.py analyze      — Живой анализ рынка и бюджетов на Reddit прямо сейчас
  python3 artist_cli.py hunt         — Тихий поиск свежих заказов (добавьте --send для отправки в ТГ)
  python3 artist_cli.py post         — Предпросмотр авто-поста в Bluesky/ТГ (добавьте --publish для отправки)
  python3 artist_cli.py watch        — Запустить 24/7 мониторинг заказов с отправкой в Telegram
  python3 artist_cli.py serve        — Запустить локальный предпросмотр сайта (http://localhost:8080)
"""
        )
        return

    cmd = sys.argv[1].lower()
    extra = sys.argv[2:]
    if cmd == "doctor":
        run_doctor()
    elif cmd == "setup":
        run_step("1/4. Обработка артов и обновление галереи сайта", [sys.executable, "tools/art_processor.py"])
        run_step("2/4. Генерация текстов профилей (EN/RU), ToS и синхронизация сайта", [sys.executable, "tools/profile_generator.py"])
        run_step("3/4. Проверка доступности никнейма по платформам", [sys.executable, "tools/username_checker.py"])
        run_step("4/4. Тихий скан свежих заказов (Reddit + Bluesky + Habr)", [sys.executable, "watcher/lead_watcher.py", "--once", "--dry-run"])
        print("\n🎉 ВСЁ ГОТОВО! Запусти `python3 artist_cli.py serve` или `python3 artist_cli.py doctor`.")
    elif cmd == "check":
        run_step("Проверка никнейма по платформам", [sys.executable, "tools/username_checker.py", *extra])
    elif cmd == "art":
        run_step("Обработка артов и вотермаркинг", [sys.executable, "tools/art_processor.py", *extra])
    elif cmd == "profile":
        run_step("Генерация Bio, прайса и правил (ToS)", [sys.executable, "tools/profile_generator.py"])
    elif cmd == "analyze":
        run_step("Анализ рыночного спроса и бюджетов на Reddit", [sys.executable, "watcher/lead_watcher.py", "--analyze"])
    elif cmd == "hunt":
        args = [sys.executable, "watcher/lead_watcher.py", "--once"]
        if "--send" not in extra:
            args.append("--dry-run")
        run_step("Поиск свежих заказов", args)
    elif cmd == "post":
        run_step("Авто-постинг портфолио", [sys.executable, "tools/social_autoposter.py", *extra])
    elif cmd == "watch":
        run_step("Запуск 24/7 мониторинга заказов", [sys.executable, "watcher/lead_watcher.py"])
    elif cmd == "serve":
        print("🌐 Сайт-портфолио с калькулятором доступен по адресу: http://localhost:8080")
        print("Нажми Ctrl+C для остановки сервера.")
        subprocess.run([sys.executable, "-m", "http.server", "8080", "--directory", "site"], cwd=BASE_DIR)
    else:
        print(f"Неизвестная команда: {cmd}. Запусти `python3 artist_cli.py` без аргументов для справки.")


if __name__ == "__main__":
    main()
