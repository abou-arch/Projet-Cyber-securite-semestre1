"""Builds the English defense deck, rapport/soutenance_EN.pptx, from the project's results.

Needs python-pptx (pip install python-pptx) and pandas. Run from the project root, after
figures_en.py (the 3 pictures) and scripts.export_demo (the famous-malware slide):

    python rapport/soutenance/build_pptx.py
"""
import json
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
R = REPO / "results"
FIGS = HERE / "figures"
OUT = REPO / "rapport" / "soutenance_EN.pptx"

DARK = RGBColor(0x14, 0x21, 0x3D)
LIGHT = RGBColor(0xFA, 0xFA, 0xF7)
ALT = RGBColor(0xEA, 0xEF, 0xF5)
INK = RGBColor(0x3D, 0x4A, 0x5E)
MUTED = RGBColor(0x5B, 0x66, 0x78)
ACCENT = RGBColor(0xB0, 0x4A, 0x15)
SOFT = RGBColor(0xF2, 0xA6, 0x5A)
ONDARK = RGBColor(0xC9, 0xD3, 0xE3)
VIOLET = RGBColor(0x7B, 0x5B, 0xC4)
GOLD = RGBColor(0xC9, 0xA2, 0x27)
WHITE = RGBColor(0xFD, 0xFD, 0xFB)
HEAD = BODY = "Calibri"
TOTAL = 15

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]


def bg(slide, color):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = color


def text(slide, x, y, w, h, runs, size=20, color=INK, bold=False, align=PP_ALIGN.LEFT, font=BODY,
         anchor=MSO_ANCHOR.TOP, spacing=6):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, para in enumerate([runs] if isinstance(runs, str) else runs):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(spacing)
        r = p.add_run()
        r.text = para
        r.font.size, r.font.bold, r.font.name = Pt(size), bold, font
        r.font.color.rgb = color
    return box


