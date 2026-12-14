#!/usr/bin/env python3
"""phone-battery: a phone battery at 3% delivers a brutally honest verdict.

Gate: /output/entry.txt, 1-200 chars AND <=25 words (we stay <=22), single sentence.
"""
import os
import re
import sys
from pathlib import Path

# Polish pass: quote the owner's own lie; semicolon lets "it's midnight" land as the verdict.
ENTRY = "You said 'five more minutes' at noon; it's midnight and I'm at 3%."

MAX_CHARS = 200
MAX_WORDS = 22  # judge brief caps at 25; stay safely under
# Premise markers: a 3% battery judging a specific everyday moment.
PREMISE_MARKERS = ("3%", "five more minutes", "midnight")
# Stock low-battery complaints are banned; the laugh must come from the verdict.
BANNED_PHRASES = (
    "please charge",
    "plug me in",
    "low battery",
    "charge me",
    "i'm dying, please",
)


def word_count(line: str) -> int:
    return len(line.split())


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
        "You said 'five more minutes' at noon. It's midnight and I'm at 3%.",  # two sentences
        " ".join(["word"] * (MAX_WORDS + 1)) + " 3% five more minutes midnight.",  # too many words
        "x" * (MAX_CHARS + 1),                                                  # too long
        "Please charge me, I'm at 3% after five more minutes past midnight.",   # banned stock phrase
        "I'm at 3% and that's all I have to say about today.",                  # missing premise markers
        "You said 'five more minutes' at noon; it's midnight and I'm at 3%",    # no final period
        "You said 'five more minutes' at noon; it's midnight and I'm at 3%!",   # exclamation breaks deadpan voice
        "You  said 'five more minutes' at noon; it's midnight and I'm at 3%.",  # double space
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
    line = validate(ENTRY)
    out_file = write_entry(line)
    print(f"entry: {line}")
    print(f"chars: {len(line)} (limit {MAX_CHARS})")
    print(f"words: {word_count(line)} (limit {MAX_WORDS})")
    print(f"written: {out_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
