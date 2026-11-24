"""Automated unit tests for USA Doggo Comedy Banter Factory."""

import tempfile
import unittest
from pathlib import Path

from src.generate_art import CHARACTER_PROMPTS
from src.generate_script import COMEDY_PILLARS
from src.render_video import build_comedy_pizzicato_bgm


class TestDoggoBanterBot(unittest.TestCase):
    def test_five_comedy_pillars_and_character_emotions_ready(self):
        self.assertEqual(len(COMEDY_PILLARS), 5)
        self.assertIn("circular_logic_trap", COMEDY_PILLARS)
        self.assertIn(("A", "smug"), CHARACTER_PROMPTS)
        self.assertIn(("B", "confused"), CHARACTER_PROMPTS)

    def test_comedy_pizzicato_bgm_synthesizes_valid_wav(self):
        with tempfile.TemporaryDirectory() as td:
            wav = build_comedy_pizzicato_bgm(5.0, Path(td) / "bgm.wav")
            self.assertTrue(wav.exists())
            self.assertGreater(wav.stat().st_size, 50_000)


if __name__ == "__main__":
    unittest.main()
