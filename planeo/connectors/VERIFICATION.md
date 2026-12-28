# Connector verification record

These are observations from an isolated Cloud checkout. No live cluster, provider account, real MCP profile or external SQLite snapshot was used.

| Check | Observed |
| --- | --- |
| `python3 -B -m unittest discover -s . -v` | 12 passed on Python 3.12.14. The original 11 also passed on 3.13.5 before the optional actor test. Python 3.11 grammar check passed. A 3.11 runtime was unavailable. |
| Synthetic stdio demos | Farm, art and engineering read one matching row and denied a second subject. Default CLI invocations took roughly 0.1 seconds here. This is a local smoke measurement. |
| Snapshot path | The README snapshot example returned two response frames including Lua. Changing the view declaration after generation prevented launch. A table substituted for a view was rejected. |
| HTTP adapter | Missing grant and browser origin returned 403. Invalid MCP version returned 400. An authorized request returned the expected row. |
| Official [Python SDK](https://github.com/modelcontextprotocol/python-sdk) 1.29.0 | 7 independent sessions negotiated 2025-11-25. Each passed initialize, ping, list, authorized read and denial. Three used subprocess stdio, three used loopback Streamable HTTP and one tested the dedicated actor handler. |
| Deterministic model | A single advertised farm tool produced the expected cow-01 request. A tool response ended the exchange without reflecting the response text. A loopback streaming request returned the expected art tool call and completion marker. |
| Deployment | Bash syntax and fresh-state `kind.sh render` passed. The pinned kagent binary accepted the configuration. The CLI exported an install plan and Helm 3.19 rendered all six charts. |
| Schema checks | 12 generated kagent resources, the rendered WorkerPool and ModelConfig passed schema checks. All 11 generated native Kubernetes objects passed the pinned OpenAPI checks below. |
| Still to test | kind startup, Kubernetes admission and CEL rules, controller reconciliation, actor creation and gVisor isolation, NetworkPolicy enforcement, grant injection, approval UI, model streaming through the gateway and the full actor-to-service path. |

## Bounded access check and Blood evaluation

[Blood](https://github.com/anomalyco/blood/tree/v0.0.25) is a general-purpose language with a [verification library](https://github.com/anomalyco/blood/blob/v0.0.25/pkg/verify/README.md). Its model, transition and invariant API is a potential fit for grants changing over time. The project warns that it is pre-alpha. The [release](https://github.com/anomalyco/blood/releases/tag/v0.0.25) Linux x86-64 archive alone was listed at 140,098,080 bytes. We verified the release digest and ran three independent Blood VM tests. See the [policy study](https://github.com/ohanalabs-ai/herdr-core/tree/planeo/blood-policy/planeo/policy).

The bounded Python check exercises the same reader and SQLite lookups used by the tool. It enumerates 3 fixed tenant profiles × 4 roles × 2 selected subjects × 4 tool names × 2 requested subjects. Every fixture includes a foreign tenant with the same identifier. The only acceptable results pair the selected tenant's named role and tool with the same existing subject. Exactly **3 allowed and 189 denied** across 192 cases. Separate tests cover another valid same-tenant subject, an injected SQL argument, missing records, duplicates, projection and write denial.

```sh
python3 -B -m unittest test_legacy.Tools.test_bounded_policy -v
```

This is finite testing. It leaves concurrency, revocation, cache invalidation, arbitrary schemas and tenant identity issuance unresolved. The Blood study separately covers 192 cases and 3,125 short event histories in a proposed lifecycle. That model does not establish enforcement in the running service.

The live kind command stopped before creating the cluster. The rootless Docker engine lacked systemd cgroup delegation. See [kind rootless prerequisites](https://kind.sigs.k8s.io/docs/user/rootless/). A normal desktop Docker setup or an appropriately delegated Linux environment is needed. The [separate actor experiment](ACTOR.md) also remains untested on Kubernetes.

## Reproduce the native resource check

Run from `planeo/connectors` with the virtual environment and state directory from the [README](README.md). Only public, versioned schema documents are downloaded. The checker verifies each SHA-256 before parsing.

```sh
schemas="$(mktemp -d "$PLANEO_CONNECTOR_STATE/schemas.XXXXXXXX")"
for group in api__v1 apis__apps__v1 apis__networking.k8s.io__v1
do
  curl -fsSL "https://raw.githubusercontent.com/kubernetes/kubernetes/v1.37.0/api/openapi-spec/v3/${group}_openapi.json" -o "$schemas/$group.json"
done
python3 -B deploy.py native "$schemas"
```

The 23 generated lab objects comprise one ServiceAccount, one NetworkPolicy, one immutable ConfigMap, four Deployments, four ClusterIP Services and three each of RemoteMCPServer, Harness, AgentTemplate and Agent. The three transient development grants are generated separately during `up`. Validation uses the JSON Schema subset of [Kubernetes OpenAPI](https://github.com/kubernetes/kubernetes/tree/v1.37.0/api/openapi-spec/v3) and the chart CRDs. It cannot establish admission or runtime behavior. The install path also requests a Kubernetes server-side dry run for the 23 lab objects.

### Upstream render evidence

The six public OCI releases rendered 105 objects. Observed manifest digests from Helm are listed for reproducibility. The CLI uses version tags during installation.

| Chart | Objects | Observed OCI SHA-256 |
| --- | ---: | --- |
| kagent-crds 1.0.2 | 8 | `833a8fc697860b6e6fd716014623c1baa18061d548f9077bd5cba8d301b91494` |
| substrate-crds 1.1.0-rc.5 | 3 | `860ebf4fd846a753de1fce781b396275a5d5b32c118cbcaaf623800299becfea` |
| substrate-podcert 1.1.0-rc.5 | 6 | `b65ac924aaf1316685e494a2b908d14f8f557af22e764c9c3eafdf6261fb3b66` |
| substrate-atelet 1.1.0-rc.5 | 7 | `5d6202c7471b5974690719f65b7ec12505602fe57fdcc6fd8f7985edb8b2c856` |
| substrate 1.1.0-rc.5 | 52 | `c4a898578a9f86153865192c5c6f2d9f24d2c12f5cfef9190b106e4a8e13a810` |
| kagent 1.0.2 | 29 | `fa4f1f0be55258ceae7d7d31457cb9ac817c7b81dd74e54ecc3237a0694e2423` |