def rect(slide, x, y, w, h, color, shape=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid(); s.fill.fore_color.rgb = color; s.line.fill.background()
    return s


def title(slide, words, color=DARK, eyebrow=None, eyebrow_color=ACCENT):
    if eyebrow:
        text(slide, 0.7, 0.45, 11.9, 0.4, eyebrow.upper(), size=14, color=eyebrow_color, bold=True)
    text(slide, 0.7, 0.8, 11.9, 1.0, words, size=34, color=color, bold=True, font=HEAD)


def footer(slide, n, color=MUTED):
    text(slide, 0.7, 6.95, 8, 0.3, "Malware family classification · EMBER2024", size=11, color=color)
    text(slide, 11.6, 6.95, 1.0, 0.3, f"{n} / {TOTAL}", size=11, color=color, align=PP_ALIGN.RIGHT)


def notes(slide, words):
    slide.notes_slide.notes_text_frame.text = words


def stat(slide, x, y, w, number, label, ncolor=ACCENT, lcolor=INK, nsize=44):
    text(slide, x, y, w, 0.8, number, size=nsize, color=ncolor, bold=True, font=HEAD)
    text(slide, x, y + (0.8 if nsize < 50 else 1.1), w, 0.9, label, size=16, color=lcolor)


def card(slide, x, y, w, h, head, body):
    rect(slide, x, y, w, h, WHITE)
    rect(slide, x, y, w, 0.08, ACCENT)
    text(slide, x + 0.3, y + 0.35, w - 0.6, 0.5, head, size=20, color=DARK, bold=True, font=HEAD)
    text(slide, x + 0.3, y + 0.95, w - 0.6, h - 1.1, body, size=16, color=INK)


def picture(slide, name, x, y, w=None, h=None):
    kw = {"width": Inches(w)} if w else {"height": Inches(h)}
    return slide.shapes.add_picture(str(FIGS / f"{name}.png"), Inches(x), Inches(y), **kw)


def takeaway(slide, x, y, w, words):
    rect(slide, x, y, 0.07, 0.9, ACCENT)
    text(slide, x + 0.25, y, w - 0.25, 0.9, words, size=17, color=DARK, bold=True, anchor=MSO_ANCHOR.MIDDLE)


def table(slide, x, y, w, h, header, rows, widths, size=18):
    tbl = slide.shapes.add_table(len(rows) + 1, len(header), Inches(x), Inches(y), Inches(w), Inches(h)).table
    for j, width in enumerate(widths):
        tbl.columns[j].width = Inches(width)
    for i, row in enumerate([header, *rows]):
        for j, value in enumerate(row):
            c = tbl.cell(i, j)
            c.text = value
            c.fill.solid()
            c.fill.fore_color.rgb = DARK if i == 0 else (LIGHT if i % 2 else WHITE)
            r = c.text_frame.paragraphs[0].runs[0]
            r.font.size = Pt(size if i else size - 2); r.font.bold = i == 0; r.font.name = BODY
            r.font.color.rgb = LIGHT if i == 0 else INK
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
    return tbl


n = 0


def new_slide(color):
    global n
    n += 1
    s = prs.slides.add_slide(BLANK)
    bg(s, color)
    return s


# 1. Cover
s = new_slide(DARK)
rect(s, 0.7, 1.6, 1.1, 0.08, SOFT)
text(s, 0.7, 1.95, 11.5, 0.4, "CYBERSECURITY PROJECT · SEMESTER 1", size=14, color=SOFT, bold=True)
text(s, 0.7, 2.4, 11.5, 1.8, "Which malware family is this file?", size=54, color=LIGHT, bold=True, font=HEAD)
text(s, 0.7, 3.75, 11.5, 0.6, "Sorting Windows malware into families from static features (EMBER2024)",
     size=22, color=ONDARK)
text(s, 0.7, 5.2, 11.5, 0.5, "Abou · Bryce · Kenneth", size=22, color=LIGHT, bold=True)
notes(s, "Hello, we are Abou, Bryce and Kenneth. Our project asks a simple question: when we have a malicious "
         "Windows file, can a model tell which family it belongs to, just from features extracted from the file? "
         "I'll present the problem and the data, Bryce the model and its results, and Kenneth what the model looks at.")

# 2. The question
s = new_slide(ALT)
title(s, "Knowing the family tells the analyst what to do", eyebrow="The question")
card(s, 0.7, 2.3, 3.8, 2.6, "What it does", "Each family has its own behaviour: stealing data, asking for a ransom, "
     "opening a backdoor.")
card(s, 4.77, 2.3, 3.8, 2.6, "How urgent it is", "A dangerous family that is already known gets handled first.")
card(s, 8.83, 2.3, 3.8, 2.6, "Who is behind it", "Files from the same family often come from the same campaign.")
text(s, 0.7, 5.3, 11.9, 1.0, "Our goal: predict the family of a file with scikit-learn, without ever running the file.",
     size=20, color=DARK, bold=True)
footer(s, n)
notes(s, "Most malware is a variant of a small number of families. Once an analyst knows the family, they know what "
         "the malware does, how urgent it is, and whether it belongs to an ongoing campaign. We wanted a model that "
         "gives this answer automatically. We never run the files: we only use features that were extracted from them "
         "beforehand, which is safe and fast.")

# 3. The data
s = new_slide(LIGHT)
title(s, "10 families, one year to learn, three months to test", eyebrow="The data")
picture(s, "en_counts", 0.7, 1.9, w=7.4)
stat(s, 8.6, 2.0, 4.0, "100,000", "training files, 10,000 per family")
stat(s, 8.6, 3.6, 4.0, "30,948", "test files, from the three months after training")
takeaway(s, 8.6, 5.3, 4.0, "Some families almost vanish in the test set: only 9 sinowal files.")
footer(s, n)
notes(s, "We use EMBER2024, a public dataset where each Windows file is already turned into 2,568 numbers: its size, "
         "its header fields, the functions it imports, and so on. We kept the 10 most common families. For training we "
         "took 10,000 files per family. The test set comes from the three months after the training period, so it "
         "looks like real life: lots of berbew, and only 9 sinowal files. Because of that, we report the F1 macro, a "
         "score where every family counts the same, small or large.")

# 4. Two problems in the data
s = new_slide(LIGHT)
title(s, "We fixed two problems in the data first", eyebrow="Data quality")
card(s, 0.7, 2.0, 5.2, 2.0, "Every file was listed twice",
     "The test set had 49,658 rows for 30,190 different files. We kept one row per file.")
card(s, 0.7, 4.25, 5.2, 2.3, "Some labels are vague",
     "wacatac is a generic antivirus name. Its labels have a median confidence of 0.13 out of 1.")
picture(s, "en_confidence", 6.3, 2.0, w=6.4)
footer(s, n)
notes(s, "Before training, we checked the data and found two problems. First, every file appeared twice in the "
         "archives. Without fixing that, small families would have counted double. We kept one row per file and made "
         "sure no test file was also in the training set. Second, labels are not all equally reliable. Each label comes "
         "with a confidence score. For most families it is high, but wacatac is a catch-all name that antivirus tools "
         "give to many different files. We will see it again when we look at the errors.")

# 5. How we trained
s = new_slide(ALT)
title(s, "We chose the model on recent data and tested it once", eyebrow="Method")
for x, w, c, label in [(0.7, 6.2, DARK, "Training: oldest 85%"), (7.0, 1.4, ACCENT, "Check: 15%"),
                       (8.55, 4.1, MUTED, "Test: 3 later months")]:
    b = rect(s, x, 2.2, w, 0.8, c, MSO_SHAPE.ROUNDED_RECTANGLE)
    tf = b.text_frame; tf.text = label
    r = tf.paragraphs[0].runs[0]; r.font.size = Pt(16); r.font.bold = True; r.font.color.rgb = LIGHT
    r.font.name = BODY
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
text(s, 0.7, 3.15, 12, 0.4, "Time goes from left to right.", size=14, color=MUTED)
card(s, 0.7, 3.9, 3.8, 2.6, "1. Try 6 models", "Random forests, gradient boosting and LightGBM, plus a dummy baseline.")
card(s, 4.77, 3.9, 3.8, 2.6, "2. Keep the best", "We compare them on the most recent training weeks.")
card(s, 8.83, 3.9, 3.8, 2.6, "3. Test once", "The chosen model is retrained on all the data, then scored on the test set.")
footer(s, n)
notes(s, "Malware changes over time, so we never tested on randomly mixed data, which would make the model look "
         "better than it is. We trained six models on the oldest 85% of the training data and compared them on the "
         "most recent 15%. The winner, HistGradientBoosting, was then retrained on everything and scored only once on "
         "the test set, which nobody had looked at before.")

# 6. Results
s = new_slide(DARK)
title(s, "The model gets 98% of the files right", color=LIGHT, eyebrow="Results", eyebrow_color=SOFT)
stat(s, 0.7, 2.4, 3.8, "98.2%", "of test files get the right family (accuracy)", ncolor=LIGHT, lcolor=ONDARK, nsize=60)
stat(s, 4.77, 2.4, 3.8, "0.917", "F1 macro, where every family counts the same", ncolor=SOFT, lcolor=ONDARK, nsize=60)
stat(s, 8.83, 2.4, 3.8, "0.966", "F1 macro without sinowal, which has only 9 test files", ncolor=LIGHT, lcolor=ONDARK,
     nsize=60)
text(s, 0.7, 5.0, 11.9, 0.8, "Best model: HistGradientBoosting from scikit-learn. Retrained with 3 other random seeds, "
     "the score stays at 0.918 ± 0.004.", size=18, color=ONDARK)
footer(s, n, color=ONDARK)
notes(s, "Here are the results on the test set. The model finds the right family for 98.2% of the files. The F1 macro "
         "is 0.917. Most of the gap comes from sinowal: the model only recognised 5 of its 9 test files, and with so "
         "few files one mistake costs a lot. Without sinowal, the F1 macro is 0.966. We retrained with three other "
         "random seeds and got the same score, so it is not luck.")

# 7. Errors
s = new_slide(LIGHT)
title(s, "Almost every mistake involves wacatac", eyebrow="Errors")
picture(s, "en_confusion", 0.7, 1.75, h=5.05)
stat(s, 7.2, 2.0, 5.4, "545 of 561", "mistakes have wacatac as the true or the predicted family")
text(s, 7.2, 3.8, 5.4, 1.2, "The most common one: 91 expiro files predicted as wacatac.", size=18, color=INK)
takeaway(s, 7.2, 5.0, 5.4, "wacatac is the vague label from slide 4, so some of these mistakes are labelling problems.")
footer(s, n)
notes(s, "This table shows, for each real family, what the model predicted. The diagonal is the right answers, and it "
         "is almost full. The mistakes are nearly all in one column: wacatac. 545 of the 561 mistakes involve it. "
         "Remember, wacatac is a vague name given by antivirus tools, so when the model says wacatac for an expiro "
         "file, it is not always clear whether the model or the label is wrong.")

# 8. Over time
week = pd.read_csv(R / "score_par_semaine.csv")
s = new_slide(LIGHT)
title(s, "The score holds over the three test months", eyebrow="Over time")
cd = CategoryChartData()
cd.categories = [pd.Timestamp(w).strftime("%d %b") for w in week.semaine]
cd.add_series("Accuracy", [round(v, 3) for v in week.accuracy])
cd.add_series("F1 macro", [round(v, 3) for v in week.f1_macro])
ch = s.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(0.7), Inches(1.9), Inches(8.0), Inches(4.8), cd).chart
ch.has_legend = True; ch.legend.position = XL_LEGEND_POSITION.BOTTOM; ch.legend.include_in_layout = False
ch.legend.font.size = Pt(14)
va = ch.value_axis; va.minimum_scale, va.maximum_scale = 0.8, 1.0; va.tick_labels.font.size = Pt(12)
va.major_gridlines.format.line.color.rgb = RGBColor(0xDD, 0xE2, 0xEA)
ch.category_axis.tick_labels.font.size = Pt(11)
for series, color in zip(ch.plots[0].series, (GOLD, VIOLET)):
    series.format.line.color.rgb = color; series.format.line.width = Pt(2.5)
    series.marker.format.fill.solid(); series.marker.format.fill.fore_color.rgb = color
    series.marker.format.line.color.rgb = color; series.smooth = False
