# SPDX-License-Identifier: Apache-2.0
"""Tests for restart-safe consolidated URG gap questions and receipt matching (tc-12)."""

from __future__ import annotations

import contextlib
import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from anonflow_handoff import (
    ConsolidatedGapStore,
    consolidate_gap_question,
    interaction_id_for_gap,
    load_handoff_json,
    match_receipt_to_gap,
)

DIGEST = "sha256:" + "a" * 64


def _base_receipt(interaction_id: str) -> dict:
    return {
        "schema": "anonflow.receipt/v1",
        "receipt_id": "urn:anonflow:receipt:gap-20261226-0001",
        "interaction_id": interaction_id,
        "channel": "device_code",
        "modality_id": "urn:anonflow:modality:device-code",
        "response": {
            "kind": "utterance",
            "source": "observed",
            "value": "Use the company account.",
        },
        "delivery": {
            "state": "read",
            "at": "2026-12-26T19:45:00Z",
            "transport_ref": "device:req-1",
        },
        "evidence": {
            "digest": DIGEST,
            "pointer": "audit:/gaps.jsonl#1",
        },
        "created_at": "2026-12-26T19:45:00Z",
    }


class ConsolidatedGapTests(unittest.TestCase):
    def test_deterministic_interaction_id_and_restart_idempotency(self) -> None:
        id_a = interaction_id_for_gap("gap-42", 2, ["taskinity/api", "uritime/uribus"])
        id_b = interaction_id_for_gap("gap-42", 2, ["uritime/uribus", "taskinity/api", "taskinity/api"])
        id_next_rev = interaction_id_for_gap("gap-42", 3, ["taskinity/api", "uritime/uribus"])
        self.assertEqual(id_a, id_b)
        self.assertNotEqual(id_a, id_next_rev)

        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "gaps.sqlite"
            store1 = ConsolidatedGapStore(db)
            doc1, created1 = consolidate_gap_question(
                gap_id="gap-42",
                gap_revision=2,
                projects=["taskinity/api", "uritime/uribus"],
                instruction="Which account owns this shared URG gap?",
                initiator_system="urg",
                initiator_principal="agent:coordinator",
                subject_id="owner:tom",
                created_at="2026-12-26T19:40:00Z",
                store=store1,
            )
            store1.close()

            # Simulate restart with reversed project ordering.
            store2 = ConsolidatedGapStore(db)
            doc2, created2 = consolidate_gap_question(
                gap_id="gap-42",
                gap_revision=2,
                projects=["uritime/uribus", "taskinity/api"],
                instruction="Which account owns this shared URG gap?",
                initiator_system="urg",
                initiator_principal="agent:coordinator",
                subject_id="owner:tom",
                created_at="2026-12-26T19:41:00Z",
                store=store2,
            )
            store2.close()

        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(doc1, doc2)

    def test_bad_receipt_times_never_reach_the_validator(self) -> None:
        iid = interaction_id_for_gap("gap-42", 2, ["test/api"])
        for moment in (
            "2026-02-30T12:00:00Z",
            "not-a-time",
            "2026-12-26T19:45:00",
            "2026-12-26",
            "2026-12-26T19:45:00+01:60",
            "2026-12-26T19:45:00+24:00",
        ):
            for field in ("created_at", "delivery"):
                with self.subTest(field=field, moment=moment):
                    receipt = _base_receipt(iid)
                    if field == "delivery":
                        receipt["delivery"]["at"] = moment
                    else:
                        receipt[field] = moment
                    result = match_receipt_to_gap(
                        receipt,
                        expected_interaction_id=iid,
                        expected_gap_id="gap-42",
                        expected_gap_revision=2,
                    )
                    self.assertFalse(result.closes_gap)
                    self.assertEqual(result.reason, "invalid_receipt_schema")
                    self.assertIsNone(result.answer_value)
                    self.assertIsNone(result.evidence_digest)

    def test_bad_clocks_do_not_reserve_the_question(self) -> None:
        kwargs = dict(
            gap_id="gap-42",
            gap_revision=2,
            projects=["test/api"],
            instruction="Which test account?",
            initiator_system="urg",
            initiator_principal="agent:coordinator",
            subject_id="owner:test",
            created_at="2024-02-29T22:17:12.123456+01:30",
        )
        with tempfile.TemporaryDirectory() as tmp, contextlib.closing(
            ConsolidatedGapStore(Path(tmp) / "gaps.sqlite")
        ) as store:
            for attr in ("created_at", "deadline"):
                with self.subTest(field=attr), self.assertRaisesRegex(ValueError, "invalid interaction"):
                    consolidate_gap_question(**{**kwargs, attr: "2026-02-29T00:00:00Z"}, store=store)
            item, created = consolidate_gap_question(**kwargs, store=store)
            self.assertTrue(created)
            self.assertEqual(item["created_at"], kwargs["created_at"])

    def test_missing_validator_cannot_make_receipts_trusted(self) -> None:
        iid = interaction_id_for_gap("gap-42", 2, ["test/api"])
        with patch.dict(sys.modules, {"jsonschema": None}):
            match = match_receipt_to_gap(
                _base_receipt(iid),
                expected_interaction_id=iid,
                expected_gap_id="gap-42",
                expected_gap_revision=2,
            )
        self.assertFalse(match.closes_gap)
        self.assertEqual(match.reason, "invalid_receipt_schema")
        self.assertIsNone(match.answer_value)

    def test_read_receipt_silence_and_stale_revision_never_close_gap(self) -> None:
        iid = interaction_id_for_gap("gap-42", 2, ["p1", "p2"])

        read_only = _base_receipt(iid)
        del read_only["response"]
        res = match_receipt_to_gap(
            read_only,
            expected_interaction_id=iid,
            expected_gap_id="gap-42",
            expected_gap_revision=2,
            observed_gap_revision=2,
        )
        self.assertFalse(res.closes_gap)
        self.assertEqual(res.reason, "read_receipt_without_answer")

        silence = _base_receipt(iid)
        silence["response"] = {"kind": "silence", "source": "observed"}
        res = match_receipt_to_gap(
            silence,
            expected_interaction_id=iid,
            expected_gap_id="gap-42",
            expected_gap_revision=2,
            observed_gap_revision=2,
        )
        self.assertFalse(res.closes_gap)
        self.assertEqual(res.reason, "silence_does_not_close_gap")

        stale = _base_receipt(iid)
        res = match_receipt_to_gap(
            stale,
            expected_interaction_id=iid,
            expected_gap_id="gap-42",
            expected_gap_revision=2,
            observed_gap_revision=1,
        )
        self.assertFalse(res.closes_gap)
        self.assertEqual(res.reason, "stale_gap_revision")

    def test_fail_closed_checks_and_valid_evidence_match(self) -> None:
        iid = interaction_id_for_gap("gap-42", 2, ["p1", "p2"])

        wrong_session = _base_receipt(interaction_id_for_gap("gap-99", 1, ["p1"]))
        self.assertEqual(
            match_receipt_to_gap(
                wrong_session,
                expected_interaction_id=iid,
                expected_gap_id="gap-42",
                expected_gap_revision=2,
            ).reason,
            "interaction_mismatch",
        )

        failed = _base_receipt(iid)
        failed["delivery"] = {"state": "failed", "at": "2026-12-26T19:45:00Z", "error_code": "smtp_535"}
        self.assertEqual(
            match_receipt_to_gap(
                failed,
                expected_interaction_id=iid,
                expected_gap_id="gap-42",
                expected_gap_revision=2,
            ).reason,
            "delivery_not_completed",
        )

        rejected = _base_receipt(iid)
        rejected["response"] = {"kind": "rejection", "source": "observed", "reason_code": "confirmation_mismatch"}
        self.assertEqual(
            match_receipt_to_gap(
                rejected,
                expected_interaction_id=iid,
                expected_gap_id="gap-42",
                expected_gap_revision=2,
            ).reason,
            "response_rejection",
        )

        inferred_no_consent = _base_receipt(iid)
        inferred_no_consent["response"]["source"] = "inferred"
        inferred_no_consent["consent"] = {"granted": False, "purpose": "classifier answer"}
        self.assertEqual(
            match_receipt_to_gap(
                inferred_no_consent,
                expected_interaction_id=iid,
                expected_gap_id="gap-42",
                expected_gap_revision=2,
            ).reason,
            "inferred_without_consent",
        )

        no_evidence = _base_receipt(iid)
        del no_evidence["evidence"]
        self.assertEqual(
            match_receipt_to_gap(
                no_evidence,
                expected_interaction_id=iid,
                expected_gap_id="gap-42",
                expected_gap_revision=2,
            ).reason,
            "missing_evidence_digest",
        )

        with_secret = copy.deepcopy(_base_receipt(iid))
        with_secret["response"]["token"] = "nope"
        self.assertEqual(
            match_receipt_to_gap(
                with_secret,
                expected_interaction_id=iid,
                expected_gap_id="gap-42",
                expected_gap_revision=2,
            ).reason,
            "secret_field_forbidden",
        )

        valid = _base_receipt(iid)
        res = match_receipt_to_gap(
            valid,
            expected_interaction_id=iid,
            expected_gap_id="gap-42",
            expected_gap_revision=2,
            observed_gap_revision=2,
        )
        self.assertTrue(res.closes_gap)
        self.assertEqual(res.reason, "matched_evidence_for_validator")
        self.assertEqual(res.evidence_digest, DIGEST)
        self.assertEqual(res.answer_value, "Use the company account.")
        self.assertEqual(res.authority, "ADVISORY_EVIDENCE_ONLY")

    def test_bool_and_invalid_revision_fail_closed(self) -> None:
        iid = interaction_id_for_gap("gap-42", 1, ["p1"])
        receipt = _base_receipt(iid)

        for bad_expected in (True, False, 0, -1, "1"):
            with self.subTest(expected_gap_revision=bad_expected), self.assertRaises(ValueError):
                match_receipt_to_gap(
                    receipt,
                    expected_interaction_id=iid,
                    expected_gap_id="gap-42",
                    expected_gap_revision=bad_expected,  # type: ignore[arg-type]
                )

        for bad_observed in (True, False, "1", 1.0):
            with self.subTest(observed_gap_revision=bad_observed):
                res = match_receipt_to_gap(
                    receipt,
                    expected_interaction_id=iid,
                    expected_gap_id="gap-42",
                    expected_gap_revision=1,
                    observed_gap_revision=bad_observed,  # type: ignore[arg-type]
                )
                self.assertFalse(res.closes_gap)
                self.assertEqual(res.reason, "stale_gap_revision")

    def test_non_mapping_receipt_and_invalid_response_kind_fail_closed(self) -> None:
        iid = interaction_id_for_gap("gap-42", 2, ["p1"])
        for bad_receipt in (None, [], "text", 123):
            with self.subTest(receipt_type=type(bad_receipt).__name__):
                res = match_receipt_to_gap(
                    bad_receipt,  # type: ignore[arg-type]
                    expected_interaction_id=iid,
                    expected_gap_id="gap-42",
                    expected_gap_revision=2,
                )
                self.assertFalse(res.closes_gap)
                self.assertEqual(res.reason, "invalid_receipt_type")
                self.assertIsNone(res.receipt_id)

        for bad_kind in (None, "", 123):
            with self.subTest(kind=bad_kind):
                receipt = _base_receipt(iid)
                receipt["response"]["kind"] = bad_kind
                # Unmocked schema validation rejects before response inspection.
                res_schema = match_receipt_to_gap(
                    receipt,
                    expected_interaction_id=iid,
                    expected_gap_id="gap-42",
                    expected_gap_revision=2,
                )
                self.assertFalse(res_schema.closes_gap)
                self.assertEqual(res_schema.reason, "invalid_receipt_schema")

                # Defense-in-depth guard also rejects if schema validation is bypassed.
                with patch("anonflow_handoff.consolidated._validate_schema", return_value=[]):
                    res_guard = match_receipt_to_gap(
                        receipt,
                        expected_interaction_id=iid,
                        expected_gap_id="gap-42",
                        expected_gap_revision=2,
                    )
                self.assertFalse(res_guard.closes_gap)
                self.assertEqual(res_guard.reason, "invalid_response_kind")

    def test_store_context_manager_and_rejects_nan(self) -> None:
        iid = interaction_id_for_gap("gap-77", 1, ["p1"])
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "gaps.sqlite"
            with ConsolidatedGapStore(db) as store:
                doc, created = consolidate_gap_question(
                    gap_id="gap-77",
                    gap_revision=1,
                    projects=["p1"],
                    instruction="Confirm store context manager.",
                    initiator_system="urg",
                    initiator_principal="agent:coordinator",
                    subject_id="owner:test",
                    created_at="2026-12-26T19:40:00Z",
                    store=store,
                )
                self.assertTrue(created)
                self.assertEqual(store.get(iid), doc)

                bad_doc = copy.deepcopy(doc)
                bad_doc["confidence"] = float("nan")
                with self.assertRaises(ValueError):
                    store.put_once(
                        interaction=bad_doc,
                        gap_id="gap-77",
                        gap_revision=2,
                        projects=("p1",),
                    )
                self.assertIsNone(store.get("urn:anonflow:session:00000000-0000-0000-0000-000000000000"))

    def test_load_handoff_json_strict_validation(self) -> None:
        self.assertEqual(load_handoff_json('{"ok": true, "n": 1}'), {"ok": True, "n": 1})

        for bad_input in (
            123,
            None,
            '{"a": 1, "a": 2}',
            '{"x": NaN}',
            '{"x": Infinity}',
            '{"x": -Infinity}',
            '[]',
            '"text"',
            '{"token": "nope"}',
            '{"nested": {"token": "nope"}}',
        ):
            with self.subTest(bad_input=bad_input), self.assertRaises(ValueError):
                load_handoff_json(bad_input)  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
