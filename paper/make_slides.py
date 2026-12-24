"""Build the final defense presentation (16:9) -> JISCA_Defense_Presentation.pptx in the parent folder.

All numbers come from results/*.json (or the tables of the manuscript); figures are the PNG files in figures/.
Speaker notes are written under every slide.
"""
import json, pickle
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.oxml.ns import qn
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
CODE = HERE.parent
FIG = CODE / "figures"
RES = CODE / "results"
OUT = CODE.parent / "JISCA_Defense_Presentation.pptx"
TMP = Path("C:/Users/ltybcs/AppData/Local/Temp/mlwork")
TMP.mkdir(parents=True, exist_ok=True)

R = json.load(open(RES / "main.json", encoding="utf8"))
A = json.load(open(RES / "analysis.json", encoding="utf8"))
SA = json.load(open(RES / "swiss.json", encoding="utf8"))
SB = json.load(open(RES / "swiss_noewh.json", encoding="utf8"))
REFS = json.load(open(HERE / "refs.json", encoding="utf8"))

NAVY = RGBColor(0x16, 0x28, 0x3F)
BLUE = RGBColor(0x1F, 0x4E, 0x79)
LBLUE = RGBColor(0x9D, 0xB8, 0xD4)
PALE = RGBColor(0xEE, 0xF2, 0xF6)
ORANGE = RGBColor(0xC5, 0x5A, 0x11)
GREEN = RGBColor(0x54, 0x82, 0x35)
RED = RGBColor(0xB0, 0x24, 0x18)
TEXT = RGBColor(0x1F, 0x29, 0x33)
MUTED = RGBColor(0x5B, 0x67, 0x70)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PALEBLUE = RGBColor(0xC9, 0xD7, 0xE6)
FONT = "Segoe UI"
FOOT = "Household peak demand alerts · ADA 2601-M"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
_page = [0]


# ------------------------------------------------------------------ primitives
def slide(bg=None):
    s = prs.slides.add_slide(BLANK)
    if bg is not None:
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = bg
    _page[0] += 1
    return s


