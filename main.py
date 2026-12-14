#!/usr/bin/env python3
"""phone-battery: a phone battery at 3% delivers a brutally honest verdict.

Gate: /output/entry.txt, 1-200 chars AND <=25 words (we stay <=22), single sentence.

v4 revision: the previous entry ("You said 'five more minutes' at noon; it's
midnight and I'm at 3%.", ranked 3190/3616) never judged a life choice and had
no surprising turn. The winner below was picked from 12 candidates scored
against the five judge criteria in order (see CANDIDATES and select_winner);
full analysis in notes.md.
"""
import os
import re
import sys
from pathlib import Path

# Winner (C1): the dying battery burned as a flashlight to hunt for the charger
# the owner lost months ago — the verdict ("you lost in June") is carried by
# the scene, and the laugh lands on "flashlight" before the verdict arrives.
ENTRY = "You used my last 3% as a flashlight to find the charger you lost in June."

# The entry being replaced, kept for the head-to-head check in select_winner().
CURRENT_ENTRY = "You said 'five more minutes' at noon; it's midnight and I'm at 3%."

MAX_CHARS = 200
MAX_WORDS = 22  # judge brief caps at 25; stay safely under
# Premise markers: a 3% battery spent as a flashlight hunting a long-lost charger.
PREMISE_MARKERS = ("3%", "flashlight", "charger", "June")
# Stock low-battery complaints are banned; the laugh must come from the verdict.
BANNED_PHRASES = (
    "please charge",
    "plug me in",
    "low battery",
    "charge me",
    "i'm dying, please",
)

# Judge criteria, in order:
#   1 brutally honest verdict on the owner's life choices, stays in voice
#   2 real laugh on first read (not shock / meanness / stock complaint)
#   3 true of ordinary life, one specific everyday moment
#   4 battery stays in character — weary witness who watched the owner all day
#   5 fewest words, every word pulls weight, no explaining the joke
# Each candidate carries its 1-5 scores as (c1, c2, c3, c4, c5).
CANDIDATES = [
    # C0: the current entry, scored head-to-head as the bar to beat.
    {"id": "C0", "line": CURRENT_ENTRY, "scores": (2, 2, 3, 3, 4)},
    {"id": "C1", "line": ENTRY, "scores": (5, 5, 5, 5, 4)},
    {"id": "C2", "line": "I'm at 3% because you opened 47 tabs to avoid answering one text.", "scores": (5, 4, 5, 4, 5)},
    {"id": "C3", "line": "I'm at 3% from watching you check your ex's profile like breaking news.", "scores": (5, 4, 4, 5, 5)},
    {"id": "C4", "line": "You screenshotted your boarding pass at 3% like I'd survive the airport.", "scores": (4, 4, 5, 3, 5)},
    {"id": "C5", "line": "You ignored my 20% warning at lunch and expect devotion at 3%.", "scores": (4, 3, 4, 5, 5)},
    {"id": "C6", "line": "Your charger is six feet away and you chose to watch me reach 3%.", "scores": (4, 4, 4, 4, 4)},
    {"id": "C7", "line": "You snoozed your alarm nine times this morning and still blame me at 3%.", "scores": (4, 3, 4, 5, 4)},
    {"id": "C8", "line": "You checked the weather eleven times instead of opening a window; I'm at 3%.", "scores": (3, 4, 5, 4, 3)},
    {"id": "C9", "line": "You read 214 group-chat messages about lunch and never said where; I'm at 3%.", "scores": (4, 4, 5, 4, 3)},
    {"id": "C10", "line": "You ran my brightness at maximum all afternoon to read nothing; I'm at 3%.", "scores": (3, 3, 4, 4, 4)},
    {"id": "C11", "line": "You promised yourself sleep at eleven and scrolled us both to 3%.", "scores": (3, 3, 4, 4, 5)},
    {"id": "C12", "line": "You missed the exit twice following my directions and blamed me at 3%.", "scores": (4, 3, 4, 4, 4)},
]


def word_count(line: str) -> int:
    return len(line.split())


