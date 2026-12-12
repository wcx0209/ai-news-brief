"""Gemini wire format for bilingual weekly drafts and revisions.

Store each citation list once alongside its two translations, then project
onto the existing publication format. Editorial validators run on that result.
"""


def draft_template(packet):
    """Use short source references in the example and omit repeated evidence text."""
    def prose(english, chinese):
        return {"zh": chinese, "en": english}

    events = packet["main_events"] + packet["early_signals"]
    shared = [event["evidence_ids"][0] for event in events[:2]]
    linked = {"text": prose("English copy", "中文表述"), "evidence_ids": shared}
    point = {**linked, "title": prose("English heading", "中文标题"), "support": "selection_based"}
    synthesis = {"intro": prose("English opening", "中文导读"), "limits": prose("English limits", "中文局限"),
                 "signal": point, "structure": point, "consequence": point, "evidence_ids": shared}
    def selected(rows):
        return [{"event_id": row["event_id"], "evidence_ids": [row["evidence_ids"][0]],
                 "title": prose("English headline", "中文标题"),
                 "what_changed": prose("Attributed fact", "有出处的事实"),
                 "why_it_matters": prose("Implication", "实际影响"),
                 "uncertainty": prose("Specific unknown", "具体未知项")} for row in rows]
    return {"title": prose("English title", "中文标题"), "dek": prose("English summary", "中文导语"),
            "lead": linked, "synthesis": synthesis, "main_events": selected(packet["main_events"]),
            "early_signals": selected(packet["early_signals"]), "next_watch": [linked]}


def unpack_draft(value):
    def localized(part, locale):
        if isinstance(part, list):
            return [localized(item, locale) for item in part]
        if isinstance(part, dict):
            if set(part) == {"zh", "en"} and all(isinstance(text, str) for text in part.values()):
                return part[locale]
            return {key: localized(item, locale) for key, item in part.items()}
        return part
    return {locale: localized(value, locale) for locale in ("zh", "en")}
