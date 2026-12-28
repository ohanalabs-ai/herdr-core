# Reproduction record

All case inputs are fictional. These results cover the Linux Cloud experiment, including an isolated X11 display for the native App. The ZIP includes source, fixtures, reports and screenshots. It excludes installed interpreters, compiler toolchains, signing keys, credentials, other workspaces and live databases.

| Check | Result | Evidence |
| --- | --- | --- |
| Published gallery | 1,948 mods and 966 layouts across 2,189 distinct GitHub repositories. 55 source or layout reviews, one recipe-only and 2,858 metadata-only. No bulk execution. | [Scope, upstream omissions and hashes](../catalog/README.md) |
| Python | 39 tests passed. 13 state and transport, eight release checks, twelve connector tests and six catalog tests. Both gallery exports reproduced byte for byte. | [Test log](../proof/tests.txt) |
| Fresh setup | The launcher installed a clean venv, started on loopback and served a five-role profile. 21 state, protocol and release tests also passed in that venv. | [AG-UI response](../proof/ag-ui.sse) |
| Browser | Chromium exercised the blocked and accepted paths, Archify popup, scoped reads, notebook, generated role, site controls, collection, gallery, mobile widths and adding a security reviewer. | [Index](../proof/index.html) |
| Native | App 0.1.21 and hc 0.1.23. Layout checked and rendered. The 19 live IDs remained after closing and reopening. Provisioning Vote again added no duplicate tabs. t4 and t19 shared the Kubernetes worktree. | [Session observations](../proof/terminal-lifecycle.json) and [shell](../proof/20-operator-shell.png) |
| Diagrams | Architect validated the generated Vote Markdown with zero findings after two draft warnings were fixed. Codexy showed the zoomed review in the Principal tab. Archify 3.5.0 validated and rendered the separate sequence. | [Native](../proof/21-codexy-architect.png) and [browser](../proof/03-archify.png) |
| MCP | Official SDK 1.29.0 passed seven sessions using protocol 2025-11-25. Local tests covered 192 reader cases. | [Transport log](../proof/mcp.txt) |
| Kubernetes | kagent 1.0.2, Substrate 1.1.0-rc.5, 105 Helm objects and 23 generated lab resources. 14 CR schemas and 11 native schemas validated. Three separate actor templates parsed against the pinned protobuf. | [Helm and kind log](../proof/kind.txt) and [actor steps](../connectors/ACTOR.md) |
| Blood | 0.0.25 VM ran three tests. The finite model is an independent review artifact. | [Study](https://github.com/ohanalabs-ai/herdr-core/pull/1) |

### Re-run

After starting the server, from another shell in the checkout root use the same lab directory. The base tests use no external account. Browser tests use a temporary state directory and a separate ephemeral port.

```bash
source "${PLANEO_LAB_HOME:-$HOME/.local/share/planeo-factory-lab}/venv/bin/activate"
bash planeo/test.sh
python3 -m pip install playwright
python3 -m playwright install chromium
bash planeo/test.sh browser
```

For a system Chromium binary set `CHROMIUM` to its absolute path instead of downloading a browser. Enable the Archify check by exporting `PLANEO_ARCHIFY` as in the [setup](../README.md). For independent MCP and cluster tests follow [connector setup](../connectors/README.md). Run `python3 planeo/docs/gallery.py` to regenerate the relative screenshot index, or pass an output HTML path to embed the screenshots.

### What is still open

- The live kind attempt stopped before creating the cluster. This rootless Docker host lacks delegated systemd cgroups. The [kind guide](https://kind.sigs.k8s.io/docs/user/rootless/) explains local prerequisites. Admission, authentication, actual gVisor boundaries, revocation, network isolation and approval UI remain open. No cloud provider was contacted with customer credentials.
- `just check` stopped at `cargo fmt` because Cargo was unavailable. No Rust files or schemas changed. The tests ran with a released Herdr binary. A full native source build would also require the upstream Ghostty submodule, excluded by Git archive. Use a recursive clone for upstream development.
- The native test used a separate display and explicit paths for Linux graphics libraries. The app reported harmless missing optional fonts and timer reload warnings. Final status returned an empty error list. macOS, real provider sessions, remote model calls, voice and video remain untested.
- Use this as an operator rehearsal. An accepted release has seven consistent synthetic claims and a local decision. One recorder signs the chain. The seven signatures are not individual engineers’ identities. The demonstration does not evaluate arbitrary customer acceptance text, perform a live security scan, certify compliance, verify post-quantum readiness, fix a production CVE or deploy code.
- The 52-item table and synthetic observations come from the previous Planeo Labs security experiment. The evidence view assigns gap owners. Running those 52 capabilities against a customer estate is outside the lab.
