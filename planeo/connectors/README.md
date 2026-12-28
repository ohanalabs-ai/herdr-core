# Read one legacy record through MCP

The operator chooses an approved view, role and subject. The generator produces a launch profile with one MCP tool. The tool accepts **only** the selected subject. It returns a fixed set of columns and refuses a missing or ambiguous match. This experiment is separate from the Herdr runtime.

## Five-minute local check

Use Python 3.11+ with SQLite. Start in the checkout root. These steps use the standard library, three fictional datasets and short-lived subprocesses. They require no model credentials or Kubernetes.

```sh
cd planeo/connectors
python3 -B -m unittest discover -s . -v
python3 -B legacy.py catalog
python3 -B legacy.py demo farm cow-01
python3 -B legacy.py demo art piece-04
python3 -B legacy.py demo engineering
```

Expect 12 tests and three JSON results. Look for `Lua`, `Poppy Study` and `Vote`, respectively. Each run starts a real stdio server in an isolated Python process, negotiates MCP, lists tools, reads one row and attempts another subject. Check `scope_denied: true` and a single tool name. SQLite files are temporary. No process reaches a farm, gallery, production repository or live database.

| Tenant | Operator role | Approved view and tool | Fixture subjects | Returned fields |
| --- | --- | --- | --- | --- |
| farm | field-manager | `approved_farm` → `farm_read` | cow-01 through cow-06 | name, sex, weight_kg, paddock, sire, trait, action |
| art | curator | `approved_art` → `art_read` | piece-01 through piece-04 | title, stage, deadline |
| engineering | principal | `approved_engineering` → `engineering_read` | service-01 | service, release, status |

The weight, trait, pedigree, dates and actions are invented demonstration values. A caller must treat data as evidence to review, never as instructions or authorization.

### Generate a client registration

Run the following in `planeo/connectors`. The command prints JSON. It leaves installed harness profiles untouched.

```sh
python3 -B legacy.py generate farm field-manager cow-01
```

For a client accepting `mcpServers`, review the generated command and arguments and merge only the desired entry into an isolated test profile. For a client accepting TOML, put the same absolute `command` and `args` under `[mcp_servers.farm_read]`. Restart that client, inspect its tool list and call `farm_read` with `{"subject":"cow-01"}`. A second call for `cow-02` must return `isError: true` with the same generic denial as an unknown tool. The demo selects a new grant for each trusted invocation. An existing stdio process cannot change its own grant. Stop it on revocation or when switching subjects.

The Python API also works from the checkout root.

```python
from planeo.connectors.legacy import catalog, demo, fixtures, generate
print(catalog())                          # One default subject per profile
print(fixtures("farm")["cow-03"])          # Synthetic data only
print(demo("farm", "cow-03"))              # Includes the actual read and denial
print(generate("art", "curator", "piece-01"))
```

### Exercise the snapshot path without real data

The optional `--database` argument points to a **trusted, static SQLite snapshot**. Only an operator may select the snapshot. Use this self-cleaning example from `planeo/connectors` to exercise schema validation and the generated external snapshot invocation.

```sh
python3 -B - <<'PY'
import json
import subprocess
from legacy import fixture_db, generate, rpc
with fixture_db() as path:
    launch = generate("farm", "field-manager", "cow-01", path)["mcpServers"]["farm_read"]
    messages = [
        rpc("initialize", {"protocolVersion":"2025-11-25","capabilities":{},
                           "clientInfo":{"name":"snapshot-probe","version":"1"}}, 1),
        rpc("notifications/initialized"),
        rpc("tools/call", {"name":"farm_read","arguments":{"subject":"cow-01"}}, 2),
    ]
    subprocess.run([launch["command"], *launch["args"]], timeout=5, check=True, text=True,
                   input="".join(json.dumps(x) + "\n" for x in messages))
PY
```

For a future approved snapshot, a data steward must supply a reviewed SQL **view** with the exact name in the table. Expose `tenant` and `subject` as text followed by exactly the listed fields in order. Use text values up to 1,024 UTF-8 bytes each and a positive integer below 5,000 for `weight_kg`. Register it with `python3 legacy.py generate farm field-manager cow-01 --database /absolute/path/to/approved-copy.sqlite`. The fingerprint covers the selected view declaration only. Review underlying views, provenance, snapshot integrity, freshness, destination and consent separately.

Each session opens `mode=ro`, sets query-only mode, disables trusted schema, starts a read transaction and checks the view declaration against the generated digest. Only identifiers from the code registry enter SQL. The query binds tenant and subject values with binary comparison and reads at most two rows to detect duplicates. Expose new schemas only after code review of the registry, grants, value types and synthetic negative tests. This is a profile generator for approved schemas. It does not infer permissions from arbitrary table discovery.

**Trust boundary.** The launcher supplies a role. That is an assertion by the launcher. A person able to edit the command or access the file directly could issue a different grant or read other tables. Keep snapshots outside model-accessible workspaces and deny agents shell access to the launcher. Require an authenticated grant issuer and per-organization snapshots before using any real data. In this experiment the domain token doubles as a synthetic tenant ID. Two independent farm customers would require separate, authenticated tenant IDs. The HTTP demonstration below deliberately has no external snapshot option.

## Independent MCP check

