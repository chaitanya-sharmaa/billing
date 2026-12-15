"""Draw the 'Sai Yatra Cargo Service Billing' logo (PNG + multi-size ICO + installer images)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BLUE = (29, 78, 216)
DARK = (15, 35, 110)
ORANGE = (249, 115, 22)
WHITE = (255, 255, 255)
S = 1024  # master size


def font(size: int, bold: bool = True):
    for name in ("segoeuib.ttf", "arialbd.ttf", "calibrib.ttf") if bold else ("segoeui.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def draw_mark(d: ImageDraw.ImageDraw, ox: int, oy: int, size: int) -> None:
    """Rounded blue tile with a white delivery truck, orange road/arrow and invoice sheet."""
    k = size / 1024.0

    def P(x, y):
        return (ox + x * k, oy + y * k)

    d.rounded_rectangle([*P(0, 0), *P(1024, 1024)], radius=210 * k, fill=BLUE)
    # orange road / forward arrow
    d.rounded_rectangle([*P(110, 760), *P(780, 810)], radius=25 * k, fill=ORANGE)
    d.polygon([P(760, 715), P(915, 785), P(760, 855)], fill=ORANGE)
    # truck cargo box
    d.rounded_rectangle([*P(130, 330), *P(560, 690)], radius=36 * k, fill=WHITE)
    # cab
    d.polygon([P(580, 440), P(730, 440), P(850, 560), P(880, 570), P(880, 690), P(580, 690)], fill=WHITE)
    d.polygon([P(615, 470), P(715, 470), P(795, 560), P(615, 560)], fill=BLUE)
    # invoice lines on the cargo box
    for i, w in enumerate((300, 300, 300, 190)):
        y = 395 + i * 55
        d.rounded_rectangle([*P(180, y), *P(180 + w, y + 22)], radius=11 * k, fill=BLUE if i < 3 else ORANGE)
    # wheels
    for cx in (280, 720):
        d.ellipse([*P(cx - 85, 640), *P(cx + 85, 810)], fill=DARK)
        d.ellipse([*P(cx - 52, 673), *P(cx + 52, 777)], fill=WHITE)
        d.ellipse([*P(cx - 22, 703), *P(cx + 22, 747)], fill=ORANGE)


def main() -> None:
    out = Path(__file__).resolve().parents[1] / "assets"
    out.mkdir(exist_ok=True)

    mark = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw_mark(ImageDraw.Draw(mark), 0, 0, S)
    mark.save(out / "logo_mark.png")
    mark.save(out / "app.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)])

    # Full logo with name (for README / sharing)
    W, H = 1600, 1200
    full = Image.new("RGB", (W, H), WHITE)
    fd = ImageDraw.Draw(full)
    full.paste(mark.resize((760, 760), Image.LANCZOS), ((W - 760) // 2, 60), mark.resize((760, 760), Image.LANCZOS))
    fd.text((W / 2, 930), "SAI YATRA CARGO SERVICE", font=font(84), fill=DARK, anchor="mm")
    fd.text((W / 2, 1040), "BILLING", font=font(96), fill=ORANGE, anchor="mm")
    full.save(out / "logo.png")

    # Inno Setup wizard images (BMP): large 164x314, small 55x55
    big = Image.new("RGB", (164, 314), WHITE)
    m = mark.resize((130, 130), Image.LANCZOS)
    big.paste(m, (17, 40), m)
    bd = ImageDraw.Draw(big)
    bd.text((82, 200), "SAI YATRA", font=font(22), fill=DARK, anchor="mm")
    bd.text((82, 226), "CARGO SERVICE", font=font(17), fill=DARK, anchor="mm")
    bd.text((82, 256), "BILLING", font=font(24), fill=ORANGE, anchor="mm")
    big.save(out / "wizard_large.bmp")
    small = Image.new("RGB", (55, 55), WHITE)
    sm = mark.resize((51, 51), Image.LANCZOS)
    small.paste(sm, (2, 2), sm)
    small.save(out / "wizard_small.bmp")
    print("logo assets written to", out)


if __name__ == "__main__":
    main()
