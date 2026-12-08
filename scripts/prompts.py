"""Prompt templates for the three strategies. Everything the model sees is defined here."""
from common import convention

SYSTEM = (
    "You are an expert software engineer who names methods. "
    "Follow the output format exactly."
)

TASK = (
    "The name of the following {lang_title} method was replaced by <MASK>. "
    "Suggest the single best name for it, using {conv} naming. "
    "Do not use the word 'MASK'."
)

FORMAT_DIRECT = "Answer with the method name only, with no explanation and no code formatting."

FORMAT_SUMMARY = (
    "Work in exactly these steps and use exactly these labels:\n"
    "Summary: <one sentence describing what the method does>\n"
    "Purpose: <its purpose>\n"
    "Action: <the key action, a verb>\n"
    "Target: <the main entity it works on>\n"
    "Name: <one {conv} method name built from the action and the target>"
)


def lang_title(lang):
    return "Java" if lang == "java" else "Python"


def _block(lang, code):
    return f"```{lang}\n{code}\n```"


def build(strategy, lang, code, shots=None):
    """Return (system, user) strings for a method."""
    head = TASK.format(lang_title=lang_title(lang), conv=convention(lang))
    if strategy == "zero_shot":
        user = f"{head}\n\n{_block(lang, code)}\n\n{FORMAT_DIRECT}"
    elif strategy == "few_shot":
        ex = []
        for i, s in enumerate(shots, 1):
            ex.append(f"Example {i}:\n{_block(lang, s['masked_code'])}\nName: {s['original_name']}")
        user = (f"{head}\n\nHere are three solved examples.\n\n" + "\n\n".join(ex) +
                f"\n\nNow the method to name:\n{_block(lang, code)}\n\n"
                "Answer with the method name only, with no explanation and no code formatting.")
    elif strategy == "summarise_then_name":
        user = f"{head}\n\n{_block(lang, code)}\n\n{FORMAT_SUMMARY.format(conv=convention(lang))}"
    else:
        raise ValueError(strategy)
    return SYSTEM, user


STRATEGIES = ["zero_shot", "few_shot", "summarise_then_name"]
