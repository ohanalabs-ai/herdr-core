# Planeo Herdr rehearsal on Apple Silicon

Use this launcher **or** the Sheepdog plan. Only one companion can own port 43975. This standalone option uses the [combined rehearsal at 269c1d4](https://github.com/ohanalabs-ai/herdr-core/blob/269c1d45a418a1ef3f03b3c00df88aeaa0c31f94/planeo/README.md). It leaves the checkout, your normal Herdr profile, global CLIs and provider settings alone. No Rust build or cloud login is required.

## Open the desktop

Use a separate macOS account for a demo if possible. A separate app profile does not restrict OS permissions. You need an Apple Silicon Mac, Git, Python 3.11 or later with SQLite and venv, and internet access for the first run. Python 3.12 is recommended. macOS may prompt for Command Line Tools when you first run Git.

1. Extract [Planeo-Mac-Desktop.zip](https://github.com/ohanalabs-ai/herdr-core/raw/refs/heads/planeo/downloads/Planeo-Mac-Desktop.zip). Keep the files together. Review the launcher and use Terminal in the extracted folder. In a Git checkout of the launcher branch use `cd planeo/mac`.
2. Run `bash Start-Planeo.command`. Keep that terminal open. Dismiss the Herdr welcome card if it appears. Wait for the three crews to finish loading before editing the interview. The browser companion opens at <http://127.0.0.1:43975>. Switch to the Herdr window for the terminals.
3. Look for Vote with five roles, a Human review tab and the Kubernetes split. The upper pane tracks readiness and image identity. In the lower pane run `git rev-parse --show-toplevel` to confirm the worktree. The launcher checks the two live working directories. If the split could not be confirmed, select the Kubernetes monitor and use **Open shell below** once.
4. In **Evidence**, inspect the seven handoffs. The scripted design approval starts the synthetic review with one passing check and six gaps. Load the corrected fixture and rerun to reach human review. You decide whether to accept. No production action occurs.
5. Switch to **FarmFlows** and select Rio. In **Rizko** inspect Wild Iris. Only synthetic read grants are created. Role tabs stay bound to their original worktrees.
6. Ctrl+C in the launcher terminal stops the companion. Re-run the same command to resume. Closing the window can leave Herdr terminals running. Close individual lab tabs when finished. Resume never overwrites an existing interview or submits a release decision.

The distributed ZIP includes the source archive. A Git checkout downloads it on first use. The launcher checks the source digest, Git revision and two upstream archive digests, then runs macOS code-signature checks for [Herdr App 0.1.21](https://releases.herdr.dev/app/0.1.21/herdr-app-macos-aarch64.tar.gz) and [Core 0.1.23](https://releases.herdr.dev/core/0.1.23/herdr-core-macos-aarch64.tar.gz). It installs binary Python wheels into a private virtual environment. Transitive dependencies are resolved by pip. Do not disable Gatekeeper or signature checks. Use your approved software source if required.

The private directory is `~/.pf269c1`. Its `app.log` records native startup and `state` holds the lab signing key and workspace data. Do not share the folder. The shell receives an isolated HOME and starts in a disposable worktree. A local process can read loopback data. Use fictional inputs only. There are no autonomous model calls, live speech or video. The base view includes the built-in dependency graph. For the optional Codexy, Architect and Archify pilot, use the separate manual setup in the [pinned README](https://github.com/ohanalabs-ai/herdr-core/blob/269c1d45a418a1ef3f03b3c00df88aeaa0c31f94/planeo/README.md#optional-diagrams) with a fresh profile after stopping this run.

## Verification and recovery

Run these from the same folder before starting a desktop session. They can download public artifacts. No Mac GUI opens during the tests.

```bash
bash Start-Planeo.command --verify-only
bash Start-Planeo.command --test
bash Connectors.command mcp
```

Expect three verified archives, 39 lab tests, seven launcher tests and seven MCP sessions. Two launcher tests use a simulated Herdr command interface. Five use a real AG-UI loopback server. The script refuses to bind an occupied port. If a previous session is still active use its window, or stop its companion before relaunching. If initial provisioning was interrupted after the first edit, resume the remaining steps manually. Choose the crew in the browser, then in a separate terminal use the following to provision any missing roles for that selected crew.

```bash
export PLANEO_LAB_HOME="$HOME/.pf269c1"
export PATH="$PLANEO_LAB_HOME/bin:$PLANEO_LAB_HOME/venv/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
cd "$PLANEO_LAB_HOME/Planeo-Herdr-Factory"
bash planeo/desktop.sh crew
bash planeo/desktop.sh status
```

## Optional local Kubernetes trial

From the launcher folder use [kagent v1.0.2](https://github.com/kagent-dev/kagent/releases/tag/v1.0.2) on PATH and Helm 3.19 for rendering. The rehearsal verifies the kagent executable digest. Review the printed plan before any installation. The live step also requires a local Docker Unix socket, kubectl matching Kubernetes 1.37, kind 0.33.0 and capacity for the gVisor workers. Check Docker Desktop is running locally. Use a clean shell with no Docker or builder overrides, cloud logins or production credentials.

```bash
bash Connectors.command render
# Only on the intended local Docker host, after inspecting the plan
bash Connectors.command up
bash Connectors.command status
bash Connectors.command ui
```

The wrapper uses a separate connector venv and an explicit kubeconfig in `~/.pf269c1/connectors`. It does not install Docker, alter cgroups, replace clusters or fall back to an ambient Kubernetes context. A failed installation can leave a disposable cluster. See [approval tests and guarded teardown](https://github.com/ohanalabs-ai/herdr-core/blob/269c1d45a418a1ef3f03b3c00df88aeaa0c31f94/planeo/connectors/README.md#optional-workstation-trial) with `export PLANEO_CONNECTOR_STATE="$HOME/.pf269c1/connectors"`. A healthy deployment alone cannot establish actor or network isolation.

## Validation scope

The shared Linux desktop ran the native layout, browser walkthrough, real worktree split and MCP exercise. The new launcher's checksum and test paths ran on Linux. The macOS native launch, signature enforcement, live cluster, kagent approval flow and gVisor boundaries still need workstation verification. The [desktop run ZIP](https://github.com/ohanalabs-ai/herdr-core/raw/refs/heads/planeo/downloads/Planeo-Desktop-Run.zip) contains the screenshots, checks and the failed cluster attempt.
