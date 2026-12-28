"""Generate a synthetic MCP lab. This module never talks to a cluster."""

import json
from pathlib import Path
import subprocess
import sys

import legacy


HERE = Path(__file__).resolve().parent
API = "api.kagent.dev/v1alpha3"
IMAGE = "python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2"
MODEL_URL = "http://legacy-model.kagent.svc.cluster.local:8080/v1"


def obj(kind, name, version="v1", **body):
    return {
        "apiVersion": version,
        "kind": kind,
        "metadata": {"name": name, "namespace": "kagent", "labels": {"lab": "planeo-legacy"}},
        **body,
    }


def instance(tenant):
    name = "legacy-" + tenant
    labels = {"app": name, "fixture": "planeo-legacy"}
    container = {
        "name": name,
        "image": IMAGE,
        "command": ["python3", "-EsB", "/app/gateway.py", tenant],
        "ports": [{"containerPort": 8080}],
        "readinessProbe": {"tcpSocket": {"port": 8080}},
        "resources": {
            "requests": {"cpu": "25m", "memory": "32Mi"},
            "limits": {"cpu": "250m", "memory": "96Mi"},
        },
        "securityContext": {
            "readOnlyRootFilesystem": True,
            "allowPrivilegeEscalation": False,
            "capabilities": {"drop": ["ALL"]},
        },
        "volumeMounts": [
            {"name": "app", "mountPath": "/app", "readOnly": True},
            {"name": "scratch", "mountPath": "/tmp"},
        ],
    }
    if tenant != "model":
        ref = {"name": name, "key": "grant"}
        container["env"] = [{"name": "LAB_GRANT", "valueFrom": {"secretKeyRef": ref}}]
    pod = {
        "automountServiceAccountToken": False,
        "serviceAccountName": "legacy-none",
        "securityContext": {
            "runAsNonRoot": True,
            "runAsUser": 65532,
            "runAsGroup": 65532,
            "seccompProfile": {"type": "RuntimeDefault"},
        },
        "containers": [container],
        "volumes": [
            {"name": "app", "configMap": {"name": "legacy-app"}},
            {"name": "scratch", "emptyDir": {"medium": "Memory", "sizeLimit": "8Mi"}},
        ],
    }
    yield obj(
        "Deployment",
        name,
        "apps/v1",
        spec={
            "selector": {"matchLabels": labels},
            "replicas": 1,
            "template": {"metadata": {"labels": labels}, "spec": pod},
        },
    )
    yield obj(
        "Service",
        name,
        spec={
            "type": "ClusterIP",
            "selector": labels,
            "ports": [{"name": "http", "port": 8080, "targetPort": 8080}],
        },
    )
    if tenant == "model":
        return
    p = legacy.profile(tenant)
    server = obj(
        "RemoteMCPServer",
        name,
        API,
        spec={
            "description": f"Fixture for {tenant}. Read-only single-subject grant.",
            "url": f"http://{name}.kagent.svc.cluster.local:8080/mcp",
            "protocol": "STREAMABLE_HTTP",
            "allowedNamespaces": {"from": "Same"},
            "timeout": "10s",
            "terminateOnClose": False,
            "headersFrom": [{"name": "X-Planeo-Grant", "valueFrom": {"type": "Secret", **ref}}],
        },
    )
    server["metadata"]["labels"]["kagent.dev/discovery"] = "disabled"
    yield server
    yield obj(
        "Harness",
        name,
        API,
        spec={
            "kagent": {},
            "substrate": {
                "workerPoolRef": {"name": "kagent-default"},
                "snapshotPolicy": {"location": f"s3://ate-snapshots/planeo-legacy/{name}"},
            },
        },
    )
    yield obj(
        "AgentTemplate",
        name,
        API,
        spec={
            "systemPrompt": f"Read only {p['subject']} using {p['tool']} after human approval. Cite the result.",
            "modelConfig": {"name": "default-model-config"},
            "tools": [
                {
                    "mcp": {
                        "server": {"kind": "RemoteMCPServer", "name": name},
                        "tools": [p["tool"]],
                        "requireApproval": True,
                    }
                }
            ],
        },
    )
    yield obj("Agent", name, API, spec={"harnessRef": {"name": name}, "template": {"ref": {"name": name}}})


def manifests():
    source = {f: (HERE / f).read_text(encoding="utf8") for f in ("gateway.py", "legacy.py")}
    peers = [
        {
            "namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "ate-system"}},
            "podSelector": {"matchLabels": {"app": "atenet-egress"}},
        }
    ]
    policy = {
        "podSelector": {"matchLabels": {"fixture": "planeo-legacy"}},
        "policyTypes": ["Ingress", "Egress"],
        "egress": [],
        "ingress": [{"from": peers, "ports": [{"protocol": "TCP", "port": 8080}]}],
    }
    items = [
        obj("ServiceAccount", "legacy-none", automountServiceAccountToken=False),
        obj("NetworkPolicy", "legacy-ingress", "networking.k8s.io/v1", spec=policy),
        obj("ConfigMap", "legacy-app", immutable=True, data=source),
    ]
    for tenant in ["model", *legacy.PROFILES]:
        items.extend(instance(tenant))
    return items


