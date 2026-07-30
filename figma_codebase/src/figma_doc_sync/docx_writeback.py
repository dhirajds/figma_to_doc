from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import docx
from .suggest import Suggestion


@dataclass
class WritebackStats:
    comments_added: int = 0
    insertions_added: int = 0
    skipped_no_paragraph: int = 0


def write_back(
    doc_path: Path,
    out_path: Path,
    suggestions: list[Suggestion],
    author: str = "Figma-Doc-Sync",
) -> WritebackStats:
    stats = WritebackStats()
    if not doc_path.exists():
        return stats

    doc = docx.Document(doc_path)
    matched = [s for s in suggestions if s.status == "matched" and s.paragraph_index is not None]
    
    # Sort in reverse order so paragraph insertions don't alter earlier target indices
    matched.sort(key=lambda x: x.paragraph_index or 0, reverse=True)

    for s in matched:
        if s.paragraph_index is None or s.paragraph_index >= len(doc.paragraphs):
            stats.skipped_no_paragraph += 1
            continue
        
        target_para = doc.paragraphs[s.paragraph_index]
        callout = target_para.insert_paragraph_before()
        run = callout.add_run(f"[{author} UPDATE]: {s.rationale}\nSuggested Text: {s.suggested_text}")
        run.bold = True
        stats.insertions_added += 1

    # Append unlinked design changes to an Appendix
    unlinked = [s for s in suggestions if s.status == "unlinked-design"]
    if unlinked:
        doc.add_heading("Appendix: Unlinked Figma Screen Changes", level=1)
        for s in unlinked:
            doc.add_heading(f"Screen: {s.screen_name} ({s.screen_id})", level=2)
            doc.add_paragraph(s.suggested_text)
            stats.comments_added += 1

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(out_path)
    return stats