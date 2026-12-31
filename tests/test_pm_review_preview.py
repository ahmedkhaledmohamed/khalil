import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

from pm_review_preview import MAX_BYTES, preview

PATH = "fictional/docs/sharing.md"
PROPOSAL = {
    "version": 1, "kind": "pm-hub-evidence-review",
    "recordId": "saved-search-discovery", "recordSha256": "a" * 64,
    "outcomeId": "sharing", "artifactPath": PATH,
}


def encode(value):
    return json.dumps(value).encode()


class TestPMReviewPreview(unittest.TestCase):
    def test_valid_is_never_authorization(self):
        raw = encode(PROPOSAL)
        result = preview(raw, PATH)
        self.assertEqual(result["status"], "review_required")
        self.assertIs(result["executionAllowed"], False)
        self.assertEqual(result["proposalSha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result["recordSha256"], PROPOSAL["recordSha256"])
        self.assertEqual(result["artifactPath"], PATH)

    def test_byte_change_changes_fingerprint_not_status(self):
        raw = encode(PROPOSAL)
        revised = preview(raw + b"\n", PATH)
        self.assertNotEqual(revised["proposalSha256"], preview(raw, PATH)["proposalSha256"])
        self.assertIs(revised["executionAllowed"], False)

    def test_approval_or_execution_fields_are_rejected(self):
        for field, value in [("approval", True), ("approval_granted", True), ("executionAllowed", True),
                             ("tool", "write_artifact"), ("arguments", {"path": PATH}), ("command", "echo")]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                preview(encode(dict(PROPOSAL, **{field: value})), PATH)

    def test_malformed_duplicate_and_oversized_are_rejected(self):
        for raw in [b"", b" " * (MAX_BYTES + 1), b"\xff", b"[]", b"{", b'{"version":1,"version":1}',
                    b"[" * 2000 + b"]" * 2000]:
            with self.subTest(size=len(raw)), self.assertRaises(ValueError):
                preview(raw, PATH)
        duplicate = encode(PROPOSAL)[:-1] + b', "artifactPath": "fictional/docs/sharing.md"}'
        with self.assertRaises(ValueError):
            preview(duplicate, PATH)

    def test_exact_scope_and_path_validation(self):
        with self.assertRaises(ValueError):
            preview(encode(PROPOSAL), "fictional/docs/other.md")
        for path in ["/x", "../x", "a/../b", "a//b", "a/./b", "a\\b", "a%2Fb", "a\n", "x y", "ä", "x"*65]:
            with self.subTest(path=path), self.assertRaises(ValueError):
                preview(encode(dict(PROPOSAL, artifactPath=path)), path)

    def test_versions_types_and_fingerprints(self):
        for field, value in [("version", True), ("version", 1.0), ("version", 2),
                             ("kind", "execute"), ("recordId", "x\n"),
                             ("outcomeId", []), ("recordSha256", "A"*64)]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                preview(encode(dict(PROPOSAL, **{field: value})), PATH)

    def test_cli_scope_and_no_mutation(self):
        script = pathlib.Path(__file__).resolve().parents[1] / "pm_review_preview.py"
        with tempfile.TemporaryDirectory() as tmp:
            file = pathlib.Path(tmp) / "proposal.json"
            original = encode(PROPOSAL)
            file.write_bytes(original)
            def run(*args):
                return subprocess.run([sys.executable, str(script), str(file), *args], capture_output=True, text=True)
            valid = run("--allow-path", PATH)
            self.assertEqual(valid.returncode, 0, valid.stderr)
            self.assertIs(json.loads(valid.stdout)["executionAllowed"], False)
            self.assertNotEqual(run().returncode, 0)
            wrong = run("--allow-path", "other.md")
            self.assertEqual(wrong.returncode, 1)
            self.assertEqual(wrong.stdout, "")
            self.assertEqual(file.read_bytes(), original)
            self.assertEqual(list(pathlib.Path(tmp).iterdir()), [file])


if __name__ == "__main__":
    unittest.main()
