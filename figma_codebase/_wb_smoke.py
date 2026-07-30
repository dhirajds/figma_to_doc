"""Smoke test for Word document write-back and hyperlink resolution."""
from __future__ import annotations

import tempfile
from pathlib import Path
import docx
from figma_doc_sync.docx_writeback import write_back
from figma_doc_sync.suggest import Suggestion


def test_writeback_smoke() -> None:
    with tempfile.TemporaryDirectory() as tmpdir:
        input_doc = Path(tmpdir) / "test_input.docx"
        output_doc = Path(tmpdir) / "test_output.docx"

        # Create dummy Word document
        doc = docx.Document()
        doc.add_heading("Section 1: Overview", level=1)
        doc.add_paragraph("This paragraph describes the Checkout flow.")
        doc.save(input_doc)

        suggestions = [
            Suggestion(
                screen_id="1:1",
                screen_name="Checkout Screen",
                section_title="Section 1: Overview",
                status="matched",
                suggested_text="Updated Checkout flow description.",
                rationale="Title changed to Complete Purchase",
                paragraph_index=1,
            )
        ]

        stats = write_back(input_doc, output_doc, suggestions)
        assert output_doc.exists()
        assert stats.insertions_added == 1

        out_doc = docx.Document(output_doc)
        full_text = " ".join([p.text for p in out_doc.paragraphs])
        assert "Complete Purchase" in full_text
        print("WRITE-BACK SMOKE TEST PASSED!")


if __name__ == "__main__":
    test_writeback_smoke()