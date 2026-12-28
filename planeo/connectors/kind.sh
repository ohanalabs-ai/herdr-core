#!/usr/bin/env bash
# Disposable Docker-backed kind only. Never target an ambient kubeconfig.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
root="$PWD"
state="${PLANEO_CONNECTOR_STATE:?Choose a private new directory with mktemp -d first}"
name=planeo-connectors
python3 - "$state" <<'PY'
import os
from pathlib import Path
import sys

state = Path(sys.argv[1])
if (not state.is_absolute() or not state.is_dir() or state.is_symlink() or ":" in str(state)
        or "\n" in str(state) or state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077):
    raise SystemExit("Choose an absolute private directory owned by this user")
for base in ["kubeconfig", "owned"]:
    item = state / base
    if item.is_symlink() or (item.exists() and (not item.is_file() or item.stat().st_nlink != 1)):
        raise SystemExit("Unsafe lab state")
PY
for key in "${!HELM_KUBE@}"; do unset "$key"; done
unset KUBERNETES_SERVICE_HOST KUBERNETES_SERVICE_PORT KUBERNETES_MASTER
unset HELM_NAMESPACE HELM_REGISTRY_CONFIG HELM_REPOSITORY_CACHE HELM_REPOSITORY_CONFIG
export HELM_CACHE_HOME="$state/helm/cache" HELM_DATA_HOME="$state/helm/data" HELM_CONFIG_HOME="$state/helm/config"
export KUBECONFIG="$state/kubeconfig" KIND_EXPERIMENTAL_PROVIDER=docker
export OPENAI_API_KEY=offline-placeholder

verify_cli() {
    local arch digest
    case "$(uname -m)" in x86_64) arch=amd64;; arm64|aarch64) arch=arm64;; *) exit 2;; esac
    case "$(uname -s)-$arch" in
        Darwin-amd64) digest=5817df641eec5bd4c8792b82fc43bbd30c97c0616e22e1fd793d27cfdefa142a;;
        Darwin-arm64) digest=01fdea62bde489cd36a8d2b100a8ec7361958718be43f9e2773cf6a818fe47d9;;
        Linux-amd64) digest=48f647fbb50fe478a8eebf8ad3fb8d16af3f432480e08906144e013c24ae8c2b;;
        Linux-arm64) digest=22c85a900d37a4bfb9657ac6517a81d8dd157bb4ce5457ce00cf84b605161af4;;
        *) exit 2;;
    esac
    echo "$digest  $(command -v kagent)" | shasum -a 256 -c -
    kagent --config "$root/kagent.yaml" config validate
}
plan() {
    verify_cli
    plan_dir="$(mktemp -d "$state/plan.XXXXXXXX")"
    kagent --config "$root/kagent.yaml" install --profile minimal --dry-run --output-dir "$plan_dir/export"
    python3 -B deploy.py > "$plan_dir/objects.json"
    python3 -B deploy.py validate "$plan_dir/export" "${PLANEO_CHART_CACHE:+$PLANEO_CHART_CACHE}"
    echo "Inspect $plan_dir"
}
k() { kubectl --kubeconfig "$KUBECONFIG" --context "kind-$name" "$@"; }
local_engine() {
    [[ -z "${BUILDX_BUILDER:-}${BUILDKIT_HOST:-}${DOCKER_HOST:-}${DOCKER_CONTEXT:-}" ]] || {
        echo 'Unset Docker and builder overrides. Select a local Unix socket.' >&2; exit 2
    }
    [[ "$(docker context inspect --format '{{.Endpoints.docker.Host}}')" == unix:///* ]]
}
check_identity() {
    local_engine
    [[ -s "$KUBECONFIG" ]]
    kind get kubeconfig --name "$name" | cmp -s - "$KUBECONFIG" || { echo 'Cluster identity mismatch' >&2; exit 1; }
    [[ "$(kubectl config current-context)" == "kind-$name" ]]
    [[ "$(k config view --minify -o jsonpath='{.clusters[0].cluster.server}')" =~ ^https://127\.0\.0\.1:[0-9]+$ ]]
}
owned() {
    [[ -s "$state/owned" ]] || { echo 'No recorded lab' >&2; exit 1; }
    check_identity
    [[ "$(k get namespace kube-system -o jsonpath='{.metadata.uid}')" == "$(cat "$state/owned")" ]]
}
status() {
    owned
    k -n kagent get workerpools.ate.dev kagent-default
    k -n kagent get deployments,remotemcpservers.api.kagent.dev,agents.api.kagent.dev -l lab=planeo-legacy
}
case "${1:-render}" in
    render) plan ;;
    up)
        for bin in docker kubectl helm kind kagent; do command -v "$bin" >/dev/null; done
        local_engine
        clusters="$(kind get clusters)"
        if [[ -e "$KUBECONFIG" || -e "$state/owned" ]] || grep -qx "$name" <<<"$clusters"; then
            echo 'Use a fresh state directory and an unused planeo-connectors cluster name.' >&2; exit 1
        fi
        plan
        kind create cluster --name "$name" --config "$root/kind.yaml" --kubeconfig "$KUBECONFIG" --wait 5m
        check_identity
        k get namespace kube-system -o jsonpath='{.metadata.uid}' > "$state/owned"
        owned
        kagent --config "$root/kagent.yaml" install --profile minimal
        owned
        [[ "$(k -n kagent get modelconfigs.api.kagent.dev default-model-config -o jsonpath='{.spec.openAI.baseUrl}')" == http://legacy-model.kagent.svc.cluster.local:8080/v1 ]]
        [[ "$(k -n kagent get workerpools.ate.dev kagent-default -o jsonpath='{.spec.sandboxClasses[*].name}')" == gvisor ]]
        k create --dry-run=server -f "$plan_dir/objects.json"
        # One disposable grant per connector. Never place values in a file, argv or model input.
        python3 - <<'PY' | k create -f -
import json
import secrets
items = [{"apiVersion":"v1", "kind":"Secret", "immutable":True, "type":"Opaque",
          "metadata":{"name":"legacy-" + name, "namespace":"kagent"},
          "stringData":{"grant":secrets.token_hex(32)}} for name in ("farm","art","engineering")]
print(json.dumps({"apiVersion":"v1", "kind":"List", "items":items}))
PY
        k create -f "$plan_dir/objects.json"
        k -n kagent rollout status deployment -l lab=planeo-legacy --timeout=4m
        k -n kagent wait --for=condition=Ready agents.api.kagent.dev -l lab=planeo-legacy --timeout=15m
        status
        ;;
    status) status ;;
    ui) owned; k -n kagent port-forward --address 127.0.0.1 service/kagent-ui 18946:8080 ;;
    *) echo 'Use render, up, status or ui' >&2; exit 2 ;;
esac
