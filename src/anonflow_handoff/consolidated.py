# SPDX-License-Identifier: Apache-2.0
"""Restart-safe consolidated URG gap questions and fail-closed receipt matching (tc-12).

This module is optional and keeps no runtime dependency on any launcher. Matched receipts
produce advisory evidence for the existing validator; they never grant approval or merge
authority on their own.
"""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

INTERACTION_NAMESPACE = uuid.UUID("7b8c6b2d-6c4e-4b3b-9b7a-1d3e5f7092a1")
DEFAULT_SCHEMA_DIR = Path(__file__).resolve().parents[2] / "api" / "schemas"
_SHA256_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_SAFE_GAP_REF_RE = re.compile(r"^[A-Za-z0-9._:/@#?=&-]{1,180}$")
_SECRET_KEYS = frozenset({
    "password",
    "passwd",
    "secret",
    "client_secret",
    "token",
    "access_token",
    "refresh_token",
    "private_key",
    "api_key",
    "credentials",
})
_CLOSING_RESPONSE_KINDS = frozenset({"affirmation", "utterance", "code", "signal", "scan"})
_COMPLETED_DELIVERY_STATES = frozenset({"delivered", "read"})


def _no_duplicate_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj: dict[str, Any] = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def _reject_non_finite(token: str) -> Any:
    raise ValueError(f"non-finite JSON constant: {token}")


def load_handoff_json(text: str) -> dict[str, Any]:
    """Parse a JSON object strictly, rejecting duplicate keys, non-finite numbers, and secrets."""
    if not isinstance(text, str):
        raise ValueError("JSON input must be a string")
    parsed = json.loads(
        text,
        object_pairs_hook=_no_duplicate_pairs,
        parse_constant=_reject_non_finite,
    )
    if not isinstance(parsed, dict):
        raise ValueError("JSON root must be an object")
    if _has_secret_key(parsed):
        raise ValueError("JSON payload must not contain secret fields")
    return parsed


def _canonical_projects(projects: Iterable[str]) -> tuple[str, ...]:
    cleaned = sorted({p.strip() for p in projects if isinstance(p, str) and p.strip()})
    if not cleaned:
        raise ValueError("at least one project identifier is required")
    return tuple(cleaned)


def _has_secret_key(node: Any) -> bool:
    if isinstance(node, Mapping):
        for key, value in node.items():
            if isinstance(key, str) and key.lower() in _SECRET_KEYS:
                return True
            if _has_secret_key(value):
                return True
    elif isinstance(node, list):
        return any(_has_secret_key(item) for item in node)
    return False


# fromisoformat alone accepts naive timestamps, arbitrary separators and basic ISO dates.
_DATE_TIME = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:[.][0-9]+)?(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])"
)


