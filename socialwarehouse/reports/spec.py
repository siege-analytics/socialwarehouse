"""Report spec layer — maps warehouse concepts onto the siege engine.

Reuses siege primitives (``Argument``, ``TableType``, ``ReportLink``) and adds
only the thin web-app glue: an :class:`EntityRef` that names a domain entity and
maps to a siege ``ReportLink``, and a :class:`ReportSpec` container the view and
export dispatcher consume. Django-free so it unit-tests without the ORM.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Optional

# Reuse siege primitives (engine lives upstream — SU#2160/#2161).
from siege_utilities.reporting.pages.page_models import (
    Argument,
    ReportLink,
    TableType,
)

__all__ = [
    "Argument",
    "TableType",
    "ReportLink",
    "EntityRef",
    "ReportSpec",
    "make_argument",
]


@dataclass
class EntityRef:
    """A typed link to a domain entity (store, address, geography, ...).

    A web-app-friendly wrapper that maps onto siege's generic ``ReportLink``.
    """

    kind: str
    id: str
    label: str
    url: Optional[str] = None

    def to_report_link(self) -> ReportLink:
        """Convert to the siege ``ReportLink`` the engine renders."""
        return ReportLink(label=self.label, url=self.url or "", kind=self.kind, id=self.id)


def make_argument(
    headline: str,
    narrative: str,
    table: Any,
    table_type: TableType,
    *,
    chart: Any = None,
    base_note: Optional[str] = None,
    source_note: Optional[str] = None,
    links: Optional[List[EntityRef]] = None,
    caption: Optional[str] = None,
    honesty_tag: Optional[str] = None,
) -> Argument:
    """Build a siege ``Argument`` with optional ``EntityRef`` links attached.

    Links are converted to siege ``ReportLink`` objects on ``Argument.links``.
    ``caption`` and ``honesty_tag`` (MEASURED/PROXY/PLANNED/VERDICT) feed the
    deck-idiom styling in the siege HTML renderer.
    """
    report_links = [ref.to_report_link() for ref in links] if links else None
    return Argument(
        headline=headline,
        narrative=narrative,
        table=table,
        table_type=table_type,
        chart=chart,
        base_note=base_note,
        source_note=source_note,
        links=report_links,
        caption=caption,
        honesty_tag=honesty_tag,
    )


@dataclass
class ReportSpec:
    """A render-agnostic report description consumed by the view and exporter."""

    title: str
    arguments: List[Argument] = field(default_factory=list)
    subtitle: str = ""
    client_name: str = "SocialWarehouse"
    prepared_by: str = ""
    source_note: str = ""
    theme: Any = None
    # Deck-idiom report-level slots (consumed by the siege HTML renderer).
    executive_summary: Optional[str] = None
    glossary: Optional[List[Any]] = None
