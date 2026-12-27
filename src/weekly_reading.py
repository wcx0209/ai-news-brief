"""Deterministic weekly navigation and topic links, independent of the LLM."""
from collections import Counter
import re

from editorial_domains import match_domain

# Narrow subject terms that override a publisher's broad beat, including
# cases where the registry only covers a longer or singular spelling.
_SUBJECTS = (
    ("quantum_technology", r"\bquantum (computers?|computing|state|processor|calibration|bits?)\b|量子(?:计算|状态|态|纠错|处理器)"),
    ("neurotechnology", r"\b(?:neural|brain) (?:implants?|activity|stimulation)|脑机|脑植入|大脑活动"),
    ("agrifood_technology", r"\b(?:agricultural|farm) robots?\b|农用机器人"),
    ("robotics_autonomy", r"\bembodied (?:ai|intelligence)\b|具身智能"),
    ("advanced_manufacturing", r"\b3d print(?:ing|ers?)\b|3d\s*打印"),
)


def subject_domain(title):
    for domain, pattern in _SUBJECTS:
        if re.search(pattern, title, re.I):
            return domain
    return match_domain(title)


def event_index(content, sources):
    """Use stable event IDs across languages. Legacy duplicate IDs get a suffix."""
    counts = Counter()
    events = []
    for section in ("main_events", "early_signals"):
        for row in content.get(section) or []:
            if not isinstance(row, dict):
                continue
            key = str(row.get("event_id", ""))
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}", key):
                key = str(len(events) + 1)
            counts[key] += 1
            anchor = "event-" + key + (f"-{counts[key]}" if counts[key] > 1 else "")
            source = next((sources[k] for k in row.get("evidence_ids") or []
                           if isinstance(k, str) and k in sources), {})
            title = " ".join(str((source.get(lang) or {}).get("title", "")) for lang in ("en", "zh"))
            events.append((section, row, anchor, subject_domain(title) or source.get("domain")))
    return events


# Only link explicit subjects in a published question to the next selection.
# Broad similarities (same field, publisher, or the term 'AI') are not answers.
_TOPICS = (
    r"embodied (?:ai|intelligence)", r"processing.in.memory|near.memory",
    r"brain.state|seizures?", r"multimodal|audio.video (?:perception|understanding)", r"long.context", r"quantum error correction",
    r"agent.assisted rust|rust migration", r"carbon sinks?", r"coral bleaching",
    r"metal 3d printing", r"starship", r"solid.state batter(?:ies|y)",
)


def _terms(text):
    topics = {pattern for pattern in _TOPICS if re.search(r"\b(?:" + pattern + r")\b", text, re.I)}
    # Capture distinctive named products, acronyms and multi-word names.
    names = re.findall(r"\b(?:[A-Z]{3,}[0-9]*|[A-Z][a-z]+[A-Z][A-Za-z]+|[A-Z][a-z]+ [A-Z][a-z]+|[A-Z][a-z]+ [0-9.]+)\b", text)
    return topics | {name.lower() for name in names if name not in {"API", "IPO", "LLM", "CEO", "GPU"}}


def related_events(previous, current):
    """Return aligned event positions or None, never automatic outcome verdicts."""
    questions = previous.get("en", {}).get("next_watch", [])
    rows = current["en"].get("main_events", []) + current["en"].get("early_signals", [])
    subjects = [_terms(row["title"] + " " + row["what_changed"]) for row in rows]
    matches = []
    for question in questions:
        terms = _terms(question["text"])
        scores = [len(terms & subject) for subject in subjects]
        matches.append(scores.index(max(scores)) if any(scores) else None)
    return matches
