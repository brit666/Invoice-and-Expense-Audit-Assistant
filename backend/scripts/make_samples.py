"""Generate synthetic invoice PNGs into <repo>/samples/. Synthetic data only."""
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parents[2] / "samples"
FONT_CANDIDATES = ["C:/Windows/Fonts/Nirmala.ttc", "C:/Windows/Fonts/arial.ttf",
                   "/usr/share/fonts/truetype/noto/NotoSansBengali-Regular.ttf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


def font(size):
    for path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def invoice(path, lines):
    img = Image.new("RGB", (900, 1100), "white")
    d = ImageDraw.Draw(img)
    y = 60
    for text, size in lines:
        d.text((60, y), text, fill="black", font=font(size))
        y += size * 2
    img.save(path, "PNG")


def make_invoice(name, vendor, invoice_no, date, total, bangla=False):
    lines = [(vendor, 40), ("Invoice No: " + invoice_no, 26), ("Date: " + date, 26)]
    if total is not None:
        lines.append(("Total: " + total + " BDT" if not bangla else "মোট: " + total + " টাকা", 30))
    invoice(OUT / name, lines)


def main():
    OUT.mkdir(exist_ok=True)
    make_invoice("invoice_a_en.png", "Blue Star Stationery", "INV-1001", "2026-03-10", "4,500.00")
    shutil.copyfile(OUT / "invoice_a_en.png", OUT / "invoice_a_exact_copy.png")
    img = Image.open(OUT / "invoice_a_en.png")
    img.resize((img.width * 6 // 10, img.height * 6 // 10)).save(OUT / "invoice_a_resized.png", "PNG")
    make_invoice("rent_2026_01.png", "Dhaka Property Co", "RENT-01", "2026-01-05", "25,000.00")
    make_invoice("rent_2026_02.png", "Dhaka Property Co", "RENT-02", "2026-02-04", "25,000.00")
    make_invoice("invoice_bn_no_total.png", "ঢাকা স্টোর", "BN-2201", "2026-03-12", None, bangla=True)
    print(f"Wrote {len(list(OUT.glob('*.png')))} samples to {OUT}")


if __name__ == "__main__":
    main()
