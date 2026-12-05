"""Publish the GitHub release for the version in manifest.json, once.

The Marketplace installs the repository content at the release tag, so no asset
is needed. Version 0.0.0 means "not releasable yet".
"""

from collections.abc import Callable
import json
import os
from pathlib import Path
from typing import Any
import urllib.request

BASE = "https://api.github.com/repos/ruepp-jenkins/ha-marketplace-integration-blikvm"
MANIFEST = Path("custom_components/ruepp_blikvm/manifest.json")


def github(token: str) -> Callable[..., Any]:
    """Return a function that calls the GitHub API."""

    def call(method: str, url: str, payload: dict | None = None) -> Any:
        request = urllib.request.Request(
            url,
            method=method,
            data=None if payload is None else json.dumps(payload).encode(),
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)

    return call


def release(version: str, commit: str, call: Callable[..., Any]) -> str:
    """Create the release unless it is already published."""
    existing = [
        entry
        for entry in call("GET", f"{BASE}/releases?per_page=100")
        if entry["tag_name"] == version
    ]
    if existing:
        return "exists"
    call(
        "POST",
        f"{BASE}/releases",
        {
            "tag_name": version,
            "target_commitish": commit,
            "name": version,
            "generate_release_notes": True,
        },
    )
    return "published"


def main() -> None:
    """Release the current version."""
    version = json.loads(MANIFEST.read_text(encoding="utf-8"))["version"]
    if version == "0.0.0":
        print("Release skipped: version 0.0.0")
        return
    result = release(
        version, os.environ["GIT_COMMIT"], github(os.environ["GITHUB_TOKEN"])
    )
    print(f"Release {version}: {result}")


if __name__ == "__main__":
    main()
