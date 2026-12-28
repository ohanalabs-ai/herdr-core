"""Install optional Herdr App files into a fresh, isolated profile only."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess

PINS = {
    "architect": "40f63e043d5dcbdb4a24dea4184326b11718656c",
    "codexy": "9e59e49ee3aaabee439d6a743156c9211f049bb7",
}
ROOT = Path(__file__).resolve().parent


def install(home, extras):
    if not home.is_absolute() or home.exists() or not home.parent.is_dir():
        raise ValueError("Choose a new absolute path under a private directory.")
    os.umask(0o077)
    home.mkdir(mode=0o700)
    (home / "settings.json").write_text(json.dumps({"updates": "off", "telemetry": False}))
    (home / "layouts").mkdir()
    shutil.copyfile(ROOT / "planeo-factory.json", home / "layouts/planeo-factory.json")
    dest = home / "mods/planeo-factory"
    shutil.copytree(ROOT / "mods/planeo-factory", dest)
    for svg in (ROOT / "web").glob("*.svg"):
        shutil.copyfile(svg, dest / svg.name)
    for mod, src in extras.items():
        if not src:
            continue
        # Export only tracked files from the reviewed commit, excluding local edits.
        prefix = PINS[mod]
        folders = ["mods/"] + (["layouts/"] if mod == "codexy" else [])
        git = ["git", "--no-replace-objects", "-C", str(src)]
        for line in subprocess.check_output(
            git + ["ls-tree", "-r", prefix, "--", *folders], text=True
        ).splitlines():
            meta, name = line.split("\t", 1)
            mode, kind, obj = meta.split()
            if (
                mode not in ("100644", "100755")
                or kind != "blob"
                or ".." in Path(name).parts
                or not name.startswith(tuple(folders))
            ):
                raise ValueError("Unexpected entry in optional mod")
            path = home / name
            path.parent.mkdir(exist_ok=True, parents=True)
            with path.open("xb") as file:
                subprocess.run(git + ["cat-file", "blob", obj], stdout=file, check=True)
            if mode == "100755":
                path.chmod(0o700)
    (home / "planeo-lab.json").write_text(
        json.dumps({"id": "planeo-factory", "extras": [k for k, v in extras.items() if v]})
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", type=Path, required=True)
    for key in PINS:
        parser.add_argument(
            "--" + key, type=Path, help="Explicitly trust this optional mod from a local Git clone"
        )
    args = parser.parse_args()
    install(args.home, {k: getattr(args, k) for k in PINS})
    print("Created", args.home)
