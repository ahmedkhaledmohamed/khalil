"""Offline preview of one PM AI Partner evidence-review proposal.

This module is deliberately not a skill, ExecutionBus request, approval callback,
or MCP client. A successful preview never authorizes or performs retrieval.
"""

import argparse
import hashlib
import json
import os
import re
import stat
import sys

MAX_BYTES = 4096
FIELDS = {"version", "kind", "recordId", "recordSha256", "outcomeId", "artifactPath"}
ID = re.compile(r"[a-z0-9][a-z0-9._-]{0,79}", re.ASCII)
PART = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", re.ASCII)
HASH = re.compile(r"[a-f0-9]{64}", re.ASCII)


def _path(value):
    return (isinstance(value, str) and len(value) <= 256
            and all(PART.fullmatch(part) for part in value.split("/")))


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate proposal key")
        result[key] = value
    return result


def preview(raw: bytes, allowed_path: str) -> dict:
    """Validate a small request against separately selected exact preview scope."""
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("invalid proposal size")
    if not _path(allowed_path):
        raise ValueError("invalid reviewer-selected preview path")
    try:
        proposal = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (UnicodeError, RecursionError, ValueError) as exc:
        raise ValueError("invalid proposal JSON") from exc
    if (not isinstance(proposal, dict) or set(proposal) != FIELDS
            or type(proposal["version"]) is not int or proposal["version"] != 1
            or proposal["kind"] != "pm-hub-evidence-review"):
        raise ValueError("unsupported proposal fields or version")
    for field in ("recordId", "outcomeId"):
        if not isinstance(proposal[field], str) or not ID.fullmatch(proposal[field]):
            raise ValueError("invalid record or outcome ID")
    fingerprint = proposal["recordSha256"]
    if not isinstance(fingerprint, str) or not HASH.fullmatch(fingerprint):
        raise ValueError("invalid record fingerprint")
    if not _path(proposal["artifactPath"]) or proposal["artifactPath"] != allowed_path:
        raise ValueError("artifact outside exact preview scope")
    return {
        "version": 1,
        "kind": "pm-hub-evidence-review-preview",
        "status": "review_required",
        "executionAllowed": False,
        "proposalSha256": hashlib.sha256(raw).hexdigest(),
        "recordId": proposal["recordId"],
        "recordSha256": fingerprint,
        "outcomeId": proposal["outcomeId"],
        "artifactPath": allowed_path,
        "requestedOperation": "The Hub read_artifact (evidence-v1)",
        "note": "Preview only. Separate authenticated access and approval are required; no action was dispatched.",
    }


def _read_file(path):
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as source:
        if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
            raise ValueError("expected regular proposal file")
        return source.read(MAX_BYTES + 1)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("proposal")
    parser.add_argument("--allow-path", required=True, help="Exact reviewer-selected preview path; not access authorization")
    args = parser.parse_args(argv)
    try:
        result = preview(_read_file(args.proposal), args.allow_path)
    except (OSError, ValueError):
        print("Cannot preview: invalid proposal or exact preview scope.", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
