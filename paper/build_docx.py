"""Assemble the JISCA manuscript (.docx) from markdown-like sources, tables.json, refs.json and figures.

Markup used in paper/content/*.md
    # / ## / ###   headings
    [[FIG:file.png|Caption text]]
    [[TAB:key]]     table from tables.json (caption above, note below)
    [[T:key]] / [[F:file.png]]   in-text reference to a numbered table / figure
    [[REFS]]        numbered reference list
    [[PAGEBREAK]]
    EQ: ...         centred equation line
    - item          bullet
    [@key;@key2]    citation
    **bold**, *italic* (use _1 or ^1 inside braces: _{t}, ^{2})
"""
import json, re, sys
from pathlib import Path
import docx
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = Path(__file__).resolve().parent
CODE = HERE.parent
CONTENT = HERE / "content"
FIGDIR = CODE / "figures"
OUT = CODE.parent / "JISCA_Manuscript_Household_Peak_Demand_Alerts.docx"
TABLES = json.load(open(HERE / "tables.json", encoding="utf8"))["tables"]
REFS = json.load(open(HERE / "refs.json", encoding="utf8"))
SERIF = "Times New Roman"
MATHFONT = "Cambria Math"

GREEK = {"tau": "τ", "theta": "θ", "Delta": "Δ", "alpha": "α", "beta": "β", "gamma": "γ", "lambda": "λ", "mu": "μ", "sigma": "σ",
         "epsilon": "ε", "phi": "φ", "pi": "π", "omega": "ω", "le": "≤", "leq": "≤", "ge": "≥", "geq": "≥", "times": "×",
         "ldots": "…", "dots": "…", "cdot": "·", "in": "∈", "to": "→", "rightarrow": "→", "pm": "±", "approx": "≈", "ne": "≠",
         "neq": "≠", "infty": "∞", "mid": "|", "sum": "Σ", "quad": " ", "qquad": "  ", ",": "", ";": " ", ":": " ",
         "{": "{", "}": "}", "max": "max", "min": "min", "log": "log", "exp": "exp", "argmax": "argmax", "%": "%"}
