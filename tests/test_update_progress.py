import importlib.util
import unittest
from datetime import date
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve().parent.parent / "scripts" / "update_progress.py"
SPEC = importlib.util.spec_from_file_location("update_progress", SCRIPT_PATH)
update_progress = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(update_progress)

START = update_progress.START_MARKER
END = update_progress.END_MARKER


class ReplaceProgressBlockTests(unittest.TestCase):
    def test_nominal_updates_only_marker_block(self):
        content = (
            "# Titolo\n"
            f"Prima {START}vecchio blocco{END} Dopo\n"
            "Altra riga invariata\n"
        )
        updated = update_progress.replace_progress_block(content, "nuovo blocco")

        self.assertEqual(
            updated,
            "# Titolo\n"
            f"Prima {START}nuovo blocco{END} Dopo\n"
            "Altra riga invariata\n",
        )

    def test_nominal_replacement_is_idempotent(self):
        content = f"| {START}`░░░░░░░░░░` 0% | In corso{END} |"
        first = update_progress.replace_progress_block(content, "blocco")
        second = update_progress.replace_progress_block(first, "blocco")
        self.assertEqual(first, second)

    def test_missing_markers_raise_value_error(self):
        with self.assertRaises(ValueError):
            update_progress.replace_progress_block("nessun marker", "blocco")

        with self.assertRaises(ValueError):
            update_progress.replace_progress_block(f"{START}senza fine", "blocco")

        with self.assertRaises(ValueError):
            update_progress.replace_progress_block(f"senza inizio{END}", "blocco")

    def test_closing_marker_before_opening_raises_value_error(self):
        content = f"{END}contenuto{START}"
        with self.assertRaises(ValueError):
            update_progress.replace_progress_block(content, "blocco")

    def test_duplicated_markers_raise_value_error(self):
        with self.assertRaises(ValueError):
            update_progress.replace_progress_block(
                f"{START}a{END} {START}b{END}", "blocco"
            )

        with self.assertRaises(ValueError):
            update_progress.replace_progress_block(
                f"{START}a{START}b{END}", "blocco"
            )

        with self.assertRaises(ValueError):
            update_progress.replace_progress_block(
                f"{START}a{END}b{END}", "blocco"
            )


class ComputeBlockTests(unittest.TestCase):
    def test_start_of_path(self):
        self.assertEqual(
            update_progress.compute_block(date(2026, 11, 9)),
            "`░░░░░░░░░░` 0% | In corso",
        )

    def test_midpoint_of_path(self):
        self.assertEqual(
            update_progress.compute_block(date(2027, 9, 20)),
            "`█████░░░░░` 50% | In corso",
        )

    def test_end_of_path(self):
        self.assertEqual(
            update_progress.compute_block(date(2028, 7, 31)),
            "`██████████` 100% | Completato",
        )

    def test_deterministic_for_same_date(self):
        for mocked_date in (
            date(2026, 11, 9),
            date(2027, 9, 20),
            date(2028, 7, 31),
        ):
            self.assertEqual(
                update_progress.compute_block(mocked_date),
                update_progress.compute_block(mocked_date),
            )

    def test_percentage_is_clamped_outside_path(self):
        self.assertEqual(
            update_progress.compute_block(date(2026, 11, 8)),
            "`░░░░░░░░░░` 0% | In corso",
        )
        self.assertEqual(
            update_progress.compute_block(date(2028, 8, 1)),
            "`██████████` 100% | Completato",
        )

    def test_progress_bar_has_ten_unicode_blocks(self):
        for mocked_date in (
            date(2026, 11, 9),
            date(2027, 9, 20),
            date(2028, 7, 31),
        ):
            block = update_progress.compute_block(mocked_date)
            bar_cell = block.split("`")[1]
            self.assertEqual(len(bar_cell), 10)
            self.assertTrue(set(bar_cell) <= {"█", "░"})


if __name__ == "__main__":
    unittest.main()
