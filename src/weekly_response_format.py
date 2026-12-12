"""Gemini wire format for bilingual weekly drafts and revisions.

Store each citation list once alongside its two translations, then project
onto the existing publication format. Editorial validators run on that result.
"""


def _object(**properties):
    return {"type": "object", "properties": properties,
            "required": list(properties), "additionalProperties": False}


def _array(items, minimum, maximum):
    return {"type": "array", "items": items, "minItems": minimum, "maxItems": maximum}


def draft_response_format(packet):
    text = {"type": "string"}
    translated = _object(zh=text, en=text)
    # Local checks enforce per-event citation provenance after decoding.
    citations = _array({"type": "string", "enum": packet["allowed_evidence_ids"]}, 1, 12)
    linked = _object(text=translated, evidence_ids=citations)
    point = _object(title=translated, text=translated,
                    support={"type": "string", "enum": ["selection_based", "insufficient"]}, evidence_ids=citations)
    synthesis = _object(intro=translated, limits=translated, evidence_ids=citations,
                        signal=point, structure=point, consequence=point)
    def selected(section):
        ids = [event["event_id"] for event in packet[section]]
        event = _object(event_id={"type": "string", **({"enum": ids} if ids else {})},
                        title=translated, what_changed=translated, why_it_matters=translated,
                        uncertainty=translated, evidence_ids=citations)
        return _array(event, len(ids), len(ids))
    schema = _object(title=translated, dek=translated, lead=linked, synthesis=synthesis,
                     main_events=selected("main_events"), early_signals=selected("early_signals"),
                     next_watch=_array(linked, 1, 5))
    return {"type": "json_schema", "json_schema": {"name": "bilingual_weekly_draft", "schema": schema}}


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