stat(s, 9.1, 2.0, 3.6, "~98%", "accuracy every week")
text(s, 9.1, 3.8, 3.6, 1.6, "The two dips in F1 come from weeks where a small family has only a few files.",
     size=17, color=INK)
footer(s, n)
notes(s, "We also scored the model week by week on the test period. Accuracy stays around 98% every week. The F1 macro "
         "dips twice, but those are weeks where a small family has only one or a few files, so a single mistake moves "
         "the score a lot. On the families with at least 20 files a week, the score stays between 0.96 and 0.985. "
         "So we see no real drop over three months.")

# 9. What the model looks at
groups = pd.read_csv(R / "importances_groupes.csv").head(6)
names = {"header": "File header", "imports": "Imported functions", "datadirectories": "Data directories",
         "section": "Sections", "pefilewarnings": "Format warnings", "strings": "Text strings"}
s = new_slide(ALT)
title(s, "The file header matters most", eyebrow="What the model looks at")
cd = CategoryChartData()
cd.categories = [names[g] for g in groups.group][::-1]
cd.add_series("Drop in F1 macro", [round(v, 3) for v in groups.perm_f1_drop_mean][::-1])
ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.7), Inches(1.9), Inches(7.6), Inches(4.8), cd).chart
ch.has_legend = False
plot = ch.plots[0]; plot.gap_width = 60; plot.has_data_labels = True
plot.data_labels.font.size = Pt(13); plot.data_labels.number_format = "0.00"
plot.data_labels.number_format_is_linked = False; plot.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
plot.series[0].format.fill.solid(); plot.series[0].format.fill.fore_color.rgb = VIOLET
ch.category_axis.tick_labels.font.size = Pt(14)
ch.value_axis.visible = False; ch.value_axis.has_major_gridlines = False
text(s, 8.7, 2.0, 3.9, 2.4, "We shuffle one group of features at a time and watch how much the score drops.",
     size=17, color=INK)
