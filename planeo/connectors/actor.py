"""Generate an immutable, single-record Substrate actor template for synthetic data."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import secrets
import sys

import gateway
import legacy


def template(tenant, role, subject, image, grant):
    p = legacy.profile(tenant, subject)
    if role != p["role"] or subject not in legacy.fixtures(tenant):
        raise ValueError("No matching reviewed fixture")
    if not re.fullmatch(
        r"[a-z0-9][a-z0-9.-]+(?::[0-9]+)?/[a-z0-9][a-z0-9._/-]*@sha256:[0-9a-f]{64}", image
    ):
        raise ValueError("Use the operator-reviewed, digest-pinned actor image")
    if not re.fullmatch("[a-f0-9]{64}", grant):
        raise ValueError("Expected a random grant")
    fingerprint = hashlib.sha256(grant.encode()).hexdigest()
    return {
        "metadata": {
            "atespace": "planeo-connectors",
            "name": tenant + "-" + subject + "-" + fingerprint[:8],
        },
        "workerSelector": {
            "matchLabels": {
                "kagent.dev/worker-pool-name": "kagent-default",
                "kagent.dev/worker-pool-namespace": "kagent",
            }
        },
        "containers": [
            {
                "name": "connector",
                "image": image,
                "command": ["/usr/local/bin/python3", "-EsB", "/app/actor.py", "serve"],
                "args": [tenant, role, subject, fingerprint],
                "wakeupProbe": {"httpGet": {"path": "/readyz", "port": 8080}},
            }
        ],
        "resources": {"limits": {"cpuMillicores": 250, "memoryBytes": 268435456}},
        "snapshotConfig": {"preferredFidelity": "SNAPSHOT_FIDELITY_VOLUMES"},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tenant", choices=legacy.PROFILES)
    parser.add_argument("role")
    parser.add_argument("subject")
    parser.add_argument("image")
    parser.add_argument("new_private_folder", type=Path)
    a = parser.parse_args()
    grant = secrets.token_hex(32)
    spec = template(a.tenant, a.role, a.subject, a.image, grant)
    a.new_private_folder.mkdir(mode=0o700)
    (a.new_private_folder / "template.json").write_text(json.dumps(spec, indent=2))
    (a.new_private_folder / "grant").write_text(grant)
    print(spec["metadata"]["name"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["serve"]:
        tenant, role, subject, digest = sys.argv[2:]
        if role != legacy.profile(tenant, subject)["role"] or subject not in legacy.fixtures(tenant):
            raise SystemExit("Invalid role or fixture")
        with gateway.server(tenant, None, cluster=True, subject=subject, actor_digest=digest) as http:
            http.serve_forever()
    else:
        main()
