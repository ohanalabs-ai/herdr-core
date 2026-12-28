"""Write a local Vote report or verify a prior report against an external trust record."""
import argparse
import base64
import json
import os
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from . import fixture, new_signer, run, verify


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def read(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 128 * 1024:
        raise ValueError("Supply a regular JSON file of at most 128 KiB")
    obj = json.loads(path.read_bytes(), object_pairs_hook=unique)
    if not isinstance(obj, dict):
        raise ValueError("Expected one JSON object")
    return obj


def write(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    ops = parser.add_subparsers(dest="op", required=True)
    record = ops.add_parser("run")
    record.add_argument("--ticket", required=True)
    record.add_argument("--requirement", required=True)
    source = record.add_mutually_exclusive_group()
    source.add_argument("--case", choices=("missing", "corrected"), default="missing")
    source.add_argument("--manifest", type=Path)
    for command in (record, ops.add_parser("verify")):
        command.add_argument("--report", required=True, type=Path)
        command.add_argument("--trust", required=True, type=Path)
    args = parser.parse_args()
    if args.op == "run":
        if args.report.resolve() == args.trust.resolve() or args.trust.exists():
            raise ValueError("Choose two fresh, distinct output paths")
        manifest = read(args.manifest) if args.manifest else fixture(args.case)
        signer = new_signer()
        report = run(args.ticket, args.requirement, manifest, signer=signer)
        if not verify(report, signer.public_key()):
            raise ValueError("Recorder self-check failed")
        write(args.report, report)
        pin = base64.b64encode(signer.public_key().public_bytes_raw()).decode("ascii")
        write(args.trust, dict(run_id=report["run_id"], public_key=pin))
    else:
        report, trust = read(args.report), read(args.trust)
        if set(trust) != {"run_id", "public_key"} or not isinstance(trust["run_id"], str):
            raise ValueError("Expected a trusted key and run ID")
        key = Ed25519PublicKey.from_public_bytes(base64.b64decode(trust["public_key"], validate=True))
        if not verify(report, key, expected_run_id=trust["run_id"]):
            raise ValueError("Run, policy, evidence or signature mismatch")
    print(json.dumps(dict(verified=True, run_id=report["run_id"], status=report["status"],
                          gaps=len(report["gaps"]), receipts=len(report["receipts"]),
                          human_hold=report["human_hold"], deployed=report["deployed"])))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except (OSError, TypeError, ValueError, RecursionError) as error:
        raise SystemExit(f"Vote review failed. {error}") from None