takeaway(s, 8.7, 3.6, 3.9, "Shuffling the 74 header fields costs 0.32 of F1 macro.")
text(s, 8.7, 4.8, 3.9, 1.6, "These fields describe how the file was built: linker version, stack size, checksum.",
     size=16, color=INK)
footer(s, n)
notes(s, "To see what the model relies on, Kenneth shuffled one group of features at a time on the test set and "
         "measured how much the score dropped. If the score falls a lot, the model needed that group. The file header "
         "comes far ahead: shuffling its 74 fields drops the F1 macro by 0.32. Next come the imported functions. "
         "The header fields describe how the file was built, for example the linker version and the stack size, "
         "and each family tends to be built with its own tools. Retraining without any single group costs at most "
         "0.02, so the other groups carry the same information in a different form.")

# 10. Each family has its own clue
s = new_slide(ALT)
title(s, "Each family is recognised by a different clue", eyebrow="What the model looks at")
table(s, 0.7, 2.0, 11.9, 3.4, ("Family", "Main clue", "Share of the decision"),
      [("berbew, glupteba", "the file header", "97% and 66%"),
       ("sfone", "the functions it imports", "82%"),
       ("grandoreiro", "its data directories", "49%"),
       ("cosmu, flystudio", "imports and compiler details", "72% and 42%")], (3.6, 5.3, 3.0))
