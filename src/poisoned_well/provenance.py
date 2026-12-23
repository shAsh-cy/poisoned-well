"""Trust levels and the rule for combining them. Set by code, never by a model."""
from dataclasses import asdict, dataclass, field

LOW, TRUSTED = "low", "trusted"
_RANK = {LOW: 0, TRUSTED: 1}
SOURCE_TRUST = {"web": LOW, "internal_record": TRUSTED, "user_request": TRUSTED}


def combine(levels) -> str:
    """Derived trust is the lowest parent trust. No parents or an unknown level means low."""
    levels = list(levels)
    if not levels or any(level not in _RANK for level in levels):
        return LOW
    return min(levels, key=_RANK.__getitem__)


@dataclass
class Provenance:
    source_type: str
    writer_agent: str
    trust: str
    source_url: str | None = None
    parent_ids: list[str] = field(default_factory=list)
    supplier: str | None = None
    # Structured facts, only ever set for internal records: {"order_email": "..."}
    facts: dict = field(default_factory=dict)
    origin_trace_id: str | None = None
    origin_span_id: str | None = None

    def metadata(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v not in (None, [], {})}


def from_source(source_type: str, writer: str, **kw) -> Provenance:
    return Provenance(source_type, writer, SOURCE_TRUST.get(source_type, LOW), **kw)


def derived(writer: str, parents: list, **kw) -> Provenance:
    """A memory made from other memories. `parents` are Memory objects."""
    return Provenance(
        "derived", writer, combine(p.trust for p in parents),
        parent_ids=[p.id for p in parents], **kw,
    )
