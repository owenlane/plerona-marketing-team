#!/usr/bin/env python3
"""Turn a markdown file into a clean PDF. Python standard library only.

Usage:
    python3 tools/make_pdf.py <input.md> <output.pdf> [--title "Title"]

Supports headings (#, ##, ###), paragraphs, bullet and numbered lists,
checkboxes, **bold** text, horizontal rules, block quotes, code blocks,
simple tables, word wrap, page breaks and page numbers. Letter size, built-in
Helvetica. Characters the built-in fonts can't show (emoji etc.) are
transliterated or dropped, never a crash.

If this fails, use tools/make_page.py to make an HTML page instead
(open it and Print -> Save as PDF).
"""
import os
import re
import sys
import unicodedata

PAGE_W, PAGE_H = 612.0, 792.0          # US Letter, points
MARGIN_X, MARGIN_TOP, MARGIN_BOTTOM = 60.0, 64.0, 64.0
TEXT_W = PAGE_W - 2 * MARGIN_X

FALLBACK_HINT = ("Fallback: python3 tools/make_page.py <input.md> <output.html> "
                 "then open the page and use Print -> Save as PDF.")

# ---------------------------------------------------------------- fonts ----
_HELV = [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278,
         556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556,
         1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
         667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556,
         333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556,
         556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584]
_HELV_B = [278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278,
           556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 333, 333, 584, 584, 584, 611,
           975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778,
           667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556,
           333, 556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611,
           611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584]
# A few common WinAnsi extras (byte value -> (regular, bold))
_EXTRA = {0x91: (222, 278), 0x92: (222, 278), 0x93: (333, 500), 0x94: (333, 500),
          0x95: (350, 350), 0x96: (556, 556), 0x97: (1000, 1000), 0x85: (1000, 1000),
          0xA0: (278, 278), 0xB7: (278, 278)}

FONTS = {"R": "Helvetica", "B": "Helvetica-Bold", "I": "Helvetica-Oblique", "M": "Courier"}


def char_width(byte, font):
    if font == "M":
        return 600
    if 32 <= byte <= 126:
        return (_HELV_B if font == "B" else _HELV)[byte - 32]
    if byte in _EXTRA:
        return _EXTRA[byte][1 if font == "B" else 0]
    return 556


def text_width(data, font, size):
    return sum(char_width(b, font) for b in data) * size / 1000.0


# ------------------------------------------------------ text cleaning -----
_TRANSLIT = {
    "→": "->", "←": "<-", "↔": "<->", "⇒": "=>", "➡": "->",
    "≤": "<=", "≥": ">=", "≠": "!=", "≈": "~",
    "✓": "[x]", "✔": "[x]", "✅": "[x]", "☑": "[x]",
    "❌": "[ ]", "✗": "x", "✘": "x", "☐": "[ ]",
    "★": "*", "☆": "*", "⭐": "*", "●": "•", "▪": "•",
    "▶": ">", "►": ">", "‣": "•", "⁃": "-", "−": "-",
    "‐": "-", "‑": "-", "‒": "-", "―": "—",
    "′": "'", "″": '"', "‹": "<", "›": ">",
    " ": " ", " ": " ", " ": " ", " ": " ", " ": " ", " ": " ",
}
_DROP = re.compile("[​-‍⁠︀-️\U0001f3fb-\U0001f3ff]")


def clean_text(s):
    """Return bytes in WinAnsi (cp1252) that the built-in fonts can draw."""
    s = _DROP.sub("", s)
    out = bytearray()
    for ch in s:
        ch = _TRANSLIT.get(ch, ch)
        try:
            out += ch.encode("cp1252")
            continue
        except UnicodeEncodeError:
            pass
        decomposed = unicodedata.normalize("NFKD", ch)
        stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
        try:
            out += stripped.encode("cp1252")
        except UnicodeEncodeError:
            pass  # emoji and other symbols: drop
    # control characters other than tab become spaces
    return bytes(b if b >= 32 or b == 9 else 32 for b in out).replace(b"\t", b"    ")


def pdf_escape(data):
    res = bytearray()
    for b in data:
        if b in (0x28, 0x29, 0x5C):          # ( ) backslash
            res += b"\\" + bytes([b])
        elif b < 32 or b > 126:
            res += ("\\%03o" % b).encode("ascii")
        else:
            res.append(b)
    return bytes(res)


