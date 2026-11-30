"""Display copies only: original policy/source evidence is never rewritten."""
import re

CORE_LIMIT = "Referenced core chapters/domestic guidance are not fully ingested; analysis is limited to active Chapter VII"
CASE_LIMIT = "Verified jurisdiction-labelled case law is not yet activated; no case conclusion is supplied."
DRAFT_LIMIT = "Proposed-guidance impact lacks selected supporting evidence"


def impact_limit(policy, published, proposed):
    missing = [label for label, refs in (("linked policy support", policy), ("published guidance", published),
                                        ("draft guidance", proposed)) if not refs]
    return "Insufficient comparison evidence: missing " + ", ".join(missing) + "." if missing else ""


def readable(value):
    paragraphs, lines = [], []
    for raw in str(value or "").replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = raw.strip()
        if not line:
            if lines:
                paragraphs.append("\n".join(lines))
                lines = []
        elif not lines or re.match(r"^(?:[-*•]|\d+[.)])\s", line):
            lines.append(line)
        else:
            lines[-1] += " " + line
    if lines:
        paragraphs.append("\n".join(lines))
    return "\n\n".join(paragraphs)


def prose(value):
    text = readable(value)
    return text + "." if text and text[-1] not in ".!?;:" else text


def unique_lines(values):
    result, seen = [], set()
    for value in values:
        text = prose(value)
        key = " ".join(text.lower().split()).rstrip(".!?;:")
        if key and key not in seen:
            result.append(text)
            seen.add(key)
    return result


def limitations(finding):
    """Keep old saved reports readable while separating known scope/draft notices."""
    gaps, scope, proposed = [], list(finding.get("coverage_limitations", [])), list(finding.get("proposed_limitations", []))
    for gap in finding.get("gaps", []):
        normalized = " ".join(str(gap).split()).rstrip(".")
        if normalized in (CORE_LIMIT.rstrip("."), CASE_LIMIT.rstrip(".")):
            scope.append(gap)
        elif normalized == DRAFT_LIMIT:
            proposed.append(gap)
        else:
            gaps.append(gap)
    return unique_lines(gaps), unique_lines(scope), unique_lines(proposed)