SUBS = str.maketrans("0123456789+-=()aehijklmnoprstuvx", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ")
SUPS = str.maketrans("0123456789+-=()n", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ")


def latex_to_parts(s, math=True):
    """Convert a small LaTeX subset to a list of (text, mode) with mode in {'n','sub','sup'}."""
    if math:
        s = s.strip()
        if s.startswith("$") and s.endswith("$"):
            s = s[1:-1]
        out = []
        i = 0
        while i < len(s):
            c = s[i]
            if c == "\\":
                m = re.match(r"\\([A-Za-z]+|[,;:{}%])", s[i:])
                if m:
                    cmd = m.group(1)
                    i += len(m.group(0))
                    if cmd == "hat":
                        mm = re.match(r"\{([^{}]*)\}|([A-Za-z])", s[i:])
                        if mm:
                            base = mm.group(1) or mm.group(2)
                            i += len(mm.group(0))
                            out.append((base + "\u0302", "n"))
                        continue
                    if cmd == "tilde":
                        continue
                    if cmd in ("mathrm", "text", "operatorname", "mathit", "mathbf"):
                        mm = re.match(r"\{([^{}]*)\}", s[i:])
                        if mm:
                            out.append((mm.group(1).replace("-", "-"), "n"))
                            i += len(mm.group(0))
                        continue
                    if cmd == "mathbb":
                        mm = re.match(r"\{([^{}]*)\}", s[i:])
                        if mm:
                            out.append(("𝟙" if mm.group(1) == "1" else mm.group(1), "n"))
                            i += len(mm.group(0))
                        continue
                    out.append((GREEK.get(cmd, ""), "n"))
                    continue
                i += 1
                continue
            if c in "_^":
                mode = "sub" if c == "_" else "sup"
                m = re.match(r"\{([^{}]*)\}|(\S)", s[i + 1:])
                if m:
                    piece = m.group(1) if m.group(1) is not None else m.group(2)
                    piece = re.sub(r"\\([A-Za-z]+)", lambda mm: GREEK.get(mm.group(1), mm.group(1)), piece)
                    out.append((piece, mode))
                    i += 1 + len(m.group(0))
                    continue
                i += 1
                continue
            if c == "{":
                j = s.find("}", i)
                piece = s[i + 1:j] if j > 0 else s[i + 1:]
                piece = re.sub(r"\\([A-Za-z]+)", lambda mm: GREEK.get(mm.group(1), mm.group(1)), piece)
                out.append((piece, "n"))
                i = (j + 1) if j > 0 else len(s)
                continue
            if c == "}":
                i += 1
                continue
            out.append((c, "n"))
            i += 1
        return out
    # plain text with $...$ segments handled by the caller
    return [(s, "n")]


def split_dollars(text):
    """Split text into (segment, is_math) parts on $...$."""
    parts = re.split(r"(\$[^$]*\$)", text)
    return [(p[1:-1], True) if p.startswith("$") and p.endswith("$") else (p, False) for p in parts if p]


def add_runs(par, text, size=None, bold=False, italic=False, color=None, font=SERIF, math=True):
    """Add text with **bold**, *italic*, _{sub}, ^{sup} and $math$ to a paragraph."""
    # bold / italic markers are processed after math splitting
    for seg, is_math in split_dollars(text):
        if is_math:
            for piece, mode in latex_to_parts(seg, True):
                r = par.add_run(piece)
                r.font.name = MATHFONT if any(ord(ch) > 0x2000 for ch in piece) else font
                r.font.size = Pt(size) if size else None
                r.font.bold = bold
                r.font.italic = True if mode == "n" else italic
                if mode == "sub":
                    r.font.subscript = True
                elif mode == "sup":
                    r.font.superscript = True
                r._element.rPr.rFonts.set(qn("w:eastAsia"), SERIF)
            continue
        tokens = re.split(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)", seg)
        for tok in tokens:
            if not tok:
                continue
            if tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
                r = par.add_run(tok[1:-1])
                r.font.name = "Consolas"
                r.font.size = Pt(size - 0.5 if size else 9.5)
                r.font.bold = bold
                r.font.italic = italic
                r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
                continue
            b, it = bold, italic
            if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
                tok = tok[2:-2]
                b = True
            elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
                tok = tok[1:-1]
                it = True
            # sub / superscript markup _{...} ^{...}
            for piece, mode in re.split(r"(_\{[^{}]*\}|\^\{[^{}]*\})", tok) if False else _subsup(tok):
                r = par.add_run(piece)
                r.font.name = font
                r.font.size = Pt(size) if size else None
                r.font.bold = b
                r.font.italic = it
                if mode == "sub":
                    r.font.subscript = True
                elif mode == "sup":
                    r.font.superscript = True
                r._element.rPr.rFonts.set(qn("w:eastAsia"), SERIF)
                if color:
                    r.font.color.rgb = color


def _subsup(tok):
    out = []
    for p in re.split(r"(_\{[^{}]*\}|\^\{[^{}]*\})", tok):
        if not p:
            continue
        if p.startswith("_{") and p.endswith("}"):
            out.append((p[2:-1], "sub"))
        elif p.startswith("^{") and p.endswith("}"):
            out.append((p[2:-1], "sup"))
        else:
            out.append((p, "n"))
    return out


# ---------------------------------------------------------------- document skeleton
doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21.0)
sec.top_margin = sec.bottom_margin = Cm(2.2)
sec.left_margin = sec.right_margin = Cm(2.3)

st = doc.styles["Normal"]
st.font.name = SERIF
st.font.size = Pt(10)
st.element.rPr.rFonts.set(qn("w:eastAsia"), SERIF)
pf = st.paragraph_format
pf.line_spacing = 1.0
pf.space_after = Pt(4)
pf.space_before = Pt(0)

for nm, sz, before, after in (("Heading 1", 12, 12, 4), ("Heading 2", 10.5, 8, 3), ("Heading 3", 10, 6, 2)):
    h = doc.styles[nm]
    h.font.name = SERIF
    h.font.size = Pt(sz)
    h.font.bold = True
    h.font.italic = nm == "Heading 3"
    h.font.color.rgb = RGBColor(0, 0, 0)
    h.paragraph_format.space_before = Pt(before)
    h.paragraph_format.space_after = Pt(after)
    h.paragraph_format.keep_with_next = True
    rpr = h.element.get_or_add_rPr()
    rpr.rFonts.set(qn("w:eastAsia"), SERIF)
    rpr.rFonts.set(qn("w:ascii"), SERIF)
    rpr.rFonts.set(qn("w:hAnsi"), SERIF)

# footer with page number
footer_p = sec.footer.paragraphs[0]
footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = footer_p.add_run()
for tag, txt in (("begin", None), (None, " PAGE "), ("end", None)):
    if tag:
        fc = OxmlElement("w:fldChar")
        fc.set(qn("w:fldCharType"), tag)
        run._element.append(fc)
    else:
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = txt
        run._element.append(it)
run.font.size = Pt(9)
run.font.name = SERIF


# ---------------------------------------------------------------- parsing
raw_files = sorted(CONTENT.glob("*.md"))
blocks = []   # (kind, payload)
for fp in raw_files:
    lines = fp.read_text(encoding="utf8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.startswith("### "):
            blocks.append(("h3", line[4:].strip()))
        elif line.startswith("## "):
            blocks.append(("h2", line[3:].strip()))
        elif line.startswith("# "):
            blocks.append(("h1", line[2:].strip()))
        elif line.startswith("[[ABSTRACT]]"):
            blocks.append(("abstract", ""))
        elif line.startswith("[[FRONTMATTER]]"):
            blocks.append(("front", ""))
        elif line.startswith("[[PAGEBREAK]]"):
            blocks.append(("pagebreak", ""))
        elif line.startswith("[[REFS]]"):
            blocks.append(("refs", ""))
        elif line.startswith("[[FIG:"):
            m = re.match(r"\[\[FIG:([^|]+)\|(.*)\]\]", line)
            blocks.append(("fig", (m.group(1).strip(), m.group(2).strip())))
        elif line.startswith("[[TAB:"):
            m = re.match(r"\[\[TAB:([^\]]+)\]\]", line)
            blocks.append(("tab", m.group(1).strip()))
        elif line.startswith("EQ:"):
            blocks.append(("eq", line[3:].strip()))
        elif line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(lines[i][2:].strip())
                i += 1
            blocks.append(("ul", items))
            continue
        elif re.match(r"^\d+\. ", line):
            items = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i]):
                items.append(lines[i].strip())
                i += 1
            blocks.append(("ol", items))
            continue
        elif line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s\-|:]+\|$", lines[i + 1].strip()):
            # inline pipe table
            header = [c.strip() for c in line.strip().strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            blocks.append(("inlinetable", (header, rows)))
            continue
        else:
            blocks.append(("p", line.strip()))
        i += 1

# ---------------------------------------------------------------- numbering: figures, tables, citations
fig_no, tab_no, cite_no = {}, {}, {}
order_tabs, order_figs, order_cites = [], [], []


def scan_text(t):
    for m in re.finditer(r"\[@([^\]]+)\]", t):
        for key in m.group(1).split(";"):
            key = key.strip().lstrip("@")
            if key not in cite_no:
                cite_no[key] = len(cite_no) + 1
                order_cites.append(key)


for kind, pay in blocks:
    if kind == "fig":
        fn, cap = pay
        if fn not in fig_no:
            order_figs.append(fn)
            fig_no[fn] = len(order_figs)
        scan_text(cap)
    elif kind == "tab":
        key = pay
        if key not in tab_no:
            order_tabs.append(key)
            tab_no[key] = len(order_tabs)
        tb = TABLES[key]
        scan_text(tb["caption"])
        for row in tb["header"] + sum(tb["rows"], []):
            scan_text(str(row))
        scan_text(tb.get("note", ""))
    elif kind in ("p", "h1", "h2", "h3", "eq"):
        scan_text(pay)
    elif kind in ("ul", "ol"):
        for t in pay:
            scan_text(t)
    elif kind == "inlinetable":
        for t in pay[0] + sum(pay[1], []):
            scan_text(t)


def cite_repl(m):
    keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
    nums = sorted(cite_no[k] for k in keys)
    parts = []
    i = 0
    while i < len(nums):
        j = i
        while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
            j += 1
        if j - i >= 2:
            parts.append(f"{nums[i]}–{nums[j]}")
        else:
            parts.extend(str(n) for n in nums[i:j + 1])
        i = j + 1
    return "[" + ", ".join(parts) + "]"


def resolve(t):
    t = re.sub(r"\[@([^\]]+)\]", cite_repl, t)
    t = re.sub(r"\[\[T:([^\]]+)\]\]", lambda m: f"Table {tab_no[m.group(1)]}", t)
    t = re.sub(r"\[\[F:([^\]|]+)\]\]", lambda m: f"Figure {fig_no[m.group(1).strip()]}", t)
    return t


# ---------------------------------------------------------------- block writers
def add_par(text, style=None, align=WD_ALIGN_PARAGRAPH.JUSTIFY, size=None, bold=False, italic=False, space_after=None, keep_next=False, indent=None):
    p = doc.add_paragraph(style=style)
    p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    if keep_next:
        p.paragraph_format.keep_with_next = True
    if indent is not None:
        p.paragraph_format.left_indent = Cm(indent)
    add_runs(p, resolve(text), size=size, bold=bold, italic=italic)
    return p


def heading(text, level):
    h = doc.add_heading(level=level)
    add_runs(h, resolve(text), bold=True, italic=(level == 3))


def add_figure(fn, cap):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    width = Cm(15.8)
    if fn.startswith("fig01") or fn.startswith("fig07"):
        width = Cm(13.2)
    elif fn.startswith("fig06") or fn.startswith("fig09") or fn.startswith("fig10"):
        width = Cm(14.8)
    p.add_run().add_picture(str(FIGDIR / fn), width=width)
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    c.paragraph_format.space_after = Pt(8)
    c.paragraph_format.left_indent = Cm(0.6)
    c.paragraph_format.right_indent = Cm(0.6)
    r = c.add_run(f"Figure {fig_no[fn]}. ")
    r.bold = True
    r.font.size = Pt(9)
    r.font.name = SERIF
    add_runs(c, resolve(cap), size=9)


def set_cell_bg(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trPr.append(el)


def add_table(key):
    tb = TABLES[key]
    n = tab_no[key]
    cap = doc.add_paragraph()
    cap.paragraph_format.space_before = Pt(8)
    cap.paragraph_format.space_after = Pt(3)
    cap.paragraph_format.keep_with_next = True
    r = cap.add_run(f"Table {n}. ")
    r.bold = True
    r.font.size = Pt(9)
    add_runs(cap, resolve(tb["caption"]), size=9)
    ncol = len(tb["header"])
    table = doc.add_table(rows=1, cols=ncol)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = tb.get("widths") or [100 / ncol] * ncol
    total = Cm(16.4)
    fsize = tb.get("font", 8.0)
    hdr = table.rows[0]
    repeat_header(hdr)
    for j, txt in enumerate(tb["header"]):
        cell = hdr.cells[j]
        cell.width = Cm(16.4 * widths[j] / 100)
        cell.paragraphs[0].paragraph_format.space_after = Pt(1)
        cell.paragraphs[0].paragraph_format.line_spacing = 1.0
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_runs(cell.paragraphs[0], resolve(str(txt)), size=fsize, bold=True)
        set_cell_bg(cell, "E8EDF3")
    for row in tb["rows"]:
        cells = table.add_row().cells
        for j, txt in enumerate(row):
            c = cells[j]
            c.width = Cm(16.4 * widths[j] / 100)
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.0
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            add_runs(p, resolve(str(txt)), size=fsize, bold=str(row[0]).startswith(("Mean", "Pooled")))
    # keep the header with the body and do not split rows: a short table stays on one page
    nrow = len(tb["rows"]) + 1
    for i, row in enumerate(table.rows):
        trPr = row._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "true")
        trPr.append(cs)
        if i < 4 or (nrow <= 14 and i < nrow - 1):
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next = True
    if tb.get("note"):
        nt = doc.add_paragraph()
        nt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        nt.paragraph_format.space_before = Pt(2)
        nt.paragraph_format.space_after = Pt(8)
        add_runs(nt, "Note: " + resolve(tb["note"]), size=8, italic=True)
    else:
        sp = doc.add_paragraph()
        sp.paragraph_format.space_after = Pt(2)


def add_inline_table(header, rows):
    global inline_counter
    ncol = len(header)
    table = doc.add_table(rows=1, cols=ncol)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, txt in enumerate(header):
        c = table.rows[0].cells[j]
        c.paragraphs[0].paragraph_format.space_after = Pt(1)
        add_runs(c.paragraphs[0], resolve(txt), size=8, bold=True)
        set_cell_bg(c, "E8EDF3")
    for row in rows:
        cells = table.add_row().cells
        for j, txt in enumerate(row):
            cells[j].paragraphs[0].paragraph_format.space_after = Pt(1)
            add_runs(cells[j].paragraphs[0], resolve(txt), size=8)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


# ---------------------------------------------------------------- write document
for kind, pay in blocks:
    if kind == "h1":
        heading(pay, 1)
    elif kind == "h2":
        heading(pay, 2)
    elif kind == "h3":
        heading(pay, 3)
    elif kind == "p":
        add_par(pay)
    elif kind == "eq":
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(5)
        add_runs(p, "$" + pay + "$", size=10)
    elif kind == "ul":
        for it in pay:
            add_par(it, style="List Bullet", align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    elif kind == "ol":
        for it in pay:
            p = add_par(it, align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent=0.6)
            p.paragraph_format.first_line_indent = Cm(-0.6)
            p.paragraph_format.space_after = Pt(2)
    elif kind == "fig":
        add_figure(*pay)
    elif kind == "tab":
        add_table(pay)
    elif kind == "inlinetable":
        add_inline_table(*pay)
    elif kind == "pagebreak":
        doc.add_page_break()
    elif kind == "refs":
        for key in order_cites:
            txt = REFS[key]["text"] if key in REFS else f"[MISSING {key}]"
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.left_indent = Cm(0.8)
            p.paragraph_format.first_line_indent = Cm(-0.8)
            p.paragraph_format.space_after = Pt(2)
            add_runs(p, f"[{cite_no[key]}]  {txt}", size=8.5)
    elif kind == "front":
        tp = doc.add_paragraph()
        tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        tp.paragraph_format.space_after = Pt(8)
        add_runs(tp, "Journal of Intelligent Systems, Control, and Applications (JISCA)", size=9, italic=True)
        tp2 = doc.add_paragraph()
        tp2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        tp2.paragraph_format.space_after = Pt(10)
        add_runs(tp2, "Article type: Student Project Paper", size=9)
    elif kind == "abstract":
        h = doc.add_paragraph()
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
        h.paragraph_format.space_before = Pt(10)
        h.paragraph_format.space_after = Pt(4)
        add_runs(h, "Abstract", bold=True, size=11)
        ab = (CONTENT / "abstract.txt").read_text(encoding="utf8").strip()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(0.6)
        p.paragraph_format.right_indent = Cm(0.6)
        p.paragraph_format.space_after = Pt(8)
        add_runs(p, resolve(" ".join(ab.split())), size=10)
        kw = (CONTENT / "keywords.txt").read_text(encoding="utf8").strip()
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Cm(0.6)
        p.paragraph_format.right_indent = Cm(0.6)
        r = p.add_run("Keywords: ")
        r.bold = True
        r.font.size = Pt(10)
        r.font.name = SERIF
        add_runs(p, kw, size=10)
        hl = (CONTENT / "highlights.txt").read_text(encoding="utf8").strip().splitlines()
        hp = doc.add_paragraph()
        hp.paragraph_format.left_indent = Cm(0.6)
        hp.paragraph_format.space_after = Pt(2)
        r = hp.add_run("Highlights:")
        r.bold = True
        r.font.size = Pt(10)
        r.font.name = SERIF
        for line in hl:
            if line.strip():
                bp = doc.add_paragraph(style="List Bullet")
                bp.paragraph_format.left_indent = Cm(1.1)
                bp.paragraph_format.space_after = Pt(1)
                add_runs(bp, resolve(line.strip()), size=10)

doc.save(OUT)
print("wrote", OUT)
print("figures:", len(order_figs), "tables:", len(order_tabs), "references:", len(order_cites))
missing = [k for k in order_cites if k not in REFS]
if missing:
    print("MISSING REFS:", missing)
unused = [k for k in REFS if k not in cite_no]
print("unused references:", unused)
