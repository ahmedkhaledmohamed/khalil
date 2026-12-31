# Optional PM AI Partner evidence-review preview

Khalil's existing execution policy, MCP discovery and action dispatch remain unchanged. A portable PM AI Partner record can propose a follow-up without carrying execution authority. This is a local, offline preview, not an integration endpoint or registered skill.

```sh
python3 pm_review_preview.py /path/to/proposal.json --allow-path fictional/docs/sharing.md
```

The operator selects the exact artifact path independently of the untrusted proposal. This bounds preview scope only; it does not grant read permission. The parser accepts a bounded UTF-8 JSON object with exactly six fields: version 1, kind `pm-hub-evidence-review`, recordId, recordSha256 (lowercase SHA-256 of exact record bytes), outcomeId, artifactPath. IDs and paths use a restricted ASCII subset; no relative traversal, absolute path, URL, percent encoding, spaces or path normalization. Duplicate JSON keys, unknown fields, type mismatches, invalid fingerprints, ambiguous path strings and a different selected path are rejected.

The only preview output is `review_required` and `executionAllowed: false`, with the exact input proposal SHA-256, record fingerprint, IDs and human-readable requested operation: The Hub read_artifact (evidence-v1). It never resolves the path, sends a request, reads a Hub artifact, creates approval state or instantiates an ExecutionBus. It is not an ActionRequest or an approval callback; arbitrary action names, arguments, permission overrides and embedded approvals are not part of the schema. Some valid Hub paths are intentionally unsupported. Hashes identify bytes; they do not prove identity, authority, or freshness. No record is resolved by this tool.

The [PM AI Partner framework](https://github.com/ahmedkhaledmohamed/PM-AI-Partner-Framework) owns the producer and decision record. An actual authorized read remains an independent manual action. Do not route preview output directly into the skill registry, MCP bridge, or execution layer. Any future runtime adapter must use an explicitly allowlisted operation, authenticate the user, bind approval to exact arguments, scope, proposal identity and expiry, prevent replay and route through the existing execution policy with audit and verification. This source preview supplies none of that runtime behavior.

Run the standalone stdlib tests: `python3 -m unittest discover -s tests -p test_pm_review_preview.py`. The full Khalil test suite remains required in its normal environment. No service startup or connector configuration is necessary for these preview tests.
