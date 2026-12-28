# Planeo on Herdr

**Lead with a release decision.** A customer asks whether the healthy Vote service runs the build that the team reviewed. The Principal assigns evidence checks. The Distinguished Engineer explains why six gaps still block the release. The operator sees both the responsible role and a real shell in its worktree. Only the human can accept the rehearsal.

[22 screenshots](proof/index.html) · [Operator shell](proof/20-operator-shell.png) · [Supply chain](proof/04-supply-chain.png) · [Farm](proof/07-farm.png) · [Studio](proof/10-atelier.png) · [Gallery pilots](catalog/PILOTS.md) · [What was tested](docs/RESULTS.md)

![Worktree monitor beside the crew and operator shell](proof/20-operator-shell.png)

This is an optional experiment in the fork. Herdr Core keeps the terminals alive. Herdr App loads a layout and a mod. A loopback service owns the interview, plan, Kanban board, data approvals and reports. It also drives a responsive browser companion. No change to Rust, production login, cloud model, live GitHub action or external database is required. Use synthetic inputs only. Roles run local monitors and rules, with no autonomous engineering, live speech or video.

## Start here

From the root of the extracted ZIP or the fork’s `planeo/factory-lab` branch, use Bash, Git and Python 3.12 with venv and SQLite. No build of Core is needed. Work in a disposable OS account for the native test. The first run installs the two direct dependencies and their dependencies into a private venv. Review [requirements](requirements.txt) and use your trusted package mirror.

```bash
bash planeo/start.sh
```

Open **http://127.0.0.1:43975** on the same computer. Use the numeric loopback address. Keep that terminal running. For a zero-install tour open `planeo/proof/index.html` from the extracted folder. The mobile captures use Chromium phone-sized viewports. There is no mobile app or remote listener in this experiment.

State lives under `~/.local/share/planeo-factory-lab` by default. To use a different location, set `PLANEO_LAB_HOME` to the same **new private absolute directory outside the checkout** in every shell. Ctrl-C stops the server. Run the same command to resume. Use one process per state directory. A fresh directory creates independent fixtures. Do not share or commit the state, keys, transcripts, run files or credential grants. A trusted local process can read loopback state. Multiple tabs share one active workspace. Reload a stale tab after switching elsewhere.

## Add native Herdr