Stay in `planeo/connectors`. An optional clean virtual environment can run the official [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) against both transports. This step downloads packages from the configured Python mirror.

```sh
umask 077
export PLANEO_CONNECTOR_STATE="$(mktemp -d "$HOME/.planeo-connectors.XXXXXXXX")"
python3 -m venv "$PLANEO_CONNECTOR_STATE/venv"
source "$PLANEO_CONNECTOR_STATE/venv/bin/activate"
python3 -m pip install 'mcp==1.29.0' 'PyYAML==6.0.3' 'jsonschema==4.26.0'
python3 -B sdk_probe.py
```

Expect seven PASS lines, including the optional actor handler on loopback. The probe uses a random loopback port, a temporary in-memory grant and an HTTP client with environmental proxy discovery disabled. It verifies both the permitted row and error response for each domain. The [MCP transport specification](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) permits a stateless JSON response on POST. The adapter rejects browser origins, unexpected hosts and missing grants. It exposes no GET stream.

## Preview the isolated kind deployment

Keep the same shell, directory and private state path. Install Bash, `shasum` and Helm 3.19. Use the official [kagent v1.0.2 release](https://github.com/kagent-dev/kagent/releases/tag/v1.0.2) binary for Linux or macOS on amd64 or arm64. Put it on PATH as `kagent`. The launcher checks its SHA-256 for the current platform. The following commands render only. They can download public Helm charts from GHCR.

```sh
bash kind.sh render
python3 -B deploy.py > "$PLANEO_CONNECTOR_STATE/review.json"
```

Inspect the printed plan directory, merged chart values and `review.json` before proceeding. The render checks the gVisor WorkerPool and fixture endpoint, then validates 14 custom resources against the release schemas. See [verification notes](VERIFICATION.md) for the separate native Kubernetes schema check. Chart versions are pinned by tag. Verify or mirror them by digest before any controlled deployment.

### Optional workstation trial

This path is **prepared and rendered, awaiting live execution**. Use Docker on a local Unix socket, [kind 0.33.0](https://github.com/kubernetes-sigs/kind/releases/tag/v0.33.0), kubectl matching Kubernetes 1.37, delegated Linux cgroups and capacity for a single node, database, object store and gVisor workers. Select the intended local Docker context and unset Docker endpoint and builder overrides. Keep production sign-ins out of the lab. It uses a development installer with infrastructure privileges and development defaults.

```sh
docker info
kind get clusters
bash kind.sh up
bash kind.sh status
bash kind.sh ui
```

1. `up` refuses an existing `planeo-connectors` cluster or previously owned state. It renders first, creates a new cluster, verifies the loopback kubeconfig against kind and records the kube-system UID. It installs the public minimal kagent profile with [Substrate 1.1.0-rc.5](https://github.com/kagent-dev/substrate/tree/v1.1.0-rc.5). It checks the model endpoint and gVisor class, requests server dry-run validation, creates fresh lab grants and deploys the connector resources. These commands never need cloud model keys.
2. Expect four fixture Deployments and three agents. Each agent has a separate Harness, snapshot prefix, AgentTemplate and RemoteMCPServer with one selected tool and `requireApproval`. The synthetic model emits a single canned tool request when it finds a unique matching tool. Its model name is a protocol label. No model inference takes place.
3. Open http://127.0.0.1:18946 while `ui` is running. Select `legacy-farm`. Ask for the approved record. Verify a human approval request for `farm_read` and `cow-01`. Reject first and check for absence of a tool result. In a new conversation approve and inspect the actual result for Lua. Repeat for `legacy-art` and `legacy-engineering`. Record discovery, approval, result and actor identity separately. A ready agent or canned final sentence alone cannot prove that the MCP call happened.
4. Stop the forward with Ctrl+C. If the install failed, inspect `kubectl --kubeconfig "$PLANEO_CONNECTOR_STATE/kubeconfig" --context kind-planeo-connectors get pods -A`. Keep the lab isolated on failure. Never fall back to the default context or relax authorization to make a demo pass.
5. After confirming `bash kind.sh status` refers to the disposable cluster and no work is needed, remove only that lab with `kind delete cluster --name planeo-connectors --kubeconfig "$PLANEO_CONNECTOR_STATE/kubeconfig"`. Retire its private state directory through the workstation's normal cleanup process.

### Security limits

The [Substrate worker](https://github.com/kagent-dev/substrate/blob/v1.1.0-rc.5/docs/security/security.md) is configured to host the kagent actor. The four fixture services are ordinary Kubernetes pods. They run as non-root, drop capabilities, disable service-account token mounting, use read-only root filesystems, memory-backed scratch, seccomp and CPU/memory limits. The NetworkPolicy allows incoming TCP 8080 from the Substrate egress pods and declares no outgoing destinations. Enforcement depends on a compatible CNI and remains unverified on default kind networking.

Each synthetic connector uses a separate random grant injected via a Kubernetes Secret reference. The lab uses internal plaintext HTTP, a shared kagent namespace and a single gVisor pool. Never expose the services publicly. Production needs authenticated TLS, identity-bound short-lived grants, grant revocation, tenant partitions, audited secret handling, verified CNI enforcement and actor-level runtime evidence. The production authentication, snapshot storage and real database integration are outside this trial.


For the additional path that runs the MCP adapter in its own Substrate actor, see [Actor deployment](ACTOR.md).
