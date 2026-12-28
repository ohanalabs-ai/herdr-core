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
