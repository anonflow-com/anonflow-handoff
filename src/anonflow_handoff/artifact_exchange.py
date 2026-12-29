# SPDX-License-Identifier: Apache-2.0
"""Fail-closed controlled artifact exchange handoff evaluator (tc-12, atlas-exchange-exchange-receipt).

Reuses the existing AnonFlow interaction, modality, and receipt JSON schemas and
validation helpers from ``anonflow_handoff.consolidated``. This evaluator never
grants execution or auto-import authority and never claims a verified live bridge.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from anonflow_handoff.consolidated import (
    _has_secret_key,
    _valid_date_time,
    _validate_schema,
)

EXCHANGE_DECISION_SCHEMA = "anonflow.artifact-exchange-decision/v1"
MAX_EXCHANGE_BYTES = 33_554_432  # 32 MiB
ALLOWED_AUDIENCES = frozenset({"owner", "client", "contractor"})
VERIFIED_TRANSPORTS = frozenset({"http", "mqtt", "ssh", "offline"})
_HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
SECRET_LITERAL_PATTERNS = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgho_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
)
_COMPLETED_DELIVERY_STATES = frozenset({"delivered", "read"})


def _parse_utc(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value or not _valid_date_time(value):
        return None
    try:
        dt = datetime.fromisoformat(value.upper().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        return None
    return dt.astimezone(timezone.utc)


def _contains_secret_literal(node: Any) -> bool:
    if isinstance(node, str):
        return any(pat.search(node) for pat in SECRET_LITERAL_PATTERNS)
    if isinstance(node, Mapping):
        return any(_contains_secret_literal(v) for v in node.values())
    if isinstance(node, list):
        return any(_contains_secret_literal(item) for item in node)
    return False


def evaluate_artifact_exchange_handoff(
    *,
    exchange_manifest: Mapping[str, Any],
    grant: Mapping[str, Any],
    interaction: Mapping[str, Any],
    modality: Mapping[str, Any],
    receipt: Mapping[str, Any],
    now: str,
    expected_artifact_sha256: str | None = None,
    transport: str = "offline",
    schema_dir: Path | None = None,
) -> dict[str, Any]:
    """Evaluate a controlled artifact exchange handoff fail-closed."""
    deny_reasons: set[str] = set()
    hold_reasons: set[str] = set()

    # 1. Existing AnonFlow schema validation.
    for schema_name, doc in (
        ("interaction", interaction),
        ("modality", modality),
        ("receipt", receipt),
    ):
        errs = _validate_schema(doc, schema_name, schema_dir)
        if errs:
            deny_reasons.add(f"schema_invalid:{schema_name}")

    # 2. Zero secret keys or literals anywhere.
    for doc in (exchange_manifest, grant, interaction, modality, receipt):
        if _has_secret_key(doc) or _contains_secret_literal(doc):
            deny_reasons.add("secret_detected")
            break

    # 3. Non-execution and non-auto-import boundaries.
    permissions = grant.get("permissions") if isinstance(grant.get("permissions"), Mapping) else {}
    if (
        exchange_manifest.get("execution_authority") is not False
        or exchange_manifest.get("auto_import") is not False
        or permissions.get("execute") is True
    ):
        deny_reasons.add("execution_authority_forbidden")

    # 4. Exchange manifest fields & size budget.
    exchange_id = str(exchange_manifest.get("exchange_id") or "").strip()
    scope_ref = str(exchange_manifest.get("scope_ref") or "").strip()
    audience = str(exchange_manifest.get("audience") or "").strip()
    manifest_sha = str(exchange_manifest.get("manifest_sha256") or "")
    artifact_sha = str(exchange_manifest.get("artifact_sha256") or "")
    raw_bytes = exchange_manifest.get("bytes")

    if (
        not exchange_id
        or not scope_ref
        or audience not in ALLOWED_AUDIENCES
        or not _HEX64_RE.fullmatch(manifest_sha)
        or not _HEX64_RE.fullmatch(artifact_sha)
        or not isinstance(raw_bytes, int)
        or isinstance(raw_bytes, bool)
        or raw_bytes < 0
    ):
        deny_reasons.add("manifest_invalid")
    elif raw_bytes > MAX_EXCHANGE_BYTES:
        deny_reasons.add("size_limit_exceeded")

    # 5. Grant validity, expiry, scope/audience, and separate permissions.
    now_dt = _parse_utc(now)
    expires_dt = _parse_utc(grant.get("expires_at"))
    validity = interaction.get("validity") if isinstance(interaction.get("validity"), Mapping) else {}
    deadline_dt = _parse_utc(validity.get("deadline"))

    if grant.get("revoked") is not False:
        deny_reasons.add("grant_revoked")
    if now_dt is None or expires_dt is None or now_dt > expires_dt:
        deny_reasons.add("grant_expired")
    if now_dt is None or deadline_dt is None or now_dt > deadline_dt:
        deny_reasons.add("interaction_expired")
    if (
        str(grant.get("scope_ref") or "").strip() != scope_ref
        or str(grant.get("audience") or "").strip() != audience
    ):
        deny_reasons.add("scope_or_audience_mismatch")

    read_ok = permissions.get("read") is True
    accept_ok = permissions.get("accept") is True
    export_ok = permissions.get("export") is True
    if not (read_ok and accept_ok):
        deny_reasons.add("permission_denied")

    # 6. Receipt bindings, refusal, delivery, and digest integrity.
    interaction_id = str(interaction.get("interaction_id") or "")
    modality_id = str(modality.get("modality_id") or "")
    receipt_id = str(receipt.get("receipt_id") or "")
    if (
        str(receipt.get("interaction_id") or "") != interaction_id
        or str(receipt.get("modality_id") or "") != modality_id
    ):
        deny_reasons.add("binding_mismatch")

    response = receipt.get("response") if isinstance(receipt.get("response"), Mapping) else {}
    delivery = receipt.get("delivery") if isinstance(receipt.get("delivery"), Mapping) else {}
    resp_kind = str(response.get("kind") or "")
    delivery_state = str(delivery.get("state") or "")
    if resp_kind == "rejection":
        deny_reasons.add("user_refused")
    elif resp_kind != "affirmation" or delivery_state not in _COMPLETED_DELIVERY_STATES:
        deny_reasons.add("delivery_or_response_incomplete")

    evidence = receipt.get("evidence") if isinstance(receipt.get("evidence"), Mapping) else {}
    evidence_digest = str(evidence.get("digest") or "")
    if (
        not _HEX64_RE.fullmatch(artifact_sha)
        or evidence_digest != f"sha256:{artifact_sha}"
        or (expected_artifact_sha256 is not None and artifact_sha != expected_artifact_sha256)
    ):
        deny_reasons.add("digest_mismatch")

    # 7. Transport capability boundary (verified vs planned/unknown).
    transport_norm = str(transport or "offline").strip().lower()
    if transport_norm not in VERIFIED_TRANSPORTS:
        hold_reasons.add("transport_not_verified")

    if deny_reasons:
        status = "DENIED"
        reasons = sorted(deny_reasons | hold_reasons)
    elif hold_reasons:
        status = "HOLD"
        reasons = sorted(hold_reasons)
    else:
        status = "ACCEPTED_FOR_READBACK"
        reasons = []

    accepted = status == "ACCEPTED_FOR_READBACK"
    return {
        "schema": EXCHANGE_DECISION_SCHEMA,
        "exchange_id": exchange_id,
        "scope_ref": scope_ref,
        "audience": audience,
        "transport": transport_norm,
        "status": status,
        "reasons": reasons,
        "artifact_sha256": artifact_sha,
        "receipt_id": receipt_id,
        "interaction_id": interaction_id,
        "modality_id": modality_id,
        "authority": {
            "read": bool(read_ok and accepted),
            "export": bool(export_ok and accepted),
            "accept": accepted,
            "execute": False,
        },
        "execution_authorized": False,
        "auto_import": False,
        "live_bridge_verified": False,
    }
