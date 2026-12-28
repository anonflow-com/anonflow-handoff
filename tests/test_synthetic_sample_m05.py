# SPDX-License-Identifier: Apache-2.0
"""Atlas r6.37 M05: isolated benign synthetic sample acceptance test for tc-12.

Exercises one complete benign synthetic modality -> interaction -> receipt round-trip
against the repository's Draft 2020-12 schemas and ConsolidatedGapStore /
match_receipt_to_gap helpers in an isolated temporary SQLite database.

Zero live transport, zero external files, zero secrets, and non-granting evidence only
(authority == "ADVISORY_EVIDENCE_ONLY", execution_authority: false).
"""

from __future__ import annotations

import contextlib
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
SCHEMA_DIR = ROOT / "api" / "schemas"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from anonflow_handoff import (
    ConsolidatedGapStore,
    consolidate_gap_question,
    interaction_id_for_gap,
    match_receipt_to_gap,
)

SAMPLE_DIGEST = "sha256:" + "5" * 64
SECRET_KEYS = frozenset({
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


def _collect_keys(node: object) -> set[str]:
    found: set[str] = set()
    if isinstance(node, dict):
        for key, value in node.items():
            if isinstance(key, str):
                found.add(key.lower())
            found.update(_collect_keys(value))
    elif isinstance(node, list):
        for item in node:
            found.update(_collect_keys(item))
    return found


def _load_validator(kind: str) -> Draft202012Validator:
    schema = json.loads((SCHEMA_DIR / f"anonflow.{kind}.v1.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def _benign_modality() -> dict:
    return {
        "schema": "anonflow.modality/v1",
        "modality_id": "urn:anonflow:modality:device-code",
        "kind": "device_code",
        "directions": ["present", "capture"],
        "capabilities": {
            "present": ["text"],
            "observed": ["code_entry"],
            "inferred": [],
        },
        "consent": {
            "required": False,
            "purpose": "Display one benign synthetic verification code prompt.",
        },
    }


def _benign_receipt(interaction_id: str) -> dict:
    return {
        "schema": "anonflow.receipt/v1",
        "receipt_id": "urn:anonflow:receipt:m05-synthetic-sample-0001",
        "interaction_id": interaction_id,
        "channel": "device_code",
        "modality_id": "urn:anonflow:modality:device-code",
        "response": {
            "kind": "affirmation",
            "source": "observed",
            "value": "synthetic-ack-m05",
        },
        "delivery": {
            "state": "read",
            "at": "2026-12-28T19:45:00Z",
            "transport_ref": "synthetic:m05-isolated",
        },
        "evidence": {
            "digest": SAMPLE_DIGEST,
            "pointer": "synthetic:/m05-sample.jsonl#1",
        },
        "created_at": "2026-12-28T19:45:00Z",
    }


class SyntheticSampleM05Tests(unittest.TestCase):
    def test_benign_modality_interaction_receipt_round_trip(self) -> None:
        modality = _benign_modality()
        self.assertEqual(list(_load_validator("modality").iter_errors(modality)), [])
        self.assertFalse(SECRET_KEYS & _collect_keys(modality))

        gap_id = "atlas-r637-m05-synthetic-gap"
        gap_revision = 1
        projects_a = ["anonflow-com/anonflow-handoff", "uritime/urireactor"]
        projects_b = list(reversed(projects_a))
        expected_id = interaction_id_for_gap(gap_id, gap_revision, projects_a)

        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "m05-gaps.sqlite"
            with contextlib.closing(ConsolidatedGapStore(db_path)) as store1:
                interaction1, created1 = consolidate_gap_question(
                    gap_id=gap_id,
                    gap_revision=gap_revision,
                    projects=projects_a,
                    instruction="Confirm benign synthetic sample M05 (no live effect).",
                    initiator_system="urg",
                    initiator_principal="agent:synthetic-test",
                    subject_id="synthetic:owner",
                    created_at="2026-12-28T19:40:00Z",
                    channel="device_code",
                    modality_id=modality["modality_id"],
                    transport="internal",
                    store=store1,
                )

            with contextlib.closing(ConsolidatedGapStore(db_path)) as store2:
                interaction2, created2 = consolidate_gap_question(
                    gap_id=gap_id,
                    gap_revision=gap_revision,
                    projects=projects_b,
                    instruction="Confirm benign synthetic sample M05 (no live effect).",
                    initiator_system="urg",
                    initiator_principal="agent:synthetic-test",
                    subject_id="synthetic:owner",
                    created_at="2026-12-28T19:41:00Z",
                    channel="device_code",
                    modality_id=modality["modality_id"],
                    transport="internal",
                    store=store2,
                )

        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(interaction1, interaction2)
        self.assertEqual(interaction1["interaction_id"], expected_id)
        self.assertEqual(list(_load_validator("interaction").iter_errors(interaction1)), [])
        self.assertFalse(SECRET_KEYS & _collect_keys(interaction1))

        receipt = _benign_receipt(expected_id)
        self.assertEqual(list(_load_validator("receipt").iter_errors(receipt)), [])
        self.assertFalse(SECRET_KEYS & _collect_keys(receipt))

        match = match_receipt_to_gap(
            receipt,
            expected_interaction_id=expected_id,
            expected_gap_id=gap_id,
            expected_gap_revision=gap_revision,
            observed_gap_revision=gap_revision,
        )
        self.assertTrue(match.closes_gap)
        self.assertEqual(match.reason, "matched_evidence_for_validator")
        self.assertEqual(match.authority, "ADVISORY_EVIDENCE_ONLY")
        self.assertEqual(match.interaction_id, expected_id)
        self.assertEqual(match.evidence_digest, SAMPLE_DIGEST)
        self.assertEqual(match.answer_value, "synthetic-ack-m05")

    def test_benign_sample_fail_closed_rejections(self) -> None:
        gap_id = "atlas-r637-m05-synthetic-gap"
        gap_revision = 1
        expected_id = interaction_id_for_gap(gap_id, gap_revision, ["anonflow-com/anonflow-handoff"])
        base = _benign_receipt(expected_id)

        read_only = copy.deepcopy(base)
        del read_only["response"]

        silence = copy.deepcopy(base)
        silence["response"] = {"kind": "silence", "source": "observed"}

        bad_digest = copy.deepcopy(base)
        bad_digest["evidence"] = {"digest": "sha256:not-hex", "pointer": "synthetic:/m05#1"}

        with_secret = copy.deepcopy(base)
        with_secret["response"]["token"] = "nope"

        wrong_session = _benign_receipt(interaction_id_for_gap("other-gap", 1, ["anonflow-com/anonflow-handoff"]))

        cases = [
            ("read_receipt_without_answer", read_only, 1),
            ("silence_does_not_close_gap", silence, 1),
            ("stale_gap_revision", copy.deepcopy(base), 0),
            ("invalid_receipt_schema", bad_digest, 1),
            ("secret_field_forbidden", with_secret, 1),
            ("interaction_mismatch", wrong_session, 1),
        ]
        for expected_reason, receipt, observed_rev in cases:
            with self.subTest(reason=expected_reason):
                res = match_receipt_to_gap(
                    receipt,
                    expected_interaction_id=expected_id,
                    expected_gap_id=gap_id,
                    expected_gap_revision=gap_revision,
                    observed_gap_revision=observed_rev,
                )
                self.assertFalse(res.closes_gap)
                self.assertEqual(res.reason, expected_reason)
                self.assertIsNone(res.answer_value)


if __name__ == "__main__":
    unittest.main()