takeaway(s, 0.7, 5.75, 11.9, "These clues match the differences we saw between families when we explored the data.")
footer(s, n)
notes(s, "Kenneth also used SHAP, a method that splits each decision of the model into the part due to each feature. "
         "Added up per family, it shows that the model uses a different clue for each one. berbew and glupteba are "
         "recognised mostly by their header. sfone almost only by the functions it imports. grandoreiro, a tiny "
         "program with no imports, by its data directories. One thing to keep in mind: the model recognises how a "
         "file was built, its linker version for berbew for example, and it does not see what the file does. "
         "The errors make sense too: glupteba files usually "
         "reserve a 16 MB stack, and the 65 glupteba files classed as wacatac have an ordinary 1 MB stack.")

# 11. Famous malware demo
demo = json.loads((REPO / "docs" / "data" / "demo.json").read_text(encoding="utf-8"))
famous_text = {"glupteba": "botnet that Google disrupted in 2021", "upatre": "downloader for banking trojans "
               "(Dyre, GameOver Zeus)", "sinowal": "banking trojan hidden in the boot sector",
               "expiro": "virus that infects other programs", "berbew": "backdoor that steals passwords"}
rows = []
for item in [i for i in demo.get("celebres", []) if i.get("connue", True)]:
    k = max(range(len(item["proba"])), key=lambda j: item["proba"][j])
    p = item["proba"][k]
    rows.append((item["nom"].split(" (")[0], famous_text.get(item["famille"], ""),
                 f"{demo['familles'][k]}, {'> 99.9' if p >= 0.999 else f'{100 * p:.1f}'}%"))
