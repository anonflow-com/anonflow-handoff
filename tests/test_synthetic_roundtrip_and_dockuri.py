# SPDX-License-Identifier: Apache-2.0
"""DockURI catalog conformance and Atlas r6.52 P2 synthetic roundtrip tests (tc-12)."""

from __future__ import annotations

import copy
import hashlib
import importlib
import json
import re
import unittest
from pathlib import Path
from typing import Any

from anonflow_handoff.artifact_exchange import (
    EXCHANGE_DECISION_SCHEMA,
    MAX_EXCHANGE_BYTES,
    VERIFIED_TRANSPORTS,
    evaluate_artifact_exchange_handoff,
)

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "operations" / "dockuri.json"
FIXTURES = ROOT / "tests" / "fixtures"
SECRET_RE = re.compile(
    r"(?:ghp_[A-Za-z0-9]{10,}|github_pat_[A-Za-z0-9_]{10,}|sk-[A-Za-z0-9_-]{12,}"
    r"|AKIA[0-9A-Z]{16}|Bearer\s+[A-Za-z0-9._\-]{8,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)


def _load_strict(path: Path) -> dict[str, Any]:
    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key, value in pairs:
            if key in out:
                raise ValueError(f"duplicate JSON key: {key}")
            out[key] = value
        return out

    def reject_constant(token: str) -> Any:
        raise ValueError(f"invalid JSON constant: {token}")

    data = json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=unique_object,
        parse_constant=reject_constant,
    )
    if not isinstance(data, dict):
        raise TypeError("manifest must be a JSON object")
    return data


def _fixture_doc(filename: str, name: str) -> dict[str, Any]:
    entries = json.loads((FIXTURES / filename).read_text(encoding="utf-8"))
    for item in entries:
        if item["name"] == name:
            return copy.deepcopy(item["document"])
    raise KeyError(f"{filename}:{name}")


def _roundtrip_inputs(*, transport: str = "offline") -> dict[str, Any]:
    payload_bytes = json.dumps(
        {"artifact": "synthetic-private-note", "revision": 1},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    artifact_sha = hashlib.sha256(payload_bytes).hexdigest()
    receipt = _fixture_doc("receipt.json", "handoff.confirmed")
    receipt["evidence"]["digest"] = f"sha256:{artifact_sha}"
    return {
        "exchange_manifest": {
            "schema": "uriexchange.manifest/v1-draft",
            "exchange_id": "ex-r652-roundtrip-001",
            "timestamp_utc": "2026-12-11T21:08:30Z",
            "scope_ref": "scope://wellmanifest/atlas/r652",
            "audience": "owner",
            "manifest_sha256": hashlib.sha256(b"manifest-r652").hexdigest(),
            "artifact_sha256": artifact_sha,
            "bytes": len(payload_bytes),
            "supersedes_sha256": None,
            "execution_authority": False,
            "auto_import": False,
        },
        "grant": {
            "scope_ref": "scope://wellmanifest/atlas/r652",
            "audience": "owner",
            "revoked": False,
            "expires_at": "2026-12-11T21:15:00Z",
            "permissions": {"read": True, "accept": True, "export": False, "execute": False},
        },
        "interaction": _fixture_doc("interaction.json", "handoff"),
        "modality": _fixture_doc("modality.json", "basic"),
        "receipt": receipt,
        "now": "2026-12-11T21:09:40Z",
        "expected_artifact_sha256": artifact_sha,
        "transport": transport,
    }


class AnonflowDockuriManifestTests(unittest.TestCase):
    def test_manifest_is_strict_read_only_and_secret_free(self) -> None:
        raw = MANIFEST_PATH.read_text(encoding="utf-8")
        self.assertNotIn("/home/", raw)
        self.assertNotIn("/Users/", raw)
        self.assertIsNone(SECRET_RE.search(raw))

        manifest = _load_strict(MANIFEST_PATH)
        self.assertEqual(manifest["schema"], "wellmanifest.dockuri/manifest/v1")
        self.assertEqual(manifest["app"], "anonflow-handoff")
        self.assertEqual(manifest["authority"], "catalog_only_no_execution_grant")
        self.assertIs(manifest["grants_execution_authority"], False)

        ops = manifest["operations"]
        self.assertEqual(len(ops), 4)
        self.assertEqual(len({op["id"] for op in ops}), 4)
        self.assertEqual(len({op["uri"] for op in ops}), 4)

        for op in ops:
            self.assertTrue(op["uri"].startswith("proc://anonflow-handoff/"))
            self.assertEqual(op["effects"], ["pure"])
            self.assertIn("inputSchema", op)
            self.assertIn("outputSchema", op)

            rel_path, fn_name = op["runtimeRef"].split(":", 1)
            self.assertTrue((ROOT / rel_path).is_file(), rel_path)
            mod_name = rel_path.removeprefix("src/").removesuffix(".py").replace("/", ".")
            module = importlib.import_module(mod_name)
            self.assertTrue(callable(getattr(module, fn_name)), op["runtimeRef"])


class SyntheticPrivateArtifactRoundtripTests(unittest.TestCase):
    def test_verified_transports_accept_for_readback_without_execution_or_live_claim(self) -> None:
        for transport in sorted(VERIFIED_TRANSPORTS):
            with self.subTest(transport=transport):
                decision = evaluate_artifact_exchange_handoff(**_roundtrip_inputs(transport=transport))
                self.assertEqual(decision["schema"], EXCHANGE_DECISION_SCHEMA)
                self.assertEqual(decision["status"], "ACCEPTED_FOR_READBACK")
                self.assertEqual(decision["reasons"], [])
                self.assertIs(decision["execution_authorized"], False)
                self.assertIs(decision["auto_import"], False)
                self.assertIs(decision["live_bridge_verified"], False)
                self.assertIs(decision["authority"]["execute"], False)

    def test_unverified_transports_hold_fail_closed(self) -> None:
        for transport in ("ws", "nats"):
            with self.subTest(transport=transport):
                decision = evaluate_artifact_exchange_handoff(**_roundtrip_inputs(transport=transport))
                self.assertEqual(decision["status"], "HOLD")
                self.assertIn("transport_not_verified", decision["reasons"])
                self.assertIs(decision["authority"]["accept"], False)
                self.assertIs(decision["live_bridge_verified"], False)

    def test_tampered_digest_execute_grant_secret_and_size_limit_denied(self) -> None:
        tampered = _roundtrip_inputs()
        tampered["expected_artifact_sha256"] = "0" * 64
        res = evaluate_artifact_exchange_handoff(**tampered)
        self.assertEqual(res["status"], "DENIED")
        self.assertIn("digest_mismatch", res["reasons"])

        exec_grant = _roundtrip_inputs()
        exec_grant["grant"]["permissions"]["execute"] = True
        res = evaluate_artifact_exchange_handoff(**exec_grant)
        self.assertEqual(res["status"], "DENIED")
        self.assertIn("execution_authority_forbidden", res["reasons"])

        with_secret = _roundtrip_inputs()
        with_secret["exchange_manifest"]["note"] = "sk-" + ("x" * 24)
        res = evaluate_artifact_exchange_handoff(**with_secret)
        self.assertEqual(res["status"], "DENIED")
        self.assertIn("secret_detected", res["reasons"])

        oversized = _roundtrip_inputs()
        oversized["exchange_manifest"]["bytes"] = MAX_EXCHANGE_BYTES + 1
        res = evaluate_artifact_exchange_handoff(**oversized)
        self.assertEqual(res["status"], "DENIED")
        self.assertIn("size_limit_exceeded", res["reasons"])


if __name__ == "__main__":
    unittest.main()
