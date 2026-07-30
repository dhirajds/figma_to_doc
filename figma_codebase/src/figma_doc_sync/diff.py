from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

SCREEN_TYPES = {"FRAME", "COMPONENT", "COMPONENT_SET"}
COSMETIC_FIELDS = {"fill", "stroke", "fontSize", "fontFamily"}
MOVE_THRESHOLD_PX = 2.0

@dataclass
class NodeChange:
    screen_id: str
    screen_name: str
    node_id: str
    node_name: str
    change_type: str  # "added", "removed", "modified"
    details: list[str] = field(default_factory=list)
    semantic: bool = False

def flatten(tree: dict[str, Any]) -> dict[str, dict[str, Any]]:
    nodes: dict[str, dict[str, Any]] = {}
    
    def _traverse(node: dict[str, Any], current_screen_id: str | None, current_screen_name: str | None) -> None:
        node_id = str(node.get("id", ""))
        node_type = str(node.get("type", ""))
        node_name = str(node.get("name", ""))

        if node_type in SCREEN_TYPES:
            current_screen_id = node_id
            current_screen_name = node_name

        nodes[node_id] = {
            "node": node,
            "screen_id": current_screen_id or node_id,
            "screen_name": current_screen_name or node_name,
        }

        for child in node.get("children", []):
            _traverse(child, current_screen_id, current_screen_name)

    doc = tree.get("document", tree)
    _traverse(doc, None, None)
    return nodes

def _moved(a: dict[str, Any], b: dict[str, Any]) -> bool:
    box_a = a.get("absoluteBoundingBox")
    box_b = b.get("absoluteBoundingBox")
    if not box_a or not box_b:
        return False
    dx = abs(float(box_a.get("x", 0)) - float(box_b.get("x", 0)))
    dy = abs(float(box_a.get("y", 0)) - float(box_b.get("y", 0)))
    return dx > MOVE_THRESHOLD_PX or dy > MOVE_THRESHOLD_PX

def compare_node(
    a_entry: dict[str, Any], b_entry: dict[str, Any]
) -> NodeChange | None:
    a = a_entry["node"]
    b = b_entry["node"]
    details: list[str] = []
    semantic = False

    # Check text content changes
    char_a = a.get("characters")
    char_b = b.get("characters")
    if char_a != char_b and char_a is not None and char_b is not None:
        details.append(f'Text changed: "{char_a}" -> "{char_b}"')
        semantic = True

    # Check visibility changes
    vis_a = a.get("visible", True)
    vis_b = b.get("visible", True)
    if vis_a != vis_b:
        details.append(f"Visibility changed: {vis_a} -> {vis_b}")
        semantic = True

    # Check layout movements
    if _moved(a, b):
        details.append("Node moved or resized")

    if not details:
        return None

    return NodeChange(
        screen_id=b_entry["screen_id"],
        screen_name=b_entry["screen_name"],
        node_id=str(b.get("id")),
        node_name=str(b.get("name")),
        change_type="modified",
        details=details,
        semantic=semantic,
    )

def diff(v1_tree: dict[str, Any], v2_tree: dict[str, Any]) -> list[NodeChange]:
    flat_v1 = flatten(v1_tree)
    flat_v2 = flatten(v2_tree)
    changes: list[NodeChange] = []

    for nid, b_entry in flat_v2.items():
        if nid not in flat_v1:
            changes.append(
                NodeChange(
                    screen_id=b_entry["screen_id"],
                    screen_name=b_entry["screen_name"],
                    node_id=nid,
                    node_name=str(b_entry["node"].get("name")),
                    change_type="added",
                    details=["New element added"],
                    semantic=True,
                )
            )
        else:
            change = compare_node(flat_v1[nid], b_entry)
            if change:
                changes.append(change)

    for nid, a_entry in flat_v1.items():
        if nid not in flat_v2:
            changes.append(
                NodeChange(
                    screen_id=a_entry["screen_id"],
                    screen_name=a_entry["screen_name"],
                    node_id=nid,
                    node_name=str(a_entry["node"].get("name")),
                    change_type="removed",
                    details=["Element removed"],
                    semantic=True,
                )
            )

    return changes

def rollup_by_screen(
    changes: list[NodeChange], semantic_only: bool = True
) -> dict[str, list[NodeChange]]:
    grouped: dict[str, list[NodeChange]] = {}
    for c in changes:
        if semantic_only and not c.semantic:
            continue
        grouped.setdefault(c.screen_id, []).append(c)
    return grouped