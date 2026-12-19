"""Run every Gemini test from your computer and save the evidence into this folder.

    python run_tests.py

Needs GEMINI_API_KEY in .streamlit/secrets.toml or as an environment variable.
"""

import os
import tomllib
from pathlib import Path

from google import genai

from coachbot import lab
from coachbot.engine import DEFAULT_MODEL

ROOT = Path(__file__).parent
secrets_file = ROOT / ".streamlit" / "secrets.toml"
secrets = tomllib.loads(secrets_file.read_text()) if secrets_file.exists() else {}
key = os.environ.get("GEMINI_API_KEY") or secrets.get("GEMINI_API_KEY")
if not key:
    raise SystemExit("No API key found. Add GEMINI_API_KEY to .streamlit/secrets.toml first.")
model = os.environ.get("GEMINI_MODEL") or secrets.get("GEMINI_MODEL", DEFAULT_MODEL)

table, outputs = lab.run_all(genai.Client(api_key=key), model,
                             lambda n, total, label: print(f"[{n}/{total}] {label}"))
lab.save(lab.evidence_files(table, outputs, (ROOT / "README.md").read_text(encoding="utf-8")), ROOT)
print(table[["case", "test", "result", "checks"]].to_string(index=False))
print("\nSaved in the evidence folder, and the results section of README.md is filled in.")
