"""Offline Vote review. The signing key belongs to one lab recorder."""
import base64
import hashlib
import json
from pathlib import Path
from uuid import UUID, uuid4

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from .review import evaluate


PROFILE = "planeo.vote.review.v1"
DOMAIN = PROFILE.encode("ascii") + b"\x00"


def fixture(case="missing"):
    if case not in ("missing", "corrected"):
        raise ValueError("Expected missing or corrected")
    return json.loads((Path(__file__).parent / "fixtures" / f"{case}.json").read_bytes())


def new_signer():
    return Ed25519PrivateKey.generate()


def _encode(data):
    return base64.b64encode(data).decode("ascii")


def _wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")


def _claims(body):
    """Bind every receipt to the complete review, an ordered edge and its predecessor."""
    commitment = hashlib.sha256(_wire(body)).hexdigest()
    previous = "0" * 64
    for handoff in body["handoffs"]:
        claim = dict(review=commitment, handoff=handoff, previous=previous)
        digest = hashlib.sha256(_wire(claim)).hexdigest()
        yield dict(step=handoff["step"], role=handoff["role"], previous=previous, digest=digest)
        previous = digest


def run(ticket, requirement, manifest, *, signer=None):
    """Return a JSON-serializable review. Pass a signer to pin its key outside the report."""
    report = evaluate(ticket, requirement, manifest)
    if signer is None:
        signer = new_signer()
    if not isinstance(signer, Ed25519PrivateKey):
        raise ValueError("An Ed25519 recorder is required")
    report.update(profile=PROFILE, run_id=str(uuid4()), public_key=_encode(signer.public_key().public_bytes_raw()))
    report["receipts"] = [dict(claim, signature=_encode(signer.sign(DOMAIN + _wire(claim))))
                          for claim in _claims(report)]
    return report


def verify(report, public_key, *, expected_run_id=None):
    """Replay the policy and verify every signature against an independently trusted public key."""
    if not isinstance(public_key, Ed25519PublicKey) or not isinstance(report, dict):
        return False
    try:
        run_id = report["run_id"]
        if not isinstance(run_id, str) or str(UUID(run_id)) != run_id:
            return False
        if expected_run_id is not None and expected_run_id != run_id:
            return False
        body = evaluate(report["ticket"], report["requirement"], report["manifest"])
        body.update(profile=PROFILE, run_id=run_id, public_key=_encode(public_key.public_bytes_raw()))
        observed = {k: v for k, v in report.items() if k != "receipts"}
        if _wire(observed) != _wire(body) or not isinstance(report["receipts"], list):
            return False
        for claim, receipt in zip(_claims(body), report["receipts"], strict=True):
            signature = base64.b64decode(receipt["signature"], validate=True)
            if _wire(receipt) != _wire(dict(claim, signature=_encode(signature))):
                return False
            public_key.verify(signature, DOMAIN + _wire(claim))
        return True
    except (InvalidSignature, ValueError, TypeError, KeyError, RecursionError):
        return False
