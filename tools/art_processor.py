#!/usr/bin/env python3
"""
Art Processor, Portfolio Curator & Watermarker ("Арт-комбайн")
- Imports curated SFW artworks from a source folder (e.g. /home/xonar/artist-arts)
- Generates side-by-side Sketch -> Final Render (WIP) proof sheets
- Processes avatar (pfp.png), official price sheet (прайс.png), social banner (1500x500),
  and a 2x2 Reddit [For Hire] showcase collage
- Applies protective watermarks & optimizes resolutions for web/social platforms
- Updates config/artist_profile.json, site/profile_data.js, and data/social_posts_queue.md
"""

import argparse
import json
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config" / "artist_profile.json"
RAW_DIR = BASE_DIR / "assets" / "raw_art"
EXPORT_DIR = BASE_DIR / "assets" / "export"
SITE_ASSETS_DIR = BASE_DIR / "site" / "assets"
PROCESSED_DIR = SITE_ASSETS_DIR / "gallery"
SOCIAL_QUEUE_PATH = BASE_DIR / "data" / "social_posts_queue.md"
SITE_DATA_JS_PATH = BASE_DIR / "site" / "profile_data.js"

SUPPORTED_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# Curated SFW commercial portfolio mapping: source filename -> (target filename, human-friendly title)
CURATED_ARTWORKS: List[Tuple[str, str, str]] = [
    # Headshots / Busts
    ("аустзли.png", "01_headshot_drow_archmage.png", "Drow Archmage Portrait"),
    ("Alfa.png", "02_headshot_crimson_azure_elf.png", "Crimson & Azure Elf Portrait"),
    ("no...yournot....png", "03_headshot_lavender_elf.png", "Expressive Lavender Elf"),
    ("богиня.png", "04_headshot_radiant_saint.png", "Radiant Saint Portrait"),
    ("эщкеря.png", "05_headshot_masked_assassin.png", "Masked Shadow Assassin"),
    ("ауцацуа1.png", "06_headshot_character_evolution.png", "Character Evolution Lineup"),
    ("yourdads.png", "07_headshot_intense_gaze_duo.png", "Intense Gaze Duo"),
    # Half-body
    ("dad.png", "08_halfbody_elven_ranger.png", "Elven Ranger Half-Body"),
    ("hug.png", "09_halfbody_elven_embrace.png", "Elven Father & Child Embrace"),
    ("thehistory.png", "10_halfbody_couple_moment.png", "Romantic Couple Portrait"),
    ("othergirls.png", "11_halfbody_mother_and_child.png", "Mother & Child Warmth"),
    ("DGYHUOK;.png", "12_fullbody_nauseaxe_404.png", "NauseAxe_404 (Monster x Mediator)"),
    # Full-body & Scenes
    ("weddingday.png", "13_halfbody_elven_wedding.png", "Elven Wedding Illustration"),
    ("girls.png", "14_fullbody_bioluminescent_forest.png", "Bioluminescent Forest Duo"),
    ("cardrive.png", "15_fullbody_surreal_roadside.png", "Surreal Roadside Scene"),
    ("длябиговогосани.png", "16_fullbody_scifi_anthro_bunny.png", "Sci-Fi Anthro Character"),
    ("безтекста.png", "17_halfbody_dapper_anthro.png", "Dapper Anthro Gentleman"),
    # Reference Sheets & Character Designs
    ("реф.png", "18_refsheet_lyria_elven_bard.png", "Lyria Character Sheet"),
    ("вампиры.png", "19_refsheet_vampire_duo.png", "Vampire Duo Concept Sheet"),
    ("дракон реф.png", "20_refsheet_nyx_dragon.png", "Black Dragon Reference Sheet"),
    ("редизайн арканта.png", "21_refsheet_arkant_redesign.png", "Arkant Character Redesign"),
    ("адопты.png", "22_refsheet_stylized_adoptables.png", "Stylized Character Lineup"),
]


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = FONT_BOLD if bold else FONT_REG
    if Path(path).exists():
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def flatten_to_rgb(img: Image.Image, bg_color: Tuple[int, int, int] = (18, 20, 30)) -> Image.Image:
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (*bg_color, 255))
        bg.paste(rgba, (0, 0), rgba)
        return bg.convert("RGB")
    return img.convert("RGB")


