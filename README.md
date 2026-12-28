# Planeo on Herdr

[Download Planeo-Herdr-Factory.zip](https://github.com/ohanalabs-ai/herdr-core/raw/refs/heads/planeo/downloads/Planeo-Herdr-Factory.zip) · [SHA-256](Planeo-Herdr-Factory.sha256) · [Standalone screenshot guide](https://github.com/ohanalabs-ai/herdr-core/raw/refs/heads/planeo/downloads/Planeo-Herdr-Gallery.html)

The archive includes the whole tracked [combined checkout](https://github.com/ohanalabs-ai/herdr-core/tree/269c1d45a418a1ef3f03b3c00df88aeaa0c31f94), including the independent Blood study and the 22 screenshots. The Ghostty submodule, downloaded tools and local secrets are excluded. No Rust build is needed for the study.

```sh
shasum -a 256 -c Planeo-Herdr-Factory.sha256
unzip Planeo-Herdr-Factory.zip
cd Planeo-Herdr-Factory
bash planeo/start.sh
```

Open http://127.0.0.1:43975 on your own computer. For the native layout follow [setup](https://github.com/ohanalabs-ai/herdr-core/blob/269c1d45a418a1ef3f03b3c00df88aeaa0c31f94/planeo/README.md). The program uses synthetic state and role monitors. Live Kubernetes and gVisor testing remain open.

## Native desktop bootstrap for Apple Silicon

[Mac launcher with pinned rehearsal source](Planeo-Mac-Desktop.zip) · [SHA-256](Planeo-Mac-Desktop.sha256) · [Operator guide](https://github.com/ohanalabs-ai/herdr-core/blob/70c690c3d2930cf81a44a8a9a7b0c5433e9a11ba/planeo/mac/README.md) · [20 screenshots and test logs](Planeo-Desktop-Run.zip) · [Evidence SHA-256](Planeo-Desktop-Run.sha256)

With Git and Python 3.12 installed on an Apple Silicon Mac, download the launcher ZIP and its checksum. From the download folder run the commands below. Use this path only if you are not already running the Sheepdog setup.

```bash
shasum -a 256 -c Planeo-Mac-Desktop.sha256
unzip Planeo-Mac-Desktop.zip
cd Planeo-Mac-Desktop
bash Start-Planeo.command
```

Keep Terminal open. Dismiss any Herdr welcome card. Expect three crews with a Kubernetes worktree monitor and a human shell in Vote. The test paths passed on Linux, including 39 rehearsal and seven launcher tests. The Mac GUI and live kind deployment still require local verification. For separate MCP and kind steps see the operator guide.