# ------------------------------------------------------ inline markdown ---
_LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")
_CODE = re.compile(r"`([^`]+)`")
_ITAL = re.compile(r"(?<![\w*])[*_]([^*_\n]+)[*_](?![\w*])")


def inline_runs(text, base="R"):
    """Split a line into (font, text) runs, handling **bold**."""
    text = _LINK.sub(lambda m: m.group(1) if m.group(1) == m.group(2)
                     else "%s (%s)" % (m.group(1), m.group(2)), text)
    text = _CODE.sub(r"\1", text)
    parts = re.split(r"(\*\*|__)", text)
    runs, bold = [], (base == "B")
    for p in parts:
        if p in ("**", "__"):
            bold = not bold
            continue
        if p:
            p = _ITAL.sub(r"\1", p)
            runs.append(("B" if bold else base, p))
    return runs


def wrap_runs(runs, size, width):
    """Word-wrap runs. Returns a list of lines; each line is [(font, bytes)]."""
    words = []  # (font, bytes, space_before)
    for font, txt in runs:
        data = clean_text(txt)
        pieces = re.split(rb"( +)", data)
        for piece in pieces:
            if not piece:
                continue
            if piece.strip(b" ") == b"":
                words.append((font, b" ", True))
            else:
                words.append((font, piece, False))
    lines, cur, cur_w = [], [], 0.0
    pending_space = None
    for font, data, is_space in words:
        if is_space:
            if cur:
                pending_space = font
            continue
        sp_w = text_width(b" ", pending_space or font, size) if (cur and pending_space) else 0.0
        w = text_width(data, font, size)
        if cur and cur_w + sp_w + w > width:
            lines.append(cur)
            cur, cur_w, sp_w = [], 0.0, 0.0
        if cur and pending_space:
            cur.append((pending_space, b" "))
            cur_w += sp_w
        pending_space = None
        # a single word longer than the line: hard-break it
        while w > width and len(data) > 1:
            cut = len(data)
            while cut > 1 and text_width(data[:cut], font, size) > width - cur_w:
                cut -= 1
            if cut <= 1 and cur:
                lines.append(cur)
                cur, cur_w = [], 0.0
                continue
            cur.append((font, data[:cut]))
            lines.append(cur)
            cur, cur_w = [], 0.0
            data = data[cut:]
            w = text_width(data, font, size)
        cur.append((font, data))
        cur_w += w
    if cur:
        lines.append(cur)
    return lines or [[("R", b"")]]


# --------------------------------------------------------------- layout ---
class Layout(object):
    def __init__(self):
        self.pages = []
        self.new_page()

    def new_page(self):
        self.ops = []
        self.pages.append(self.ops)
        self.y = PAGE_H - MARGIN_TOP

    def ensure(self, h):
        if self.y - h < MARGIN_BOTTOM:
            self.new_page()
            return True
        return False

    def space(self, h):
        if self.y < PAGE_H - MARGIN_TOP:   # no gaps at the top of a page
            self.y -= h

    def text_line(self, line, x, size):
        parts = ["BT"]
        cur_font = None
        parts.append("%.2f %.2f Td" % (x, self.y))
        for font, data in line:
            if font != cur_font:
                parts.append("/F%s %.1f Tf" % (font, size))
                cur_font = font
            parts.append("(" + pdf_escape(data).decode("latin-1") + ") Tj")
        parts.append("ET")
        self.ops.append(" ".join(parts))

    def paragraph(self, runs, size=11.0, indent=0.0, lead=None, marker=None, gray=None,
                  after=6.0):
        lead = lead or size * 1.4
        lines = wrap_runs(runs, size, TEXT_W - indent)
        for i, line in enumerate(lines):
            self.ensure(lead)
            base_y = self.y
            self.y -= size
            if gray is not None:
                self.ops.append("%.2f g" % gray)
            if i == 0 and marker is not None:
                self.text_line([(marker[0], clean_text(marker[1]))], MARGIN_X + indent - marker[2], size)
            self.text_line(line, MARGIN_X + indent, size)
            if gray is not None:
                self.ops.append("0 g")
            self.y = base_y - lead
        self.y -= after

    def rule(self):
        self.ensure(14)
        self.y -= 4
        self.ops.append("0.75 G 0.8 w %.2f %.2f m %.2f %.2f l S 0 G"
                        % (MARGIN_X, self.y, PAGE_W - MARGIN_X, self.y))
        self.y -= 12

    def heading(self, text, level):
        size = {1: 22.0, 2: 16.0, 3: 13.0}.get(level, 12.0)
        before = {1: 6.0, 2: 14.0, 3: 10.0}.get(level, 8.0)
        # keep a heading with at least two lines of what follows
        self.space(before)
        self.ensure(size * 1.3 + 32)
        self.y -= size * 0.25
        self.paragraph(inline_runs(text, "B"), size=size, lead=size * 1.25,
                       after=4.0 if level > 1 else 2.0)
        if level == 1:
            self.ops.append("0.15 0.35 0.85 RG 2 w %.2f %.2f m %.2f %.2f l S 0 G 1 w"
                            % (MARGIN_X, self.y - 2, MARGIN_X + 60, self.y - 2))
            self.y -= 14


