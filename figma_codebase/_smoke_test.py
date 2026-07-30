"""End-to-end smoke test using synthetic Figma node data."""
from __future__ import annotations

import tempfile
from pathlib import Path
from figma_doc_sync.diff import diff, rollup_by_screen, flatten
from figma_doc_sync.suggest import SuggestionEngine
from figma_doc_sync.report import render_markdown


def test_smoke_pipeline() -> None:
    v1_tree = {
        "document": {
            "id": "0:0",
            "type": "DOCUMENT",
            "children": [
                {
                    "id": "1:1",
                    "type": "FRAME",
                    "name": "Checkout Screen",
                    "children": [
                        {"id": "1:2", "type": "TEXT", "name": "Title", "characters": "Pay Now"}
                    ],
                }
            ],
        }
    }

    v2_tree = {
        "document": {
            "id": "0:0",
            "type": "DOCUMENT",
            "children": [
                {
                    "id": "1:1",
                    "type": "FRAME",
                    "name": "Checkout Screen",
                    "children": [
                        {"id": "1:2", "type": "TEXT", "name": "Title", "characters": "Complete Purchase"}
                    ],
                }
            ],
        }
    }

    changes = diff(v1_tree, v2_tree)
    assert len(changes) == 1
    assert "Complete Purchase" in changes[0].details[0]

    grouped = rollup_by_screen(changes)
    all_screens = flatten(v2_tree)
    engine = SuggestionEngine(api_key=None)
    suggestions = engine.suggest(grouped, [], all_screens)

    report = render_markdown(suggestions, "v1_test", "v2_test")
    assert "Checkout Screen" in report
    print("ALL SMOKE TESTS PASSED!")


if __name__ == "__main__":
    test_smoke_pipeline()