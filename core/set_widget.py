import ctypes
import logging
import sys
from datetime import date
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

from daily_quotes import get_daily_verse

BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "assets" / "wallpapers"
LOG_FILE = BASE_DIR / "assets" / "daily_dhamma.log"

# ---------------------------------------------------------------------------
# Settings you can tweak
# ---------------------------------------------------------------------------
# Where the widget sits: top-left, top-right, bottom-left, bottom-right, center
POSITION = "top-right"

TEXT_COLOR = (244, 240, 232)
ACCENT_COLOR = (214, 184, 124)
GLASS_TINT = (10, 12, 16)      # colour of the frosted panel
GLASS_STRENGTH = 0.25          # 0 = see-through, 1 = solid
BLUR_RADIUS = 25               # how much the wallpaper behind the panel is blurred

# Fonts that ship with Windows, tried in order
FONT_DIR = Path("C:/Windows/Fonts")
QUOTE_FONTS = ["georgiai.ttf", "georgia.ttf", "timesi.ttf"]
SMALL_FONTS = ["segoeui.ttf", "arial.ttf"]
# ---------------------------------------------------------------------------


def get_font(names: list[str], size: int) -> ImageFont.FreeTypeFont:
    for name in names:
        for candidate in (FONT_DIR / name, name):
            try:
                return ImageFont.truetype(str(candidate), size)
            except OSError:
                continue
    return ImageFont.load_default(size)


def get_screen_size() -> tuple[int, int]:
    if sys.platform == "win32":
        user32 = ctypes.windll.user32
        user32.SetProcessDPIAware()          # get the real pixel size
        return user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
    return 1920, 1080


def find_background() -> Path | None:
    """Your original wallpaper, saved as assets/background.(png|jpg|jpeg|webp|bmp)."""
    for ext in ("png", "jpg", "jpeg", "webp", "bmp"):
        path = BASE_DIR / "assets" / f"background.{ext}"
        if path.is_file():
            return path
    return None


def make_background(size: tuple[int, int]) -> Image.Image:
    path = find_background()
    if path is None:
        logging.warning("No assets/background.* found, using a plain dark background.")
        return Image.new("RGB", size, (18, 22, 28))
    img = Image.open(path).convert("RGB")
    return ImageOps.fit(img, size, Image.LANCZOS)   # fill the screen, like Windows "Fill"


def wrap(draw: ImageDraw.ImageDraw, text: str, font, max_width: int) -> list[str]:
    lines, current = [], ""
    for word in text.split():
        trial = f"{current} {word}".strip()
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def spaced_width(draw, text: str, font, spacing: int) -> float:
    return sum(draw.textlength(ch, font=font) + spacing for ch in text) - spacing


def draw_spaced(draw, xy, text: str, font, fill, spacing: int) -> None:
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + spacing


def rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    """Smooth-edged rounded rectangle (drawn 4x larger, then shrunk)."""
    scale = 4
    big = Image.new("L", (size[0] * scale, size[1] * scale), 0)
    ImageDraw.Draw(big).rounded_rectangle(
        (0, 0, size[0] * scale - 1, size[1] * scale - 1), radius * scale, fill=255
    )
    return big.resize(size, Image.LANCZOS)