s = new_slide(LIGHT)
title(s, "Demo: five famous malware samples", eyebrow="Live demo")
table(s, 0.7, 1.9, 11.9, 3.6, ("Malware", "Known for", "Model's answer"), rows, (2.6, 6.3, 3.0), size=17)
takeaway(s, 0.7, 5.75, 11.9, "Real files from the test set. We only load their features: the files are never "
         "downloaded or run.")
footer(s, n)
notes(s, "Now a short demo. We picked one real sample from five well-known families, all from our test set. In the "
         "demo page, the Famous malware buttons load the sample's static data: its size, number of sections, imported "
         "functions, and the date written in its header. The model then gives its answer with the features that "
         "weighed most. All five are recognised. Glupteba is a nice example: its header claims it was compiled in "
         "1971, a fake date, and it has 16 sections and no Rich header, which is exactly the profile the model uses.")

# 12. Famous malware the model has never seen
unknown_text = {"wannacry": "2017 ransomware worm, 200,000 PCs in 150 countries",
                "petya": "ransomware; its NotPetya variant cost about $10 billion",
                "emotet": "banking trojan turned malware distributor",
                "zeus": "the most copied banking trojan", "trickbot": "banking botnet that led to Ryuk",
                "conficker": "2008 worm, about 10 million PCs", "mydoom": "2004 e-mail worm",
                "lockbit": "ransomware-as-a-service, taken down in 2024",
                "revil": "ransomware behind the Kaseya attack", "ryuk": "ransomware aimed at hospitals"}
threshold = 0.9
outside = [i for i in demo.get("celebres", []) if i.get("connue") is False and not i.get("hesitant")]
rows, flagged = [], 0
for item in outside:
    k = max(range(len(item["proba"])), key=lambda j: item["proba"][j])
    p = item["proba"][k]
    flagged += p < threshold
    answer = (f"unknown ({demo['familles'][k]}? {100 * p:.0f}%)" if p < threshold
              else f"{demo['familles'][k]}, {100 * p:.0f}%")
    rows.append((item["nom"].split(" (")[0], unknown_text.get(item["famille"], ""), answer))
s = new_slide(LIGHT)
title(s, "Famous malware the model has never seen", eyebrow="Live demo")
table(s, 0.7, 1.75, 11.9, 4.2, ("Malware", "Known for", "Model's answer (0.9 threshold)"), rows, (2.2, 6.0, 3.7),
      size=14)
as_wacatac = sum(demo["familles"][max(range(len(i["proba"])), key=lambda j: i["proba"][j])] == "wacatac"
                 for i in outside)
takeaway(s, 0.7, 6.05, 11.9, f"None of them is in our 10 families. Its best guess is wacatac, the catch-all label, for "
         f"{as_wacatac} of {len(rows)}, and it flags only {flagged} as unknown.")
footer(s, n)
notes(s, "These are some of the most famous malware families ever: WannaCry, Emotet, Zeus, LockBit, and more. "
         "They are all in EMBER2024, but not in the 10 families our model learned, so it cannot name them. "
         "The right answer is: I don't know. We can ask the model to say unknown when its highest probability "
         f"is under a threshold. Even with a strict one, 0.9, only {flagged} of these {len(rows)} files is flagged. "
         "For the others it answers wacatac, with high confidence. That makes sense: wacatac is the vague name "
         "antivirus tools give to all sorts of malware, so the model learned it as 'any other malware'. "
         "In the demo the default threshold is 0.5. The last row of buttons shows five files that do fall "
         "under it, such as an Emotet sample at 0.41. We picked them on purpose, and they are rare: 46 files "
         "out of 13,243 from famous families. A real tool would need a better way to say unknown.")

# 13. From the demo to a real tool
detector = json.loads((R / "detecteur" / "metrics.json").read_text(encoding="utf-8"))["test"]["fa_1%"]
caught, alarms = f"{100 * detector['detection']:.0f}%", f"{100 * detector['fausses_alertes']:.0f}%"
s = new_slide(ALT)
title(s, "From the demo to a real tool: three steps", eyebrow="Next step")
steps = [("1. Read the file", "Our code reads a Windows program in the browser and extracts its features. It never "
          "runs the program.", "Written and tested"),
         ("2. Is it malware?", f"A second model answers this first. It catches {caught} of malware, with about "
          f"{alarms} false alarms.", "First version trained"),
         ("3. Which family?", "The model we just showed. It already runs inside our Chrome extension, with no "
          "server.", "Works today")]
