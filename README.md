# Replication package - How well does Claude suggest method names?  (CCSW 325, Part 3)

Study: Claude Sonnet 5.5 (`claude-sonnet-5-5`) names 30 masked Java/Python methods with 3 prompt strategies; names are scored
with automatic metrics, a blind human survey (20 methods) and an AI judge (all 30 methods).

```
dataset/    dataset.jsonl, dataset.csv, fewshot.jsonl, README.md
scripts/    01_extract_candidates.py  02_select_dataset.py   (dataset construction, already run)
            03_run_claude.py          Claude experiment       (needs ANTHROPIC_API_KEY)
            04_make_candidates.py     blind candidate sets + choice of the 20 survey methods
            05_make_survey.py         Google Form (Apps Script) + preview
            06_ai_judge.py            AI judge                (needs OPENAI_API_KEY)
            07_metrics.py             exact match + embedding similarity
            08_analysis.py            tables, tests, figures
            demo.py                   live demo for the presentation
results/    created by the scripts (raw prompts/answers, ratings, tables)
survey/     Google Form script, survey_methods.csv, preview
```

## Run order
```bash
pip install -r requirements.txt
cd scripts
export ANTHROPIC_API_KEY=...            # Claude Console key
python3 03_run_claude.py --dry-run      # look at the prompts first (no cost)
python3 03_run_claude.py --repeat 10    # 90 requests + 30 stability re-runs
python3 04_make_candidates.py
python3 05_make_survey.py               # then run survey/create_google_form.gs in script.google.com
export OPENAI_API_KEY=...
python3 06_ai_judge.py                  # default gpt-4.1; use --model <current model> if retired
python3 07_metrics.py
# export the Google Form answers as results/human_responses.csv, then:
python3 08_analysis.py
```
Keep `results/candidate_key.csv` away from the raters (it reveals which name is the original). Cost of a full run is
a few US dollars at most (about 120 short requests to Claude and 30 to the judge).

## No-API route (manual, via claude.ai)
```bash
python3 03a_export_manual_prompts.py     # writes manual/prompts_person1..5.txt (18 prompts each)
```
Each person pastes each prompt in a NEW chat and pastes Claude's full reply into one shared file
`results/manual_answers.txt` using the blocks `### M01 | zero_shot` (see manual/answers_template.txt). Then:
```bash
python3 03b_import_manual.py ../results/manual_answers.txt "Claude Sonnet 5.5 (claude.ai)"
```
and continue with step 04. Record the model name shown in the app; temperature cannot be set, so report this as a deviation.
