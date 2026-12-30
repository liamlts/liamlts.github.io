"""Make card thumbnails for the site from figure sources, and shrink oversized images.

Each entry in THUMBS names a source (an image file, a page of a PDF, or an image inside a
.pptx written as "deck.pptx::ppt/media/image1.png"), the part of it to keep (a crop box
in fractions of width and height: left, top, right, bottom), and the output path under
site/. The crop is padded with BG to a 16:10 frame and saved as an 880-px-wide JPEG, so
every card shows its whole figure at the same size.

Usage (from the repo root):
    python3 scripts/thumbs.py              # make every thumbnail in THUMBS
    python3 scripts/thumbs.py raman mrs    # only entries whose output path contains a word
    python3 scripts/thumbs.py --shrink     # downsize oversized images already in site/images
    python3 scripts/thumbs.py --icons      # link-preview card and tab icon

Sources live outside this repo, so this only runs on a machine that has them.
"""

import io
import os
import sys
import zipfile

import fitz  # PyMuPDF, for PDF pages
from PIL import Image

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
SOURCES = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "sources"
)  # kept in repo
HOME = os.path.expanduser("~")

WIDTH = 880  # px; cards show images at <= 440 css px, so this is sharp on 2x screens
ASPECT = 1.6  # 16:10 frame
PAD = 0.07  # white margin around the crop, as a fraction of the frame
BG = (255, 255, 255)
QUALITY = 82
PDF_DPI = 300

# Featured images on the research detail pages are shown wider than cards.
SHRINK_LIMITS = {"images/projects": 1400}
SHRINK_DEFAULT = WIDTH

# (output under site/, source path, PDF page index or None, crop box (l, t, r, b), padding or None to fill)
THUMBS = [
    # MRS Fall 2026 talk: strain-pattern artwork from the title slide
    (
        "images/events/mnte-mrs-2026.jpg",
        f"{HOME}/Projects/prelim-proposal/conference_talk_mrs/mrs_talk_v1.pptx::ppt/media/image1.png",
        None,
        (0.45, 0.0, 1.0, 1.0),
        None,
    ),
    # NU magnetics Dec 2026 talk: Mn L3 RIXS maps on GaAs and SrF2
    (
        "images/events/mnte-nu-magnetics-2026.jpg",
        f"{HOME}/Projects/prelim-proposal/figures/fig_mnte_rixs_data.png",
        None,
        (0.0, 0.0, 0.875, 0.50),
        PAD,
    ),
    # Raman preprint: table-of-contents graphic
    (
        "images/publications/mnte-raman-2026.jpg",
        f"{HOME}/Research/MnTe/_unsorted/Nurul_Raman_08262026_presubmission.pdf",
        1,
        (0.36, 0.125, 0.64, 0.318),
        PAD,
    ),
    # APS New England Section Fall 2025 talk: AHE vs field-cooling direction (slide 7)
    (
        "images/events/mnte-aps-nes-2025.jpg",
        f"{HOME}/Research/MnTe/_unsorted/Schmidt_APS_NES_Nov25.pdf",
        6,
        (0.04, 0.41, 0.31, 0.88),
        PAD,
    ),
    # IEEE ATC-ATG 2024 talk: Cr L-edge XAS of CuCrP2S6 / AgCrP2S6
    (
        "images/events/cr-ieee-2024.jpg",
        f"{HOME}/Research/CuCrP2S6-AgCrP2S6/XAS-XMCD/_loose/Cr_XANES_APS.pdf",
        0,
        (0.48, 0.368, 0.66, 0.86),
        PAD,
    ),
    # Northeast Quantum Forum 2024 poster: honeycomb lattices of CuCrP2S6 / AgCrP2S6
    (
        "images/events/cr-neqf-2024.jpg",
        f"{HOME}/Research/CuCrP2S6-AgCrP2S6/XAS-XMCD/_loose/Cr_XANES_APS.pdf",
        0,
        (0.32, 0.08, 0.66, 0.329),
        PAD,
    ),
    # PRB 114, 194403: XMCD vs field (tall figure, so shown whole rather than cropped)
    (
        "images/publications/mnte-ahe-2026.jpg",
        f"{SOURCES}/mnte-ahe-2026.jpg",
        None,
        (0.0, 0.0, 1.0, 1.0),
        PAD,
    ),
    # Optical Materials Express 2025: tr-RIXS schematic, shown whole
    (
        "images/publications/tr-rixs-kitaev-2025.jpg",
        f"{SOURCES}/tr-rixs-kitaev-2025.jpg",
        None,
        (0.0, 0.0, 1.0, 1.0),
        PAD,
    ),
    # ASEE-NE 2026 student papers: photos of each build, full-bleed
    (
        "images/publications/asee-dice-2026.jpg",
        f"{HOME}/Teaching/PHYS2371-Electronics/05-student-projects/ASEE-2026_Electronic-Dice-PRNG_FINAL.pdf",
        4,
        (0.125, 0.515, 0.875, 0.780),
        None,
    ),
    (
        "images/publications/asee-lights-out-2026.jpg",
        f"{HOME}/Teaching/PHYS2371-Electronics/05-student-projects/ASEE-2026_Lights-Out-Logic-Puzzle_FINAL.pdf",
        5,
        (0.143, 0.181, 0.463, 0.499),
        None,
    ),
    (
        "images/publications/asee-lock-2026.jpg",
        f"{HOME}/Teaching/PHYS2371-Electronics/05-student-projects/ASEE-2026_Hexadecimal-Lock_FINAL.pdf",
        3,
        (0.592, 0.115, 0.864, 0.321),
        None,
    ),
    # Teaching: Electronics Lab shows another student build (LED breadboard from the lock paper)
    (
        "images/teaching/electronics-lab.jpg",
        f"{HOME}/Teaching/PHYS2371-Electronics/05-student-projects/ASEE-2026_Hexadecimal-Lock_FINAL.pdf",
        5,
        (0.523, 0.566, 0.846, 0.745),
        None,
    ),
    # Teaching: Physics for Life Sciences gets a lens ray diagram (drawn by fig_lens.py)
    (
        "images/teaching/physics-life-sci.jpg",
        f"{SOURCES}/life-sci-lens.png",
        None,
        (0.0, 0.0, 1.0, 1.0),
        PAD,
    ),
]


