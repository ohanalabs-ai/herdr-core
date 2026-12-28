# Vote release evidence rehearsal

**Can we tell a customer which Vote build is running and what still needs review?** Walk the `demo-website` crew through ticket `VOTE-18` for `planeodev/docker-voting-app-example`. Use only synthetic inputs. The review reads JSON and applies fixed rules locally. It never contacts a repository, cluster, scanner, model, agent service or credential store. It has no deploy or release operation.

## Five-minute walkthrough

Run from the repository root on Python 3.10+ with `cryptography` 42 or later. The examples were recorded with CPython 3.12.14 and `cryptography` 50.0.0. Use the app's Python environment if it provides these. Otherwise prepare a temporary environment from an approved package mirror.

```sh
umask 077
LAB="$(mktemp -d)"
python3 -m venv "$LAB/venv"
. "$LAB/venv/bin/activate"
python3 -m pip install --only-binary=:all: 'cryptography==50.0.0'
```

Once installed, the following review runs offline. Use a new directory for each rehearsal. The CLI refuses to overwrite either file.

```sh
python3 -m unittest planeo.security.test_pipeline -v
REVIEW="$(mktemp -d)"
mkdir "$REVIEW/reports" "$REVIEW/pins"
ASK='Show which Vote build is running and which release checks still need evidence before human review.'
for CASE in missing corrected; do
  python3 -m planeo.security run --ticket VOTE-18 --requirement "$ASK" --case "$CASE" \
    --report "$REVIEW/reports/$CASE.json" --trust "$REVIEW/pins/$CASE.json" || break
  python3 -m planeo.security verify \
    --report "$REVIEW/reports/$CASE.json" --trust "$REVIEW/pins/$CASE.json" || break
done
```

| Walkthrough | Expected decision | What to show the reviewer |
| --- | --- | --- |
| [Missing evidence](evidence/missing.json) | `blocked`, 6 gaps, 7 signed handoffs | Vote claims readiness. Neither candidate nor workload includes a digest. The synthetic advisory remains open. Inventory, build provenance, test and PR records are absent. |
| [Corrected evidence](evidence/corrected.json) | `review`, 0 gaps, 7 signed handoffs | All claims refer to the same candidate. A named PR approval is recorded. The release still needs a human decision. |
| Either case | `human_hold=true`, `deployed=false` | The operator can accept a rehearsal in the outer app. Its acceptance stays separate from these immutable reports. |

The second fixture replaces the first input. No software was patched and no vulnerability was assessed. The advisory ID `CVE-DEMO-001` is invented. The customer request is recorded verbatim and bound to the evidence. It does not change the rules or trigger commands. Use public demo text only.

### Reproduce a mismatch

Supply your own synthetic manifest with `--manifest` in place of `--case`. Try a passing test claim for a different build.

```sh
python3 - "$REVIEW" <<'PY'
import json, pathlib, sys
from planeo.security import fixture
manifest = fixture("corrected")
manifest["tests"]["revision"] = "b" * 40
(pathlib.Path(sys.argv[1]) / "other.json").write_text(json.dumps(manifest))
PY
python3 -m planeo.security run --ticket VOTE-18 --requirement "$ASK" \
  --manifest "$REVIEW/other.json" --report "$REVIEW/reports/other.json" --trust "$REVIEW/pins/other.json"
```

Expect `blocked` with one gap for release tests. A valid receipt can record a blocked decision. To check tampering, change only a copy of the signed output and retain the original public key and run ID.

```sh
sed 's/"deployed": false/"deployed": true/' "$REVIEW/reports/corrected.json" > "$REVIEW/changed.json"
python3 -m planeo.security verify --report "$REVIEW/changed.json" --trust "$REVIEW/pins/corrected.json"
```