def tb(s, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    box = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    return tf


def para(tf, runs, size=13, color=TEXT, bold=False, italic=False, first=False, before=0, after=0, align=PP_ALIGN.LEFT, spacing=1.0):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align
    p.space_before = Pt(before)
    p.space_after = Pt(after)
    p.line_spacing = spacing
    if isinstance(runs, str):
        runs = [(runs, bold, color)]
    for r in runs:
        text, b, c = (r + (None, None))[:3] if isinstance(r, tuple) else (r, bold, color)
        run = p.add_run()
        run.text = text
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.bold = bool(b)
        run.font.italic = italic
        run.font.color.rgb = c if c is not None else color
    return p


def rect(s, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE, line_w=0.75):
    sh = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(line_w)
    sh.shadow.inherit = False
    sh.text_frame.text = ""
    return sh


def hline(s, x, y, w, color=BLUE, width=1.0):
    ln = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x), Inches(y), Inches(x + w), Inches(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    return ln


def pic(s, name, x, y, w):
    s.shapes.add_picture(str(FIG / name), Inches(x), Inches(y), width=Inches(w))


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


def header(s, title, sub=None, size=28):
    tf = tb(s, 0.75, 0.38, 11.85, 0.65)
    para(tf, title, size=size, color=NAVY, bold=True, first=True)
    if sub:
        tf2 = tb(s, 0.75, 1.02, 11.85, 0.45)
        para(tf2, sub, size=13.5, color=MUTED, first=True)


def footer(s):
    tf = tb(s, 0.75, 7.04, 8.0, 0.3)
    para(tf, FOOT, size=9, color=MUTED, first=True)
    tf2 = tb(s, 11.2, 7.04, 1.4, 0.3)
    para(tf2, str(_page[0]), size=9, color=MUTED, first=True, align=PP_ALIGN.RIGHT)


def ptable(s, x, y, w, col_w, rows, header=None, font=10.5, head_bg=NAVY, row_h=0.32, head_h=0.34,
           bold_first_col=False, align=None, band=True, text_color=None, head_color=WHITE):
    nrow = len(rows) + (1 if header else 0)
    shp = s.shapes.add_table(nrow, len(col_w), Inches(x), Inches(y), Inches(w), Inches(head_h + row_h * len(rows)))
    t = shp.table
    # remove default style banding look
    tbl = t._tbl
    tblPr = tbl.tblPr
    tblPr.set("firstRow", "0")
    tblPr.set("bandRow", "0")
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    r0 = 0
    if header:
        t.rows[0].height = Inches(head_h)
        for j, h in enumerate(header):
            c = t.cell(0, j)
            c.fill.solid(); c.fill.fore_color.rgb = head_bg
            c.margin_left = c.margin_right = Inches(0.07); c.margin_top = c.margin_bottom = Inches(0.03)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame; tf.word_wrap = True
            para(tf, h, size=font, color=head_color, bold=True, first=True)
        r0 = 1
    for i, row in enumerate(rows):
        t.rows[r0 + i].height = Inches(row_h)
        for j, val in enumerate(row):
            c = t.cell(r0 + i, j)
            c.fill.solid(); c.fill.fore_color.rgb = PALE if (band and i % 2 == 1) else WHITE
            c.margin_left = c.margin_right = Inches(0.07); c.margin_top = c.margin_bottom = Inches(0.02)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame; tf.word_wrap = True
            a = PP_ALIGN.LEFT
            if align and j < len(align):
                a = align[j]
            para(tf, str(val), size=font, color=text_color or TEXT, bold=(bold_first_col and j == 0), first=True, align=a)
    return t


def bullets(tf, items, size=13, color=TEXT, gap=5, first=False, spacing=1.02, bullet="•  ", bullet_color=BLUE):
    for k, it in enumerate(items):
        if isinstance(it, tuple):
            lead, rest = it
            runs = [(bullet, True, bullet_color), (lead, True, color)]
            if rest:
                runs.append((rest, False, color))
        else:
            runs = [(bullet, True, bullet_color), (it, False, color)]
        para(tf, runs, size=size, color=color, first=(first and k == 0), after=gap, spacing=spacing)


def card(s, x, y, w, h, title, body, accent=BLUE, title_size=14.5, body_size=12.5, fill=PALE):
    rect(s, x, y, w, h, fill)
    rect(s, x, y, w, 0.06, accent)
    tf = tb(s, x + 0.22, y + 0.18, w - 0.44, h - 0.3)
    para(tf, title, size=title_size, bold=True, color=NAVY, first=True, after=5)
    if isinstance(body, str):
        para(tf, body, size=body_size, color=TEXT, spacing=1.05)
    else:
        for k, b in enumerate(body):
            if isinstance(b, tuple):
                para(tf, [(b[0], True, TEXT), (b[1], False, TEXT)], size=body_size, after=4, spacing=1.05)
            else:
                para(tf, b, size=body_size, after=4, spacing=1.05)
    return tf


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


# ------------------------------------------------------------------ title background
def make_title_bg():
    c = pickle.load(open(RES / "main.pkl", "rb"))
    p = c["p"]; tau = c["tau"]
    idx = p.index
    sl = (idx >= "2010-03-22") & (idx < "2010-03-24")
    y = p.values[sl].astype(float)
    y = np.where(np.isnan(y), np.nan, y)
    x = np.arange(len(y))
    fig = plt.figure(figsize=(13.333, 2.45), dpi=230)
    ax = fig.add_axes([0, 0, 1, 1])
    fig.patch.set_facecolor("#16283F")
    ax.set_facecolor("#16283F")
    ax.fill_between(x, 0, np.nan_to_num(y), step="post", color="#2C4866", zorder=2)
    ax.step(x, y, where="post", color="#8FB3D9", lw=1.6, zorder=3)
    ax.axhline(tau, color="#C55A11", ls="--", lw=1.6, zorder=4)
    ax.set_xlim(0, len(y) - 1)
    ax.set_ylim(0, max(tau * 1.55, np.nanmax(y) * 1.08))
    ax.axis("off")
    out = TMP / "title_bg.png"
    fig.savefig(out, facecolor="#16283F")
    plt.close(fig)
    return out


# ================================================================== 1. Title
bg = make_title_bg()
s = slide(NAVY)
s.shapes.add_picture(str(bg), 0, Inches(5.05), width=prs.slide_width)
tf = tb(s, 0.9, 0.75, 11.6, 1.55)
para(tf, "Household Peak Demand Alerts From\nShort-Horizon Power Forecasts", size=39, bold=True, color=WHITE, first=True, spacing=1.02)
tf = tb(s, 0.9, 2.5, 11.3, 0.5)
para(tf, "Calibrated thresholds and event-level evaluation of warning lead time on two household datasets",
     size=18, color=LBLUE, first=True)
tf = tb(s, 0.9, 3.42, 11.2, 1.4)
para(tf, "Denis Polezhaev, Daniyar Kylyshbekov, Dana Kossymzhanova", size=17, bold=True, color=WHITE, first=True, after=4)
para(tf, "Group ADA 2601-M · Astana IT University · Machine Learning and Artificial Intelligence", size=13.5, color=PALEBLUE, spacing=1.1)
para(tf, "Final defense · December 2026 · denis.polezhaev@mail.ru", size=12, color=RGBColor(0x8F, 0xA3, 0xB8), before=6)
notes(s, "Good afternoon. We present the final manuscript 'Household Peak Demand Alerts From Short-Horizon Power Forecasts'. "
         "The question is how reliably and how early a one-hour-ahead load forecast can warn a household about a demand peak. "
         "We answer it on two datasets: the UCI single house with sub-meters, and twenty recent Swiss houses with one 15-minute meter. "
         "The plot at the bottom is two real test days of the UCI house with the peak level tau as a dashed line.")

# ================================================================== 2. Problem & RQ
s = slide(WHITE)
footer(s)
header(s, "Problem and research question", "A forecast is judged by its average error, but a household needs a warning before the peak.")
blocks = [
    ("Average error hides the peaks",
     "Only 5.8% of test intervals exceed the peak level τ. A model that never predicts a peak is right about 94% of the time."),
    ("Forecasts are too low when it matters",
     "Over intervals with load above τ, the best mean forecast is 0.40 kW low 15 minutes ahead and 1.33 kW low 60 minutes ahead."),
    ("A warning needs time",
     "An alert that arrives together with the peak leaves no time to move an appliance or pause a load."),
]
yy = 1.62
for head, body in blocks:
    tf = tb(s, 0.75, yy, 6.0, 1.4)
    para(tf, head, size=15, bold=True, color=NAVY, first=True, after=3)
    para(tf, body, size=12.5, color=TEXT, spacing=1.06)
    hline(s, 0.75, yy + 1.28, 6.0)
    yy += 1.5
rect(s, 7.1, 1.58, 5.5, 4.95, NAVY)
tf = tb(s, 7.42, 1.86, 4.9, 4.4)
para(tf, "Research question", size=12.5, bold=True, color=ORANGE, first=True, after=6)
para(tf, "How reliably, and how early, can forecasts for the next hour warn a household that a demand peak is about to begin?",
     size=20.5, bold=True, color=WHITE, spacing=1.04, after=12)
for k, (lead, rest) in enumerate([("Threshold. ", "Physical peak level, or a threshold tuned on validation data?"),
                                  ("Model. ", "Forecast then threshold, or a classifier trained on peaks?"),
                                  ("Time. ", "How much detection remains 15 or 30 minutes ahead?"),
                                  ("Transfer. ", "Do the answers hold on 20 recent Swiss houses with one 15-minute meter?")]):
    para(tf, [(f"{k + 1}. {lead}", True, WHITE), (rest, False, PALEBLUE)], size=12.5, after=6, spacing=1.05)
notes(s, "Average error is a poor guide to an alert. Peaks cover only about 6 percent of the intervals, and the mean forecast is far too low exactly when load is high. "
         "The useful event is the onset of a peak. The research question has four parts: the threshold, the model route, the warning time, and transfer to recent data. "
         "The fourth part is new in the final manuscript and comes from the second, Swiss dataset.")

# ================================================================== 3. Related work
s = slide(WHITE)
footer(s)
header(s, "Related work and research gap", "Three lines of work, and the gap between them.")
cols = [
    ("Peak-aware load forecasting", BLUE,
     [("Gilbert et al. (2023): ", "fuse load and daily-peak forecasts, 742 London households; peak CRPS improves 6.0% for homes."),
      ("Xia et al. (2024), Rasouli et al. (2025): ", "model the timing or the class of peak load."),
      ("Moon et al. (2020): ", "learn a peak representation on the UCI house, −23.6% forecast error.")],
     "Better error at peaks, but no alert"),
    ("Alerting one user", GREEN,
     [("Komatsu & Kimura (2020): ", "e-mail alerts for 273 offices with an SVM; precision and recall against lead time."),
      ("Nathan et al. (2026): ", "same UCI house, hourly model, peak precision 64.3%."),
      ("Fu et al. (2022): ", "utility peak day, action when probability exceeds 3%.")],
     "Alerts exist, but at office or system scale"),
    ("Forecast or classifier?", ORANGE,
     [("Jiang et al. (2021): ", "in appliance monitoring a classifier beats a regressor converted to binary state."),
      ("Inala & Manojkumar (2025): ", "LightGBM the best of nine learners on London homes."),
      ("Botman et al. (2025): ", "probabilistic forecasts from similar homes.")],
     "Route and transfer untested for peak alerts"),
]
xx = 0.75
for title, acc, items, bottom in cols:
    tfc = card(s, xx, 1.62, 3.78, 3.95, title, [f"{a}{b}" for a, b in items], accent=acc, title_size=14, body_size=11.8)
    tfx = tb(s, xx + 0.22, 5.06, 3.4, 0.45)
    para(tfx, "→  " + bottom, size=11.5, bold=True, italic=True, color=acc, first=True)
    xx += 4.03
rect(s, 0.75, 5.78, 11.85, 0.95, NAVY)
tf = tb(s, 0.98, 5.9, 11.4, 0.75, anchor=MSO_ANCHOR.MIDDLE)
para(tf, [("Gap: ", True, ORANGE),
          ("no study scores peak onsets in a single home under one alert rule, measures warning lead time with uncertainty, "
           "and tests whether the answers transfer to recent multi-house data. We also add a lead-time label and compare both routes under the same protocol.", False, WHITE)],
     size=12.5, first=True, spacing=1.06)
notes(s, "Prior work either improves forecasts at peaks, or studies alerts at office or utility scale, or compares classifiers and regressors for appliance state. "
         "None of them scores peak onsets in a single household with an explicit alert rule, lead time and uncertainty. "
         "That gap is what this project fills, and the Swiss data let us test transfer.")

# ================================================================== 4. Two datasets
s = slide(WHITE)
footer(s)
header(s, "Two datasets, one protocol", "An old single house with sub-meters, and twenty recent houses with one meter.")
rows = [
    ["Location", "Sceaux, near Paris, France", "Canton of Zurich, Switzerland"],
    ["Period", "December 2006 – November 2010", "January 2023 – December 2024"],
    ["Resolution", "1 minute, averaged to 15-minute means", "15-minute energy values"],
    ["Households", "1 (UCI benchmark)", "2,447 installations; 20 selected (10 + 10)"],
    ["Inputs", "Active/reactive power, voltage, current, 3 sub-meters", "Active and reactive energy only; no sub-meters"],
    ["Peak level τ", "2.61 kW (90th percentile of 2007–2008)", "Per house, 90th percentile of 2023: 0.88–5.63 kW"],
    ["Splits", "Train 2007–08 · Val 2009 · Test Jan–Nov 2010", "Train 2023 · Val Jan–Jun 2024 · Test Jul–Dec 2024"],
    ["Test peaks", "646 onsets (1.96 per day)", "8,701 onsets in 20 houses"],
    ["Features / models", "51 features / 9 models", "40 features / 7 models"],
]
ptable(s, 0.75, 1.62, 11.85, [1.85, 4.85, 5.15], rows, header=["", "UCI household data [1]", "Swiss smart-meter data [2]"],
       font=11, row_h=0.4, head_h=0.4, bold_first_col=True)
tf = tb(s, 0.75, 6.12, 11.85, 0.75)
bullets(tf, [("Common protocol: ", "15-minute intervals, q = 0.90 peak level, 60-minute alert window, chronological splits, thresholds fixed before test."),
             ("Why add the Swiss data: ", "recent period, many houses, and no sub-meter information — the setting of a real single-meter home.")],
        size=12, gap=3, first=True)
notes(s, "The first dataset is the familiar UCI house: one minute data, sub-meters, voltage, current, and only one household. "
         "The second is the Swiss dataset published in 2026 on Zenodo: 2,447 installations in 2023 to 2024 at 15-minute resolution. "
         "From it we selected 20 single-family homes in two groups of ten, with and without an electric water heater. "
         "The Swiss data have no sub-meters, so they also test how much a single-meter home loses. Both use the same protocol.")

# ================================================================== 5. Peak events
s = slide(WHITE)
footer(s)
header(s, "Peak events and the alert rule", "A peak is scored once, at its onset. An ongoing peak earns no credit.")
pic(s, "fig01_alert_timing.png", 0.75, 1.62, 7.55)
tf = tb(s, 8.62, 1.62, 4.0, 4.7)
para(tf, "Definitions", size=14, bold=True, color=NAVY, first=True, after=6)
items = [
    ("High interval: ", "p_t > τ, where τ is the 90th percentile of the training load."),
    ("Armed: ", "the last hour (4 intervals) was not high."),
    ("Onset o_t: ", "the first high interval after an armed one."),
    ("Alert: ", "sent at the end of t, covers t+1 … t+4 (60 min); at most one per hour, windows never overlap."),
    ("Lead time: ", "L = 15·(s − t − 1) minutes, from the alert to the peak start."),
    ("Metrics: ", "event precision, recall, missed peaks, share flagged ≥15 and ≥30 min ahead, alerts per day."),
]
bullets(tf, items, size=12.2, gap=6)
tf = tb(s, 0.75, 5.55, 7.55, 1.1)
para(tf, "Why an event view: an interval-by-interval score rewards predicting high load inside a peak that is already under way. "
         "And a miss at 0 minutes is not the same warning as a miss 45 minutes ahead.",
     size=12, italic=True, color=MUTED, first=True, spacing=1.08)
notes(s, "A peak is an interval above tau after a quiet hour. Once load is high, an alert brings no new information, so only the onset is scored. "
         "The alert system stays armed only after the quiet time, sends at most one alert per hour, and each alert covers the next 60 minutes. "
         "Lead time runs from the end of the alert interval to the start of the peak. "
         "Precision and recall are event-level, and we report how many onsets are flagged 15 or 30 minutes ahead.")

# ================================================================== 6. One day
s = slide(WHITE)
footer(s)
header(s, "One test day: 23 March 2010", "A single day shows every outcome we count.")
pic(s, "fig03_test_day.png", 0.75, 1.62, 7.6)
outs = [
    (GREEN, "08:15 alert → onset 08:30", "Lead 0 minutes: the alert arrives at the interval directly before the peak."),
    (BLUE, "14:15 alert → onset 15:15", "Lead 45 minutes: the longest notice the 60-minute window allows."),
    (RED, "19:30 onset — missed", "Load jumps from a quiet evening straight above τ, with no sign in advance."),
    (MUTED, "22:30 alert — false", "No onset in the following hour."),
]
yy = 1.70
for col, head, body in outs:
    rect(s, 8.65, yy, 0.11, 0.92, col)
    tf = tb(s, 8.92, yy, 3.68, 0.95)
    para(tf, head, size=13, bold=True, color=NAVY, first=True, after=2)
    para(tf, body, size=11.5, color=TEXT, spacing=1.05)
    yy += 1.1
tf = tb(s, 8.65, 6.25, 3.95, 0.6)
para(tf, "LightGBM forecast, tuned threshold 2.28 kW. Four onsets and six alerts on 1 July 2024 in a Swiss house give the same picture.",
     size=11, italic=True, color=MUTED, first=True, spacing=1.05)
notes(s, "This is one real test day from the UCI house. Three alerts were sent: one directly before the 08:30 onset, giving zero lead time; "
         "one 45 minutes before the 15:15 onset; and one false alarm at 22:30. The 19:30 onset was missed because load jumped from a quiet evening. "
         "This mix of early, last-minute, missed and false alerts is exactly what the metrics count.")

# ================================================================== 7. Two routes & features
s = slide(WHITE)
footer(s)
header(s, "Two routes from data to an alert", "Both routes share the features, the peak definition and the alert rule; only the score differs.")
tf = card(s, 0.75, 1.6, 5.75, 2.25, "Forecast route",
          [("Predict p_{t+h} for h = 1…4 → ", "alert score s_t = max(ŷ_{t,1}, …, ŷ_{t,4}) in kW → alert if s_t ≥ θ."),
           "Models: persistence, Ridge, LightGBM mean, LightGBM 90% quantile."],
          accent=BLUE, body_size=12.2)
tf = card(s, 6.85, 1.6, 5.75, 2.25, "Classification route",
          [("Predict the peak label → ", "P(peak in t+1…t+4 | x_t) or P(peak at ≥15 min | x_t) → alert if probability ≥ θ."),
           "Models: climatology, logistic, MLP (64, 32), LightGBM classifier, lead-aware classifier."],
          accent=GREEN, body_size=12.2)
rect(s, 0.75, 4.05, 11.85, 1.5, PALE)
rect(s, 0.75, 4.05, 11.85, 0.06, NAVY)
tf = tb(s, 0.98, 4.2, 11.45, 1.3)
para(tf, "Features (51 UCI / 40 Swiss)", size=13.5, bold=True, color=NAVY, first=True, after=4)
para(tf, [("Recent load & ramps", True, TEXT), (" (current, 2 h back, 1 h and 4 h back, differences) · ", False, TEXT),
          ("rolling mean/max", True, TEXT), (" over 1 h, 4 h, 24 h · ", False, TEXT),
          ("sub-meters", True, TEXT), (" (UCI only, 6 features) · ", False, TEXT),
          ("voltage & reactive power", True, TEXT), (" (UCI only) · ", False, TEXT),
          ("within-interval shape", True, TEXT), (" (last minute, max minute, std) · ", False, TEXT),
          ("previous days", True, TEXT), (" (same clock time yesterday, 7 days ago, 7-day mean at each horizon) · ", False, TEXT),
          ("calendar", True, TEXT), (" (hour sin/cos, weekday, weekend, day of year)", False, TEXT)],
     size=11.8, spacing=1.07)
tf = tb(s, 0.75, 5.85, 11.85, 0.9)
bullets(tf, [("Leakage guard: ", "every feature is computed at the end of t from data up to t; a target window that would cross a split boundary is excluded; scalers, imputers and trees are fitted on training data only; Swiss calendar features use local Zurich time.")],
        size=11.8, first=True)
notes(s, "We compare two routes with identical features and rules. The forecast route predicts load in kW for four horizons and alerts on the maximum. "
         "The classification route predicts the peak probability directly, including a lead-aware label that ignores peaks starting in the next 15 minutes. "
         "The UCI model has 51 features in seven groups; the within-interval shape features and sub-meters exist only in the minute data. "
         "The Swiss model keeps 40 main-meter features. No feature ever reads the future.")

# ================================================================== 8. Splits & thresholds
s = slide(WHITE)
footer(s)
header(s, "Chronological splits and threshold selection", "Train → validation (threshold) → test. The test period is touched once per rule.")
bars = [
    ("Main", 1.62, [("Train 2007–2008\nfit → Sep–Dec early stop", 0.0, 5.0, LBLUE), ("Val 2009\nthreshold, 791 onsets", 5.0, 2.35, RGBColor(0xF2, 0xC4, 0x9B)), ("Test Jan–Nov 2010\n646 onsets", 7.35, 3.15, BLUE)]),
    ("Replay", 2.62, [("Train 2006–2007", 0.0, 5.0, LBLUE), ("Val 2008", 5.0, 2.35, RGBColor(0xF2, 0xC4, 0x9B)), ("Test 2009\n730 onsets", 7.35, 3.15, BLUE)]),
    ("Swiss", 3.62, [("Train 2023\nfit → Sep–Dec early stop", 0.0, 5.0, LBLUE), ("Val Jan–Jun 2024", 5.0, 2.35, RGBColor(0xF2, 0xC4, 0x9B)), ("Test Jul–Dec 2024\n8,701 onsets", 7.35, 3.15, BLUE)]),
]
for name, y, segs in bars:
    tf = tb(s, 0.75, y + 0.22, 0.9, 0.4)
    para(tf, name, size=12.5, bold=True, color=NAVY, first=True)
    for lab, dx, w, col in segs:
        sh = rect(s, 1.75 + dx, y, w - 0.04, 0.86, col)
        tf = sh.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = Inches(0.06)
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        lines = lab.split("\n")
        para(tf, lines[0], size=11.5, bold=True, color=WHITE if col in (BLUE, GREEN) else NAVY, first=True, align=PP_ALIGN.CENTER)
        if len(lines) > 1:
            para(tf, lines[1], size=9.5, color=WHITE if col == BLUE else NAVY, align=PP_ALIGN.CENTER)
rules = [
    ["Physical level", "θ = τ; alert when the forecast reaches the peak level", "2.61 kW (classifier: p = 0.5)"],
    ["Best event F1", "maximise event F1 on validation data", "2.28 kW"],
    ["Early warnings", "maximise F1 counting only onsets ≥15 min after the alert", "1.97 kW"],
    ["Budget", "maximise recall with ≤2 alerts per day on validation data", "2.45 kW"],
]
ptable(s, 0.75, 4.75, 7.7, [1.45, 4.35, 1.9], rules, header=["Rule", "Definition", "UCI threshold (best F1 model = LGBM forecast)"],
       font=10, row_h=0.36, head_h=0.38, bold_first_col=True)
tf = tb(s, 8.75, 4.72, 3.9, 2.1)
para(tf, "Protection against leakage", size=13, bold=True, color=NAVY, first=True, after=4)
bullets(tf, [
    "τ from training data only; no target window crosses a split boundary",
    "threshold fixed before the test period, then used for all bootstrap resamples",
    "Swiss thresholds chosen per house on its own validation half-year",
], size=11.3, gap=4)
notes(s, "All splits are chronological and target windows never cross a boundary. The main split trains to 2008, selects thresholds on 2009 and tests on 2010. "
         "The replay moves every boundary one year earlier. The Swiss split trains on 2023, validates on the first half of 2024 and tests on the second half. "
         "We compare four rules for choosing the threshold: the physical peak level, the best event F1, the best early-warning F1, and a budget of at most two alerts per day. "
         "The threshold is fixed on validation data and used once on the test period.")

# ================================================================== 9. Result 1
s = slide(WHITE)
footer(s)
header(s, "Result 1: the threshold is a policy",
       "Lowering θ from the peak level 2.61 kW to 2.28 kW finds 73.2% of 646 onsets instead of 54.2%, at a cost in precision.")
pic(s, "fig05_threshold_tradeoff.png", 0.75, 1.72, 7.25)
F = R["models"]["LightGBM forecast"]
rows = []
for lab, r in (("Peak level 2.61 kW", "fixed"), ("Best F1 2.28 kW", "f1"), ("Budget 2.45 kW", "budget"), ("Early 1.97 kW", "lead")):
    e = F[r]
    rows.append([lab, f"{e['precision']:.3f}", f"{e['recall']:.3f}", f"{e['f1']:.3f}", pct(e["recall15"]), f"{e['per_day']:.2f}"])
ptable(s, 8.3, 1.72, 4.3, [1.32, 0.62, 0.6, 0.6, 0.62, 0.54], rows,
       header=["LightGBM forecast", "P", "R", "F1", "≥15m", "/day"], font=9.5, row_h=0.33, head_h=0.45,
       bold_first_col=True)
tf = tb(s, 8.3, 3.95, 4.32, 2.4)
para(tf, "Tuned vs physical level (paired bootstrap)", size=12.5, bold=True, color=NAVY, first=True, after=5)
df = A["diff"]["LightGBM forecast f1 - LightGBM forecast fixed"]
for lab, k, unit in (("Recall", "recall", "pts"), ("Precision", "precision", "pts"), ("Flagged ≥15 min", "recall15", "pts"), ("Event F1", "f1", "")):
    m, lo, hi = df[k]
    if unit:
        para(tf, f"{lab}:  {100 * m:+.1f} pts  [{100 * lo:+.1f}, {100 * hi:+.1f}]", size=11.5, after=2)
    else:
        para(tf, f"{lab}:  {m:+.3f}  [{lo:+.3f}, {hi:+.3f}]", size=11.5, after=2)
para(tf, "Alerts 1.43 → 2.38 per day; false alerts 0.37 → 0.95. At the early threshold (1.97 kW): 3.62 alerts per day.", size=10.8, italic=True, color=MUTED, before=5, spacing=1.05)
tf = tb(s, 0.75, 6.15, 7.25, 0.75)
para(tf, "The same trained model moves from cautious to aggressive with one number. The F1 gain is modest (+0.034) and does not repeat in 2009 (+0.015 [−0.005, 0.036]); the gain in useful notice repeats (×2).",
     size=11, italic=True, color=MUTED, first=True, spacing=1.05)
notes(s, "With the physical peak level the forecast is cautious: precision 0.743, but only 54.2% of onsets found and 13.5% flagged 15 minutes ahead. "
         "A threshold tuned on 2009, 2.28 kW, finds 73.2% of onsets at precision 0.602; recall rises by 19 points and precision falls by 14, both clearly outside zero. "
         "Event F1 improves only slightly, from 0.627 to 0.661, but early warnings double and alerts grow from 1.4 to 2.4 per day. "
         "The early-warning rule and the budget rule show the two ends of the dial.")

# ================================================================== 10. Result 2
s = slide(WHITE)
footer(s)
header(s, "Result 2: forecast or classifier?", "On 2010 the two routes are equivalent on event F1; in the 2009 replay the forecast leads by 0.045. Gradient boosting beats linear models in both.")
pic(s, "fig06_model_comparison.png", 0.75, 1.65, 7.25)
tf = tb(s, 8.3, 1.68, 4.32, 5.0)
para(tf, "Test period, tuned F1 thresholds", size=13, bold=True, color=NAVY, first=True, after=6)
bullets(tf, [
    ("LightGBM forecast: ", "F1 0.661 [0.636, 0.685]; classifier 0.651 [0.620, 0.680]."),
    ("Difference: ", "+0.010 [−0.013, +0.033] — within noise on 2010. In 2009: +0.045 [0.028, 0.064]; classifier +8.5 pts early warnings."),
    ("Lead-aware classifier: ", "F1 0.553, but 34.5% of onsets flagged ≥15 min ahead instead of 24.5%."),
    ("Linear models: ", "logistic 0.519, Ridge 0.515, MLP 0.508."),
    ("Baselines: ", "persistence 0.397, climatology 0.305."),
    ("Gap to persistence: ", "+0.264 F1 [0.234, 0.293]."),
], size=12, gap=7)
tf = tb(s, 0.75, 6.2, 7.25, 0.6)
para(tf, "Climatology reaches 40.2% early warnings, but at 5.8 alerts per day and precision 0.204: a clock can warn early, it cannot keep quiet.",
     size=11.5, italic=True, color=MUTED, first=True)
notes(s, "Gradient boosting leads. On the 2010 test year the forecast and classifier versions cannot be separated: their F1 difference is 0.010 with an interval that crosses zero. "
         "In the 2009 replay the forecast has higher F1 by 0.045 and the classifier flags 8.5 points more onsets early. On 2010 the forecast finds about six points more onsets, the classifier is slightly more precise. "
         "The lead-aware classifier buys 10 points of early warnings but loses almost 10 points of F1, so it moves along the trade-off curve. "
         "Simple baselines are clearly worse, although climatology warns early too, at the price of six alerts a day.")

# ================================================================== 11. Result 3
s = slide(WHITE)
footer(s)
header(s, "Result 3: most warnings come at the last moment",
       "27.7% of onsets are flagged 15 minutes ahead; 45.5% only at the last interval; 26.8% are missed.")
pic(s, "fig07_lead_distribution.png", 0.75, 1.62, 6.55)
pic(s, "fig08_missed_peaks.png", 7.55, 1.78, 5.05)
hline(s, 0.75, 4.98, 11.85, color=RGBColor(0xC9, 0xCF, 0xD6))
cards = [
    (GREEN, "Flagged ≥15 min ahead · 27.7%", "Starts from 2.11 kW, jumps 0.98 kW. Load builds over several appliances, so the rise is visible."),
    (ORANGE, "Flagged at 0 min · 45.5%", "Starts from 1.79 kW, jumps 1.42 kW. The signal arrives just in time for a controller, not for a person."),
    (RED, "Missed · 26.8%", "Starts from 1.46 kW, jumps 1.72 kW, lasts 30 min (median). One large appliance switched on in a quiet house."),
]
xx = 0.75
for col, head, body in cards:
    rect(s, xx, 5.15, 3.78, 1.45, PALE)
    rect(s, xx, 5.15, 0.09, 1.45, col)
    tf = tb(s, xx + 0.22, 5.25, 3.45, 1.3)
    para(tf, head, size=12.5, bold=True, color=NAVY, first=True, after=3)
    para(tf, body, size=11.2, color=TEXT, spacing=1.05)
    xx += 4.03
notes(s, "This is the core result on warning time. Of 646 onsets, 27.7% are flagged at least 15 minutes ahead and only 10.7% at least 30 minutes ahead. "
         "45.5% get an alert at zero minutes, directly before the peak, and 26.8% are missed. "
         "The right panel explains why: missed peaks start from the lowest base load and jump by 1.7 kW in one interval. "
         "Peaks flagged early start higher and rise less, because several appliances accumulate. "
         "The information about single-appliance peaks is simply not in the recent load.")

# ================================================================== 12. Features & ablation
s = slide(WHITE)
footer(s)
header(s, "What drives the alerts: sub-meters and the last minute",
       "Removing the sub-meters costs 0.12 of event F1 — close to what a single-meter house loses.")
pic(s, "fig10_ablation.png", 0.75, 1.7, 7.25)
tf = tb(s, 8.3, 1.68, 4.32, 5.0)
para(tf, "Top features by gain (LightGBM classifier)", size=12.5, bold=True, color=NAVY, first=True, after=4)
imp = R["importance"]
for k in ("plast", "pmax", "lag0", "s1", "wk_mean_h4", "hour"):
    para(tf, [("•  ", True, BLUE), (k, True, TEXT), (f" — {imp[k]:,.0f}".replace(",", " "), False, TEXT)], size=11.5, after=1)
para(tf, "Ablation: UCI event F1", size=12.5, bold=True, color=NAVY, before=10, after=4)
for k, v in (("All features", "0.641"), ("Without sub-meters", "0.520"), ("Without within-interval shape", "0.614"),
             ("Lagged load + calendar only", "0.434"), ("Lagged load only", "0.419"), ("Without voltage / reactive", "0.645")):
    para(tf, f"•  {k}: {v}", size=11.5, after=1)
para(tf, "Fewer, slower features raise the early-warning share (31.0% lag + calendar) but lower precision.", size=10.8, italic=True, color=MUTED, before=6, spacing=1.05)
tf = tb(s, 0.75, 6.2, 7.25, 0.6)
para(tf, "Prediction from the ablation: a main-meter 15-minute house should land near F1 0.52. The Swiss experiment tests this.",
     size=11.5, italic=True, color=MUTED, first=True)
notes(s, "The two within-interval shape features dominate: the last minute and the maximum minute of the interval. "
         "But the ablation shows that the sub-meter channels matter most as a group: without them F1 falls from 0.641 to 0.520. "
         "With lagged load and calendar only, F1 is 0.434, and early warnings are actually more frequent, at lower precision. "
         "This gives a clear prediction for a single-meter house, and the Swiss data let us test it.")

# ================================================================== 13. Robustness
s = slide(WHITE)
footer(s)
header(s, "Robustness: earlier year, seeds, feature set, definitions",
       "The ranking holds; F1 is stable across seeds, while recall and early warnings vary more.")
r3 = [
    ("Replay split (test 2009)", BLUE,
     [("Routes: ", "forecast F1 0.652 vs classifier 0.606, +0.045 [0.028, 0.064]; classifier +8.5 pts early (33.6% vs 25.1%)."),
      ("Tuning the threshold: ", "F1 +0.015 [\u22120.005, 0.036] \u2014 not confirmed; recall +13.5 and early +11.6 pts repeat."),
      "Ridge 0.517, persistence 0.417, climatology 0.338: ranking intact."]),
    ("Five random seeds", GREEN,
     [("LGBM forecast: ", "F1 0.658 (SD 0.002); recall 70.3% (66.3\u201373.2%); early 25.4% (22.3\u201327.7%)."),
      ("Classifier: ", "F1 0.643 \u00b1 0.008; lead-aware 0.548; MLP 0.517."),
      "Main run (seed 0) is at the favourable end for recall and early warnings."]),
    ("Sensitivity to setting", ORANGE,
     [("q = 0.85: ", "F1 0.654, 33.3% early; q = 0.95: F1 0.519, 22.2% early."),
      ("H = 30 min: ", "F1 0.613, 15.0% early."),
      ("H = 120 min: ", "F1 0.696, 47.1% early.")]),
]
xx = 0.75
for title, acc, items in r3:
    card(s, xx, 1.62, 3.78, 2.42, title, items, accent=acc, title_size=13, body_size=10.2)
    xx += 4.03
pic(s, "fig11_sensitivity.png", 0.75, 4.15, 7.25)
tf = tb(s, 8.3, 4.18, 4.32, 2.5)
para(tf, "How to read the tests", size=12.5, bold=True, color=NAVY, first=True, after=5)
bullets(tf, [
    ("Replay: ", "the ranking and the recall gain hold; the F1 gain of tuning and the route equivalence do not repeat."),
    ("Seeds: ", "F1 is stable; recall and early warnings span several points across runs."),
    ("Sensitivity: ", "rarer peaks are harder; a longer window raises early warnings because more onsets fall inside it."),
    ("Uncertainty: ", "95% intervals from 4,000 weekly block-bootstrap resamples."),
], size=10.4, gap=4)
notes(s, "We tested robustness four ways. In the replay split, with every date moved one year earlier, the model ranking is the same. "
         "Two claims do not repeat there: the forecast is better than the classifier by 0.045 of F1, and the classifier flags 8.5 points more onsets early; "
         "the F1 gain from tuning the threshold is only plus 0.015 with an interval that crosses zero, while the recall and early-warning gains repeat. "
         "With five random seeds the F1 is stable, SD 0.002 for the forecast, but recall ranges from 66 to 73 percent and early warnings from 22 to 28 percent; "
         "the main run is at the favourable end. Changing the peak quantile or the alert horizon moves the absolute level, but the ordering of models is stable. "
         "All intervals in the paper are 95% weekly block-bootstrap intervals from 4000 resamples.")

# ================================================================== 14. Swiss dataset
s = slide(WHITE)
footer(s)
header(s, "Second dataset: 20 Swiss houses, 2023–2024",
       "Recent 15-minute data, a single meter, and a water heater on utility ripple control in half of the houses.")
pic(s, "fig12_swiss_houses.png", 0.75, 1.62, 7.35)
tf = tb(s, 8.45, 1.62, 4.15, 3.6)
para(tf, "Selection", size=13, bold=True, color=NAVY, first=True, after=5)
steps = ["2,447 installations (495 single-family houses), Zenodo 2026, CC BY 4.0",
         "143 after excluding heat pumps, electric heating, EV, PV, pilot control and missing data",
         "81 with an electric water heater · 62 without",
         "10 + 10 houses: most complete records; without heater also τ ≥ 1 kW and ≥100 test onsets"]
for k, st in enumerate(steps):
    para(tf, [(f"{k + 1}   ", True, ORANGE), (st, False, TEXT)], size=11.3, after=4, spacing=1.05)
hline(s, 8.45, 5.05, 4.15, color=RGBColor(0xC9, 0xCF, 0xD6))
tf = tb(s, 8.45, 5.15, 4.15, 1.75)
para(tf, "Protocol per house", size=13, bold=True, color=NAVY, first=True, after=4)
para(tf, "τ = 90th percentile of that house in 2023 · 40 main-meter features · 7 models · thresholds on Jan–Jun 2024, test Jul–Dec 2024 · results per house, mean over houses and pooled.",
     size=11.3, spacing=1.06)
tf = tb(s, 0.75, 6.35, 7.35, 0.5)
para(tf, "Peak levels 0.88–5.63 kW; mean load 0.4–2.0 kW; 157–950 test onsets per house (0.8–5.2 per day). Group A is recognised by its regular water-heater plateaus.",
     size=11, italic=True, color=MUTED, first=True, spacing=1.05)
notes(s, "The second dataset is from Kaiser et al., 2026, on Zenodo. We select single-family houses without heat pumps, electric heating, EV chargers, PV or pilot control, "
         "and split them into two groups of ten: with and without an electric water heater. "
         "Panel a shows a day in house 167251: the ripple-controlled heater creates a plateau, four onsets, and all four were covered by alerts, three of them 45 minutes ahead. "
         "Panel b shows that peak levels and mean load differ by a factor of six between houses.")

# ================================================================== 15. Swiss results
s = slide(WHITE)
footer(s)
header(s, "Swiss houses: lower F1, huge spread, learned models still ahead",
       "Mean F1 0.60 with water heaters and 0.49 without, against 0.66 on the UCI house \u2014 close to the 0.52 predicted without sub-meters.")
pic(s, "fig13_swiss_f1.png", 0.75, 1.62, 5.62)
pic(s, "fig14_swiss_models.png", 6.72, 1.62, 5.88)
hline(s, 0.75, 4.98, 11.85, color=RGBColor(0xC9, 0xCF, 0xD6))
cols = [
    ("Pooled event F1", BLUE,
     ["A (water heater): classifier 0.613 \u00b7 forecast \u03b8=\u03c4 0.605 \u00b7 forecast tuned 0.544 \u00b7 persistence 0.321",
      "B (no heater): logistic 0.508 \u00b7 Ridge 0.500 \u00b7 forecast 0.485 \u00b7 classifier 0.482 \u00b7 persistence 0.384"]),
    ("Thresholds behave differently", ORANGE,
     ["In A the defaults win: classifier p=0.5 gives F1 0.638 at 1.83 alerts/day.",
      "Validation-tuned thresholds over-alert in houses 130663 and 132967 (9\u201314 alerts/day); \u03b8=\u03c4 sends zero alerts in 130663 and 132256."]),
    ("What transfers, and what does not", GREEN,
     ["Learned models beat persistence and climatology in pooled F1 in both groups.",
      "Not in every house: forecast is below persistence in 4 of 20 houses (199529, 132967, 142999, 132256) and below climatology in 152807.",
      "Early warnings 40\u201347% (vs 25\u201328% on UCI), at lower precision; per-house F1 0.17\u20130.95."]),
]
xx = 0.75
for head, col, items in cols:
    rect(s, xx, 5.12, 3.78, 1.62, PALE)
    rect(s, xx, 5.12, 0.09, 1.62, col)
    tf = tb(s, xx + 0.22, 5.19, 3.47, 1.52)
    para(tf, head, size=11.6, bold=True, color=NAVY, first=True, after=2)
    for it in items:
        para(tf, it, size=9.4, after=2, spacing=1.0)
    xx += 4.03
notes(s, "The Swiss experiment repeats the whole protocol per house. The qualitative ranking transfers in pooled form: learned models beat persistence and climatology in both groups. "
         "The advantage is not uniform by house: the forecast is below persistence in four of the twenty houses and below climatology in one. "
         "The level is lower than on the UCI house, 0.61 pooled with water heaters and 0.48 to 0.51 without, which is close to the 0.52 predicted by the sub-meter ablation. "
         "Early warnings are far more common, 40 to 47 percent, because scheduled water heaters and slower accumulation make peaks predictable; precision is lower. "
         "The spread between houses is huge, from 0.17 to 0.95. And the tuned thresholds, chosen on half a year, over-alerted in two houses, while the physical level sent no alerts in two others.")

# ================================================================== 16. Limitations
s = slide(WHITE)
footer(s)
header(s, "Limitations")
rows = [
    ["One UCI house, 2006–2010", "Fine-resolution numbers may not transfer; the Swiss data confirm only the coarse picture at 15 minutes."],
    ["20 Swiss houses, 10 + 10", "Selected by completeness and device set; SD of F1 is 0.16–0.19; not all Swiss homes."],
    ["Peak = 90th percentile + quiet hour", "A choice: at q = 0.85 F1 is 0.654, at q = 0.95 it is 0.519. A tariff or fuse limit would differ."],
    ["No weather, occupancy or appliance schedules", "Single-appliance peaks that start low and jump 1.72 kW stay hard to foresee."],
    ["One validation period per house", "After a seasonal shift a tuned threshold can sit too low and over-alert (Swiss group A)."],
    ["15-minute averages", "Short spikes are smoothed out, and lead time moves in 15-minute steps."],
    ["Offline evaluation", "We did not test whether residents act on alerts or how much peak load falls."],
]
ptable(s, 0.75, 1.6, 11.85, [4.45, 7.4], rows, header=["Limitation", "What it means for the findings"],
       font=12, row_h=0.62, head_h=0.42, bold_first_col=True)
notes(s, "The main limitation is data: one old house in fine resolution and twenty recent houses with one 15-minute meter. "
         "The peak definition is a choice, and the sensitivity analysis shows how much it matters. "
         "The Swiss tuned thresholds show that half a year of validation is a thin basis after a seasonal shift. "
         "And the evaluation is offline: we did not measure how residents react to an alert.")

# ================================================================== 17. Feedback and changes
s = slide(WHITE)
footer(s)
header(s, "Internal review: comment, change, location in the paper", "How each point of our own review of the first version was answered in the revised manuscript.")
rows = [
    ["Seed stability shown only for classifiers and MLP", "Added LightGBM forecast over 5 seeds: F1 0.658 (stable), recall 70.3% (66.3\u201373.2%), early 25.4%", "Sec. 6.7, Table 17, Abstract"],
    ["\u201cRoutes are equivalent\u201d does not hold in 2009", "Claim limited to 2010; replay reported: forecast +0.045 F1, classifier +8.5 pts early warnings", "Sec. 6.7, 8.1; Slides 10, 13, 18"],
    ["F1 gain of tuned threshold not confirmed in 2009", "Replay gain +0.015 [\u22120.005, 0.036] reported; recall and early-warning gains kept", "Sec. 6.7, 8.1; Slide 9"],
    ["\u201cLearned models beat baselines on all 20 houses\u201d", "Corrected to pooled group result; forecast below persistence in 4 houses, climatology in 1", "Sec. 7.6; Slides 15, 18"],
    ["Highlights: threshold \u201cmore important than model family\u201d", "Reworded: tuning adds 0.034 F1; boosting adds 0.12\u20130.15 (forecast), the classifier 0.07\u20130.14", "Highlights, Sec. 8.1"],
    ["Numeric and wording errors (8.1, 7.4, 7.3, 6.6, 8.5, 5.1)", "All checked against the result files and corrected", "Sec. 5.1, 6.6, 7.3, 7.4, 8.1, 8.5, 9.2"],
    ["Table notes 1 and 9; Tables 26 and 28; reference [2]", "Section 7, fitting and stopping blocks, p = 0.5 for classifiers, per-house group B table, full author names", "Tables 1, 9, 26, 28; Ref. [2]"],
    ["Equations (2) and (18), wk_mean, code backticks", "Equations rewritten and the Word build now sets code in monospace", "Sec. 3.2, 4.1, 4.4, 5.4"],
    ["AI-use disclosure missing", "Added Use of AI Tools statement; authors checked all output and take full responsibility", "Declarations"],
]
ptable(s, 0.75, 1.55, 11.85, [3.55, 5.25, 3.05], rows,
       header=["Comment", "What we changed", "Where in the paper"], font=9.1, row_h=0.49, head_h=0.36)
notes(s, "This slide lists the points from our own internal review of the first version, not a journal review, and what was done about each one. "
         "The main scientific corrections are three: the seed check now includes the LightGBM forecast, the equivalence of the two routes is limited to the 2010 test year, "
         "and the gain in F1 from tuning the threshold is reported as not confirmed in 2009. "
         "For the Swiss houses, the claim is limited to pooled group results, because the forecast loses to persistence in four houses and to climatology in one. "
         "The Highlights wording, the remaining numbers, the table notes, the formatting and the AI-use disclosure were also corrected; the last column gives the section.")

# ================================================================== 18. Conclusions
s = slide(WHITE)
footer(s)
header(s, "Conclusions", "Answer: a one-hour forecast gives useful notice of peak onsets \u2014 more often with tuned thresholds and predictable loads, rarely at 30+ minutes.")
concl = [
    ("1", "The threshold is a policy.", "\u03b8 2.61 \u2192 2.28 kW: recall 54.2% \u2192 73.2%, precision 74.3% \u2192 60.2%, early warnings 13.5% \u2192 27.7%. Event F1 gain is modest (0.627 \u2192 0.661) and not confirmed in 2009.", BLUE),
    ("2", "The route is not the issue on 2010.", "LightGBM forecast 0.661 vs classifier 0.651 [\u22120.013, +0.033]; in 2009 the forecast leads (+0.045). Lead-aware label buys early warnings (34.5%) and loses F1 (0.553).", GREEN),
    ("3", "Time is the bottleneck.", "45.5% of onsets flagged at 0 min, 26.8% missed. Missed peaks start from 1.46 kW and jump 1.72 kW in one interval.", ORANGE),
    ("4", "Transfer is partial.", "Learned models beat the baselines in pooled F1 on 20 Swiss houses; F1 0.60 / 0.49; 40\u201347% early warnings; calibrate and monitor per household.", NAVY),
]
xx = 0.75
for num, head, body, col in concl:
    rect(s, xx, 1.68, 2.85, 3.55, PALE)
    rect(s, xx, 1.68, 2.85, 0.07, col)
    tf = tb(s, xx + 0.2, 1.88, 2.45, 3.2)
    para(tf, num, size=26, bold=True, color=col, first=True, after=2)
    para(tf, head, size=13.5, bold=True, color=NAVY, after=6, spacing=1.02)
    para(tf, body, size=11.4, color=TEXT, spacing=1.06)
    xx += 3.0
rect(s, 0.75, 5.55, 11.85, 1.15, NAVY)
tf = tb(s, 1.0, 5.68, 11.4, 0.95, anchor=MSO_ANCHOR.MIDDLE)
para(tf, [("Practical message: ", True, ORANGE),
          ("judge alerts as events; treat the threshold as a policy; prefer gradient boosting; expect mean forecasts to be low at peaks; calibrate and monitor per home.", False, WHITE)],
     size=13, first=True)
para(tf, [("Future work: ", True, LBLUE),
          ("weather, occupancy and appliance schedules; per-house calibration; testing alerts with residents.", False, PALEBLUE)],
     size=12, before=3)
notes(s, "To conclude. First, the threshold is a policy: it moves recall by 19 points and doubles good warnings, while the F1 gain is small and not confirmed in 2009. "
         "Second, on the 2010 test year the forecast and classification routes are equivalent, but in 2009 the forecast leads by 0.045 of F1; the lead-aware label trades F1 for earlier warnings. "
         "Third, time is the bottleneck: most detected peaks are flagged at the last interval, and a quarter is missed because a single appliance switches on. "
         "Fourth, transfer is partial: learned models beat the baselines in pooled F1 on twenty Swiss houses, the level is lower, early warnings are more frequent, and calibration must be per house.")

# ================================================================== 19. References
s = slide(WHITE)
footer(s)
header(s, "References (selected)", "Full list of 50 references is in the manuscript.")
keys = ["hebrail", "kaiser2026", "komatsu2020", "nathan2026", "gilbert2023", "jiangj2021", "inala2025", "xia2024", "moon2020", "fu2022", "harikrishnan2025", "botman2025"]
tf = tb(s, 0.75, 1.6, 11.85, 5.2)
for i, k in enumerate(keys):
    txt = REFS[k]["text"]
    para(tf, [(f"[{i + 1}]  ", True, NAVY), (txt, False, TEXT)], size=9.8, first=(i == 0), after=3.5, spacing=1.0)
notes(s, "These are the twelve references used on the slides. The manuscript cites 50 sources, of which 38 are peer-reviewed journal articles published from 2021 onward.")

prs.save(OUT)
print("wrote", OUT, "slides:", len(prs.slides._sldIdLst))
