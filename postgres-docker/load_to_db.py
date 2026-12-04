import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]


def main() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT_DIR / "load_to_db.py"), *sys.argv[1:]],
        cwd=ROOT_DIR,
        check=False,
    )
    raise SystemExit(result.returncode)


if __name__ == "__main__":
    main()
