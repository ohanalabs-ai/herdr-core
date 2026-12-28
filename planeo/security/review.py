"""Pure rules for the Vote candidate. All inputs are claims supplied by the caller."""
import re
from copy import deepcopy

SECTIONS = {
    "candidate": {"digest", "revision"},
    "workload": {"ready", "digest"},
    "sbom": {"digest", "format", "ref"},
    "build": {"digest", "revision", "ref"},
    "remediation": {"digest", "advisory", "status", "ref"},
    "tests": {"digest", "revision", "result", "ref"},
    "approval": {"digest", "revision", "decision", "reviewer", "ref"},
}


def validate(ticket, requirement, manifest):
    if not isinstance(ticket, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{0,31}-[1-9][0-9]{0,11}", ticket):
        raise ValueError("Expected a ticket such as VOTE-18")
    if not (isinstance(requirement, str) and requirement.strip() and len(requirement) <= 4096
            and all(c.isprintable() or c in "\n\r\t" for c in requirement)):
        raise ValueError("Supply up to 4096 characters of plain customer text")
    if not isinstance(manifest, dict) or manifest.keys() - SECTIONS.keys():
        raise ValueError("Unexpected manifest section")
    for section, fields in manifest.items():
        if not isinstance(fields, dict) or fields.keys() - SECTIONS[section]:
            raise ValueError(f"Invalid fields in {section}")
        for field, value in fields.items():
            if field == "ready":
                valid = isinstance(value, bool)
            else:
                valid = isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:@-]{0,127}", value)
            if not valid:
                raise ValueError(f"Invalid {section}.{field}")


def checks_for(manifest):
    workload = manifest.get("workload", {})
    candidate = manifest.get("candidate", {})
    digest = candidate.get("digest", "")
    revision = candidate.get("revision", "")
    valid_digest = bool(re.fullmatch(r"sha256:[a-f0-9]{64}", digest))
    valid_revision = bool(re.fullmatch(r"[a-f0-9]{40}", revision))
    checks = []

    def record(identifier, role, title, status, evidence, action):
        checks.append(dict(id=identifier, role=role, title=title, status=status,
                           evidence=evidence, action=action if status != "pass" else ""))

    ready = workload.get("ready")
    record("readiness", "k8s", "Workload readiness",
           "missing" if ready is None else "pass" if ready else "mismatch",
           {True: "Vote reports ready.",
            False: "Vote reports that it is not ready.", None: "No workload readiness supplied."}[ready],
           "Ask the platform owner for a current Vote readiness record.")

    if not digest or not workload.get("digest"):
        image = "missing", "We need both image digests to identify the running build."
    elif not valid_digest or workload["digest"] != digest:
        image = "mismatch", "The claimed workload and candidate lack a matching SHA-256 digest."
    else:
        image = "pass", f"The reported workload matches the candidate image digest ({digest[:19]}…)."
    record("image", "k8s", "Image identity", *image, "Match the reported workload digest to the release candidate.")

    def artifact(identifier, role, title, section, expected, action):
        # A contradictory claim remains visible even if its supporting reference is missing.
        fields = manifest.get(section, {})
        mismatches = [k for k, value in expected.items() if k in fields and fields[k] != value]
        for key, target, valid in (("digest", digest, valid_digest), ("revision", revision, valid_revision)):
            if key in fields and target and (not valid or fields[key] != target):
                mismatches.append(key)
        missing = sorted(SECTIONS[section] - fields.keys())
        if not digest:
            missing.append("candidate.digest")
        if "revision" in SECTIONS[section] and not revision:
            missing.append("candidate.revision")
        if section == "remediation" and fields.get("advisory") == "CVE-DEMO-001" and fields.get("status") == "open":
            status = "mismatch"
            evidence = "The supplied record lists CVE-DEMO-001 as open."
        elif mismatches:
            status = "mismatch"
            evidence = "Unexpected " + ", ".join(f"{section}.{k}={fields[k]}" for k in mismatches) + "."
        elif missing:
            status = "missing"
            evidence = (f"No evidence supplied for {title.lower()}." if not fields
                        else f"Missing fields for {section} include " + ", ".join(missing) + ".")
        else:
            status = "pass"
            label = fields["ref"]
            evidence = {
                "sbom": f"{label} lists an SPDX inventory for this image.",
                "build": f"{label} links the image to the candidate revision.",
                "remediation": f"{label} marks CVE-DEMO-001 fixed for this image.",
                "tests": f"{label} reports passing tests for this build.",
                "approval": f"{label} records PR approval by {fields.get('reviewer')} for this build.",
            }[section]
        record(identifier, role, title, status, evidence, action)

    artifact("sbom", "docker", "Software bill of materials", "sbom", {"format": "SPDX-2.3"},
             "Attach an SPDX 2.3 inventory reference for this image.")
    artifact("provenance", "docker", "Build provenance", "build", {},
             "Supply a build reference linking the image digest to its source revision.")
    artifact("remediation", "docker", "CVE-DEMO-001 remediation", "remediation",
             {"advisory": "CVE-DEMO-001", "status": "fixed"},
             "Ask the owner for a fixed-status record for CVE-DEMO-001 on this image.")
    artifact("tests", "github", "Release tests", "tests", {"result": "passed"},
             "Supply passing test evidence for this revision and image.")
    artifact("approval", "github", "Pull request review", "approval", {"decision": "approved"},
             "Obtain a named reviewer's PR approval for this exact revision and image.")
    return checks


def evaluate(ticket, requirement, manifest):
    validate(ticket, requirement, manifest)
    manifest = deepcopy(manifest)
    checks = checks_for(manifest)
    gaps = [c["action"] for c in checks if c["status"] != "pass"]
    summary = (f"{len(gaps)} of {len(checks)} evidence checks need follow-up. Hold for a human."
               if gaps else "All seven evidence checks match the supplied claims. A human must decide on release.")
    handoffs = []

    def add(role, to, depends_on, message=None):
        owned = [c for c in checks if c["role"] == role]
        if message is None:
            message = " ".join(c["evidence"] for c in owned)
        handoffs.append(dict(step=len(handoffs) + 1, role=role, to=to, depends_on=depends_on,
                             check_ids=[c["id"] for c in owned], summary=message))

    add("principal", "k8s", [], f"{ticket} · Compare Vote readiness and workload identity with the candidate.")
    add("principal", "docker", [], f"{ticket} · Review the inventory, build and declared remediation.")
    add("k8s", "github", [1])
    add("docker", "github", [2])
    add("github", "principal", [3, 4])
    add("principal", "de", [5], summary)
    add("de", "human", [6], "Start with the first gap. " + gaps[0] if gaps else
        "The PR review is recorded. Please decide whether the evidence supports a separate release request.")
    return dict(ticket=ticket, requirement=requirement, crew="demo-website",
                repository="planeodev/docker-voting-app-example", manifest=manifest,
                checks=checks, gaps=gaps, summary=summary, status="blocked" if gaps else "review",
                human_hold=True, deployed=False, handoffs=handoffs)
