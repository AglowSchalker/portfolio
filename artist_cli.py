#!/usr/bin/env python3
"""
Единый пульт управления продвижением художника (Artist Automation CLI)
Запуск: python3 artist_cli.py [команда]
"""

import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent


def run_step(title: str, cmd: list[str]) -> None:
    print(f"\n{'=' * 70}\n🚀 {title}\n{'=' * 70}")
    subprocess.run(cmd, cwd=BASE_DIR, check=False)


def main() -> None:
    if len(sys.argv) < 2:
        print(
            """
🎨 ПУЛЬТ УПРАВЛЕНИЯ ПРОДВИЖЕНИЕМ ХУДОЖНИКА (100% Free Stack)
Использование:
  python3 artist_cli.py setup        — Прогнать ВСЁ разом (проверка ника, обработка артов, генерация профилей, обновление сайта)
  python3 artist_cli.py check <nick> — Проверить свободен ли никнейм на всех арт-платформах
  python3 artist_cli.py art          — Обработать арты из папки assets/raw_art/ (вотермарка + ресайз + обновление сайта)
  python3 artist_cli.py profile      — Сгенерировать готовые тексты Bio (EN/RU), прайс и ToS для всех площадок
  python3 artist_cli.py analyze      — Живой анализ рынка и бюджетов на Reddit прямо сейчас
  python3 artist_cli.py hunt         — Найти свежие заказы прямо сейчас и сгенерировать готовые отклики
  python3 artist_cli.py watch        — Запустить 24/7 мониторинг заказов с отправкой в Telegram
  python3 artist_cli.py serve        — Запустить локальный предпросмотр сайта-портфолио (http://localhost:8080)
"""
        )
        return

    cmd = sys.argv[1].lower()
    if cmd == "setup":
        run_step("1/4. Обработка артов и обновление галереи сайта", [sys.executable, "tools/art_processor.py"])
        run_step("2/4. Генерация текстов профилей (EN/RU), ToS и синхронизация сайта", [sys.executable, "tools/profile_generator.py"])
        run_step("3/4. Проверка доступности никнейма по платформам", [sys.executable, "tools/username_checker.py"])
        run_step("4/4. Поиск свежих реальных заказов (Reddit + Bluesky)", [sys.executable, "watcher/lead_watcher.py", "--once"])
        print("\n🎉 ВСЁ ГОТОВО! Проверь папку data/ и запусти сайт командой: python3 artist_cli.py serve")
    elif cmd == "check":
        extra = [sys.argv[2]] if len(sys.argv) > 2 else []
        run_step("Проверка никнейма по платформам", [sys.executable, "tools/username_checker.py", *extra])
    elif cmd == "art":
        run_step("Обработка артов и вотермаркинг", [sys.executable, "tools/art_processor.py"])
    elif cmd == "profile":
        run_step("Генерация Bio, прайса и правил (ToS)", [sys.executable, "tools/profile_generator.py"])
    elif cmd == "analyze":
        run_step("Анализ рыночного спроса и бюджетов на Reddit", [sys.executable, "watcher/lead_watcher.py", "--analyze"])
    elif cmd == "hunt":
        run_step("Разовый поиск свежих заказов", [sys.executable, "watcher/lead_watcher.py", "--once"])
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
