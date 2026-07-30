from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import docx

NODE_ID_RE = re.compile(r"node-id=([0-9a-z%:-]+)", re.IGNORECASE)
NAMESPACES = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

@dataclass
class Link:
    node_id: str
    url: str
    paragraph_index: int
    text: str
    section_heading: str | None
    section_level: int

@dataclass
class Section:
    heading: str
    level: int
    start_index: int

def normalize_node_id(raw: str) -> str | None:
    if not raw:
        return None
    val = raw.replace("%3A", ":").replace("%3a", ":").strip()
    # Replace hyphen with colon only if it matches standard Figma id pattern (e.g., 1-23 -> 1:23)
    if re.match(r"^\d+-\d+$", val):
        val = val.replace("-", ":")
    return val

def extract_figma_node_id(url: str) -> str | None:
    match = NODE_ID_RE.search(url)
    if not match:
        return None
    return normalize_node_id(match.group(1))

def parse_docx(doc_path: Path) -> tuple[list[Link], list[Section]]:
    if not doc_path.exists():
        return [], []

    doc = docx.Document(doc_path)
    links: list[Link] = []
    sections: list[Section] = []
    current_heading: str | None = None
    current_level = 0

    for idx, para in enumerate(doc.paragraphs):
        # Identify heading levels
        if para.style and para.style.name.startswith("Heading"):
            try:
                current_level = int(para.style.name.split(" ")[-1])
                current_heading = para.text.strip()
                sections.append(Section(heading=current_heading, level=current_level, start_index=idx))
            except ValueError:
                pass

        # Robust XML hyperlink parsing
        para_element: Any = para._element
        hyperlink_elements = para_element.findall(".//w:hyperlink", NAMESPACES)
        
        for h_elem in hyperlink_elements:
            r_id = h_elem.get(f"{{{NAMESPACES['r']}}}id")
            if not r_id:
                continue
            try:
                rel = para.part.rels[r_id]
                target_url = rel.target_ref
                node_id = extract_figma_node_id(target_url)
                if node_id:
                    links.append(
                        Link(
                            node_id=node_id,
                            url=target_url,
                            paragraph_index=idx,
                            text=para.text.strip(),
                            section_heading=current_heading,
                            section_level=current_level,
                        )
                    )
            except KeyError:
                continue

    return links, sections