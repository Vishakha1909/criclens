"""Conservative normalization for explicitly stated cricket commentary details."""

import re


VERSION = 2
LEG_BYE = re.compile(r"\bleg[- ]?byes?\b", re.I)
LEG_BYE_COUNT = re.compile(
    rf"\b(?P<before>a|one|two|three|four|five|six|[1-9]\d*)\s+{LEG_BYE.pattern}|"
    rf"{LEG_BYE.pattern}\s*,\s*(?P<after>[1-9]\d*)\s+runs?\b", re.I
)
NUMBER_WORDS = {"a": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
POSITION = (
    r"(?:deep square leg|deep mid[- ]?wicket|short fine[- ]?leg|backward point|"
    r"square leg|fine[- ]?leg|mid[- ]?wicket|mid[- ]?on|mid[- ]?off|"
    r"long[- ]?on|long[- ]?off|extra cover|cover point|cover|point)"
)
SHOT_DIRECTION = re.compile(
    rf"\b(?:mistimes?|drives?|flicks?|pulls?|pushes?|steers?|cuts?|clips?|"
    rf"sweeps?|nudges?|works?)\s+(?:it\s+)?towards?\s+(?P<position>{POSITION})\b", re.I
)
UNCERTAIN = re.compile(r"\b(?:if|could|would|should|might|tries? to|looks? to|not|never)\b", re.I)
SHOT_DIRECTIONS = {"midon": "mid on", "midoff": "mid off", "mid wicket": "midwicket",
                   "deep mid wicket": "deep midwicket"}


def normalize_direction(value: str) -> str:
    direction = re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()
    return SHOT_DIRECTIONS.get(direction, direction)


def enrich_claims(claims: list[dict], evidence: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    """Normalize explicit leg-byes and add tightly matched shot-direction claims."""
    enriched, edits = [], []
    for claim in claims:
        row = dict(claim)
        if (row["field"] in {"team_runs", "batter_runs"} and LEG_BYE.search(row["quote"])
                and (LEG_BYE.search(row["text"]) or re.search(r"\bleg-by\b", row["text"], re.I))):
            match = LEG_BYE_COUNT.search(row["quote"])
            if match:
                count_text = (match.group("before") or match.group("after")).lower()
                count = int(count_text) if count_text.isdecimal() else NUMBER_WORDS[count_text]
                text = "The batting team got one leg-bye" if count == 1 else f"The batting team got {count} leg-byes"
                field, value = "leg_bye", str(count)
            else:
                field, value, text = "detail", "", "The commentary reports a leg-bye"
            edits.append({"id": row["id"], "previous_field": row["field"],
                          "previous_value": row["value"], "field": field, "value": value})
            row.update(field=field, value=value, text=text)
        enriched.append(row)

    known = {(row["source_id"], row["field"], row["value"]) for row in enriched}
    for source_id, evidence_row in evidence.items():
        text = " ".join(evidence_row["text"].split())
        for match in SHOT_DIRECTION.finditer(text):
            prefix = re.split(r"[.!?,;]", text[:match.start()])[-1]
            value = normalize_direction(match.group("position"))
            key = (source_id, "shot_direction", value)
            if key in known or UNCERTAIN.search(prefix):
                continue
            known.add(key)
            enriched.append({"id": f"D{len(enriched) + 1:02d}", "ball": evidence_row["ball"],
                             "source_id": source_id, "quote": match.group(),
                             "text": f"The shot went toward {match.group('position').lower()}",
                             "field": "shot_direction", "value": value, "salience": 1})
            edits.append({"id": enriched[-1]["id"], "field": "shot_direction", "source_id": source_id})
    return enriched, edits
