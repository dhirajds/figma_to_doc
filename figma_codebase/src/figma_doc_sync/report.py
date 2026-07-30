from __future__ import annotations

from datetime import datetime
from .suggest import Suggestion


def render_markdown(
    suggestions: list[Suggestion], v1_label: str, v2_label: str
) -> str:
    lines = [
        "# Figma -> Document Sync Report",
        f"*Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*",
        "",
        f"- **Base Version (v1):** `{v1_label}`",
        f"- **Target Version (v2):** `{v2_label}`",
        "",
        "## Summary",
        "",
    ]

    matched = [s for s in suggestions if s.status == "matched"]
    unlinked = [s for s in suggestions if s.status == "unlinked-design"]
    stale = [s for s in suggestions if s.status == "stale-doc"]

    lines.append(f"- **Document Sections Updated:** {len(matched)}")
    lines.append(f"- **Unlinked Screens with Changes:** {len(unlinked)}")
    lines.append(f"- **Stale Document Links:** {len(stale)}")
    lines.append("")

    if matched:
        lines.append("## Suggested Document Edits")
        for s in matched:
            lines.append(f"### {s.section_title or 'Untitled Section'} (`{s.screen_name}`)")
            lines.append(f"**Rationale:** {s.rationale}")
            lines.append("```text")
            lines.append(s.suggested_text)
            lines.append("```")
            lines.append("")

    if unlinked:
        lines.append("## Changed Screens Not Linked in Document")
        for s in unlinked:
            lines.append(f"### Screen: `{s.screen_name}` (`{s.screen_id}`)")
            lines.append(f"**Rationale:** {s.rationale}")
            lines.append("```text")
            lines.append(s.suggested_text)
            lines.append("```")
            lines.append("")

    if stale:
        lines.append("## Stale Document Sections (Figma Screen Removed)")
        for s in stale:
            lines.append(f"- **Section:** `{s.section_title}` (Linked ID: `{s.screen_id}`)")

    return "\n".join(lines)