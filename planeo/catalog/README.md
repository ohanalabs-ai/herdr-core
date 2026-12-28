# Herdr catalog for Planeo

**Start with Agent Crew Board for delegation, Mission Control for Jira and PR context, Corral for multiple agents per task, and Huddle for explicit questions.** Give a human the final decision on the exact revision. Keep a card visible when an agent exits before verified work arrives. Use Sheepdog to evaluate a voice handoff after the text flow is reliable.

This is a discovery and design review of public Herdr **App** packages. Core alone does not render them. No package, installer, agent hook, helper, daemon or permission action was run. The examples below are independent experiments. Combining their layouts or loading all their modules together has not been validated.

## Find a candidate

Run in this directory with Python 3.10+ and its standard library. Searching, testing and rebuilding the frozen inventory work offline.

```sh
python3 inventory.py --role kanban --type layout --review source
python3 inventory.py --role handoff --text worktree
python3 inventory.py --role generated-ui --limit 20
python3 inventory.py --role platform --text Kubernetes
python3 inventory.py --text "Jira" --review source
python3 test_inventory.py
```

[Inventory CSV](inventory.csv) contains every entry, exact upstream revision, date, popularity, flags, role, score, analyst note and evidence links. Filter the review column first. [Gallery JSON](gallery.json) is a compact export with metadata and score-sorted items. [Reviews](reviews.json) records evidence digests, roles and notes keyed by package identity and tied to a single upstream revision. For a ranked walkthrough with pinned source links see [pilot decisions](PILOTS.md).

## Coverage and limits

| Frozen public index | Generated UTC | Entries | Repositories | Skipped repositories | Source warnings |
| --- | --- | ---: | ---: | ---: | ---: |
| [Mods](https://assets.herdr.dev/mods/index.json) | 2026-12-28 14:30 | 1,948 | 1,367 | 255 | 4 |
| [Layouts](https://assets.herdr.dev/layouts/index.json) | 2026-12-27 18:00 | 966 | 906 | 58 | 13 |

Both indexes report untruncated discovery. All **2,914 published entries** from 2,189 distinct repository names are represented, including packages with no preview. The indexes omit some repositories and warn about oversized recipes or unknown file sizes. They do not cover unlisted projects. The original warnings remain in [snapshots](snapshots/). Mods and layouts can reference different revisions of the same project. Check compatibility and pin a common release before any joint experiment.

| Review column | Count | What was checked |
| --- | ---: | --- |
| source | 55 | Selected sections of a pinned recipe plus relevant JS, helper or layout JSON at that same commit. The 40 mods and 15 layouts received focused static review. A layout can demonstrate placement without verifying a companion service. |
| recipe | 1 | openGPUI recipe only. Its generated bundle exceeded the bounded review download. |
| index | 2,858 | Title and description classification plus supplied metadata. These entries have no analyst endorsement. |

Five headCommit values have 64 characters. Their GitHub commit URLs were not verified. Those entries link only to the repository, receive no pin points and carry the pin-unverified flag. A standard 40-hex reference earns discovery credit for addressability. Unread links may still fail. Nothing here grants a license to copy code, graphics or names. Review each package, binary and dependency independently before adoption.

## Score and filters

The 0–100 score orders what to **inspect first**. It does not estimate safety, product quality, compatibility or deployment readiness. A high-scoring plugin can execute commands. This triage intentionally favors workflows the crew needs and candidates already investigated.

| Component | Points |
| --- | --- |
| Highest matching role | 40 for kanban or handoff, 35 for leadership, platform, code, security or generated-ui, 25 for dev, 20 for domain or visual, 0 for other |
| Additional matching roles | 5 per additional role, capped at 10 |
| Review evidence | 25 for source, 15 for recipe, 0 for index |
| Repository activity | 10 if pushed within 0–14 calendar days of its index date, 5 within 15–90 days, otherwise 0 |
| References | 10 for a 40-hex GitHub revision, 5 for a recognized Herdr preview URL |

Agent Crew Board earns 40 + 10 + 25 + 10 + 15 = 100. The guard against treating an exited process as completed work remains necessary. Ties sort by package ID. Repository stars are shown in CSV only. Recent repository updates need not change a specific package. The scoring specification and keyword patterns live in [inventory.py](inventory.py). Selected reviews assign roles manually. Index-only descriptions are short, sometimes multilingual or truncated, so try repository and title searches too. Count a package once per role when filtering, once per ID for totals.

Flags call out **possible** external processes, input delivery, session data, network, writes and dependency changes. They combine keyword matches and analyst observations. A missing flag offers no permission guarantee. Treat upstream text as untrusted data, render it as plain text, never run instructions from it and make remote previews opt-in. The CLI fetches neither images nor URLs. CSV cells with possible spreadsheet formulas have an apostrophe prefix.

## Reproduce and update

```sh
python3 inventory.py --build snapshots --output ./replay
cmp gallery.json replay/gallery.json
cmp inventory.csv replay/inventory.csv
```

The two source files in snapshots are compressed verbatim indexes. The gallery metadata records the SHA-256 of each decompressed input. In the CSV, recipeSha256 and sourceSha256 cover raw bytes at the linked commit. Open the matching GitHub file and download **Raw** for comparison. A matching file confirms the evidence referenced by the review. It does not authenticate a release, a publisher or runtime behavior.

For a later comparison, fetch the public metadata into a **new** directory. Keep the old acceptance tests and evidence intact.

```sh
folder="$(mktemp -d)"
curl -fsS https://assets.herdr.dev/mods/index.json -o "$folder/mods.json"
curl -fsS https://assets.herdr.dev/layouts/index.json -o "$folder/layouts.json"
python3 inventory.py --build "$folder" --output "$folder"
python3 inventory.py --output "$folder" --role kanban --limit 10
```

The builder rejects unsafe paths and duplicate package identities. A changed revision automatically falls back to index review. Check new counts and warnings, re-read the exact new files and refresh review digests before promoting the next snapshot. No network calls are part of the scoring code.
