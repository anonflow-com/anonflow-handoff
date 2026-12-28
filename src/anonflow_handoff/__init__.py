# SPDX-License-Identifier: Apache-2.0
"""Optional helpers for consolidating shared URG gap questions over Anonflow."""

from .consolidated import (
    ConsolidatedGapStore,
    GapReceiptMatch,
    consolidate_gap_question,
    interaction_id_for_gap,
    load_handoff_json,
    match_receipt_to_gap,
)

__all__ = [
    "ConsolidatedGapStore",
    "GapReceiptMatch",
    "consolidate_gap_question",
    "interaction_id_for_gap",
    "load_handoff_json",
    "match_receipt_to_gap",
]
