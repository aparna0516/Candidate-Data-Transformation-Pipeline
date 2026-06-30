"""Root CLI entrypoint.

Usage:
    python main.py --csv input/recruiter.csv --resume input/resume.pdf \
      --config input/config.json --output output/result.json
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from candidate_transformer.main import app


if __name__ == "__main__":
    app()