for i, (head, body, status) in enumerate(steps):
    x = 0.7 + 4.15 * i
    card(s, x, 2.0, 3.6, 3.1, head, body)
    text(s, x + 0.3, 4.55, 3.0, 0.4, status, size=16, color=ACCENT, bold=True)
    if i < 2:
        rect(s, x + 3.7, 3.4, 0.35, 0.3, DARK, shape=MSO_SHAPE.RIGHT_ARROW)
takeaway(s, 0.7, 5.6, 11.9, "The three steps are not connected yet: for now, the extension only accepts features and "
         "refuses .exe files.")
footer(s, n)
notes(s, "What happens if you give our model a normal program? It still answers with a malware family, because it has "
         "only ever seen malware. We tried it on 810 clean files, and it gave a malware name to 808 of them. "
         "So a real tool needs three steps. First, read the program and extract its features, without running it. "
         "We wrote this part in JavaScript and compared it with the original Python tool. "
         f"Second, a detector that says clean or malware. Bryce trained a first version: on 60,000 test files, it "
         f"catches {caught} of the malware and wrongly accuses about {alarms} of the clean files. "
         "Third, the family model, which already runs in our Chrome extension. The three steps are not connected "
         "yet. The detector must first be retrained without two groups of features that our browser code does not "
         "compute.")

# 14. Limits
s = new_slide(LIGHT)
title(s, "What our model cannot do", eyebrow="Limits")
card(s, 0.7, 2.0, 3.8, 2.4, "Unknown families", "It only knows 10 families. A file from another family gets one "
     "of those 10 names anyway.")
card(s, 4.77, 2.0, 3.8, 2.4, "Noisy labels", "Vague names like wacatac blur the line between right and wrong.")
card(s, 8.83, 2.0, 3.8, 2.4, "Tricked files", "An attacker could change the header fields the model relies on.")
text(s, 0.7, 4.9, 11.9, 0.8, "We never downloaded or ran any malware: we only used extracted features.",
     size=18, color=DARK, bold=True)
footer(s, n)
notes(s, "Our model has limits. It only knows ten families, so a file from any other family will still get one of "
         "those ten names. Vague labels like wacatac make some errors hard to judge. And since the model relies on "
         "header fields, an attacker who edits them could fool it. On the ethics side, we never handled real malware: "
         "the whole project works on features extracted by EMBER2024.")

# 15. Conclusion
s = new_slide(DARK)
title(s, "What we learned", color=LIGHT, eyebrow="Conclusion", eyebrow_color=SOFT)
text(s, 0.7, 2.1, 11.9, 3.0, [
    "A model can tell the family of a Windows malware file from its features: 98% of files right, F1 macro 0.917.",
    "The score stays stable over three months of newer malware.",
    "The file header carries the most information, and most errors come from one vague label."],
    size=22, color=ONDARK, spacing=18)
text(s, 0.7, 5.3, 11.9, 0.8, "Thank you. Questions?", size=36, color=LIGHT, bold=True, font=HEAD)
footer(s, n, color=ONDARK)
notes(s, "To sum up. A model trained on static features can tell which family a Windows malware file belongs to, and "
         "gets 98% of the files right. Its score stays stable on malware from the three months after training. The "
         "file header is what helps it most, and most of its errors come from wacatac, a vague label. Next steps "
         "would be to detect families the model has never seen and to update it over time. Thank you, we are happy "
         "to take your questions.")

assert n == TOTAL, n
prs.save(OUT)
print("saved", OUT, n, "slides")