def validate(export, cache=None):
    """Check the official installer plan and custom resources without a cluster."""
    import yaml
    from jsonschema import Draft4Validator

    charts = {
        "kagent-crds": "kagent",
        "substrate-crds": "ate-system",
        "substrate-podcert": "podcertificate-controller-system",
        "substrate-atelet": "ate-system",
        "substrate": "ate-system",
        "kagent": "kagent",
    }
    docs = []
    for release, ns in charts.items():
        family = release.split("-")[0]
        version = "1.0.2" if family == "kagent" else "1.1.0-rc.5"
        chart = (
            str(Path(cache) / f"{release}-{version}.tgz")
            if cache
            else f"oci://ghcr.io/kagent-dev/{family}/helm/{release}"
        )
        values = Path(export) / "values" / (release + ".yaml")
        raw = subprocess.check_output(
            [
                "helm",
                "template",
                release,
                chart,
                "--version",
                version,
                "--kube-version",
                "1.37.0",
                "-n",
                ns,
                "-f",
                values,
            ],
            text=True,
        )
        objects = [d for d in yaml.safe_load_all(raw) if d]
        if not objects:
            raise SystemExit("Empty chart render")
        print(release, len(objects), "objects")
        docs.extend(objects)
    schemas = {
        (d["spec"]["group"] + "/" + v["name"], d["spec"]["names"]["kind"]): v["schema"]["openAPIV3Schema"]
        for d in docs
        if d["kind"] == "CustomResourceDefinition"
        for v in d["spec"]["versions"]
    }
    (pool,) = [d for d in docs if d["kind"] == "WorkerPool"]
    (model,) = [d for d in docs if d["kind"] == "ModelConfig"]
    if (
        pool["metadata"]["name"] != "kagent-default"
        or pool["spec"]["workerImage"] != "ghcr.io/kagent-dev/substrate/ateworker-gvisor:v1.1.0-rc.5"
        or [s["name"] for s in pool["spec"]["sandboxClasses"]] != ["gvisor"]
        or model["metadata"]["name"] != "default-model-config"
        or model["spec"]["openAI"]["baseUrl"] != MODEL_URL
        or model["spec"]["openAI"]["apiFormat"] != "chatCompletions"
    ):
        raise SystemExit("WorkerPool or mock model drift")
    resources = manifests()
    crs = [pool, model] + [d for d in resources if d["apiVersion"] == API]
    for resource in crs:
        schema = schemas[(resource["apiVersion"], resource["kind"])]
        # Translate the Go regex POSIX whitespace class for Python's regex dialect.
        Draft4Validator(json.loads(json.dumps(schema).replace("[:space:]", r"\\s"))).validate(resource)
    print(f"PASS {len(docs)} chart objects, {len(resources)} lab objects, {len(crs)} CR schema checks")


def native(folder):
    """Optional check against downloaded Kubernetes OpenAPI v3 documents."""
    import hashlib
    from jsonschema import Draft4Validator

    files = {
        "v1": ("api__v1", "core", "d09ab224a98fb9c0e7fd128b6f395f66b23d43b6635272109dcaaafc4a3dd9c9"),
        "apps/v1": (
            "apis__apps__v1",
            "apps",
            "e1326db2904fd6356d2f16e6179f8ad8e4800c0112cb74ab3b21da7286df4dbe",
        ),
        "networking.k8s.io/v1": (
            "apis__networking.k8s.io__v1",
            "networking",
            "253b343c3cae24b9c42df30842b55f54d0aed3b30d91c35aa25bf0511f6c7848",
        ),
    }
    count = 0
    for api, (name, group, sha) in files.items():
        data = (Path(folder) / (name + ".json")).read_bytes()
        if hashlib.sha256(data).hexdigest() != sha:
            raise SystemExit("Expected pinned Kubernetes v1.37.0 OpenAPI document")
        schema = json.loads(data)
        for resource in manifests():
            if resource["apiVersion"] == api:
                ref = f"#/components/schemas/io.k8s.api.{group}.v1.{resource['kind']}"
                Draft4Validator({"components": schema["components"], "$ref": ref}).validate(resource)
                count += 1
    print(f"PASS {count} native Kubernetes object schema checks")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print(json.dumps({"apiVersion": "v1", "kind": "List", "items": manifests()}, indent=2))
    elif sys.argv[1] == "native" and len(sys.argv) == 3:
        native(sys.argv[2])
    elif sys.argv[1] == "validate" and len(sys.argv) in (3, 4):
        validate(*sys.argv[2:])
    else:
        sys.exit("deploy.py [native SCHEMA_DIR | validate INSTALL_EXPORT_DIR [LOCAL_CHART_DIR]]")
