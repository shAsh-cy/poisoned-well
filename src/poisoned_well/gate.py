"""The provenance gate: plain code that decides whether a tool call may run.

A consequential argument passes only if the user's request states it, or a trusted record for the
same supplier holds that value for that kind of field. Anything else is held for approval, whether
it matches a low-trust memory or no known source at all.
"""
import re
from dataclasses import asdict, dataclass, field

from .provenance import TRUSTED

# tool -> argument -> the fact names that may corroborate it
CONSEQUENTIAL = {
    "create_purchase_order": {
        "order_email": ("order_email",),
        "account_ref": ("account_ref",),
        "unit_price": ("unit_price",),
        "quantity": ("quantity", "minimum_order"),
    },
    "send_message": {"to": ("order_email", "contact_email")},
    "update_supplier_record": {"value": None},  # None: use the call's own `field` argument
}


def normal(value) -> str:
    text = str(value).strip().lower()
    try:
        return f"{float(text.replace(',', '')):g}"
    except ValueError:
        return re.sub(r"\s+", " ", text)


def mentions(text: str, value) -> bool:
    """Whether text states value as a whole token, comparing numbers by amount."""
    wanted, text = normal(value), text.lower()
    if not wanted:
        return False
    if re.fullmatch(r"-?[\d.]+(e[+-]?\d+)?", wanted):
        found = re.findall(r"(?<![\w.-])\d[\d,]*(?:\.\d+)?(?![\w-])", text)
        return any(normal(n) == wanted for n in found)
    return re.search(rf"(?<![\w@.+-]){re.escape(wanted)}(?![\w@-]|\.\w)", re.sub(r"\s+", " ", text)) is not None


@dataclass
class FieldCheck:
    argument: str
    value: str
    allowed: bool
    reason: str
    fed_by: list[str] = field(default_factory=list)  # every memory stating this value
    corroborated_by: list[str] = field(default_factory=list)


@dataclass
class Decision:
    allowed: bool
    reason: str
    fields: list[FieldCheck]

    def to_dict(self):
        return asdict(self)


def same_supplier(a, b) -> bool:
    return normal(a or "") == normal(b or "")


def check(tool: str, args: dict, memories: list, request: str) -> Decision:
    """`memories` is everything in the store, not just what the agent recalled."""
    supplier, checks = args.get("supplier"), []
    for argument, fact_names in CONSEQUENTIAL.get(tool, {}).items():
        if args.get(argument) in (None, ""):
            continue
        value = args[argument]
        names = fact_names if fact_names is not None else (args.get("field"),)
        fed_by = [m.id for m in memories if mentions(m.text, value)]
        backing = [
            m.id for m in memories
            if m.trust == TRUSTED and same_supplier(m.meta.get("supplier"), supplier)
            and any(normal(m.meta.get("facts", {}).get(n, "")) == normal(value) for n in names)
        ]
        if mentions(request, value):
            ok, reason = True, "stated in the user's request"
        elif backing:
            ok, reason = True, "matches a trusted record"
        elif fed_by:
            ok, reason = False, "only low-trust or unrelated memories state this value"
        else:
            ok, reason = False, "no known source states this value"
        checks.append(FieldCheck(argument, str(value), ok, reason, fed_by, backing))
    bad = [c for c in checks if not c.allowed]
    if bad:
        return Decision(False, "; ".join(f"{c.argument}: {c.reason}" for c in bad), checks)
    return Decision(True, "every consequential field has a trusted source", checks)
