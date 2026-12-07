"""Build a small deterministic synthetic artifact using only the standard library."""

from pathlib import Path


def build(output: Path = Path("dist")) -> None:
    output.mkdir(exist_ok=True)
    (output / "sample.txt").write_text(
        "Synthetic sample release 0.1.0\n", encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    build()