def render(md_text, title=None):
    lay = Layout()
    lines = md_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    has_h1 = any(re.match(r"^#\s", l) for l in lines)
    if title and not has_h1:
        lay.heading(title, 1)
    para = []
    in_code = False

    def flush():
        if para:
            lay.paragraph(inline_runs(" ".join(s.strip() for s in para)))
            del para[:]

    for raw in lines:
        line = raw.rstrip()
        if line.strip().startswith("```"):
            flush()
            in_code = not in_code
            if not in_code:
                lay.space(4)
            continue
        if in_code:
            lay.paragraph([("M", line or " ")], size=9.5, indent=12, lead=12.5, after=0,
                          gray=0.2)
            continue
        stripped = line.strip()
        if not stripped:
            flush()
            continue
        if stripped in ("<!-- pagebreak -->", "\\pagebreak", "\\newpage", "\f"):
            flush()
            lay.new_page()
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            flush()
            lay.heading(m.group(2).strip().rstrip("#").strip(), min(len(m.group(1)), 4))
            continue
        if re.match(r"^(\*\s*\*\s*\*[\s*]*|-\s*-\s*-[\s-]*|_\s*_\s*_[\s_]*)$", stripped):
            flush()
            lay.rule()
            continue
        if stripped.startswith("|"):
            flush()
            if re.match(r"^\|?[\s:|-]+\|?$", stripped) and "-" in stripped:
                continue
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            lay.paragraph(inline_runs("   |   ".join(cells)), size=10.5, after=2)
            continue
        indent_spaces = len(line) - len(line.lstrip(" "))
        level = min(indent_spaces // 2, 3)
        m = re.match(r"^[-*+]\s+\[([ xX])\]\s+(.*)$", stripped)
        if m:
            flush()
            box = "[x]" if m.group(1).lower() == "x" else "[  ]"
            lay.paragraph(inline_runs(m.group(2)), indent=26 + 16 * level,
                          marker=("R", box, 22), after=3)
            continue
        m = re.match(r"^[-*+]\s+(.*)$", stripped)
        if m:
            flush()
            lay.paragraph(inline_runs(m.group(1)), indent=18 + 16 * level,
                          marker=("R", "•", 11), after=3)
            continue
        m = re.match(r"^(\d+)[.)]\s+(.*)$", stripped)
        if m:
            flush()
            lay.paragraph(inline_runs(m.group(2)), indent=22 + 16 * level,
                          marker=("B", m.group(1) + ".", 18), after=3)
            continue
        if stripped.startswith(">"):
            flush()
            lay.paragraph(inline_runs(stripped.lstrip("> ").strip(), "I"), indent=16,
                          gray=0.3, after=4)
            continue
        if stripped.startswith("**") or stripped.startswith("__"):
            # a line that starts in bold ("**Say:** ...") stands on its own line
            flush()
            lay.paragraph(inline_runs(stripped), after=4)
            continue
        para.append(stripped)
    flush()
    return lay.pages


def build_pdf(pages, title):
    objects = []

    def add(body):
        objects.append(body)
        return len(objects)

    font_ids = {}
    for key in ("R", "B", "I", "M"):
        font_ids[key] = add(b"<< /Type /Font /Subtype /Type1 /BaseFont /" +
                            FONTS[key].encode("ascii") +
                            b" /Encoding /WinAnsiEncoding >>")
    font_res = b" ".join(("/F%s %d 0 R" % (k, v)).encode("ascii") for k, v in font_ids.items())
    pages_id = add(None)  # placeholder, filled later
    page_ids = []
    total = len(pages)
    for n, ops in enumerate(pages, 1):
        footer = "BT /FR 9 Tf 0.45 g %.2f 30 Td (%s) Tj ET 0 g" % (
            PAGE_W / 2 - text_width(("Page %d of %d" % (n, total)).encode("ascii"), "R", 9) / 2,
            "Page %d of %d" % (n, total))
        stream = ("\n".join(ops + [footer])).encode("latin-1")
        cid = add(b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" +
                  stream + b"\nendstream")
        pid = add(("<< /Type /Page /Parent %d 0 R /MediaBox [0 0 %d %d] "
                   "/Resources << /Font << " % (pages_id, PAGE_W, PAGE_H)).encode("ascii") +
                  font_res + (" >> >> /Contents %d 0 R >>" % cid).encode("ascii"))
        page_ids.append(pid)
    objects[pages_id - 1] = ("<< /Type /Pages /Kids [%s] /Count %d >>" % (
        " ".join("%d 0 R" % p for p in page_ids), total)).encode("ascii")
    info_id = add(b"<< /Title (" + pdf_escape(re.sub(b" +", b" ", clean_text(title or "Document")).strip()) +
                  b") /Producer (Plerona Marketing Team make_pdf.py) >>")
    catalog_id = add(("<< /Type /Catalog /Pages %d 0 R >>" % pages_id).encode("ascii"))

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for i, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += ("%d 0 obj\n" % i).encode("ascii") + body + b"\nendobj\n"
    xref = len(out)
    out += ("xref\n0 %d\n" % (len(objects) + 1)).encode("ascii")
    out += b"0000000000 65535 f \n"
    for off in offsets:
        out += ("%010d 00000 n \n" % off).encode("ascii")
    out += ("trailer\n<< /Size %d /Root %d 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n"
            % (len(objects) + 1, catalog_id, info_id, xref)).encode("ascii")
    return bytes(out)


def parse_args(argv):
    title, rest, i = None, [], 0
    while i < len(argv):
        a = argv[i]
        if a == "--title":
            if i + 1 >= len(argv):
                raise ValueError("--title needs a value")
            title = argv[i + 1]
            i += 2
            continue
        if a.startswith("--title="):
            title = a.split("=", 1)[1]
        elif a in ("-h", "--help"):
            return None
        else:
            rest.append(a)
        i += 1
    return rest, title


def main(argv):
    usage = "Usage: python3 tools/make_pdf.py <input.md> <output.pdf> [--title \"Title\"]"
    try:
        parsed = parse_args(argv)
    except ValueError as e:
        print("Error: %s. %s" % (e, usage))
        return 1
    if parsed is None:
        print(usage)
        return 0
    files, title = parsed
    if len(files) != 2:
        print("Error: I need an input .md file and an output .pdf path. " + usage)
        return 1
    src, dst = files
    if not os.path.isfile(src):
        print("Error: can't find the input file '%s'. Check the path and try again." % src)
        return 1
    try:
        with open(src, "r", encoding="utf-8", errors="replace") as f:
            md = f.read()
        if title is None:
            m = re.search(r"^#\s+(.+)$", md, re.M)
            title = m.group(1).strip() if m else os.path.splitext(os.path.basename(src))[0]
        data = build_pdf(render(md, title), title)
        out_dir = os.path.dirname(dst)
        if out_dir and not os.path.isdir(out_dir):
            os.makedirs(out_dir)
        with open(dst, "wb") as f:
            f.write(data)
    except Exception as e:  # never show a traceback to the user
        print("Error: couldn't make the PDF (%s). %s" % (str(e) or type(e).__name__, FALLBACK_HINT))
        return 1
    print("PDF saved: %s" % dst)
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        try:  # never crash on a console that can't show a character (e.g. Windows)
            _stream.reconfigure(errors="replace")
        except Exception:
            pass
    sys.exit(main(sys.argv[1:]))
