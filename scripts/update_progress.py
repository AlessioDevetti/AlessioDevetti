#!/usr/bin/env python3
"""Aggiorna la barra di avanzamento del percorso ITS nel README.md.

Il blocco dinamico e' delimitato nel README dai marker HTML:
    <!-- PROGRESS:START --> ... <!-- PROGRESS:END -->
La sostituzione avviene tramite regex non-greedy e fallisce in modo esplicito
se i marker mancano, sono duplicati o sono in ordine errato.
"""

import argparse
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

START_DATE = date(2026, 11, 9)
END_DATE = date(2028, 7, 31)
README_PATH = Path(__file__).resolve().parent.parent / "README.md"

START_MARKER = "<!-- PROGRESS:START -->"
END_MARKER = "<!-- PROGRESS:END -->"
BLOCK_PATTERN = re.compile(
    re.escape(START_MARKER) + r"(.*?)" + re.escape(END_MARKER),
    re.DOTALL,
)


def build_progress_bar(pct: int, length: int = 10) -> str:
    filled = round((pct / 100) * length)
    return f"`{'█' * filled}{'░' * (length - filled)}` {pct}%"


def compute_block(today: date) -> str:
    total_days = (END_DATE - START_DATE).days
    elapsed_days = (today - START_DATE).days

    pct = max(0, min(100, round((elapsed_days / total_days) * 100)))
    status = "Completato" if pct >= 100 else "In corso"
    bar = build_progress_bar(pct)
    return f"{bar} | {status}"


def replace_progress_block(content: str, block: str) -> str:
    """Sostituisce il contenuto tra i marker con `block`.

    Solleva ValueError se i marker non sono presenti esattamente una volta
    o se non delimitano un blocco valido.
    """
    start_count = content.count(START_MARKER)
    end_count = content.count(END_MARKER)

    if start_count != 1 or end_count != 1:
        raise ValueError(
            "Marker del blocco progresso non validi in README.md: "
            f"attesi 1 '{START_MARKER}' e 1 '{END_MARKER}', "
            f"trovati {start_count} e {end_count}."
        )

    replacement = f"{START_MARKER}{block}{END_MARKER}"
    updated_content, count = BLOCK_PATTERN.subn(
        lambda _match: replacement,
        content,
        count=1,
    )
    if count != 1:
        raise ValueError(
            "Blocco delimitato dai marker non trovato o marker in ordine errato "
            "in README.md."
        )
    return updated_content


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Aggiorna la barra di avanzamento ITS nel README.md.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help=(
            "Verifica i marker e stampa su stdout il blocco generato "
            "senza scrivere su disco."
        ),
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    try:
        today = datetime.now(timezone.utc).date()
        block = compute_block(today)

        content = README_PATH.read_text(encoding="utf-8")
        updated_content = replace_progress_block(content, block)

        if args.dry_run:
            # Evita errori di encoding su console Windows (cp1252) con i blocchi Unicode.
            try:
                sys.stdout.reconfigure(encoding="utf-8")
            except (AttributeError, OSError):
                pass
            print(block)
            return 0

        if updated_content != content:
            README_PATH.write_text(updated_content, encoding="utf-8")
        return 0
    except (ValueError, OSError) as exc:
        print(f"Errore: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
