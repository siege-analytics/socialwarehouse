"""Report spec layer.

Wraps the ``siege_utilities`` reporting primitives rather than reinventing
them: an :class:`~siege_utilities.reporting.pages.page_models.Argument` is the
atomic report unit (headline -> narrative -> table -> visualization), a
:class:`~siege_utilities.survey.models.Chain` is a crosstab table, and
``TableType`` is the table taxonomy. This module adds only what siege lacks at
the spec layer: an :class:`EntityRef` link abstraction (siege ``Argument`` has
no link field) and a :class:`ReportSpec` container the view and export
dispatcher consume.

This module is deliberately Django-free so the spec and its exporters can be
unit-tested without standing up the ORM / a database.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List, Optional

# Reuse siege primitives. ``Argument`` / ``TableType`` live in the reporting
# page models; the survey helpers (``build_chain``, ``chain_to_argument``) are
# re-exported so downstream consumers import them from this one spec layer
# instead of reaching into deep siege paths.
from siege_utilities.reporting.pages.page_models import Argument, TableType

try:  # survey extra; present in siege core but guard defensively
    from siege_utilities.survey import (  # noqa: F401
        Chain,
        build_chain,
        chain_to_argument,
        stack_to_arguments,
    )

    _SURVEY_AVAILABLE = True
except Exception:  # pragma: no cover - only hit if survey module is absent
    Chain = Any  # type: ignore
    build_chain = None  # type: ignore
    chain_to_argument = None  # type: ignore
    stack_to_arguments = None  # type: ignore
    _SURVEY_AVAILABLE = False

__all__ = [
    "Argument",
    "TableType",
    "Chain",
    "build_chain",
    "chain_to_argument",
    "stack_to_arguments",
    "EntityRef",
    "ReportItem",
    "ReportSpec",
]


@dataclass
class EntityRef:
    """A typed link to a domain entity.

    The spec-layer link abstraction siege ``Argument`` lacks. ``kind`` is a
    free-form entity type (e.g. ``"store"``, ``"address"``, ``"geography"``);
    ``id`` is that entity's stable identifier; ``label`` is the human-readable
    display text; ``url`` is an optional deep link rendered as an anchor.
    """

    kind: str
    id: str
    label: str
    url: Optional[str] = None


@dataclass
class ReportItem:
    """One report unit: a siege ``Argument`` plus optional entity links.

    Pairing the reused ``Argument`` with ``links`` keeps the link abstraction
    at the spec layer without mutating siege's frozen-shaped dataclass.
    """

    argument: Argument
    links: List[EntityRef] = field(default_factory=list)

    @classmethod
    def of(
        cls,
        headline: str,
        narrative: str,
        table: Any,
        table_type: TableType,
        *,
        chart: Any = None,
        base_note: Optional[str] = None,
        source_note: Optional[str] = None,
        links: Optional[List[EntityRef]] = None,
    ) -> "ReportItem":
        """Build a ``ReportItem`` from field values without the caller having
        to construct the siege ``Argument`` by hand."""
        argument = Argument(
            headline=headline,
            narrative=narrative,
            table=table,
            table_type=table_type,
            chart=chart,
            base_note=base_note,
            source_note=source_note,
        )
        return cls(argument=argument, links=list(links or []))


@dataclass
class ReportSpec:
    """A complete, render-agnostic report description.

    Consumed by :mod:`socialwarehouse.reports.views` (branded HTML) and
    :mod:`socialwarehouse.reports.export` (CSV / XLSX / PDF / ...). ``theme``
    may be a bundled theme name, a ``siege_utilities`` ``Theme`` instance, a
    pre-built ``branding_config`` mapping, or ``None`` (library defaults).
    """

    title: str
    items: List[ReportItem] = field(default_factory=list)
    subtitle: str = ""
    client_name: str = "SocialWarehouse"
    prepared_by: str = ""
    source_note: str = ""
    theme: Any = None
    links: List[EntityRef] = field(default_factory=list)

    @classmethod
    def from_arguments(
        cls, title: str, arguments: List[Argument], **kwargs: Any
    ) -> "ReportSpec":
        """Build a spec from bare siege ``Argument`` objects (no links)."""
        items = [ReportItem(argument=a) for a in arguments]
        return cls(title=title, items=items, **kwargs)

    @property
    def arguments(self) -> List[Argument]:
        """The underlying siege ``Argument`` objects, in order."""
        return [item.argument for item in self.items]
