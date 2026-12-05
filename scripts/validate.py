"""Check the rules of this project that hassfest does not know about."""

import json
from pathlib import Path
import re
import sys

DOMAIN = "ruepp_blikvm"
INTEGRATION = Path("custom_components") / DOMAIN


def read_json(path: Path) -> dict:
    """Read a JSON file."""
    return json.loads(path.read_text(encoding="utf-8"))


def keys(value: dict, prefix: str = "") -> set[str]:
    """Return the dotted paths of all texts in a translation file."""
    result: set[str] = set()
    for key, child in value.items():
        if isinstance(child, dict):
            result |= keys(child, f"{prefix}{key}.")
        else:
            result.add(f"{prefix}{key}")
    return result


def main() -> int:
    """Validate metadata and translations."""
    errors: list[str] = []
    manifest = read_json(INTEGRATION / "manifest.json")
    version = manifest["version"]

    if manifest["domain"] != DOMAIN:
        errors.append(f"domain must be {DOMAIN}")
    if not read_json(Path("hacs.json"))["name"].startswith("Ruepp "):
        errors.append("hacs.json name must start with 'Ruepp '")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        errors.append(f"invalid version: {version}")
    changelog = Path("CHANGELOG.md").read_text(encoding="utf-8")
    if version != "0.0.0" and f"## {version}" not in changelog:
        errors.append(f"CHANGELOG.md has no section for {version}")

    translations = INTEGRATION / "translations"
    if keys(read_json(translations / "en.json")) != keys(
        read_json(translations / "de.json")
    ):
        errors.append("en.json and de.json do not have the same keys")

    for image in ("icon.png", "icon@2x.png"):
        if not (INTEGRATION / "brand" / image).is_file():
            errors.append(f"brand/{image} is missing")

    print("\n".join(errors) if errors else "Validation passed")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
