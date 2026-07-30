from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from .diff import NodeChange
from .doc_map import Link

SYSTEM_PROMPT = """You are a technical document maintainer for a product design team.
Given a list of changes in a Figma design screen and the corresponding Word document section text,
suggest concise updates to the Word document so it reflects the latest design.
Return valid JSON adhering to this schema:
{
    "suggested_text": "string - updated section text",
    "rationale": "string - explanation of what changed"
}"""

@dataclass
class Suggestion:
    screen_id: str
    screen_name: str
    section_title: str | None
    status: str  # "matched", "unlinked-design", "stale-doc"
    suggested_text: str
    rationale: str
    paragraph_index: int | None = None

class SuggestionEngine:
    def __init__(self, api_key: str | None, model: str = "gpt-4o") -> None:
        self._api_key = api_key
        self._model = model
        self._client: Any = None
        if api_key:
            try:
                from openai import OpenAI
                self._client = OpenAI(api_key=api_key)
            except ImportError:
                pass

    def _call_llm(self, changes: list[NodeChange], current_text: str) -> tuple[str, str]:
        if not self._client:
            # Deterministic fallback stub if offline or missing API key
            details = [f"- [{c.change_type.upper()}] {c.node_name}: {', '.join(c.details)}" for c in changes]
            summary = " ; ".join([c.details[0] for c in changes if c.details])
            updated = f"{current_text}\n\n[DESIGN UPDATE]:\n" + "\n".join(details)
            return updated, f"Updated based on Figma design changes: {summary}"

        try:
            prompt = f"Current documentation text:\n{current_text}\n\nFigma Screen Changes:\n"
            for c in changes:
                prompt += f"- {c.change_type.upper()} '{c.node_name}': {', '.join(c.details)}\n"

            response = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.2,
            )
            payload = json.loads(response.choices[0].message.content)
            return payload.get("suggested_text", current_text), payload.get("rationale", "Design updated.")
        except Exception as e:
            return current_text, f"LLM error: {e}"

    def suggest(
        self,
        grouped_changes: dict[str, list[NodeChange]],
        links: list[Link],
        all_screens: dict[str, dict[str, Any]],
    ) -> list[Suggestion]:
        suggestions: list[Suggestion] = []
        linked_screen_ids = {link.node_id for link in links}

        # 1. Matched screens with active changes
        for link in links:
            changes = grouped_changes.get(link.node_id, [])
            screen_info = all_screens.get(link.node_id, {})
            screen_name = screen_info.get("screen_name", f"Screen {link.node_id}")

            if not changes:
                continue

            suggested_text, rationale = self._call_llm(changes, link.text)
            suggestions.append(
                Suggestion(
                    screen_id=link.node_id,
                    screen_name=screen_name,
                    section_title=link.section_heading,
                    status="matched",
                    suggested_text=suggested_text,
                    rationale=rationale,
                    paragraph_index=link.paragraph_index,
                )
            )

        # 2. Unlinked Figma screens that have changes
        for screen_id, changes in grouped_changes.items():
            if screen_id in linked_screen_ids:
                continue
            screen_name = changes[0].screen_name if changes else screen_id
            details_list = "\n".join([f"- {c.node_name}: {', '.join(c.details)}" for c in changes])
            suggestions.append(
                Suggestion(
                    screen_id=screen_id,
                    screen_name=screen_name,
                    section_title=None,
                    status="unlinked-design",
                    suggested_text=f"New Screen: {screen_name}\nChanges:\n{details_list}",
                    rationale="Screen changed in Figma but is not linked in the Word document.",
                    paragraph_index=None,
                )
            )

        # 3. Document links pointing to missing/removed screens
        for link in links:
            if link.node_id not in all_screens:
                suggestions.append(
                    Suggestion(
                        screen_id=link.node_id,
                        screen_name="Unknown / Removed Screen",
                        section_title=link.section_heading,
                        status="stale-doc",
                        suggested_text=link.text,
                        rationale="This Word section links to a Figma node ID that no longer exists in v2.",
                        paragraph_index=link.paragraph_index,
                    )
                )

        return suggestions