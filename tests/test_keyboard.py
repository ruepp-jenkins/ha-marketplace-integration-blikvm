"""Tests of the keyboard layouts."""

import pytest

from custom_components.ruepp_blikvm.keyboard import (
    KEY_CODES,
    LAYOUTS,
    text_to_sequence,
)


@pytest.mark.parametrize("layout", LAYOUTS)
def test_layout_uses_known_keys(layout: str) -> None:
    """Every printable ASCII character can be typed with valid key codes."""
    printable = "".join(chr(code) for code in range(32, 127))
    for chord in text_to_sequence(printable, layout):
        assert set(chord) <= KEY_CODES


def test_unknown_character() -> None:
    """Characters outside the layout are refused, not skipped."""
    with pytest.raises(ValueError, match="ä"):
        text_to_sequence("ä", "en-US")


def test_newlines() -> None:
    """Windows line endings give one Enter."""
    assert text_to_sequence("\r\n", "en-US") == [["Enter"]]