Expect a nonzero exit with a mismatch. Verification also rejects missing or reordered receipts, unknown fields, a different run, replaced signatures and the wrong trusted key. The eight tests include a replay of the two archived examples with their accompanying public pins. Those files demonstrate reproducibility. Anyone able to replace both report and trust file could replace the whole example. Retain real verifier pins independently.

## Follow the work

Each edge has a source `role`, destination `to`, one-based `step`, `depends_on` prerequisites, `check_ids` and a short `summary`. The first two assignments are independent. Their deterministic order makes the example easy to replay. They represent logical handoffs by a local evaluator, with no live agent inference.

| Step | From → to | Evidence or decision |
| --- | --- | --- |
| 1 | Principal → Kubernetes | Compare readiness and workload image identity. |
| 2 | Principal → Docker | Check inventory, build and remediation claims. |
| 3 | Kubernetes → GitHub | Return `readiness` and `image` after step 1. |
| 4 | Docker → GitHub | Return `sbom`, `provenance` and `remediation` after step 2. |
| 5 | GitHub → Principal | Join both reports, check `tests` and `approval`. |
| 6 | Principal → Distinguished Engineer | Report all seven results and count gaps. |
| 7 | Distinguished Engineer → human | Request the first missing item or a human release review. |

Use the [corrected example](fixtures/corrected.json) as a field guide. Omit missing fields or sections as in the [incomplete example](fixtures/missing.json). The fixed candidate is a Vote image digest (`sha256:` and 64 lowercase hex characters) plus a 40-character lowercase Git revision. Workload readiness is a JSON boolean. A match requires the same digest throughout and the same revision for build, tests and approval. Inventory expects SPDX 2.3, remediation requires the exact advisory marked fixed, tests require passed and PR review requires approved with a named reviewer. Every record except candidate and workload needs an opaque reference. No reference is dereferenced.

The CLI accepts a single regular JSON file up to 128 KiB. Duplicate keys, unexpected sections, lists and unrecognized fields are rejected. Use compact identifiers of at most 128 characters for field values. The checks distinguish missing, contradictory and matching claims. They do not authenticate the reviewer, resolve the opaque evidence, prove freshness, verify the named images or certify compliance.

## Python integration

```python
from planeo.security import fixture, new_signer, run, verify

recorder = new_signer()
trusted_key = recorder.public_key()
report = run("VOTE-18", "Which build is running?", fixture("missing"), signer=recorder)
trusted_run = report["run_id"]  # Retain separately before handing a copy to another process.
assert verify(report, trusted_key, expected_run_id=trusted_run)
assert report["status"] == "blocked" and report["human_hold"] and not report["deployed"]
```

Use a Jira-style ticket and 1–4096 characters of customer text. Keep sensitive data out of the report. Pin the public key, run ID and expected request in the caller. A subsequent submission should match the active request before signoff. The reporter's embedded public key is informational. The standalone CLI generates an ephemeral key for each run and writes only the public key and run ID in the trust file.

One recorder signs each reported handoff **after** the review. The `planeo.vote.review.v1` payload commits to the whole review except the receipts, the handoff and the previous digest, starting with 64 zeros. The recorder uses Python's sorted compact ASCII JSON, SHA-256 and Ed25519 from [cryptography](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/). Verification replays this version of the rules, compares the complete review and checks every signature. Changing policy text or rules requires keeping the original verifier for old exports.

The signatures support local tamper detection. They do not attest to separate worker identities, protect against replacement of both recorder and verifier state, enforce policy before tool calls, or establish that the original claims were true. This is a local profile. It makes no OpenExecution, Agent Custody, post-quantum or FIPS conformance claim. For a future live integration, enforce scoped grants before each call, compare the gateway's observation to the signed summary and retain independently witnessed receipts. See [Agent Custody's receipt tutorials](https://agent-custody.dev/receipts/tutorials) and the [OpenExecution execution chain](https://github.com/Open-Execution/openexecution-provenance-spec/blob/master/spec/execution-chain.md).