def select_winner() -> str:
    """Pick the winner by the judge criteria in order.

    Tie-break is lexicographic over (c1, c2, c3, c4, c5): a higher score on an
    earlier criterion beats any later-criterion advantage, mirroring the
    brief's "criteria in order". Remaining ties go to the higher total, then
    fewer bytes (the ranking rules place the smaller text first on an exact
    rate tie), then fewer words, then the earlier candidate. The winner must
    also beat the current entry (C0) on criteria 2 (laugh) and 3 (specific
    moment).
    """
    def key(indexed):
        idx, cand = indexed
        return (cand["scores"], sum(cand["scores"]),
                -len(cand["line"].encode("utf-8")), -word_count(cand["line"]), -idx)

    _, winner = max(enumerate(CANDIDATES), key=key)
    current = CANDIDATES[0]
    assert current["line"] == CURRENT_ENTRY
    for criterion in (1, 2):  # zero-based indexes of criteria 2 and 3
        if winner["scores"][criterion] <= current["scores"][criterion]:
            raise AssertionError(
                f"winner {winner['id']} does not beat current entry on criterion {criterion + 1}"
            )
    if winner["line"] != ENTRY:
        raise AssertionError(f"ENTRY is not the selected winner: {winner['id']}")
    return winner["line"]


def validate(line: str) -> str:
    if not isinstance(line, str):
        raise ValueError("entry must be a string")
    if "\n" in line or "\r" in line:
        raise ValueError("entry must be one line")
    if line != line.strip():
        raise ValueError("entry must not have leading/trailing whitespace")
    if not (1 <= len(line) <= MAX_CHARS):
        raise ValueError(f"entry must be 1-{MAX_CHARS} chars, got {len(line)}")
    if word_count(line) > MAX_WORDS:
        raise ValueError(f"entry must be <={MAX_WORDS} words, got {word_count(line)}")
    # Single sentence: exactly one sentence-ending mark, at the end.
    if not line.endswith("."):
        raise ValueError("single sentence must end with '.'")
    endings = re.findall(r"[.!?]", line)
    if len(endings) != 1:
        raise ValueError(f"entry must be a single sentence, found {len(endings)} endings")
    for marker in PREMISE_MARKERS:
        if marker not in line:
            raise ValueError(f"missing premise marker: {marker!r}")
    # Scene order carries the joke: charge spent (3%) -> absurd use
    # (flashlight) -> hunted object (charger) -> verdict (lost in June).
    # Any other order lets the punch leak before the setup lands.
    positions = [line.index(marker) for marker in PREMISE_MARKERS]
    if positions != sorted(positions):
        raise ValueError(f"premise markers out of scene order: {positions}")
    lowered = line.lower()
    for phrase in BANNED_PHRASES:
        if phrase in lowered:
            raise ValueError(f"banned stock phrase: {phrase!r}")
    if "  " in line:
        raise ValueError("entry must not contain double spaces")
    if "!" in line or "?" in line:
        raise ValueError("verdict stays deadpan: no '!' or '?'")
    line.encode("utf-8")
    return line


def negative_tests() -> None:
    bad_variants = [
        "You used my last 3% as a flashlight. The charger you lost in June is gone.",  # two sentences
        " ".join(["word"] * (MAX_WORDS + 1)) + " 3% flashlight charger June.",          # too many words
        "x" * (MAX_CHARS + 1),                                                          # too long
        "Please charge me, I'm at 3% after the flashlight hunt for the charger lost in June.",  # banned stock phrase
        "You used my last 3% as a flashlight to find the charger.",                     # missing premise marker (June)
        "You used my last 3% as a flashlight to find the charger you lost in June",     # no final period
        "You used my last 3% as a flashlight to find the charger you lost in June!",    # exclamation breaks deadpan voice
        "You  used my last 3% as a flashlight to find the charger you lost in June.",   # double space
        "You said 'five more minutes' at noon; it's midnight and I'm at 3%.",           # old premise: markers gone
        "The charger you lost in June took a flashlight at 3% to find.",                # markers out of scene order
    ]
    for bad in bad_variants:
        try:
            validate(bad)
        except ValueError:
            continue
        raise AssertionError(f"negative test failed, accepted: {bad!r}")


def write_entry(line: str) -> Path:
    out_dir = Path("/output")
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        out_dir = Path(__file__).resolve().parent / "output"
        out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "entry.txt"
    out_file.write_text(line + "\n", encoding="utf-8")
    # chmod the file first and separately: /output is a root-owned mount
    # point in the grader, so chmod on the directory raises EPERM and must
    # never skip making the entry file world-readable (0644).
    try:
        os.chmod(out_file, 0o644)
    except OSError:
        pass
    try:
        os.chmod(out_dir, 0o755)
    except OSError:
        pass  # EPERM on the grader's /output mount; file mode is what matters
    # Grader runs with the repo read-only at /bot, so no local mirror:
    # /output/entry.txt is the only artifact written.
    return out_file


def main() -> int:
    negative_tests()
    line = validate(select_winner())
    out_file = write_entry(line)
    print(f"entry: {line}")
    print(f"chars: {len(line)} (limit {MAX_CHARS})")
    print(f"words: {word_count(line)} (limit {MAX_WORDS})")
    print(f"written: {out_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
