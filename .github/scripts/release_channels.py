"""Read both existing Supervisor app feeds and check each published release."""
import os
from pathlib import Path
import re
import subprocess

import yaml

ROOT = Path(__file__).resolve().parents[2]
MAIN = "refs/remotes/origin/main"
LEGACY = "refs/remotes/origin/candidate-1.4.0"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def version(ref):
    config = yaml.safe_load(git("show", ref + ":spinfx/config.yaml"))
    assert config["slug"] == "spinfx", f"Changed app identity on {ref}"
    return config["version"]


def compare_feeds(released=None):
    current, earlier = version(MAIN), version(LEGACY)
    print(f"Supervisor app feeds: main {current}, candidate-1.4.0 {earlier}")
    assert current == earlier, "An app repository is behind. Update both supported branches."
    assert git("rev-parse", MAIN + ":spinfx") == git("rev-parse", LEGACY + ":spinfx"), (
        "Both branches need the same app and changelog."
    )
    if released is not None:
        assert released == f"v{current}", "Published tag differs from the app version"
        # Notes may have been clarified since a release was tagged.
        assert not git("diff", "--name-only", MAIN, "HEAD", "--", "spinfx/",
                       ":(exclude)spinfx/CHANGELOG.md"), "Published app differs from the branches"
    print("Both supported repositories offer the same app and release notes.")


def check_channels():
    event = os.getenv("GITHUB_EVENT_NAME")
    if event == "release":
        compare_feeds(os.environ["GITHUB_REF_NAME"])
    elif event in {"push", "workflow_dispatch"}:
        compare_feeds()
    # Pull requests run the native HA checks against their proposed app.
