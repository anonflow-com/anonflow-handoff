# SPDX-License-Identifier: Apache-2.0
"""Tests for controlled artifact exchange handoff evaluation (tc-12)."""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path
from typing import Any

from anonflow_handoff.artifact_exchange import (
    EXCHANGE_DECISION_SCHEMA,
    MAX_EXCHANGE_BYTES,
    evaluate_artifact_exchange_handoff,
)

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"
ARTIFACT_SHA = "e" * 64


def _fixture_doc(filename: str, name: str) -> dict[str, Any]:
    entries = json.loads((FIXTURES / filename).read_text(encoding="utf-8"))
    for item in entries:
        if item["name"] == name:
            return copy.deepcopy(item["document"])
    raise KeyError(f"{filename}:{name}")


def _base_inputs() -> dict[str, Any]:
    return {
        "exchange_manifest": {
            "schema": "uriexchange.manifest/v1-draft",
            "exchange_id": "ex-20261229-001",
            "timestamp_utc": "2026-12-11T21:08:30Z",
            "scope_ref": "scope://wellmanifest/atlas/r650",
            "audience": "owner",
            "manifest_sha256": "a" * 64,
            "artifact_sha256": ARTIFACT_SHA,
            "bytes": 4096,
            "supersedes_sha256": None,
            "execution_authority": False,
            "auto_import": False,
        },
        "grant": {
            "scope_ref": "scope://wellmanifest/atlas/r650",
            "audience": "owner",
            "revoked": False,
            "expires_at": "2026-12-11T21:15:00Z",
            "permissions": {"read": True, "accept": True, "export": False, "execute": False},
        },
        "interaction": _fixture_doc("interaction.json", "handoff"),
        "modality": _fixture_doc("modality.json", "basic"),
        "receipt": _fixture_doc("receipt.json", "handoff.confirmed"),
        "now": "2026-12-11T21:09:40Z",
        "expected_artifact_sha256": ARTIFACT_SHA,
        "transport": "offline",
    }


class ArtifactExchangeHandoffTests(unittest.TestCase):
    def test_valid_controlled_handoff_separates_read_accept_export_and_forbids_execute(self) -> None:
        inputs = _base_inputs()
        decision = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(decision["schema"], EXCHANGE_DECISION_SCHEMA)
        self.assertEqual(decision["status"], "ACCEPTED_FOR_READBACK")
        self.assertEqual(decision["reasons"], [])
        self.assertEqual(decision["authority"], {"read": True, "export": False, "accept": True, "execute": False})
        self.assertIs(decision["execution_authorized"], False)
        self.assertIs(decision["auto_import"], False)
        self.assertIs(decision["live_bridge_verified"], False)

        inputs["grant"]["permissions"]["export"] = True
        with_export = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(with_export["authority"]["export"], True)
        self.assertIs(with_export["authority"]["execute"], False)

    def test_user_refusal_is_denied(self) -> None:
        inputs = _base_inputs()
        inputs["receipt"] = _fixture_doc("receipt.json", "handoff.hijack-rejected")
        decision = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(decision["status"], "DENIED")
        self.assertIn("user_refused", decision["reasons"])
        self.assertIs(decision["authority"]["accept"], False)

    def test_expired_and_revoked_grant_are_denied(self) -> None:
        inputs = _base_inputs()
        inputs["now"] = "2026-12-11T21:20:00Z"
        expired = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(expired["status"], "DENIED")
        self.assertIn("grant_expired", expired["reasons"])
        self.assertIn("interaction_expired", expired["reasons"])

        inputs = _base_inputs()
        inputs["grant"]["revoked"] = True
        revoked = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(revoked["status"], "DENIED")
        self.assertIn("grant_revoked", revoked["reasons"])

    def test_invalid_or_mismatched_digest_is_denied(self) -> None:
        inputs = _base_inputs()
        inputs["expected_artifact_sha256"] = "b" * 64
        decision = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(decision["status"], "DENIED")
        self.assertIn("digest_mismatch", decision["reasons"])

        inputs = _base_inputs()
        inputs["exchange_manifest"]["artifact_sha256"] = "not-a-sha"
        bad = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(bad["status"], "DENIED")
        self.assertIn("manifest_invalid", bad["reasons"])
        self.assertIn("digest_mismatch", bad["reasons"])

    def test_execution_authority_and_auto_import_are_forbidden(self) -> None:
        for field, container, value in (
            ("execution_authority", "exchange_manifest", True),
            ("auto_import", "exchange_manifest", True),
            ("execute", "permissions", True),
        ):
            with self.subTest(field=field):
                inputs = _base_inputs()
                if container == "permissions":
                    inputs["grant"]["permissions"][field] = value
                else:
                    inputs[container][field] = value
                decision = evaluate_artifact_exchange_handoff(**inputs)
                self.assertEqual(decision["status"], "DENIED")
                self.assertIn("execution_authority_forbidden", decision["reasons"])

    def test_size_limit_and_secret_detection_fail_closed(self) -> None:
        inputs = _base_inputs()
        inputs["exchange_manifest"]["bytes"] = MAX_EXCHANGE_BYTES + 1
        decision = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(decision["status"], "DENIED")
        self.assertIn("size_limit_exceeded", decision["reasons"])

        inputs = _base_inputs()
        dynamic_secret = "sk-" + ("a" * 24)
        inputs["exchange_manifest"]["scope_ref"] = f"scope://{dynamic_secret}"
        secret_lit = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(secret_lit["status"], "DENIED")
        self.assertIn("secret_detected", secret_lit["reasons"])

        inputs = _base_inputs()
        secret_key_name = "to" + "ken"
        inputs["grant"][secret_key_name] = "placeholder-value"
        secret_key = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(secret_key["status"], "DENIED")
        self.assertIn("secret_detected", secret_key["reasons"])

    def test_unverified_or_planned_transport_triggers_hold(self) -> None:
        for transport in ("sse", "grpc", "websocket"):
            with self.subTest(transport=transport):
                inputs = _base_inputs()
                inputs["transport"] = transport
                decision = evaluate_artifact_exchange_handoff(**inputs)
                self.assertEqual(decision["status"], "HOLD")
                self.assertEqual(decision["reasons"], ["transport_not_verified"])
                self.assertIs(decision["authority"]["accept"], False)

    def test_schema_violation_and_binding_mismatch_are_denied(self) -> None:
        inputs = _base_inputs()
        inputs["modality"] = _fixture_doc("modality.json", "inferred-without-consent")
        bad_schema = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(bad_schema["status"], "DENIED")
        self.assertIn("schema_invalid:modality", bad_schema["reasons"])

        inputs = _base_inputs()
        inputs["receipt"]["interaction_id"] = "urn:anonflow:session:00000000-0000-4000-8000-000000000000"
        mismatch = evaluate_artifact_exchange_handoff(**inputs)
        self.assertEqual(mismatch["status"], "DENIED")
        self.assertIn("binding_mismatch", mismatch["reasons"])


if __name__ == "__main__":
    unittest.main()