def build_wip_comparison(sketch_path: Path, final_path: Path, out_path: Path, label_left: str, label_right: str) -> None:
    """Creates a clean side-by-side Sketch -> Final Render proof image."""
    with Image.open(sketch_path) as s_img, Image.open(final_path) as f_img:
        s_rgb = flatten_to_rgb(s_img, (24, 24, 34))
        f_rgb = flatten_to_rgb(f_img, (24, 24, 34))

        target_h = 900
        s_w = int(s_rgb.width * (target_h / s_rgb.height))
        f_w = int(f_rgb.width * (target_h / f_rgb.height))
        s_res = s_rgb.resize((s_w, target_h), Image.Resampling.LANCZOS)
        f_res = f_rgb.resize((f_w, target_h), Image.Resampling.LANCZOS)

        gap = 28
        pad = 32
        header_h = 64
        canvas = Image.new("RGB", (s_w + f_w + gap + pad * 2, target_h + header_h + pad * 2), (14, 15, 22))
        draw = ImageDraw.Draw(canvas)

        font_hdr = load_font(28, bold=True)
        canvas.paste(s_res, (pad, pad + header_h))
        canvas.paste(f_res, (pad + s_w + gap, pad + header_h))

        draw.text((pad + s_w // 2, pad + header_h // 2), label_left, fill=(248, 113, 113), font=font_hdr, anchor="mm")
        draw.text((pad + s_w + gap + f_w // 2, pad + header_h // 2), label_right, fill=(192, 132, 252), font=font_hdr, anchor="mm")
        draw.text((pad + s_w + gap // 2, pad + header_h // 2), "➔", fill=(255, 255, 255), font=font_hdr, anchor="mm")

        canvas.save(out_path, "PNG")


def build_price_process_crop(price_sheet_path: Path, out_path: Path) -> None:
    """Extracts the Sketch / Flat Color / Full Render progression showcase from прайс.png."""
    with Image.open(price_sheet_path) as im:
        rgb = flatten_to_rgb(im, (255, 255, 255))
        # Left ~72% of прайс.png includes Full Render, Flat Color, Sketch AND full framing labels without clipping
        crop_w = int(rgb.width * 0.722)
        cropped = rgb.crop((0, 0, crop_w, rgb.height))
        cropped.save(out_path, "PNG")


def make_circular_avatar(pfp_path: Path, size: int) -> Image.Image:
    """Crops white square corners from pfp.png into a clean transparent circle."""
    with Image.open(pfp_path) as pfp:
        rgba = pfp.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
        mask = Image.new("L", (size, size), 0)
        mdraw = ImageDraw.Draw(mask)
        # Slightly inset by 2% so white anti-aliased edge on pfp.png is cleanly trimmed
        inset = max(2, int(size * 0.015))
        mdraw.ellipse([inset, inset, size - inset, size - inset], fill=255)
        out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        out.paste(rgba, (0, 0), mask)
        return out


def build_social_banner(source_dir: Path, pfp_path: Optional[Path], nickname: str) -> None:
    """Generates a 1500x500 social banner for Bluesky/Cara/Reddit/Boosty using her real artwork."""
    w, h = 1500, 500
    canvas = Image.new("RGB", (w, h), (13, 14, 24))

    # Background strip from ауцацуа1.png or weddingday.png
    bg_art = source_dir / "ауцацуа1.png"
    if not bg_art.exists():
        bg_art = source_dir / "weddingday.png"

    if bg_art.exists():
        with Image.open(bg_art) as im:
            rgb = flatten_to_rgb(im)
            scale = max(w / rgb.width, h / rgb.height)
            nw, nh = int(rgb.width * scale), int(rgb.height * scale)
            resized = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
            left = (nw - w) // 2
            top = (nh - h) // 2
            cropped = resized.crop((left, top, left + w, top + h))
            canvas.paste(cropped, (0, 0))

    # Dark left-to-right gradient overlay so text & avatar pop crisply
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    for x in range(w):
        alpha = int(230 * max(0.22, 1.0 - (x / w) * 0.88))
        odraw.line([(x, 0), (x, h)], fill=(12, 13, 22, alpha))

    canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay)
    draw = ImageDraw.Draw(canvas)

    # Paste circular avatar on left if available
    text_x = 90
    if pfp_path and pfp_path.exists():
        pfp_rgba = make_circular_avatar(pfp_path, 240)
        # Subtle purple glow ring behind avatar
        draw.ellipse([66, (h - 248) // 2, 314, (h + 248) // 2], outline=(168, 85, 247, 220), width=4)
        canvas.paste(pfp_rgba, (70, (h - 240) // 2), pfp_rgba)
        text_x = 345

    # Background strip from ауцацуа1.png or weddingday.png
    f_title = load_font(54, bold=True)
    f_sub = load_font(27, bold=False)
    f_badge = load_font(22, bold=True)

    draw.text((text_x, 155), nickname.upper(), fill=(255, 255, 255, 255), font=f_title)
    draw.text((text_x, 232), "2D Digital Artist  •  Fantasy, DnD, OCs & Anthro", fill=(216, 180, 254, 255), font=f_sub)

    # Status pill
    pill_box = [text_x, 290, text_x + 410, 342]
    draw.rounded_rectangle(pill_box, radius=26, fill=(34, 197, 94, 45), outline=(74, 222, 128, 220), width=2)
    draw.text((text_x + 205, 316), "COMMISSIONS OPEN  •  NO AI", fill=(134, 239, 172, 255), font=f_badge, anchor="mm")

    out_rgb = canvas.convert("RGB")
    SITE_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    out_rgb.save(SITE_ASSETS_DIR / "banner.jpg", "JPEG", quality=92)
    out_rgb.save(EXPORT_DIR / "banner_1500x500.jpg", "JPEG", quality=94)


def build_reddit_collage(gallery_paths: List[Path], nickname: str) -> None:
    """Builds a 2x2 showcase collage optimized for Reddit [FOR HIRE] posts."""
    if len(gallery_paths) < 4:
        return
    cell = 750
    gap = 20
    header = 110
    w = cell * 2 + gap * 3
    h = cell * 2 + gap * 3 + header
    canvas = Image.new("RGB", (w, h), (13, 14, 24))
    draw = ImageDraw.Draw(canvas)

    f_hdr = load_font(38, bold=True)
    f_sub = load_font(24, bold=False)
    draw.text((w // 2, 42), f"{nickname} — 2D Character & Fantasy Commissions OPEN", fill=(255, 255, 255), font=f_hdr, anchor="mm")
    draw.text((w // 2, 84), "Sketch ($5–$30)  •  Flat Color ($10–$60)  •  Full Render ($25–$75)  •  100% Hand-Drawn", fill=(192, 132, 252), font=f_sub, anchor="mm")

    coords = [
        (gap, header + gap),
        (gap * 2 + cell, header + gap),
        (gap, header + gap * 2 + cell),
        (gap * 2 + cell, header + gap * 2 + cell),
    ]
    for path, (cx, cy) in zip(gallery_paths[:4], coords):
        with Image.open(path) as im:
            rgb = flatten_to_rgb(im)
            scale = max(cell / rgb.width, cell / rgb.height)
            nw, nh = int(rgb.width * scale), int(rgb.height * scale)
            res = rgb.resize((nw, nh), Image.Resampling.LANCZOS)
            left, top = (nw - cell) // 2, (nh - cell) // 2
            canvas.paste(res.crop((left, top, left + cell, top + cell)), (cx, cy))

    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    canvas.save(EXPORT_DIR / "reddit_for_hire_collage.jpg", "JPEG", quality=92)


def import_from_source(source_dir: Path, nickname: str) -> Dict[str, str]:
    """Curates artworks from source_dir into assets/raw_art/, cleans dummy files, and builds WIPs/assets."""
    if not source_dir.exists():
        raise FileNotFoundError(f"Source directory not found: {source_dir}")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    SITE_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    # Remove old placeholder demos or stale processed gallery files
    for old_demo in RAW_DIR.glob("*"):
        if old_demo.is_file():
            old_demo.unlink()
    if PROCESSED_DIR.exists():
        for old_web in PROCESSED_DIR.glob("*"):
            if old_web.is_file():
                old_web.unlink()

    title_map: Dict[str, str] = {}

    for src_name, dst_name, clean_title in CURATED_ARTWORKS:
        src_path = source_dir / src_name
        if src_path.exists():
            shutil.copy2(src_path, RAW_DIR / dst_name)
            title_map[Path(dst_name).stem] = clean_title

    # Build WIP Proof 1: Red-line Sketch -> Final Drow Render
    sketch_drow = source_dir / "而代乳粉贴膏药回家.png"
    final_drow = source_dir / "аустзли.png"
    if sketch_drow.exists() and final_drow.exists():
        wip1 = RAW_DIR / "23_wip_drow_sketch_to_render.png"
        build_wip_comparison(sketch_drow, final_drow, wip1, "SKETCH / LINEART WIP", "FINAL RENDER")
        title_map[wip1.stem] = "Process: Sketch to Final Render"

    # Build WIP Proof 2 & Official Price Sheet from прайс.png
    price_src = source_dir / "прайс.png"
    if price_src.exists():
        wip2 = RAW_DIR / "24_wip_elf_sketch_flat_render.png"
        build_price_process_crop(price_src, wip2)
        title_map[wip2.stem] = "Process: Render Tiers Comparison"

        with Image.open(price_src) as p_img:
            p_rgb = flatten_to_rgb(p_img, (255, 255, 255))
            p_rgb.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
            p_rgb.save(SITE_ASSETS_DIR / "commission_sheet.jpg", "JPEG", quality=92)
            p_rgb.save(EXPORT_DIR / "commission_sheet.jpg", "JPEG", quality=94)

    # Process Avatar (pfp.png) with clean circular transparency
    pfp_src = source_dir / "pfp.png"
    if pfp_src.exists():
        make_circular_avatar(pfp_src, 600).save(SITE_ASSETS_DIR / "avatar.png", "PNG", optimize=True)
        make_circular_avatar(pfp_src, 1000).save(EXPORT_DIR / "avatar_pfp.png", "PNG", optimize=True)

    # Build Banner & Reddit Collage
    build_social_banner(source_dir, pfp_src if pfp_src.exists() else None, nickname)
    collage_sources = [
        RAW_DIR / "01_headshot_drow_archmage.png",
        RAW_DIR / "13_halfbody_elven_wedding.png",
        RAW_DIR / "17_halfbody_dapper_anthro.png",
        RAW_DIR / "18_refsheet_lyria_elven_bard.png",
    ]
    build_reddit_collage([p for p in collage_sources if p.exists()], nickname)

    return title_map


def apply_watermark(img: Image.Image, watermark_text: str) -> Image.Image:
    """Applies a subtle diagonal repeating protection layer + clean bottom-right signature badge."""
    base = flatten_to_rgb(img).convert("RGBA")
    w, h = base.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    font_badge = load_font(max(14, int(min(w, h) * 0.017)), bold=True)
    font_diag = load_font(max(16, int(min(w, h) * 0.022)), bold=True)

    # 1. Corner badge
    bbox = draw.textbbox((0, 0), watermark_text, font=font_badge)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 22, 12
    bx0 = w - tw - pad_x * 2 - 18
    by0 = h - th - pad_y * 2 - 18
    draw.rounded_rectangle(
        [bx0, by0, w - 18, h - 18],
        radius=10,
        fill=(12, 12, 18, 175),
        outline=(255, 255, 255, 85),
        width=1,
    )
    draw.text(
        (bx0 + (w - 18 - bx0) // 2, by0 + (h - 18 - by0) // 2),
        watermark_text,
        fill=(255, 255, 255, 230),
        font=font_badge,
        anchor="mm",
    )

    # 2. Subtle repeating anti-theft / anti-scraper watermark
    step_x = max(280, w // 3)
    step_y = max(240, h // 3)
    for y in range(step_y // 2, h, step_y):
        for x in range(step_x // 2, w, step_x):
            draw.text((x, y), watermark_text, fill=(255, 255, 255, 24), font=font_diag, anchor="mm")

    combined = Image.alpha_composite(base, overlay)
    return combined.convert("RGB")


def infer_category_from_filename(name: str) -> str:
    low = name.lower()
    if "wip" in low or "process" in low or "sketch" in low:
        return "wip"
    if "head" in low or "bust" in low or "portrait" in low:
        return "headshot"
    if "half" in low or "waist" in low:
        return "halfbody"
    if "ref" in low or "sheet" in low or "adopt" in low or "redesign" in low:
        return "refsheet"
    return "fullbody"


def process_all_images(profile: Dict[str, Any], max_dim: int = 1600, title_map: Optional[Dict[str, str]] = None) -> List[Dict[str, str]]:
    artist = profile.get("artist", {})
    nickname = artist.get("nickname", "Schalker")
    wm_text = f"© {nickname} • No AI / Do Not Repost"
    title_map = title_map or {}

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    raw_files = sorted([p for p in RAW_DIR.iterdir() if p.suffix.lower() in SUPPORTED_EXTS])
    gallery_items: List[Dict[str, str]] = []

    for img_path in raw_files:
        try:
            with Image.open(img_path) as img:
                orig_w, orig_h = img.size
                scale = min(1.0, max_dim / max(orig_w, orig_h))
                new_size = (int(orig_w * scale), int(orig_h * scale))
                resized = img.resize(new_size, Image.Resampling.LANCZOS)

                watermarked = apply_watermark(resized, wm_text)
                out_name = f"{img_path.stem}_web.jpg"
                out_path = PROCESSED_DIR / out_name
                watermarked.save(out_path, "JPEG", quality=90, optimize=True)

                cat = infer_category_from_filename(img_path.stem)
                clean_title = title_map.get(img_path.stem) or (
                    img_path.stem.lstrip("0123456789_- ")
                    .replace("_", " ")
                    .replace("-", " ")
                    .title()
                ) or "Character Illustration"

                gallery_items.append(
                    {
                        "file": f"assets/gallery/{out_name}",
                        "title": clean_title,
                        "category": cat,
                        "dimensions": f"{new_size[0]}x{new_size[1]}",
                    }
                )
                print(f"  ✔ Обработан арт: {img_path.name} -> {out_path.relative_to(BASE_DIR)} ({cat})")
        except Exception as e:
            print(f"  [!] Ошибка обработки {img_path.name}: {e}")

    return gallery_items


def generate_social_posts_queue(profile: Dict[str, Any], gallery_items: List[Dict[str, str]]) -> None:
    artist = profile.get("artist", {})
    links = profile.get("links", {})
    nickname = artist.get("nickname", "Schalker")
    portfolio = links.get("portfolio_main", "https://schalkerart.github.io/portfolio")
    slots = artist.get("slots_available", 4)

    lines = [
        f"# 📣 Готовая очередь постов для соцсетей ({nickname})",
        "*Для каждого арта ниже сгенерированы готовые заголовки, описания и теги под Reddit, Bluesky и Cara.*\n",
        "## 📦 Готовые промо-файлы для загрузки в 1 клик (`assets/export/`):",
        "- `assets/export/avatar_pfp.png` — аватарка 1000×1000 (прозрачный фон сохранен)",
        "- `assets/export/banner_1500x500.jpg` — шапка профиля 1500×500 для Bluesky / Cara / Reddit / Boosty",
        "- `assets/export/commission_sheet.jpg` — прайс-лист в высоком качестве",
        "- `assets/export/reddit_for_hire_collage.jpg` — готовый коллаж из 4 лучших артов специально для постов `[For Hire]` на Reddit!\n",
        "---\n",
    ]

    for idx, item in enumerate(gallery_items, 1):
        title = item["title"]
        cat = item["category"]
        extra_sub = ", `r/furry`, `r/anthro`" if "anthro" in title.lower() or "dragon" in title.lower() else ""
        lines.extend(
            [
                f"## {idx}. Арт: `{title}` (`site/{item['file']}`)",
                "",
                "### 📌 Куда выложить на Reddit:",
                f"- Профильные арт-сабреддиты (для кармы и органики): `r/Illustration`, `r/characterdrawing`, `r/DnD`, `r/DigitalArt`, `r/FantasyArtists`{extra_sub}",
                "- Биржи заказов (с тегом `[For Hire]`): `r/HungryArtists`, `r/artcommissions`, `r/commissions`",
                "",
                "**Заголовок для арт-сабреддитов (нативный, для просмотров и кармы):**",
                f"```text\n[OC] {title} — 2D digital illustration by {nickname}\n```",
                "",
                "**Заголовок для бирж (`r/HungryArtists`, `r/commissions`):**",
                f"```text\n[FOR HIRE] {nickname} — Fantasy, DnD, OCs & Anthro Commissions OPEN! (Sketch $5+ / Full Render $25–$75 | {slots} slots)\n```",
                "",
                "### 🦋 Текст для Bluesky / Cara / X:",
                "```text",
                f"✨ {title} ✨\n",
                f"Commissions are OPEN ({slots} slots)! Sketch / Flat Color / Full Render available.",
                f"🎨 Portfolio & Interactive Price Calculator: {portfolio}",
                "🚫 100% Hand-drawn, No AI | Reposts help a ton!\n",
                "#art #digitalart #commissionsopen #characterart #dndart #oc #humanartist #noai",
                "```\n---",
            ]
        )

    SOCIAL_QUEUE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SOCIAL_QUEUE_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Curate, process & watermark artworks for portfolio and social media")
    parser.add_argument("--source-dir", type=str, help="Optional source directory of raw artworks to import & curate")
    parser.add_argument("--max-dim", type=int, default=1600, help="Max width/height in pixels for web export")
    args = parser.parse_args()

    profile = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    nickname = profile.get("artist", {}).get("nickname", "Schalker")

    title_map = {Path(dst).stem: title for _, dst, title in CURATED_ARTWORKS}
    title_map["23_wip_drow_sketch_to_render"] = "Process: Sketch to Final Render"
    title_map["24_wip_elf_sketch_flat_render"] = "Process: Render Tiers Comparison"

    if args.source_dir:
        print(f"📥 Импортирую и сортирую работы из {args.source_dir}...")
        title_map.update(import_from_source(Path(args.source_dir), nickname))

    print("🎨 Запускаю обработку артов и наложение защитной вотермарки...")
    gallery_items = process_all_images(profile, max_dim=args.max_dim, title_map=title_map)

    profile["gallery"] = gallery_items
    CONFIG_PATH.write_text(json.dumps(profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    SITE_DATA_JS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SITE_DATA_JS_PATH.write_text(
        "// Auto-generated from config/artist_profile.json\n"
        f"window.ARTIST_PROFILE = {json.dumps(profile, indent=2, ensure_ascii=False)};\n",
        encoding="utf-8",
    )

    generate_social_posts_queue(profile, gallery_items)
    print(f"✅ Галерея сайта обновлена ({len(gallery_items)} работ, включая Sketch -> Final WIP!).")
    print(f"✅ Готовые шаблоны постов и хэштегов сохранены в: {SOCIAL_QUEUE_PATH}")


if __name__ == "__main__":
    main()