def render(verse: dict, size: tuple[int, int], position: str = POSITION) -> Image.Image:
    width, height = size
    img = make_background(size)
    measure = ImageDraw.Draw(img)

    text = verse["text"].replace("--", "\u2014")

    # ----- panel size and text layout --------------------------------------
    panel_w = min(max(int(width * 0.17), 290), int(width * 0.6))
    pad = int(panel_w * 0.08)
    inner_w = panel_w - 2 * pad
    max_quote_h = int(height * 0.50)

    font_size = int(height * 0.019)
    while True:
        quote_font = get_font(QUOTE_FONTS, font_size)
        lines = wrap(measure, text, quote_font, inner_w)
        line_h = int(font_size * 1.4)
        if len(lines) * line_h <= max_quote_h or font_size <= 16:
            break
        font_size -= 1

    small_size = max(int(font_size * 0.5), 13)
    small = get_font(SMALL_FONTS, small_size)
    label = "VERSE OF THE DAY"
    attribution = f"Dhammapada {verse['verse_label']}  \u00b7  {verse['chapter_title']}"

    gap = int(font_size * 0.75)
    panel_h = (pad + small_size + gap + len(lines) * line_h
               + gap + 3 + gap + small_size + pad)

    # ----- position ---------------------------------------------------------
    margin = int(min(width, height) * 0.05)
    bottom_margin = margin + int(height * 0.045)      # keep clear of the taskbar
    xs = {"left": margin, "right": width - panel_w - margin,
          "center": (width - panel_w) // 2}
    ys = {"top": margin, "bottom": height - panel_h - bottom_margin,
          "center": (height - panel_h) // 2}
    if position == "center":
        vertical = horizontal = "center"
    else:
        vertical, _, horizontal = position.partition("-")   # e.g. "top-left"
    x = xs.get(horizontal, xs["left"])
    y = ys.get(vertical, ys["top"])

    # ----- frosted-glass panel ---------------------------------------------
    box = (x, y, x + panel_w, y + panel_h)
    region = img.crop(box).filter(ImageFilter.GaussianBlur(BLUR_RADIUS))
    region = Image.blend(region, Image.new("RGB", region.size, GLASS_TINT), GLASS_STRENGTH)
    mask = rounded_mask(region.size, radius=int(pad * 0.9))
    img.paste(region, (x, y), mask)

    # thin light border
    border = Image.new("RGB", region.size, (255, 255, 255))
    edge = ImageChops.difference(mask, mask.filter(ImageFilter.MinFilter(3))).point(lambda p: int(p * 0.3))
    img.paste(border, (x, y), edge)

    # ----- text ---------------------------------------------------------------
    draw = ImageDraw.Draw(img)
    tx, ty = x + pad, y + pad

    draw_spaced(draw, (tx, ty), label, small, ACCENT_COLOR, spacing=max(small_size // 4, 2))
    ty += small_size + gap

    for line in lines:
        draw.text((tx, ty), line, font=quote_font, fill=TEXT_COLOR)
        ty += line_h
    ty += gap

    # dotted divider
    dot_x = tx
    while dot_x < tx + int(inner_w * 0.45):
        draw.ellipse((dot_x, ty, dot_x + 3, ty + 3), fill=ACCENT_COLOR)
        dot_x += 9
    ty += 3 + gap

    draw.text((tx, ty), attribution, font=small, fill=ACCENT_COLOR)
    return img


def get_current_wallpaper() -> Path | None:
    if sys.platform != "win32":
        return None
    buf = ctypes.create_unicode_buffer(520)
    ctypes.windll.user32.SystemParametersInfoW(0x73, 520, buf, 0)   # SPI_GETDESKWALLPAPER
    return Path(buf.value) if buf.value else None


def set_wallpaper(path: Path) -> None:
    if sys.platform != "win32":
        logging.info("Not on Windows, so the wallpaper was saved but not applied.")
        return
    SPI_SETDESKWALLPAPER = 20
    SPIF_UPDATEINI_AND_SENDCHANGE = 3
    ok = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, str(path.resolve()), SPIF_UPDATEINI_AND_SENDCHANGE
    )
    if not ok:
        raise OSError("Windows refused to change the wallpaper.")


def main() -> None:
    # Never replace your wallpaper with a plain dark one if the original is missing
    if find_background() is None:
        raise SystemExit("No assets/background.* found. Copy your original wallpaper there first.")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # A new filename each day, so Windows never reuses a cached image
    path = OUTPUT_DIR / f"wallpaper_{date.today().isoformat()}.png"

    # Already done today? Then there is nothing to do.
    # (The scheduled task starts on several triggers, so this runs often.)
    current = get_current_wallpaper()
    if path.is_file() and current is not None and current.resolve() == path.resolve():
        logging.info("Already up to date")
        return

    verse = get_daily_verse()
    render(verse, get_screen_size()).save(path)
    set_wallpaper(path)

    # Remove yesterday's (and older) images. Your original is never touched.
    for old in OUTPUT_DIR.glob("wallpaper_*.png"):
        if old != path:
            old.unlink(missing_ok=True)

    logging.info("Wallpaper set: Dhammapada %s", verse["verse_label"])


if __name__ == "__main__":
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    handlers = [logging.FileHandler(LOG_FILE, encoding="utf-8")]
    if sys.stdout is not None:                 # pythonw (the scheduled task) has no console
        handlers.append(logging.StreamHandler())
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", handlers=handlers)

    logging.info("Started")
    try:
        main()
    except Exception:
        logging.exception("Failed")
        raise
