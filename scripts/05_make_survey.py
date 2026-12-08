#!/usr/bin/env python3
"""
Step 5: generate the blind human survey.
Outputs
  survey/create_google_form.gs  - Google Apps Script: paste into script.google.com and press Run; it builds the form
  survey/survey_preview.md      - the same content as plain text (to review or build the form by hand)
Form grids are titled "Mxx | Clarity", "Mxx | Purpose", "Mxx | Accuracy" with rows "Name A".."Name D" so that the
exported responses can be parsed by 08_analysis.py.
"""
import base64
import io
import json
import random

from common import ROOT, load_jsonl

data = {m["id"]: m for m in load_jsonl(ROOT / "dataset" / "dataset.jsonl")}
cands = json.load(open(ROOT / "results" / "candidates.json"))
ids = [l.strip() for l in open(ROOT / "survey" / "survey_methods.csv")][1:]
order = ids[:]
random.Random(99).shuffle(order)  # presentation order is shuffled, not sorted by language

def code_png_b64(code, lang):
    """Syntax-highlighted PNG of the method (needs pygments + pillow); None if unavailable."""
    try:
        from pygments import highlight
        from pygments.formatters import ImageFormatter
        from pygments.lexers import JavaLexer, PythonLexer
        from PIL import Image
    except ImportError:
        return None
    png = highlight(code, JavaLexer() if lang == "java" else PythonLexer(),
                    ImageFormatter(font_size=15, line_numbers=False, image_pad=14, line_pad=3))
    im = Image.open(io.BytesIO(png)).convert("P", palette=Image.ADAPTIVE, colors=32)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


INTRO = ("You will see 20 methods. In each, the real name was hidden. Under every method you get several candidate names "
         "(A, B, C...). Rate EVERY candidate on three criteria from 1 (very poor) to 5 (excellent): "
         "CLARITY - is the name easy to read and understand? PURPOSE - does the name express what the method is for? "
         "ACCURACY - is the name functionally correct, i.e. consistent with what the code really does? "
         "Participation is voluntary and anonymous; no personal data is collected. Please do not rate code you wrote.")
CRIT = [("Clarity", "Is the name clear and easy to understand?"),
        ("Purpose", "Does the name express the purpose of the method?"),
        ("Accuracy", "Is the name functionally accurate for what the code does?")]
SCALE = ["1 (very poor)", "2", "3", "4", "5 (excellent)"]

md = ["# Survey: Quality of method names", "", INTRO, ""]
js = []
js.append("function createSurvey() {")
js.append("  var form = FormApp.create('CCSW 325 - Method name quality survey');")
js.append("  form.setDescription(" + json.dumps(INTRO) + ");")
js.append("  form.setProgressBar(true);")
js.append("  form.setCollectEmail(false);")
js.append("  form.addCheckboxItem().setTitle('Consent').setRequired(true).setChoiceValues(["
          "'I agree to take part voluntarily. My answers will be used only for this course study and reported anonymously.']);")
js.append("  form.addTextItem().setTitle('Name (optional)').setHelpText('Used only to avoid duplicate answers; it is removed before analysis and never reported.');")
js.append("  form.addMultipleChoiceItem().setTitle('Education level').setRequired(true).setChoiceValues(['Undergraduate student','Graduate student (Master/PhD)','Graduate / working professional','Other']);")
js.append("  form.addMultipleChoiceItem().setTitle('Major').setRequired(true).setChoiceValues(['Software Engineering','Computer Science','Information Technology','Information Systems','Cybersecurity','AI / Data Science','Other engineering or science','Other']);")
js.append("  form.addMultipleChoiceItem().setTitle('Programming experience').setRequired(true).setChoiceValues(['Less than 1 year','1-2 years','3-5 years','More than 5 years']);")
js.append("  form.addMultipleChoiceItem().setTitle('Java skill').setRequired(true).setChoiceValues(['None','Basic','Intermediate','Advanced']);")
js.append("  form.addMultipleChoiceItem().setTitle('Python skill').setRequired(true).setChoiceValues(['None','Basic','Intermediate','Advanced']);")
js.append("  form.addMultipleChoiceItem().setTitle('Professional experience').setRequired(true).setChoiceValues(['None','Internship / co-op','Part-time or freelance work','Full-time software job']);")
js.append("  form.addMultipleChoiceItem().setTitle('Did you write or contribute to any of the code shown in this survey?').setRequired(true).setChoiceValues(['No','Yes (then please stop: you cannot rate it)']);")
js.append("  var scale = " + json.dumps(SCALE) + ";")
for n, mid in enumerate(order, 1):
    m = data[mid]
    code = m["masked_code"].replace("<MASK>", "_____")
    md += [f"## Method {n} of 20 ({mid}, {m['language'].title()})", "```" + m["language"], code, "```", ""]
    b64 = code_png_b64(code, m["language"])
    if b64:
        js.append("  form.addPageBreakItem().setTitle(" + json.dumps(f"Method {n} of 20 ({mid}, {m['language'].title()})") +
                  ").setHelpText('Read the code below, then rate every candidate name.');")
        js.append("  form.addImageItem().setTitle('Code').setImage(Utilities.newBlob(Utilities.base64Decode('" + b64 +
                  "'), 'image/png', '" + mid + ".png')).setWidth(640);")
    else:
        js.append("  form.addPageBreakItem().setTitle(" + json.dumps(f"Method {n} of 20 ({mid}, {m['language'].title()})") + ")"
                  ".setHelpText(" + json.dumps(code) + ");")
    rows = [f"Name {c['label']}" for c in cands[mid]]
    for c in cands[mid]:
        md.append(f"- Name {c['label']}: `{c['name']}`")
    md.append("")
    js.append("  form.addSectionHeaderItem().setTitle(" + json.dumps(f"{mid}: candidate names") + ").setHelpText("
              + json.dumps("\\n".join(f"Name {c['label']}: {c['name']}" for c in cands[mid])) + ");")
    for crit, q in CRIT:
        js.append("  form.addGridItem().setTitle(" + json.dumps(f"{mid} | {crit}") + ").setHelpText(" + json.dumps(q) +
                  ").setRows(" + json.dumps(rows) + ").setColumns(scale).setRequired(true);")
js.append("  Logger.log('Edit URL: ' + form.getEditUrl()); Logger.log('Share URL: ' + form.getPublishedUrl());")
js.append("}")
(ROOT / "survey" / "create_google_form.gs").write_text("\n".join(js), encoding="utf-8")
(ROOT / "survey" / "survey_preview.md").write_text("\n".join(md), encoding="utf-8")
print("survey written:", len(order), "methods, presentation order:", order)