def _valid_date_time(value: object) -> bool:
    """Check the wire layout and calendar without jsonschema's optional format plugins."""
    if not isinstance(value, str):
        return True  # Types are checked separately by the schema.
    if not _DATE_TIME.fullmatch(value):
        return False
    try:
        datetime.fromisoformat(value.upper().replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _validate_schema(document: Mapping[str, Any], schema_name: str, schema_dir: Path | None) -> list[str]:
    base = schema_dir or DEFAULT_SCHEMA_DIR
    schema_path = base / f"anonflow.{schema_name}.v1.schema.json"
    if not schema_path.is_file():
        return [f"schema_missing:{schema_name}"]
    try:
        from jsonschema import Draft202012Validator, FormatChecker
    except ImportError:
        return ["schema_validator_missing"]
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    checker = FormatChecker(formats=[])
    checker.checks("date-time")(_valid_date_time)
    validator = Draft202012Validator(schema, format_checker=checker)
    return [error.message for error in validator.iter_errors(document)]


def interaction_id_for_gap(gap_id: str, gap_revision: int, projects: Iterable[str]) -> str:
    """Return a deterministic ``anonflow.interaction/v1`` session URN for a gap revision."""
    if not isinstance(gap_id, str) or not _SAFE_GAP_REF_RE.fullmatch(gap_id):
        raise ValueError("invalid gap_id")
    if not isinstance(gap_revision, int) or isinstance(gap_revision, bool) or gap_revision < 1:
        raise ValueError("gap_revision must be a positive integer")
    canonical = _canonical_projects(projects)
    seed = f"{gap_id}\0{gap_revision}\0{','.join(canonical)}"
    return f"urn:anonflow:session:{uuid.uuid5(INTERACTION_NAMESPACE, seed)}"


class ConsolidatedGapStore:
    """Durable SQLite store preventing duplicate questions for the same gap revision."""

    def __init__(self, path: str | Path) -> None:
        self._path = str(path)
        self._conn = sqlite3.connect(self._path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=FULL")
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS gap_questions (
                interaction_id TEXT PRIMARY KEY,
                gap_id TEXT NOT NULL,
                gap_revision INTEGER NOT NULL,
                projects_json TEXT NOT NULL,
                interaction_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        self._conn.commit()

    def __enter__(self) -> ConsolidatedGapStore:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()

    def close(self) -> None:
        self._conn.close()

    def get(self, interaction_id: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT interaction_json FROM gap_questions WHERE interaction_id = ?",
            (interaction_id,),
        ).fetchone()
        return None if row is None else json.loads(row["interaction_json"])

    def put_once(
        self,
        *,
        interaction: Mapping[str, Any],
        gap_id: str,
        gap_revision: int,
        projects: tuple[str, ...],
    ) -> tuple[dict[str, Any], bool]:
        interaction_id = str(interaction["interaction_id"])
        encoded = json.dumps(dict(interaction), sort_keys=True, separators=(",", ":"), allow_nan=False)
        cur = self._conn.execute(
            """
            INSERT OR IGNORE INTO gap_questions
                (interaction_id, gap_id, gap_revision, projects_json, interaction_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                interaction_id,
                gap_id,
                gap_revision,
                json.dumps(list(projects), separators=(",", ":")),
                encoded,
                str(interaction["created_at"]),
            ),
        )
        self._conn.commit()
        if cur.rowcount == 1:
            return dict(interaction), True
        existing = self.get(interaction_id)
        if existing is None:
            raise RuntimeError("failed to read back persisted gap question")
        return existing, False


def consolidate_gap_question(
    *,
    gap_id: str,
    gap_revision: int,
    projects: Iterable[str],
    instruction: str,
    initiator_system: str,
    initiator_principal: str,
    subject_id: str,
    created_at: str,
    channel: str = "device_code",
    modality_id: str = "urn:anonflow:modality:device-code",
    transport: str = "internal",
    deadline: str | None = None,
    store: ConsolidatedGapStore | None = None,
    schema_dir: Path | None = None,
) -> tuple[dict[str, Any], bool]:
    """Build (and optionally persist once) one interaction for a shared URG gap."""
    canonical = _canonical_projects(projects)
    interaction_id = interaction_id_for_gap(gap_id, gap_revision, canonical)
    if store is not None:
        existing = store.get(interaction_id)
        if existing is not None:
            return existing, False
    payload_ref = f"ticket:{gap_id}@{gap_revision}"
    interaction: dict[str, Any] = {
        "schema": "anonflow.interaction/v1",
        "interaction_id": interaction_id,
        "initiator": {
            "system": initiator_system,
            "principal": initiator_principal,
            "transport": transport,
        },
        "subject": {
            "subject_id": subject_id,
            "kind": "human",
        },
        "channel": channel,
        "verb": "confirm" if deadline is not None else "ask",
        "prompt": {
            "payload_ref": payload_ref,
            "modality_id": modality_id,
            "instruction": instruction,
        },
        "authorization": {
            "ticket_ref": gap_id[:64],
        },
        "state": "created",
        "created_at": created_at,
    }
    if deadline is not None:
        interaction["validity"] = {"deadline": deadline}
    if _has_secret_key(interaction):
        raise ValueError("interaction must not contain secret fields")
    errors = _validate_schema(interaction, "interaction", schema_dir)
    if errors:
        raise ValueError(f"invalid interaction: {'; '.join(errors)}")
    if store is not None:
        return store.put_once(
            interaction=interaction,
            gap_id=gap_id,
            gap_revision=gap_revision,
            projects=canonical,
        )
    return interaction, True


@dataclass(frozen=True)
class GapReceiptMatch:
    """Result of matching an ``anonflow.receipt/v1`` against a consolidated gap."""

    closes_gap: bool
    reason: str
    interaction_id: str
    gap_id: str
    gap_revision: int
    receipt_id: str | None = None
    evidence_digest: str | None = None
    answer_value: str | None = None
    authority: str = "ADVISORY_EVIDENCE_ONLY"


def match_receipt_to_gap(
    receipt: Mapping[str, Any],
    *,
    expected_interaction_id: str,
    expected_gap_id: str,
    expected_gap_revision: int,
    observed_gap_revision: int | None = None,
    schema_dir: Path | None = None,
) -> GapReceiptMatch:
    """Evaluate fail-closed whether a receipt supplies matching evidence for the validator.

    Read receipts without an answer, silence responses, and answers belonging to a stale
    gap revision never close the gap.
    """
    if type(expected_gap_revision) is not int or expected_gap_revision < 1:
        raise ValueError("expected_gap_revision must be a positive integer")

    receipt_id = (
        receipt.get("receipt_id")
        if isinstance(receipt, Mapping) and isinstance(receipt.get("receipt_id"), str)
        else None
    )

    def _reject(reason: str) -> GapReceiptMatch:
        return GapReceiptMatch(
            closes_gap=False,
            reason=reason,
            interaction_id=expected_interaction_id,
            gap_id=expected_gap_id,
            gap_revision=expected_gap_revision,
            receipt_id=receipt_id,
        )

    if not isinstance(receipt, Mapping):
        return _reject("invalid_receipt_type")
    if _has_secret_key(receipt):
        return _reject("secret_field_forbidden")
    if _validate_schema(receipt, "receipt", schema_dir):
        return _reject("invalid_receipt_schema")
    if receipt.get("interaction_id") != expected_interaction_id:
        return _reject("interaction_mismatch")
    if observed_gap_revision is not None and (
        type(observed_gap_revision) is not int or observed_gap_revision != expected_gap_revision
    ):
        return _reject("stale_gap_revision")

    delivery = receipt.get("delivery")
    if not isinstance(delivery, Mapping) or delivery.get("state") not in _COMPLETED_DELIVERY_STATES:
        return _reject("delivery_not_completed")

    response = receipt.get("response")
    if not isinstance(response, Mapping):
        return _reject("read_receipt_without_answer")

    kind = response.get("kind")
    if not isinstance(kind, str) or not kind:
        return _reject("invalid_response_kind")
    if kind == "silence":
        return _reject("silence_does_not_close_gap")
    if kind not in _CLOSING_RESPONSE_KINDS:
        return _reject(f"response_{kind}")

    if response.get("source") == "inferred":
        consent = receipt.get("consent")
        if not isinstance(consent, Mapping) or consent.get("granted") is not True:
            return _reject("inferred_without_consent")

    value = response.get("value")
    if not isinstance(value, str) or not value.strip():
        return _reject("empty_answer")

    evidence = receipt.get("evidence")
    digest = evidence.get("digest") if isinstance(evidence, Mapping) else None
    if not isinstance(digest, str) or not _SHA256_RE.fullmatch(digest):
        return _reject("missing_evidence_digest")

    return GapReceiptMatch(
        closes_gap=True,
        reason="matched_evidence_for_validator",
        interaction_id=expected_interaction_id,
        gap_id=expected_gap_id,
        gap_revision=expected_gap_revision,
        receipt_id=receipt_id,
        evidence_digest=digest,
        answer_value=value.strip(),
        authority="ADVISORY_EVIDENCE_ONLY",
    )
