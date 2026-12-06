import pymupdf
import pytesseract
from PIL import Image, ImageOps
import imagehash

MAX_W = 1000


def _ocr(img):
    d = pytesseract.image_to_data(img, lang="ben+eng", output_type=pytesseract.Output.DICT)
    w, h = img.size
    words = []
    for i, t in enumerate(d["text"]):
        if t.strip() and float(d["conf"][i]) >= 0:
            x, y, bw, bh = d["left"][i], d["top"][i], d["width"][i], d["height"][i]
            line = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
            words.append({"t": t.strip(), "b": [x / w, y / h, (x + bw) / w, (y + bh) / h], "line": line})
    return words


def read(path, mime, preview_path):
    """Write preview.png; return (words, source, phash). Boxes normalized 0-1."""
    if mime == "application/pdf":
        page = pymupdf.open(path)[0]
        s = MAX_W / page.rect.width
        page.get_pixmap(matrix=pymupdf.Matrix(s, s)).save(preview_path)
        pw, ph = page.rect.width, page.rect.height
        words = [{"t": w[4], "b": [w[0] / pw, w[1] / ph, w[2] / pw, w[3] / ph], "line": (w[5], w[6])}
                 for w in page.get_text("words") if w[4].strip()]
        source = "text"
        if sum(len(w["t"]) for w in words) < 20:
            pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
            words, source = _ocr(Image.frombytes("RGB", (pix.width, pix.height), pix.samples)), "ocr"
    else:
        img = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        words, source = _ocr(img), "ocr"
        if img.width > MAX_W:
            img = img.resize((MAX_W, round(img.height * MAX_W / img.width)))
        img.save(preview_path)
    return words, source, str(imagehash.phash(Image.open(preview_path)))


def lines(words):
    out = {}
    for w in words:
        out.setdefault(w["line"], []).append(w)
    return list(out.values())
