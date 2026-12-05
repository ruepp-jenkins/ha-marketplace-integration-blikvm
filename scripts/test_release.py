"""Tests for the release script."""

import unittest

from release import release


class ReleaseTest(unittest.TestCase):
    """A version is published exactly once."""

    def run_release(self, releases: list[dict]) -> tuple[str, list[str]]:
        """Run the release against a fake API and record the methods used."""
        calls: list[str] = []

        def call(method: str, url: str, payload: dict | None = None) -> list[dict]:
            calls.append(method)
            return releases

        return release("1.0.0", "abc", call), calls

    def test_publishes_new_version(self) -> None:
        self.assertEqual(self.run_release([]), ("published", ["GET", "POST"]))

    def test_keeps_existing_version(self) -> None:
        self.assertEqual(self.run_release([{"tag_name": "1.0.0"}]), ("exists", ["GET"]))


if __name__ == "__main__":
    unittest.main()
