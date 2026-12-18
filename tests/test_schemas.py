"""Check the Anonflow v1 schema drafts against their synthetic examples.

Run: python3 tests/test_schemas.py   (needs the jsonschema package)
"""
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent
KINDS = ("interaction", "modality", "receipt")
SECRET_KEYS = {
    "password", "passwd", "secret", "client_secret", "token", "access_token",
    "refresh_token", "private_key", "api_key", "credentials",
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def keys(node):
    if isinstance(node, dict):
        for key, value in node.items():
            yield key.lower()
            yield from keys(value)
    elif isinstance(node, list):
        for value in node:
            yield from keys(value)


class SchemaExamples(unittest.TestCase):
    def cases(self):
        for kind in KINDS:
            schema = read(ROOT.parent / f"api/schemas/anonflow.{kind}.v1.schema.json")
            Draft202012Validator.check_schema(schema)
            for case in read(ROOT / f"fixtures/{kind}.json"):
                errors = list(Draft202012Validator(schema).iter_errors(case["document"]))
                yield kind, case, errors

    def test_examples_give_the_expected_result(self):
        for kind, case, errors in self.cases():
            with self.subTest(kind=kind, name=case["name"]):
                found = [error.message for error in errors]
                self.assertEqual(found, case["errors"])

    def test_each_schema_accepts_an_example(self):
        accepted = {kind for kind, _, errors in self.cases() if not errors}
        self.assertEqual(accepted, set(KINDS))

    def test_examples_hold_no_secret_fields(self):
        for kind, case, _ in self.cases():
            with self.subTest(kind=kind, name=case["name"]):
                self.assertFalse(SECRET_KEYS & set(keys(case["document"])))


if __name__ == "__main__":
    unittest.main()
