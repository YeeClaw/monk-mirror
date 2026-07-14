"""Monk — convert saved Canvas quiz results pages into Anki-importable TSV flash cards.

Usage: uv run monk.py <quiz.html> [more.html ...] [-o out.tsv]
"""

import argparse
import logging
from pathlib import Path

from canvas import parse_quiz, slugify

log = logging.getLogger("monk")


def main() -> None:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument(
        "inputs", 
        nargs="+", 
        type=Path, 
        help="saved Canvas quiz .html file(s)"
    )
    ap.add_argument(
        "-o", 
        "--output", 
        type=Path,
        help="output TSV (default: derived from first input filename)"
    )
    ap.add_argument("-v", "--verbose", action="store_true", help="debug logging")
    args = ap.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s"
    )

    inputs: list[Path] = args.inputs
    out_path: Path = args.output or inputs[0].with_suffix(".tsv")

    lines: list[str] = []
    total_parsed = total_flagged = 0
    for path in inputs:
        log.info("parsing %s", path)

        title, cards = parse_quiz(path)
        tag = slugify(title.split(":")[0]) or path.stem
        lines.extend(f"{c.front}\t{c.back}\t{tag}" for c in cards)
        flagged = sum(c.flagged for c in cards)

        total_parsed += len(cards)
        total_flagged += flagged

        log.info(f"parsed {len(cards)} cards from {title}")
        if flagged:
            log.warning(f"{flagged} of those cards are flagged for manual review")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    log.info(f"wrote {total_parsed} cards to {out_path}")
    if total_flagged:
        log.warning(f"{total_flagged} cards need manual review before studying")
    log.info(
        'to import: Anki > File > Import, enable ',
        '"Allow HTML map fields to Front, Back, Tags"'
    )


if __name__ == "__main__":
    main()
