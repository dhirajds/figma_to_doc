from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Project root (two levels up from this file: src/figma_doc_sync/config.py -> root)
print(Path(__file__).resolve().parents[2])
ROOT = Path(__file__).resolve().parents[2]

print(ROOT)
OUTPUT_DIR = ROOT / "output"
CACHE_DIR = ROOT / "cache"

@dataclass(frozen=True)
class Config:
    figma_token: str
    figma_file_key: str
    figma_version_v1: str | None
    figma_version_v2: str | None
    openai_api_key: str | None
    docx_path: Path
    report_path: Path
    docx_out_path: Path

    @staticmethod
    def load() -> Config:
        load_dotenv()
        
        token = os.getenv("FIGMA_TOKEN", "").strip()
        file_key = os.getenv("FIGMA_FILE_KEY", "").strip()
        
        if not token or not file_key:
            print("Error: FIGMA_TOKEN and FIGMA_FILE_KEY must be set in .env", file=sys.stderr)
            sys.exit(1)

        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

        return Config(
            figma_token=token,
            figma_file_key=file_key,
            figma_version_v1=os.getenv("FIGMA_VERSION_V1", "").strip() or None,
            figma_version_v2=os.getenv("FIGMA_VERSION_V2", "").strip() or None,
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip() or None,
            docx_path=Path(os.getenv("DOCX_PATH", str(ROOT / "input" / "design_doc_v1.docx"))),
            report_path=Path(os.getenv("REPORT_PATH", str(OUTPUT_DIR / "change_report.md"))),
            docx_out_path=Path(os.getenv("DOCX_OUT_PATH", str(OUTPUT_DIR / "design_doc_v2_suggested.docx"))),
        )