def load(src, page):
    """Open an image file or an image inside a .pptx, or render one page of a PDF at PDF_DPI."""
    if "::" in src:
        archive, member = src.split("::", 1)
        with zipfile.ZipFile(archive) as z:
            return Image.open(io.BytesIO(z.read(member))).convert("RGB")
    if page is None:
        return Image.open(src).convert("RGB")
    pix = fitz.open(src)[page].get_pixmap(dpi=PDF_DPI)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def frame(im, pad):
    """Put an image in a 16:10 frame and scale it to WIDTH.

    pad=None fills the frame and trims the overflow (for full-bleed artwork). Otherwise the
    whole image is kept, centred on BG with at least `pad` margin (for data figures, whose
    axes and labels must stay visible).
    """
    w, h = im.size
    if pad is None:
        if w / h > ASPECT:  # too wide: trim the sides
            cw = round(h * ASPECT)
            im = im.crop(((w - cw) // 2, 0, (w - cw) // 2 + cw, h))
        else:  # too tall: trim top and bottom
            ch = round(w / ASPECT)
            im = im.crop((0, (h - ch) // 2, w, (h - ch) // 2 + ch))
    else:
        fw = max(w, h * ASPECT) / (1 - 2 * pad)
        fh = fw / ASPECT
        canvas = Image.new("RGB", (round(fw), round(fh)), BG)
        canvas.paste(im, (round((fw - w) / 2), round((fh - h) / 2)))
        im = canvas
    return im.resize((WIDTH, round(WIDTH / ASPECT)), Image.Resampling.LANCZOS)


def make(out, src, page, box, pad):
    im = load(src, page)
    w, h = im.size
    im = im.crop(
        (round(box[0] * w), round(box[1] * h), round(box[2] * w), round(box[3] * h))
    )
    im = frame(im, pad)
    path = os.path.join(SITE, out)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, "JPEG", quality=QUALITY, optimize=True, progressive=True)
    print(f"{out:45s} {im.size[0]}x{im.size[1]}  {os.path.getsize(path) // 1024} KB")


def shrink():
    """Downsize JPEGs wider than their limit; keep the framing, only fewer pixels."""
    for root, _, files in os.walk(os.path.join(SITE, "images")):
        rel = os.path.relpath(root, SITE)
        limit = next(
            (v for k, v in SHRINK_LIMITS.items() if rel.startswith(k)), SHRINK_DEFAULT
        )
        for f in sorted(files):
            if not f.lower().endswith((".jpg", ".jpeg")):
                continue
            path = os.path.join(root, f)
            before = os.path.getsize(path)
            im = Image.open(path)
            if im.width <= limit and before < 150_000:
                continue
            im = im.convert("RGB")
            if im.width > limit:
                im = im.resize(
                    (limit, round(im.height * limit / im.width)),
                    Image.Resampling.LANCZOS,
                )
            tmp = path + ".tmp"
            im.save(tmp, "JPEG", quality=QUALITY, optimize=True, progressive=True)
            if os.path.getsize(tmp) < before:
                os.replace(tmp, path)
                print(
                    f"{os.path.join(rel, f):45s} {before // 1024:4d} -> {os.path.getsize(path) // 1024} KB"
                )
            else:
                os.remove(tmp)


FONT = "/System/Library/Fonts/HelveticaNeue.ttc"  # faces: 0 regular, 1 bold, 10 medium
DARK, CARD, CYAN, MUTED, DIM, WHITE = (
    "#0f0f0f",
    "#1a1a1a",
    "#22d3ee",
    "#a1a1aa",
    "#71717a",
    "#f0f0f0",
)


def icons():
    """Link-preview card (media/og-card.jpg, 1200x630) and tab icon (apple-touch-icon.png)."""
    from PIL import ImageDraw, ImageFont

    def font(size, face):
        return ImageFont.truetype(FONT, size, index=face)

    card = Image.new("RGB", (1200, 630), DARK)
    photo = Image.open(os.path.join(SITE, "media/avatar.jpg")).convert("RGB")
    side = min(photo.size)
    photo = photo.crop(
        (
            (photo.width - side) // 2,
            (photo.height - side) // 2,
            (photo.width + side) // 2,
            (photo.height + side) // 2,
        )
    )
    card.paste(photo.resize((630, 630), Image.Resampling.LANCZOS), (570, 0))
    d = ImageDraw.Draw(card)
    d.text((64, 170), "Liam T. Schmidt", font=font(58, 1), fill=WHITE)
    d.text((66, 268), "PhD Candidate", font=font(32, 10), fill=CYAN)
    d.text((66, 310), "Condensed Matter Physics", font=font(32, 10), fill=CYAN)
    d.text(
        (66, 380), "Northeastern University · DeLTA Lab", font=font(25, 0), fill=MUTED
    )
    d.text((66, 540), "liamlts.github.io", font=font(24, 0), fill=DIM)
    card.save(
        os.path.join(SITE, "media/og-card.jpg"), "JPEG", quality=86, optimize=True
    )

    icon = Image.new("RGB", (180, 180), DARK)
    d = ImageDraw.Draw(icon)
    d.rounded_rectangle((0, 0, 179, 179), radius=36, fill=CARD)
    d.text((90, 91), "LTS", font=font(70, 1), fill=CYAN, anchor="mm")
    icon.save(os.path.join(SITE, "apple-touch-icon.png"), optimize=True)
    print("media/og-card.jpg, apple-touch-icon.png")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--shrink"]:
        shrink()
    elif args == ["--icons"]:
        icons()
    else:
        for out, src, page, box, pad in THUMBS:
            if not args or any(a in out for a in args):
                make(out, src, page, box, pad)
