from __future__ import annotations

import argparse
import sys
from pathlib import Path
from src.figma_doc_sync.config import Config
from src.figma_doc_sync.diff import diff, rollup_by_screen, flatten
from src.figma_doc_sync.doc_map import parse_docx
from src.figma_doc_sync.figma_client import FigmaClient
from src.figma_doc_sync.report import render_markdown
from src.figma_doc_sync.suggest import SuggestionEngine
from src.figma_doc_sync.docx_writeback import write_back


def main() -> None:
    parser = argparse.ArgumentParser(description="Synchronize Figma designs with Word documentation.")
    parser.add_argument("--list-versions", action="store_true", help="List saved file versions and exit.")
    parser.add_argument("--no-llm", action="store_true", help="Use deterministic stub suggestions without calling OpenAI.")
    parser.add_argument("--write-docx", action="store_true", help="Write annotated document updates back to DOCX.")
    args = parser.parse_args()

    cfg = Config.load()
    # print(Config.ROOT / "cache")
    client = FigmaClient(token=cfg.figma_token, cache_dir="src/figma_doc_sync/cache")
    # print(Config.ROOT / "cache")


    if args.list_versions:
        versions = client.list_versions(cfg.figma_file_key)
        print(f"Versions for file: {cfg.figma_file_key}")
        for v in versions[:10]:
            print(f"- [{v.id}] {v.label} (by {v.user} on {v.created_at})")
        return

    print("Fetching v1 and v2 Figma document trees...")
    v1_tree = client.get_file_tree(cfg.figma_file_key, cfg.figma_version_v1)
    v2_tree = client.get_file_tree(cfg.figma_file_key, cfg.figma_version_v2)

    print("Calculating design differences...")
    changes = diff(v1_tree, v2_tree)
    grouped = rollup_by_screen(changes, semantic_only=True)
    all_screens = flatten(v2_tree)

    print("Parsing Word documentation...")
    links, _ = parse_docx(cfg.docx_path)

    print("Generating synchronization suggestions...")
    api_key = None if args.no_llm else cfg.openai_api_key
    engine = SuggestionEngine(api_key=api_key)
    suggestions = engine.suggest(grouped, links, all_screens)

    report_md = render_markdown(
        suggestions,
        v1_label=cfg.figma_version_v1 or "v1",
        v2_label=cfg.figma_version_v2 or "v2",
    )
    cfg.report_path.write_text(report_md, encoding="utf-8")
    print(f"Markdown report generated: {cfg.report_path}")

    if args.write_docx:
        stats = write_back(cfg.docx_path, cfg.docx_out_path, suggestions)
        print(f"Annotated Word document saved to: {cfg.docx_out_path}")
        print(f"Write-back stats: {stats}")


if __name__ == "__main__":
    main()
