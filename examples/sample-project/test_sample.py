"""Tests for the deliberately small synthetic artifact builder."""

import tempfile
import unittest
from pathlib import Path

from build_demo import build


class BuildTests(unittest.TestCase):
    def test_build_writes_declared_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "dist"
            build(output)
            self.assertEqual(
                (output / "sample.txt").read_text(encoding="utf-8"),
                "Synthetic sample release 0.1.0\n",
            )


if __name__ == "__main__":
    unittest.main()
