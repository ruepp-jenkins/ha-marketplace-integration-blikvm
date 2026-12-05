"""Translate text into key presses for the keyboard layout of the target computer."""

LETTERS = "abcdefghijklmnopqrstuvwxyz"
SHIFT = "ShiftLeft"
ALT_GR = "AltRight"

MODIFIERS = (
    "ControlLeft",
    "ShiftLeft",
    "AltLeft",
    "MetaLeft",
    "ControlRight",
    "ShiftRight",
    "AltRight",
    "MetaRight",
)

_NAMED_KEYS = """
    Enter Escape Backspace Tab Space Minus Equal BracketLeft BracketRight Backslash
    NonUSHash Semicolon Quote Backquote Comma Period Slash CapsLock PrintScreen
    ScrollLock Pause Insert Home PageUp Delete End PageDown ArrowRight ArrowLeft
    ArrowDown ArrowUp NumLock NumpadDivide NumpadMultiply NumpadSubtract NumpadAdd
    NumpadEnter NumpadDecimal NumpadEqual IntlBackslash ContextMenu
"""

KEY_CODES = frozenset(
    [
        *MODIFIERS,
        *(f"Key{letter.upper()}" for letter in LETTERS),
        *(f"Digit{number}" for number in range(10)),
        *(f"Numpad{number}" for number in range(10)),
        *(f"F{number}" for number in range(1, 13)),
        *_NAMED_KEYS.split(),
    ]
)


def _keys(
    codes: str, plain: str, shifted: str, alt_gr: dict[str, str]
) -> dict[str, list[list[str]]]:
    """Build a character table from the keys of one layout."""
    table: dict[str, list[list[str]]] = {
        " ": [["Space"]],
        "\n": [["Enter"]],
        "\t": [["Tab"]],
    }
    for code, normal, upper in zip(codes.split(), plain, shifted, strict=True):
        table[normal] = [[code]]
        table[upper] = [[SHIFT, code]]
    for character, code in alt_gr.items():
        table[character] = [[ALT_GR, code]]
    return table


def _letters(order: str) -> tuple[str, str, str]:
    """Return codes and characters of the letter keys."""
    codes = " ".join(f"Key{letter.upper()}" for letter in LETTERS)
    return codes, order, order.upper()


def _layout(
    letters: str, codes: str, plain: str, shifted: str, alt_gr: dict[str, str]
) -> dict[str, list[list[str]]]:
    letter_codes, lower, upper = _letters(letters)
    return _keys(f"{letter_codes} {codes}", lower + plain, upper + shifted, alt_gr)


_DIGITS = " ".join(f"Digit{number}" for number in "1234567890")

_US = _layout(
    LETTERS,
    f"{_DIGITS} Minus Equal BracketLeft BracketRight Backslash Semicolon Quote "
    "Backquote Comma Period Slash",
    r"1234567890-=[]\;'`,./",
    '!@#$%^&*()_+{}|:"~<>?',
    {},
)

_DE = _layout(
    # The characters printed by the keys KeyA to KeyZ: Y and Z are swapped.
    "abcdefghijklmnopqrstuvwxzy",
    f"{_DIGITS} Minus BracketLeft BracketRight Semicolon Quote Backslash Comma "
    "Period Slash IntlBackslash",
    "1234567890ßü+öä#,.-<",
    "!\"§$%&/()=?Ü*ÖÄ';:_>",
    {
        "²": "Digit2",
        "³": "Digit3",
        "{": "Digit7",
        "[": "Digit8",
        "]": "Digit9",
        "}": "Digit0",
        "@": "KeyQ",
        "€": "KeyE",
        "µ": "KeyM",
        "\\": "Minus",
        "~": "BracketRight",
        "|": "IntlBackslash",
    },
)
_DE["°"] = [[SHIFT, "Backquote"]]
# Dead keys need a following space to appear on their own.
_DE["^"] = [["Backquote"], ["Space"]]
_DE["´"] = [["Equal"], ["Space"]]
_DE["`"] = [[SHIFT, "Equal"], ["Space"]]

LAYOUTS = {"en-US": _US, "de-DE": _DE}


def text_to_sequence(text: str, layout: str) -> list[list[str]]:
    """Return the key chords that type the text. Raise for unknown characters."""
    table = LAYOUTS[layout]
    sequence: list[list[str]] = []
    for character in text.replace("\r\n", "\n"):
        if character not in table:
            raise ValueError(character)
        sequence.extend(table[character])
    return sequence
