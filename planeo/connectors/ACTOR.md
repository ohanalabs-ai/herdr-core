# A separate Substrate actor for a connector

The main [kind rehearsal](README.md) puts the **agent** on Substrate and uses internal MCP Services. This additional experiment places the **MCP server** inside a dedicated actor. These are separate tests. The second one uses a loopback proxy and a single fixture record. It does not register this proxy as a cluster service or replace the first experiment.

An operator selects a tenant, role, existing subject and an approved OCI image digest. The generator creates a new immutable template, pins its worker labels to the rendered kagent gVisor pool and writes a random grant to a private local file. The template contains only the grant verifier. A new template gets a different name, allowing an operator to compare grants without replacing an active actor. Names and fixture IDs are visible to the control plane.

## What ran

The pinned [Substrate API](https://github.com/kagent-dev/substrate/blob/v1.1.0-rc.5/api/ateapi/v1/ateapi.proto), [counter template](https://github.com/kagent-dev/substrate/blob/v1.1.0-rc.5/demos/counter/counter-template.yaml.tmpl) and [proxy command](https://github.com/kagent-dev/substrate/blob/v1.1.0-rc.5/cmd/kubectl-ate/internal/cmd/proxy.go) supply the wire format. All three generated documents parsed with the compiled ActorTemplate protobuf. The selected labels matched the rendered pool. The loopback actor handler passed an independent MCP SDK session for cow-03 and denied another subject. The image has not been built or published, and the cluster did not boot in Cloud. Admission, actor routing, image availability, snapshot behavior and gVisor confinement remain unverified.

Reproduce the wire check in `planeo/connectors` using a disposable virtual environment. The dummy digest is for parsing only.

```sh
python3 -m pip install grpcio-tools
d="$(mktemp -d)"
curl -fsSL https://raw.githubusercontent.com/kagent-dev/substrate/v1.1.0-rc.5/api/ateapi/v1/ateapi.proto -o "$d/ate.proto"
echo "ec93def984a1b0e48bd7106a2a585b65587e3a12ddfab86f845806b3761f1d68  $d/ate.proto" | shasum -a 256 -c - &&
python3 -m grpc_tools.protoc -I"$d" --python_out="$d" "$d/ate.proto"
PYTHONPATH="$d" python3 - <<'PY'
from google.protobuf.json_format import ParseDict
import actor, ate_pb2, legacy
for p in legacy.catalog():
    image = 'registry.example.invalid/lab/connector@sha256:' + 'b'*64
    spec = actor.template(p['tenant'], p['role'], p['subject'], image, 'a'*64)
    print(ParseDict(spec, ate_pb2.ActorTemplate()).metadata.name)
PY
```

## Desktop acceptance test

1. Finish `bash kind.sh up` and `bash kind.sh status`. Keep `PLANEO_CONNECTOR_STATE` set. Install the [matching kubectl-ate plugin](https://github.com/kagent-dev/substrate/tree/v1.1.0-rc.5/cmd/kubectl-ate). Use only that private cluster. Verify its WorkerPool labels and gVisor class. Keep this trial separate from the agent trial if a single worker is busy.
2. Review `Actor.Dockerfile` and its context allowlist. Build the connector in `planeo/connectors` with `docker build -f Actor.Dockerfile -t planeo-connector:lab .`. Use the organization's approved build and registry process to make the image available to the experimental worker. Set `ACTOR_IMAGE` to the resulting registry path with its sha256 digest. A local Docker image ID is insufficient. Never use a real database or production registry.
3. Generate the template locally. Inspect its image, fixed command, subject and worker selector. Do not print the grant. Do not pass the grant in CLI arguments. Stop if the identity or selector does not match.

```sh
set -eu
umask 077
bash kind.sh status
export KUBECONFIG="$PLANEO_CONNECTOR_STATE/kubeconfig"
test "$(kubectl config current-context)" = kind-planeo-connectors
kubectl get workerpools.ate.dev -A --show-labels
export ACTOR_DIR="$PLANEO_CONNECTOR_STATE/rio"
name="$(python3 actor.py farm field-manager cow-03 "${ACTOR_IMAGE:?Set a reviewed registry reference}" "$ACTOR_DIR")"
cat "$ACTOR_DIR/template.json"
```

4. In a fresh trial create the atespace once, then the template and actor. The template is an ateapi document, so use the plugin. If administrative permissions or access policies are missing, stop and collect the denial. Do not switch clusters.

```sh
kubectl ate create atespace planeo-connectors
kubectl ate create actor-template -f "$ACTOR_DIR/template.json"
kubectl ate create actor "$name" -a planeo-connectors --template "$name"
kubectl ate proxy actor "$name" 18947:8080 -a planeo-connectors --address 127.0.0.1
```

5. In a second terminal set `ACTOR_DIR` to the same private path, enter `planeo/connectors` and activate the SDK environment. Require a 403 without a grant and a single authorized row with the grant. The probe also checks an out-of-scope subject. Stop the proxy after the test and dispose of only the verified lab cluster using the [cleanup steps](README.md). Delete the private lab credentials when no longer needed.

```sh
python3 - <<'PY'
from pathlib import Path
import asyncio, httpx, os
from sdk_probe import check, legacy, streamable_http_client
async def probe():
    url='http://127.0.0.1:18947/mcp'
    key=(Path(os.environ['ACTOR_DIR'])/'grant').read_text()
    async with httpx.AsyncClient(trust_env=False,timeout=10) as client:
        assert (await client.post(url,json={})).status_code == 403
        client.headers['X-Planeo-Grant']=key
        async with streamable_http_client(url,http_client=client) as streams:
            await check(streams,legacy.profile('farm','cow-03'),'gvisor-candidate')
asyncio.run(probe())
PY
```

Before any partner data, require isolated worker identities, authenticated encrypted routing, verified image provenance, short-lived revocable grants, independent denial tests, egress enforcement, audit and snapshot deletion. A matching protobuf alone establishes none of these.