Install [Herdr App](https://herdr.dev/) with its CLI and [Herdr Core](https://github.com/herdrdev/herdr-core). Verify `herdr-app --version` and `hc --version`. Tested on Linux X11 with App 0.1.21 and hc 0.1.23. On macOS make sure the CLI, not just the app icon, is on PATH. The wrapper uses a separate home, XDG directories, a pf-desktop session and an empty environment apart from desktop paths. It does not forward provider credentials. Use an isolated account, as trusted mods and shell processes retain the OS account’s permissions.

In a second terminal at the same root run the following once. For Codexy and Architect, use the optional init below instead of the first command.

```bash
bash planeo/desktop.sh init
bash planeo/desktop.sh open
```

Dismiss the welcome card. In a third terminal run the following with the same lab home.

```bash
bash planeo/desktop.sh check
bash planeo/desktop.sh crew
bash planeo/desktop.sh status
```

Expect the `planeo-factory` layout, a Human review tab and a named monitor for each active role. A throwaway Git repository and detached worktrees are created inside the new profile. No existing repository is modified. Select Kubernetes, then **Open shell below**. Confirm both panes share the tab and verify `git rev-parse --show-toplevel` in the new shell. A human can type commands there. No agent command is automatically pasted or executed. Use trusted inputs. Do not type secrets into a demo.

Select FarmFlows, Rizko or a generated workspace and run `bash planeo/desktop.sh crew` once for each. Re-run after assigning roles. Existing names are skipped. Old tabs remain bound to their original role and show inactive status after a switch. Provision after choosing solo or team mode. The sidebar follows the selected profile and switches to an existing space when one is available. Browser views open via the native buttons. If the profiles differ, select the matching terminals before proceeding. Closing the window keeps role processes alive. Close the test tabs explicitly in this isolated instance when finished.

### Optional diagrams

Review the code at the pinned revisions before enabling it. Community mods are trusted local programs. This test does not bulk install gallery entries. D2 0.12.1, `rsvg-convert` and Node 20+ must be on PATH before opening the native app. Use a fresh lab location if you already initialized a profile.

```bash
extras="$(mktemp -d)"
git clone https://github.com/Ethereal49/codexy-herdr.git "$extras/codexy"
git clone https://github.com/jordyvanvorselen/herdr-architect.git "$extras/architect"
git clone https://github.com/tt-a1i/archify.git "$extras/archify"
git -C "$extras/archify" checkout --detach 4bf3d33a43a7f95e8c0af6c6194eafda4fcc8c87
bash planeo/desktop.sh init --codexy "$extras/codexy" --architect "$extras/architect"
export PLANEO_ARCHIFY="$extras/archify/archify/bin/archify.mjs"
bash planeo/start.sh
```

The installer extracts tracked blobs at Codexy `9e59e49ee3aaabee439d6a743156c9211f049bb7` and Architect `40f63e043d5dcbdb4a24dea4184326b11718656c`. It refuses to replace an existing profile. Start the native app, provision the crew and draft a design as above. Run `bash planeo/desktop.sh plan` once per design. It checks the generated Markdown, opens Architect beside the Principal or domain lead, then zooms the pane. `bash planeo/desktop.sh codexy` shows the alternate project rail. `bash planeo/desktop.sh factory` restores the Planeo layout. Toggle pane zoom to return to the terminal. Codexy can hide a separate terminal-free plan tab, so the launcher splits the existing role tab.

Architect reviews D2. Archify independently validates and renders a sequence when `PLANEO_ARCHIFY` was set before drafting. The companion always provides the dependency diagram, Markdown and sequence JSON. Use the companion for approval. A native Architect comment does not update Planeo, and monitor tabs do not process review messages.

## Demo with a partner

1. **Interview.** In Vote, start the interview. Change the example to the customer’s words and capture the acceptance condition. The interview is versioned. Starting a replacement clears the active plan, approval and report. Historical evidence remains visible.
2. **Optional staffing challenge.** Before drafting, open Security coverage. In Vote, RS36 carries conflicting tool grants. Assign its reviewer. The new role receives no credentials. Compare with Boutique, where only one of 52 capabilities has an observation. The two scopes do not exchange assignments. Return to Architecture.
3. **Design.** Draft the graph, inspect the dependencies and approve. Finish any additional manual tasks using Start and Finish. The fixed Vote checks then become available. The specialist roles are simulated. The graph ties customer requirements to work ownership. It does not infer arbitrary application topology.
4. **Evidence.** Run seven checks. Readiness passes and six release claims lack evidence. Open Evidence and inspect the signed handoffs. The board shows blockers even if the terminals exit. Load the corrected fixture, repeat any manual checks and rerun. All seven checks should pass. The reviewer can accept the rehearsal. No deployment exists. See [the release policy](security/README.md).
5. **FarmFlows.** Select the farm. Enable scoped reads, choose Rio and ask the lead about his recorded sire. Expect 792 kg, West, Atlas Sr and the recorded trait. Capture a local observation, then open Farm office and select Rio again. Use the Accounting, Livestock sales and Meat CRM desks for notes tied to the same tag. Field notes are separate from the read-only ledger. This is a traceability exercise with fictional data and no animal-management recommendations.
6. **Rizko.** Choose the gallery, enable reads and select Wild Iris. Expect Framing and 2027-01-14. Switch to Solo view to see one active artist and a cleared grant. Return to Team view for five roles. Site options are synthetic previews sharing the sample dataset. They are not tenant isolation. Select sites before intake.
7. **Create a view.** In New workspace try `An archive. Groups: Collections, Publishing. Agents: Archivist, Editor. Stations: Intake, Restore, Publish.` Then add a proofreader with the mission “Verify photo credits before publication.” Capture an interview, approve the design and advance dependent steps to human review. An unknown domain has no data permissions. The field syntax and templates are deterministic, with up to eight names per prompt field, twelve roles and 32 profiles.

## Engineering references

- [Product decisions and next gates](docs/PRODUCT.md) and [verification record](docs/RESULTS.md)
- [Herdr inventory](catalog/README.md), [ranked CSV](catalog/inventory.csv) and [fifteen pilot decisions](catalog/PILOTS.md)
- [SQLite, MCP and kind](connectors/README.md) and [on-demand Substrate connector](connectors/ACTOR.md)
- [Separate Blood study](https://github.com/ohanalabs-ai/herdr-core/pull/1) included in the combined ZIP under `planeo/policy`
- [AG-UI sample events](proof/ag-ui.sse) and [recorded terminal lifecycle](proof/terminal-lifecycle.json)
