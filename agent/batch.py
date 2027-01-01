"""Route explicit multi-line orders without asking a model to transcribe numbers."""

import re
from uuid import uuid4

from langchain_core.messages import AIMessage

LINE = re.compile(r"([+-]?[0-9]{1,18})\s+(?:of\s+|x\s+)?([a-z0-9-]+)", re.I)
HELP = "Nothing added. Use explicit IDs, e.g. Add 5 of P-0018 and 3 of P-0017."


def batch_request(text):
    """Return a single LangChain tool call, a format error, or None for ordinary turns."""
    if not re.match(r"^(?:(?:can|could)\s+you\s+)?(?:please\s+)?add\b", text, re.I):
        return None
    order = re.sub(
        r"^(?:(?:can|could)\s+you\s+)?(?:please\s+)?add\s+", "", text, flags=re.I
    )
    order = re.sub(
        r"\s+to (?:my |the )?shortlist$", "", order.rstrip(".!? "), flags=re.I
    )
    parts = re.split(r"\s*,\s*(?:and\s+)?|\s+(?:and|&|\+)\s+", order, flags=re.I)
    if len(parts) == 1:
        if len(re.findall(r"\b(?:P-\d+|00\d{5})\b", order, re.I)) > 1:
            return AIMessage(content=HELP)
        return None
    lines = []
    for part in parts:
        match = LINE.fullmatch(part.strip())
        if not match:
            return AIMessage(content=HELP)
        lines.append(dict(product_id=match[2].upper(), quantity=int(match[1])))
    return AIMessage(
        content="",
        tool_calls=[
            dict(
                name="add_to_shortlist",
                args={**lines[0], "additional_items": lines[1:]},
                id=uuid4().hex,
            )
        ],
    )
