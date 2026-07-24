from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence, Tuple
from xml.sax.saxutils import escape

from . import (
    ID_GRAMMAR,
    MAX_FILE_BYTES,
    VCS_DIRS,
    _load_yaml_all,
    find_attribute_warnings,
    find_dangling_links,
    find_undefined_ids,
    find_name_warnings,
    iter_links,
    normalize_id,
    normalize_name,
    scan_repository,
    validate_artifacts,
)

try:
    import yaml as _yaml
except ImportError:  # pragma: no cover
    _yaml = None


# Where the commands that produce a committable artifact write when told nothing
# else. Relative to the working directory, not to the scanned path: you run
# `amark c4 ../some-repo` from your own checkout and expect the document here.
DEFAULT_OUTPUT_DIR = Path("docs/architecture-markup")

# One name per output format, so a second run overwrites the first rather than
# littering, and so the file is recognisable in a diff.
COMMANDS = (
    "init", "scan", "validate", "graph", "c4", "impact", "tech",
    "merge", "export", "import",
)

SINGLE_ROOT_COMMANDS = ("init", "scan", "validate", "graph", "c4", "export")

DEFAULT_OUTPUT_NAMES = {
    "c4": "architecture-c4.md",
    "json": "index.json",
    "graph": "graph.txt",
    "archimate": "model.archimate",
    "backstage": "catalog-info.yaml",
}


def resolve_output(args, output_format: str) -> Path | None:
    """The path a document command writes to, or None for stdout.

    `-o PATH` is exact, `-o -` is stdout (so pipelines stay possible), and
    nothing at all means the default directory. Commands that print a *report*
    rather than produce an artifact - scan, graph, validate, impact, tech - are
    not routed through here and always go to stdout.
    """
    if args.output == "-":
        return None
    if args.output:
        return Path(args.output)
    return Path(args.out_dir) / DEFAULT_OUTPUT_NAMES[output_format]


def _json_safe(value: Any) -> Any:
    """`value` with everything JSON (RFC 8259) cannot hold turned into a string.

    YAML attributes may carry dates, non-string mapping keys and `.nan`/`.inf`.
    """
    if isinstance(value, dict):
        return {key if isinstance(key, str) else str(key): _json_safe(item)
                for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, float) and (value != value or value in (float("inf"), float("-inf"))):
        return str(value)
    if value is None or isinstance(value, (str, int, float)):
        return value
    return str(value)


def to_json(value: Any) -> str:
    return json.dumps(_json_safe(value), indent=2, allow_nan=False)


def load_index(path: Path) -> List[Dict[str, Any]]:
    """Read one `scan --format json` / `merge` index file. Raises ValueError on junk."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        raise ValueError(f"cannot read index {path}: {exc}") from exc
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise ValueError(f"index {path} is not a JSON list of artifacts")
    for number, item in enumerate(data, 1):
        if item.get("attributes") is not None and not isinstance(item["attributes"], dict):
            raise ValueError(f"index {path}, artifact {number}: attributes must be an object")
        if "source" in item and not isinstance(item["source"], str):
            raise ValueError(f"index {path}, artifact {number}: source must be a string")
    return data


def collect_artifacts(sources: Sequence[str], scan) -> List[Dict[str, Any]]:
    """Artifacts from a mix of directories to scan and index files to read.

    In a multi-repo estate the true answer lives in the merged index, not in any
    one repository: an artifact's dependents are frequently in a repo it has
    never heard of. Commands that interrogate the graph therefore have to be
    able to consume what `merge` produced, not only re-scan a directory - and
    re-scanning a parent folder is not a substitute, because the repositories
    are rarely all checked out side by side.
    """
    artifacts: List[Dict[str, Any]] = []
    candidates: List[Dict[str, Any]] = []
    for source in sources:
        path = Path(source)
        items = load_index(path) if path.is_file() else scan(path)
        artifacts.extend(items)
        candidates.extend({**a, "source": f"{path}::{a.get('source', number)}"}
                          for number, a in enumerate(items, 1))
    # The sources need not be a complete corpus, so an id defined elsewhere
    # warns, as in `validate` (spec 8.4); only `merge` requires definitions.
    errors = validate_artifacts(candidates, require_definitions=False)
    if errors:
        raise ValueError("invalid architecture input:\n" + "\n".join(errors))
    for warning in find_undefined_ids(candidates):
        print(f"WARNING: {warning}", file=sys.stderr)
    return artifacts


def write_document(path: Path, text: str, label: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Stage beside the destination so replace is atomic, even across filesystems.
    # A failed write must leave the previous good architecture document intact.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=path.parent, delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(text if text.endswith("\n") else text + "\n")
        if path.is_file():
            temporary.chmod(path.stat().st_mode & 0o777)
        else:
            # The temporary file is 0600; a new document gets the usual umask mode.
            umask = os.umask(0)
            os.umask(umask)
            temporary.chmod(0o666 & ~umask)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    print(f"Wrote {label} to {path}")


def init_repository(root: Path | str) -> None:
    root_path = Path(root)
    root_path.mkdir(parents=True, exist_ok=True)
    (root_path / "docs").mkdir(exist_ok=True)
    samples = {
        root_path / "README.md":
            "# Sample Repository\n\nThis repository has been initialized for Architecture Markup.\n",
        root_path / "docs" / "overview.md":
            "---\namark-id: SYS-PLATFORM\namark-kind: system\n"
            "amark-text: Describe the purpose of this system.\namark-links: []\n---\n\n"
            "# Platform Overview\n\nAdd contains: links as you define the system's components.\n",
    }
    # Never replace a file that is already there: the default path is `.`, and
    # that is usually a repository with a README of its own.
    for path, text in samples.items():
        if not path.exists():
            path.write_text(text, encoding="utf-8")


INVERSE_RELATIONSHIPS = frozenset({"called_by", "implemented_by"})


def build_impact(artifacts: Iterable[Dict[str, Any]], target_id: str) -> Dict[str, Any]:
    """Impact analysis for one id: what it depends on, and what depends on it.

    Returns a dict with the target's definition status, its direct outgoing links
    (`depends_on`), and every artifact that reaches it through one or more links
    (`impacted`, breadth-first, `depth` = shortest number of hops). The impacted
    set answers the working architect's question: "what breaks if this changes?"
    """
    merged = merge_artifacts_by_id(artifacts)
    canonical = normalize_id(target_id)

    # `A called_by B` says B depends on A, so the edge runs the other way.
    reverse: Dict[str, List[Tuple[str, str]]] = {}
    forward: Dict[str, List[Tuple[str, str]]] = {}
    for artifact_id, artifact in merged.items():
        for relation, target in iter_links(artifact["links"]):
            if relation in INVERSE_RELATIONSHIPS:
                reverse.setdefault(artifact_id, []).append((relation, target))
                forward.setdefault(target, []).append((relation, artifact_id))
            else:
                reverse.setdefault(target, []).append((relation, artifact_id))
                forward.setdefault(artifact_id, []).append((relation, target))

    target = merged.get(canonical)
    outgoing = sorted(set(forward.get(canonical, [])))

    impacted: List[Dict[str, Any]] = []
    seen = {canonical}
    frontier = [canonical]
    depth = 0
    while frontier:
        depth += 1
        next_frontier: List[str] = []
        # Sort for deterministic output: by relation then dependent id.
        for node in frontier:
            for relation, dependent in sorted(reverse.get(node, [])):
                if dependent in seen:
                    continue
                seen.add(dependent)
                impacted.append({
                    "id": dependent,
                    "kind": merged.get(dependent, {}).get("kind", ""),
                    "defined": dependent in merged,
                    "via": relation,
                    "through": node,
                    "depth": depth,
                })
                next_frontier.append(dependent)
        frontier = sorted(next_frontier)

    return {
        "id": canonical,
        "defined": target is not None,
        "kind": (target or {}).get("kind", ""),
        "source": (target or {}).get("source", ""),
        "depends_on": [
            {"relation": relation, "target": t, "defined": t in merged}
            for relation, t in outgoing
        ],
        "impacted": impacted,
    }


def format_impact(report: Dict[str, Any]) -> str:
    """Human-readable rendering of a build_impact() report."""
    lines: List[str] = []
    header = report["id"]
    if report["defined"]:
        kind = report["kind"] or "?"
        header += f" ({kind})"
        if report["source"]:
            header += f" - defined in {report['source']}"
    else:
        header += " - not defined in what was scanned"
    lines.append(header)

    lines.append("")
    lines.append("Depends on (direct):")
    if report["depends_on"]:
        for link in report["depends_on"]:
            suffix = "" if link["defined"] else "  (undefined)"
            lines.append(f"  {link['relation']} {link['target']}{suffix}")
    else:
        lines.append("  (nothing)")

    lines.append("")
    lines.append(f"Impacted if {report['id']} changes (transitive dependents):")
    if report["impacted"]:
        for entry in report["impacted"]:
            kind = f" ({entry['kind']})" if entry.get("kind") else ""
            via = f"{entry['via']} -> {entry['through']}"
            undefined = " (undefined)" if not entry.get("defined", True) else ""
            lines.append(f"  depth {entry['depth']}: {entry['id']}{kind}{undefined} via {via}")
        lines.append("")
        lines.append(f"Total: {len(report['impacted'])} artifact(s) impacted.")
    else:
        lines.append("  (none - nothing links to it)")
    return "\n".join(lines)


def build_tech_inventory(artifacts: Iterable[Dict[str, Any]]) -> Dict[str, List[str]]:
    """Aggregate `amark-technology` across a corpus: token -> sorted artifact ids.

    The technology value is a comma-separated list of tokens (spec section
    3.10); tokens are trimmed and lower-cased so `Postgres-16` and
    `postgres-16` aggregate as one. Artifacts without the attribute are
    skipped. This powers the `amark tech` inventory (end-of-life and
    consolidation questions) without technology ever appearing in diagrams.
    """
    merged = merge_artifacts_by_id(artifacts)
    inventory: Dict[str, List[str]] = {}
    for artifact_id in sorted(merged):
        value = (merged[artifact_id].get("attributes") or {}).get("technology")
        if not isinstance(value, str):
            continue
        for raw_token in value.split(","):
            token = normalize_name(raw_token)
            if token and artifact_id not in inventory.setdefault(token, []):
                inventory[token].append(artifact_id)
    return inventory


def _graph_token(value: Any) -> str:
    """Quote a token that is not printable ASCII without spaces (spec section 10).

    Ids and names come from untrusted files; a newline in a link target would
    otherwise print as an extra, invented edge line.
    """
    text = str(value)
    if text and all("!" <= char <= "~" for char in text):
        return text
    return json.dumps(text)


def build_graph(artifacts: list[dict]) -> list[str]:
    result = set()
    for artifact in merge_artifacts_by_id(artifacts).values():
        source = _graph_token(artifact.get("id", ""))
        for relationship, target in iter_links(artifact.get("links", [])):
            result.add(f"{source} --{_graph_token(relationship)}--> {_graph_token(target)}")
    return sorted(result)


def _dedup_link(links: List[Any], seen: set, link: Any) -> None:
    """Append `link` unless its canonical (relation, target) pair is already present.

    Spec section 3.4: duplicate links (same relationship and same canonical target)
    are a single link, regardless of whether they were written as a string or a
    mapping, or in a different case. `seen` accumulates the canonical pairs.
    """
    pairs = list(iter_links([link]))
    if pairs and all(pair in seen for pair in pairs):
        return
    links.append(link)
    seen.update(pairs)


def _merge_attr(attributes: Dict[str, Any], key: str, value: Any) -> None:
    """Merge one custom attribute, preferring the first non-empty value.

    Mirrors the first-non-empty rule used for ``kind``: a real value from an
    artifact's Markdown definition wins over an empty placeholder that an
    identity marker may carry for the same key.
    """
    if attributes.get(key) in (None, "") and value not in (None, ""):
        attributes[key] = value
    else:
        attributes.setdefault(key, value)


def merge_artifacts_by_id(artifacts: Iterable[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Collapse artifacts that share an id into one.

    Scanning a real repo yields both the ``amark:id=`` source marker (kind empty)
    and the Markdown architecture file (kind + links) for the same id. Merge them
    so the graph and C4 output show a single node: keep the first non-empty kind
    and the union of links.
    """
    merged: Dict[str, Dict[str, Any]] = {}
    seen_by_id: Dict[str, set] = {}
    for artifact in sorted(artifacts, key=lambda a: (
        normalize_id(a.get("id", "")), not bool(a.get("kind")), str(a.get("source", ""))
    )):
        artifact_id = normalize_id(artifact.get("id", ""))
        if not artifact_id:
            continue
        kind = artifact.get("kind") or ""
        if not isinstance(kind, str):
            # `amark-kind: 2024` is a validation warning, not a reason for every
            # renderer downstream to die on `.lower()`.
            artifact = {**artifact, "kind": str(kind)}
        if artifact_id not in merged:
            merged[artifact_id] = {
                "id": artifact_id,
                "kind": normalize_name(artifact.get("kind", "")),
                "links": [],
                "source": artifact.get("source", ""),
                "attributes": {},
            }
            seen_by_id[artifact_id] = set()
        entry = merged[artifact_id]
        if not entry["kind"] and artifact.get("kind"):
            entry["kind"] = normalize_name(artifact["kind"])
            entry["source"] = artifact.get("source", "")
        for key, value in (artifact.get("attributes") or {}).items():
            _merge_attr(entry["attributes"], key, value)
        for relation, target in iter_links(artifact.get("links")):
            _dedup_link(entry["links"], seen_by_id[artifact_id], f"{relation}:{target}")
    for entry in merged.values():
        entry["links"].sort()
    return merged


def merge_indexes(
    indexes: Iterable[Tuple[str, Iterable[Dict[str, Any]]]],
) -> Tuple[List[Dict[str, Any]], List[Tuple[str, List[str]]]]:
    """Combine several per-repo `scan --format json` indexes into one global list.

    ``indexes`` is a sequence of ``(label, artifacts)`` pairs, one per repo. Each
    index is first collapsed by id locally (so a repo's own source-marker + Markdown
    pair is not mistaken for a collision), then merged across indexes.

    Returns ``(merged, collisions)`` where ``collisions`` lists every id that is
    defined in more than one index - a breach of the global-uniqueness rule.
    """
    origins: Dict[str, List[str]] = {}
    per_id: Dict[str, Dict[str, Any]] = {}
    seen_by_id: Dict[str, set] = {}
    for label, artifacts in sorted(indexes, key=lambda item: item[0]):
        for artifact_id, artifact in merge_artifacts_by_id(artifacts).items():
            if artifact.get("kind"):
                origins.setdefault(artifact_id, []).append(label)
            if artifact_id not in per_id:
                per_id[artifact_id] = artifact
                seen_by_id[artifact_id] = {
                    pair for link in artifact["links"] for pair in iter_links([link])
                }
                continue
            existing = per_id[artifact_id]
            if not existing["kind"] and artifact.get("kind"):
                existing["kind"] = artifact["kind"]
                existing["source"] = artifact.get("source", "")
            attrs = existing.setdefault("attributes", {})
            for key, value in (artifact.get("attributes") or {}).items():
                _merge_attr(attrs, key, value)
            for link in artifact.get("links") or []:
                _dedup_link(existing["links"], seen_by_id[artifact_id], link)
    collisions = [(aid, labels) for aid, labels in origins.items() if len(labels) > 1]
    for entry in per_id.values():
        entry["links"].sort()
    return [per_id[aid] for aid in sorted(per_id)], sorted(collisions)


# Single kind -> C4 rendering table. Each entry declares the element used in a
# C4Context diagram (`context`, None = not shown at context level), the element used
# inside a C4Container diagram (`container`, None = a boundary/not a node), and the
# technology string for Container-family elements. A kind absent from this table and
# from C4_SKIP renders as a generic Container - so custom and future kinds work with
# no code change. Mirrors the spec's kind registry (Appendix A).
C4_KINDS: Dict[str, Dict[str, Any]] = {
    "system":    {"context": "System",     "container": None,             "tech": None},
    "person":    {"context": "Person",     "container": "Person",         "tech": None},
    "external":  {"context": "System_Ext", "container": "System_Ext",     "tech": None},
    "resource":  {"context": "System_Ext", "container": "System_Ext",     "tech": None},
    "component": {"context": None,          "container": "Container",      "tech": "component"},
    "backend":   {"context": None,          "container": "Container",      "tech": "backend"},
    "frontend":  {"context": None,          "container": "Container",      "tech": "frontend"},
    "api":       {"context": None,          "container": "Container",      "tech": "api"},
    "library":   {"context": None,          "container": "Container",      "tech": "library"},
    "pipeline":  {"context": None,          "container": "Container",      "tech": "pipeline"},
    "database":  {"context": None,          "container": "ContainerDb",    "tech": "database"},
    "storage":   {"context": None,          "container": "ContainerDb",    "tech": "storage"},
    "queue":     {"context": None,          "container": "ContainerQueue", "tech": "queue"},
}
# Documentation / logical kinds that carry no runtime C4 element.
C4_SKIP = {"document", "decision", "test", "requirement", "capability", "event"}
# Context-level kinds are those with a context element.
C4_CONTEXT_KINDS = {kind for kind, spec in C4_KINDS.items() if spec["context"]}


def _alias(artifact_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_]", "_", artifact_id)


def _safe_label(text: str) -> str:
    """Escape a value for a quoted Mermaid label (spec section 10, injection).

    Ids that pass the grammar are already safe; this hardens against unvalidated
    link targets that become placeholder node labels.
    """
    return (
        str(text)
        .replace("\\", "")
        .replace('"', "'")
        .replace("\n", " ")
        .replace("\r", " ")
        .replace("`", "'")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _lifecycle(node: Dict[str, Any]) -> str:
    """The artifact's canonical lifecycle value, or '' if absent."""
    value = (node.get("attributes") or {}).get("lifecycle")
    return normalize_name(value) if isinstance(value, str) else ""


def _c4_desc(node: Dict[str, Any]) -> str:
    """The artifact's amark-text free-text field, if any, as a C4 description.

    Deprecated/retired artifacts are marked visibly (spec section 3.9)."""
    text = (node.get("attributes") or {}).get("text")
    desc = _safe_label(text) if text else ""
    lifecycle = _lifecycle(node)
    if lifecycle in {"deprecated", "retired"}:
        marker = f"[{lifecycle.upper()}]"
        desc = f"{marker} {desc}" if desc else marker
    return desc


def _table_cell(text: Any) -> str:
    """Escape a value for a Markdown table cell in a generated document."""
    return (
        str(text)
        .replace("\\", "\\\\")
        .replace("&", "&amp;")
        .replace("`", "&#96;")
        .replace("[", "&#91;")
        .replace("]", "&#93;")
        .replace("|", "\\|")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", " ")
        .replace("\r", " ")
    )


def _c4_node(artifact: Dict[str, Any]) -> str | None:
    """Render a context-level node (System/Person/System_Ext); None if not shown."""
    kind = (artifact.get("kind") or "").lower()
    spec = C4_KINDS.get(kind)
    element = spec["context"] if spec else None
    if element is None:
        return None
    alias = _alias(artifact["id"])
    label = _safe_label(artifact["id"])
    desc = _c4_desc(artifact)
    parts = f'"{label}"' + (f', "{desc}"' if desc else "")
    return f"    {element}({alias}, {parts})"


def _container_element(kind: str) -> Tuple[str | None, str | None]:
    """Return (C4 container element, technology) for a kind, or (None, None) if it
    is not a container node. Unknown/future kinds render as a generic Container."""
    kind = (kind or "").lower()
    if kind in C4_SKIP:
        return None, None
    spec = C4_KINDS.get(kind)
    if spec is None:
        return "Container", kind or "component"
    return spec["container"], spec["tech"]


def _container_node_line(node: Dict[str, Any], external: bool) -> str | None:
    """Render a single container-diagram node. `external` picks the `_Ext` variant."""
    element, tech = _container_element(node.get("kind", ""))
    if element is None:
        return None
    alias = _alias(node["id"])
    label = _safe_label(node["id"])
    desc = _c4_desc(node)
    desc_suffix = f', "{desc}"' if desc else ""
    if element == "System_Ext":
        return f'System_Ext({alias}, "{label}"{desc_suffix})'
    if external:
        element = f"{element}_Ext"
    if tech:
        return f'{element}({alias}, "{label}", "{_safe_label(tech)}"{desc_suffix})'
    return f'{element}({alias}, "{label}"{desc_suffix})'


def _system_container_diagram(
    boundary_id: str,
    boundary_label: str,
    member_ids: List[str],
    all_nodes: Dict[str, Dict[str, Any]],
    edges: List[Tuple[str, str, str]],
) -> str | None:
    """Render one C4Container diagram: member containers in a boundary, plus the
    out-of-system targets their links reach. Returns None if there is nothing to show."""
    members = list(dict.fromkeys(member_ids))
    member_set = set(members)
    skip = {"external", "resource", "system"}

    inside = []
    for mid in members:
        node = all_nodes.get(mid)
        if node is None or (node.get("kind") or "").lower() in skip:
            continue
        line = _container_node_line(node, external=False)
        if line:
            inside.append("        " + line)

    rels: List[str] = []
    outside_ids: List[str] = []
    outside_seen: set = set()
    for source, relation, target in edges:
        if source not in member_set and target not in member_set:
            continue
        source_node = all_nodes.get(source)
        if source_node is None or (source_node.get("kind") or "").lower() == "system":
            continue
        target_node = all_nodes.get(target)
        if target_node is None or (target_node.get("kind") or "").lower() == "system":
            continue
        # A kind that is not drawn (a requirement, a document) has no node for
        # the relation to attach to.
        if (_container_element(source_node.get("kind", ""))[0] is None
                or _container_element(target_node.get("kind", ""))[0] is None):
            continue
        rels.append(
            f'    Rel({_alias(source)}, {_alias(target)}, "{_safe_label(relation.replace("_", " "))}")'
        )
        if target not in member_set and target not in outside_seen:
            outside_seen.add(target)
            outside_ids.append(target)
        if source not in member_set and source not in outside_seen:
            outside_seen.add(source)
            outside_ids.append(source)

    # External/resource members belong outside the boundary, not inside it.
    for mid in members:
        node = all_nodes.get(mid)
        if node and (node.get("kind") or "").lower() in {"external", "resource"} and mid not in outside_seen:
            outside_seen.add(mid)
            outside_ids.append(mid)

    outside = []
    for oid in sorted(outside_ids):
        node = all_nodes.get(oid)
        if node is None:
            continue
        line = _container_node_line(node, external=(oid not in member_set))
        if line:
            outside.append("    " + line)

    if not inside and not outside:
        return None

    body = [f'    System_Boundary({_alias(boundary_id)}, "{boundary_label}") {{']
    body.extend(inside)
    body.append("    }")
    body.extend(outside)
    body.extend(rels)
    return "\n".join(body)


def build_c4(artifacts: Iterable[Dict[str, Any]]) -> str:
    """Generate a C4 Model document (Mermaid C4) from scanned artifacts.

    Level 1 is a single System Context diagram. Level 2 is one Container diagram
    per system - each system's members (declared via `contains` links) are grouped
    in a boundary, with out-of-system dependencies shown as external nodes.
    """
    # An id is written into headings, titles and table cells as-is, so one that
    # breaks the grammar is left out rather than rendered (spec Section 10);
    # `validate` is what reports it.
    merged = {
        artifact_id: artifact
        for artifact_id, artifact in merge_artifacts_by_id(artifacts).items()
        if ID_GRAMMAR.match(artifact_id)
    }

    # Link targets not defined in this scan (external/catalog/cross-repo ids)
    # become external placeholder nodes so every edge has both endpoints.
    placeholders: Dict[str, Dict[str, Any]] = {}
    edges: List[Tuple[str, str, str]] = []
    for artifact_id, artifact in merged.items():
        for relation, target in iter_links(artifact["links"]):
            if not ID_GRAMMAR.fullmatch(target):
                continue
            edges.append((artifact_id, relation, target))
            if target not in merged and target not in placeholders:
                placeholders[target] = {"id": target, "kind": "external", "links": []}

    all_nodes: Dict[str, Dict[str, Any]] = {**merged, **placeholders}

    # --- Level 1: System Context ---
    # Links are mostly written on members, not on systems, so each end is lifted
    # to the system that contains it. Otherwise the context diagram shows systems
    # with no relations between them.
    system_ids = {aid for aid, node in all_nodes.items()
                  if (node.get("kind") or "").lower() == "system"}
    owner_system: Dict[str, str] = {}
    for system_id in sorted(system_ids):
        for relation, member in iter_links(all_nodes[system_id].get("links") or []):
            if relation == "contains" and member not in system_ids:
                owner_system.setdefault(member, system_id)
    context_rels: Dict[Tuple[str, str], List[str]] = {}
    for source, relation, target in edges:
        if source in system_ids and relation == "contains":
            continue
        lifted = (owner_system.get(source, source), owner_system.get(target, target))
        if lifted[0] == lifted[1] or not all(
                (all_nodes[end].get("kind") or "").lower() in C4_CONTEXT_KINDS
                for end in lifted):
            continue
        labels = context_rels.setdefault(lifted, [])
        if relation not in labels:
            labels.append(relation)
    linked = {end for pair in context_rels for end in pair}
    context_ids = [aid for aid in all_nodes if aid in system_ids or aid in linked]
    context_lines = [line for line in (_c4_node(all_nodes[aid]) for aid in context_ids) if line]
    for (source, target), relations in sorted(context_rels.items()):
        label = ", ".join(relation.replace("_", " ") for relation in sorted(relations))
        context_lines.append(
            f'    Rel({_alias(source)}, {_alias(target)}, "{_safe_label(label)}")'
        )
    context_body = "\n".join(context_lines) or "    %% No system artifacts found"

    # --- Level 2: one Container diagram per system, via `contains` membership ---
    membership: Dict[str, List[str]] = {}
    for artifact_id, artifact in merged.items():
        if (artifact.get("kind") or "").lower() == "system":
            membership[artifact_id] = [
                target for relation, target in iter_links(artifact["links"]) if relation == "contains"
            ]
    assigned = {mid for members in membership.values() for mid in members}

    sections: List[str] = []
    for system_id in sorted(membership):
        diagram = _system_container_diagram(
            system_id, system_id, membership[system_id], all_nodes, edges
        )
        if diagram is not None:
            sections.append(
                f"### {system_id}\n\n```mermaid\nC4Container\n    title Containers - {system_id}\n{diagram}\n```"
            )

    # Containers that no system contains fall into an Unassigned bucket.
    unassigned = [
        aid for aid, art in merged.items()
        if aid not in assigned
        and (art.get("kind") or "").lower() not in {"system", "external", "resource"}
        and (art.get("kind") or "").lower() not in C4_SKIP
    ]
    # A valid id never starts with "_", so this alias cannot clash with an artifact.
    unassigned_diagram = _system_container_diagram(
        "_UNASSIGNED", "Unassigned", unassigned, all_nodes, edges
    )
    if unassigned_diagram is not None:
        sections.append(
            f"### Unassigned\n\n```mermaid\nC4Container\n    title Containers - Unassigned\n{unassigned_diagram}\n```"
        )

    containers_body = "\n\n".join(sections) or "_No container artifacts found._"

    def _index_row(art: Dict[str, Any]) -> str:
        attrs = art.get("attributes") or {}
        owner = attrs.get("owner") if isinstance(attrs.get("owner"), str) else ""
        cells = (art["id"], art.get("kind", "") or "", owner,
                 _lifecycle(art), art.get("source", "") or "")
        return "| " + " | ".join(_table_cell(cell) for cell in cells) + " |"

    index_rows = "\n".join(_index_row(art) for art in merged.values())

    # The document declares what it documents, so it carries information rather
    # than sitting in the graph as an empty node - and `amark-generated-by` marks
    # it as machine-written, which keeps discovery from reading back what this
    # command just wrote (spec Section 3.11).
    documented = sorted(
        artifact_id for artifact_id, art in merged.items()
        if normalize_name(art.get("kind", "")) == "system"
    )
    documents_links = "".join(f"\n  - documents:{artifact_id}" for artifact_id in documented)
    links_block = f"\namark-links:{documents_links}" if documented else ""

    return f"""---
amark-id: DOC-ARCH-C4
amark-kind: document
amark-generated-by: amark c4{links_block}
---

# C4 Architecture

Generated with Architecture Markup.

## Level 1 - System Context

```mermaid
C4Context
    title System Context
{context_body}
```

## Level 2 - Containers (per system)

{containers_body}

## Artifact index

| id | kind | owner | lifecycle | source |
| -- | ---- | ----- | --------- | ------ |
{index_rows}
"""


# AMARK kind -> ArchiMate element type (ArchiMate 3.x). Covers core kinds plus the
# togaf./archimate. and cloud (aws./azure./gcp.) profile kinds; unmapped kinds
# default to ApplicationComponent. Kinds in ARCHIMATE_SKIP have no ArchiMate element.
ARCHIMATE_ELEMENT_TYPES: Dict[str, str] = {
    "person": "BusinessActor",
    "system": "Grouping",
    "component": "ApplicationComponent",
    "backend": "ApplicationComponent",
    "frontend": "ApplicationComponent",
    "library": "ApplicationComponent",
    "api": "ApplicationService",
    "database": "SystemSoftware",
    "storage": "SystemSoftware",
    "queue": "SystemSoftware",
    "pipeline": "ApplicationProcess",
    "external": "ApplicationComponent",
    "resource": "Node",
    "capability": "Capability",
    "requirement": "Requirement",
    "event": "ApplicationEvent",
    "document": "Deliverable",
    "archimate.business-service": "BusinessService",
    "archimate.business-process": "BusinessProcess",
    "archimate.business-function": "BusinessFunction",
    "archimate.business-role": "BusinessRole",
    "archimate.business-object": "BusinessObject",
    "archimate.product": "Product",
    "archimate.application-function": "ApplicationFunction",
    "archimate.data-object": "DataObject",
    "archimate.node": "Node",
    "archimate.device": "Device",
    "archimate.system-software": "SystemSoftware",
    "archimate.artifact": "Artifact",
    "archimate.network": "CommunicationNetwork",
    "archimate.facility": "Facility",
    "archimate.driver": "Driver",
    "archimate.assessment": "Assessment",
    "archimate.goal": "Goal",
    "archimate.principle": "Principle",
    "archimate.constraint": "Constraint",
    "archimate.value": "Value",
    "archimate.course-of-action": "CourseOfAction",
    "archimate.value-stream": "ValueStream",
    "archimate.work-package": "WorkPackage",
    "archimate.plateau": "Plateau",
    "archimate.gap": "Gap",
    "togaf.business-service": "BusinessService",
    "togaf.business-function": "BusinessFunction",
    "togaf.process": "BusinessProcess",
    "togaf.data-entity": "DataObject",
    "togaf.principle": "Principle",
    "togaf.constraint": "Constraint",
    "togaf.gap": "Gap",
    "togaf.work-package": "WorkPackage",
    "togaf.value-stream": "ValueStream",
    "togaf.role": "BusinessRole",
    "togaf.node": "Node",
    "togaf.platform-service": "TechnologyService",
    "togaf.technology-component": "SystemSoftware",
    "togaf.goal": "Goal",
    "togaf.product": "Product",
    "togaf.org-unit": "BusinessRole",
    "togaf.assumption": "Assessment",
    "togaf.standard": "Principle",
    "togaf.abb": "Grouping",
    "azure.function-app": "ApplicationComponent",
    "azure.logic-app": "ApplicationComponent",
    "azure.aks": "Node",
    "azure.vm": "Node",
    "azure.app-service-plan": "Node",
    "azure.gateway": "Node",
    "azure.managed-identity": "Node",
    "azure.app-insights": "SystemSoftware",
    "azure.redis": "SystemSoftware",
    "azure.event-hub": "SystemSoftware",
    "azure.event-grid": "SystemSoftware",
    "aws.lambda": "ApplicationComponent",
    "aws.step-functions": "ApplicationProcess",
    "aws.eks": "Node",
    "aws.ec2": "Node",
    "aws.load-balancer": "Node",
    "aws.cloudfront": "Node",
    "aws.iam-role": "Node",
    "aws.cloudwatch": "SystemSoftware",
    "aws.elasticache": "SystemSoftware",
    "aws.sns": "SystemSoftware",
    "aws.kinesis": "SystemSoftware",
    "aws.eventbridge": "SystemSoftware",
    "gcp.cloud-function": "ApplicationComponent",
    "gcp.workflows": "ApplicationProcess",
    "gcp.gke": "Node",
    "gcp.compute-engine": "Node",
    "gcp.load-balancer": "Node",
    "gcp.cdn": "Node",
    "gcp.service-account": "Node",
    "gcp.monitoring": "SystemSoftware",
    "gcp.memorystore": "SystemSoftware",
    "gcp.bigquery": "SystemSoftware",
}
ARCHIMATE_SKIP = {"decision", "test"}
# Data stores, queues and their cloud services are technology that serves the
# application (SystemSoftware), not passive Artifacts: a passive element cannot
# serve, so `depends_on` a database would be an invalid relationship.
# Access may only target a passive element; see build_archimate().
ARCHIMATE_PASSIVE_TYPES = {"Artifact", "DataObject", "BusinessObject", "Contract",
                           "Representation"}

# AMARK relationship -> (ArchiMate relationship type, swap endpoints?). AMARK links are
# source->target ("source uses/realizes target"); ArchiMate Serving points from the
# provider to the consumer, so usage relations swap to stay semantically correct.
ARCHIMATE_REL_TYPES: Dict[str, Tuple[str, bool]] = {
    "contains": ("Composition", False),
    "implements": ("Realization", False),
    "implemented_by": ("Realization", True),
    "exposes": ("Realization", False),
    "togaf.realizes": ("Realization", False),
    "archimate.realization": ("Realization", False),
    "togaf.resolves": ("Realization", False),
    "archimate.assignment": ("Assignment", False),
    "togaf.assigned-to": ("Assignment", False),
    "archimate.serving": ("Serving", False),
    "togaf.serves": ("Serving", False),
    "persists_to": ("Access", False),
    "reads_from": ("Access", False),
    "writes_to": ("Access", False),
    "reads_secrets_from": ("Access", False),
    "archimate.access": ("Access", False),
    "togaf.accesses": ("Access", False),
    "archimate.triggering": ("Triggering", False),
    "archimate.flow": ("Flow", False),
    "archimate.aggregation": ("Aggregation", False),
    "archimate.influence": ("Influence", False),
    "togaf.governs": ("Influence", False),
    "archimate.specialization": ("Specialization", False),
    "consumes": ("Serving", True),
    "calls": ("Serving", True),
    "called_by": ("Serving", False),
    "publishes_to": ("Flow", False),
    "subscribes_to": ("Flow", True),
    "depends_on": ("Serving", True),
    "integrates_with": ("Serving", True),
    "documents": ("Association", False),
    "azure.hosted_on": ("Assignment", True),
    "azure.authenticates_with": ("Serving", True),
    "aws.hosted_on": ("Assignment", True),
    "gcp.hosted_on": ("Assignment", True),
    "togaf.traces-to": ("Realization", True),
    "aws.deployed_to": ("Assignment", True),
    "aws.assumes_role": ("Assignment", True),
    "azure.deployed_to": ("Assignment", True),
    "gcp.deployed_to": ("Assignment", True),
    "gcp.runs_as": ("Assignment", True),
}

# accessType for Access relationships (ArchiMate MEFF). Read/Write/ReadWrite are
# emitted; the unspecified default "Access" is omitted.
ARCHIMATE_ACCESS_TYPE: Dict[str, str] = {
    "reads_from": "Read",
    "reads_secrets_from": "Read",
    "writes_to": "Write",
    "persists_to": "ReadWrite",
}
_ARCHIMATE_NS = "http://www.opengroup.org/xsd/archimate/3.0/"


def _archimate_id(artifact_id: str) -> str:
    """A valid xsd:ID (NCName) for an ArchiMate identifier."""
    return "id-" + re.sub(r"[^A-Za-z0-9_.-]", "_", artifact_id)


def _xml_text(value: Any) -> str:
    """Escape text and omit characters forbidden by XML 1.0."""
    return escape("".join(char for char in str(value)
                          if char in "\t\n\r" or 0x20 <= ord(char) <= 0xD7FF
                          or 0xE000 <= ord(char) <= 0xFFFD
                          or 0x10000 <= ord(char) <= 0x10FFFF))


def build_archimate(artifacts: Iterable[Dict[str, Any]]) -> str:
    """Export the AMARK graph as an ArchiMate Model Exchange File Format document.

    Elements are the artifacts (mapped to ArchiMate element types); relationships
    are the links whose source and target are both exported elements.
    """
    merged = merge_artifacts_by_id(artifacts)

    elements: List[Tuple[str, str, str, Any]] = []
    for artifact_id, artifact in merged.items():
        kind = (artifact.get("kind") or "").lower()
        if kind in ARCHIMATE_SKIP:
            continue
        element_type = ARCHIMATE_ELEMENT_TYPES.get(kind, "ApplicationComponent")
        text = (artifact.get("attributes") or {}).get("text")
        elements.append((artifact_id, element_type, artifact_id, text))
    element_ids = {aid for aid, _type, _name, _text in elements}
    element_types = {aid: element_type for aid, element_type, _name, _text in elements}

    relationships: List[Tuple[str, str, str, str]] = []
    seen: set = set()
    for artifact_id, artifact in merged.items():
        if artifact_id not in element_ids:
            continue
        for relation, target in iter_links(artifact["links"]):
            if target not in element_ids:
                continue
            rel_type, swap = ARCHIMATE_REL_TYPES.get(relation, ("Association", False))
            if rel_type == "Access" and element_types[target] not in ARCHIMATE_PASSIVE_TYPES:
                # Reading from a database is using a service it provides.
                rel_type, swap = "Serving", True
            source, dest = (target, artifact_id) if swap else (artifact_id, target)
            # Reading and writing one store are two Access relationships, not one.
            access = ARCHIMATE_ACCESS_TYPE.get(relation) if rel_type == "Access" else None
            key = (source, dest, rel_type, access)
            if key in seen:
                continue
            seen.add(key)
            relationships.append((source, dest, rel_type, relation))

    lines = ['<?xml version="1.0" encoding="UTF-8"?>']
    lines.append(
        f'<model xmlns="{_ARCHIMATE_NS}" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'identifier="id-amark-model">'
    )
    lines.append('  <name xml:lang="en">Architecture Markup export</name>')
    lines.append("  <elements>")
    for artifact_id, element_type, name, text in elements:
        lines.append(f'    <element identifier="{_archimate_id(artifact_id)}" xsi:type="{element_type}">')
        lines.append(f'      <name xml:lang="en">{_xml_text(name)}</name>')
        if text:
            lines.append(f'      <documentation xml:lang="en">{_xml_text(text)}</documentation>')
        lines.append("    </element>")
    lines.append("  </elements>")
    if relationships:
        lines.append("  <relationships>")
        for index, (source, dest, rel_type, relation) in enumerate(relationships, 1):
            access = ARCHIMATE_ACCESS_TYPE.get(relation) if rel_type == "Access" else None
            access_attr = f' accessType="{access}"' if access else ""
            lines.append(
                f'    <relationship identifier="id-rel-{index}" '
                f'source="{_archimate_id(source)}" target="{_archimate_id(dest)}" '
                f'xsi:type="{rel_type}"{access_attr}>'
            )
            lines.append(f'      <name xml:lang="en">{_xml_text(relation)}</name>')
            lines.append("    </relationship>")
        lines.append("  </relationships>")
    lines.append("</model>")
    return "\n".join(lines) + "\n"


# --- Backstage interop (docs/profiles/backstage.md) ---

# Backstage Component/Resource spec.type -> AMARK kind refinement on import.
_BACKSTAGE_COMPONENT_TYPES = {"service": "backend", "website": "frontend", "library": "library"}
_BACKSTAGE_RESOURCE_TYPES = {"database": "database", "storage": "storage", "queue": "queue", "topic": "queue"}

# AMARK kind -> (Backstage entity kind, spec.type) on export. AMARK kinds absent here
# (document, decision, test, requirement, capability, event, person) have no
# Backstage catalog entity and are reported as skipped.
BACKSTAGE_EXPORT_KINDS: Dict[str, Tuple[str, Any]] = {
    "system":    ("System", None),
    "component": ("Component", "service"),
    "backend":   ("Component", "service"),
    "frontend":  ("Component", "website"),
    "library":   ("Component", "library"),
    "pipeline":  ("Component", "pipeline"),
    "api":       ("API", "unknown"),
    "database":  ("Resource", "database"),
    "storage":   ("Resource", "storage"),
    "queue":     ("Resource", "queue"),
    "resource":  ("Resource", "resource"),
    "external":  ("Resource", "external"),
}

# AMARK lifecycle -> Backstage well-known lifecycle (export). Others pass verbatim.
_BACKSTAGE_LIFECYCLE = {"active": "production", "planned": "experimental"}


def _backstage_ref_name(ref: Any) -> str:
    """The name part of a Backstage entity ref (``[kind:][namespace/]name``)."""
    return str(ref).split(":")[-1].split("/")[-1]


def _backstage_id(name: Any, namespace: str = "default") -> str:
    """AMARK id for a Backstage entity name: `.`/`_` become hyphens, canonical upper."""
    cleaned = re.sub(r"[._]+", "-", str(name))
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-")
    if namespace.lower() != "default":
        cleaned = re.sub(r"[._]+", "-", namespace) + "-" + cleaned
    result = normalize_id(cleaned)
    if not ID_GRAMMAR.fullmatch(result):
        raise ValueError(f"Backstage name {name!r} in namespace {namespace!r} is not an AMARK id")
    return result


def _backstage_target(ref: Any, namespace: str) -> str:
    if not isinstance(ref, str) or not ref.strip():
        raise ValueError("Backstage entity references must be non-empty strings")
    name = ref.split(":", 1)[-1]
    if "/" in name:
        namespace, name = name.split("/", 1)
    return _backstage_id(name, namespace)


def artifacts_from_backstage(
    documents: Iterable[Tuple[str, Dict[str, Any]]],
) -> List[Dict[str, Any]]:
    """Convert Backstage catalog entities into AMARK artifact dicts.

    ``documents`` are ``(source_label, entity)`` pairs. Component, API, System,
    Resource, and Domain entities convert; Group/User/Location/Template are not
    architecture artifacts and are skipped. ``spec.system`` and
    ``spec.subcomponentOf`` become ``contains`` links on the parent (materialized
    with kind ``system``/``component`` when the parent entity is not in the input).
    """
    artifacts: List[Dict[str, Any]] = []
    by_id: Dict[str, Dict[str, Any]] = {}
    # (parent id, member id, parent kind if it must be materialized, source)
    memberships: List[Tuple[str, str, str, str]] = []

    for source, entity in documents:
        if not isinstance(entity, dict):
            continue
        metadata = entity.get("metadata", {})
        spec = entity.get("spec", {})
        if not isinstance(metadata, dict) or not isinstance(spec, dict):
            raise ValueError(f"invalid Backstage entity in {source}: metadata and spec must be mappings")
        name = metadata.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"invalid Backstage entity in {source}: metadata.name must be a non-empty string")
        namespace = metadata.get("namespace", "default")
        if not isinstance(namespace, str) or not namespace.strip():
            raise ValueError(f"invalid Backstage namespace in {source}")
        bs_kind = str(entity.get("kind", ""))
        if bs_kind == "Component":
            am_kind = _BACKSTAGE_COMPONENT_TYPES.get(
                str(spec.get("type", "")).lower(), "component"
            )
        elif bs_kind == "API":
            am_kind = "api"
        elif bs_kind == "System":
            am_kind = "system"
        elif bs_kind == "Domain":
            am_kind = "backstage.domain"
        elif bs_kind == "Resource":
            am_kind = _BACKSTAGE_RESOURCE_TYPES.get(
                str(spec.get("type", "")).lower(), "resource"
            )
        else:
            continue  # Group/User/Location/Template are not architecture artifacts

        artifact_id = _backstage_id(name, namespace)
        if artifact_id in by_id:
            raise ValueError(f"Backstage id collision: {artifact_id} in "
                             f"{by_id[artifact_id]['source']} and {source}; rename conflicting entities")
        links: List[str] = []
        for field, relation in (("dependsOn", "depends_on"), ("providesApis", "exposes"),
                                ("consumesApis", "consumes")):
            refs = spec.get(field, [])
            if not isinstance(refs, list):
                raise ValueError(f"invalid Backstage spec.{field} in {source}: expected a list")
            for ref in refs:
                links.append(f"{relation}:{_backstage_target(ref, namespace)}")
        if spec.get("system"):
            parent = _backstage_target(spec["system"], namespace)
            memberships.append((parent, artifact_id, "system", source))
        if spec.get("subcomponentOf"):
            parent = _backstage_target(spec["subcomponentOf"], namespace)
            memberships.append((parent, artifact_id, "component", source))

        attributes: Dict[str, Any] = {}
        if metadata.get("description"):
            attributes["text"] = str(metadata["description"])
        if spec.get("owner"):
            attributes["owner"] = _backstage_ref_name(spec["owner"])
        if spec.get("lifecycle"):
            attributes["lifecycle"] = str(spec["lifecycle"])

        artifact = {
            "id": artifact_id,
            "kind": am_kind,
            "links": links,
            "source": source,
            "attributes": attributes,
        }
        artifacts.append(artifact)
        by_id.setdefault(artifact_id, artifact)

    for parent, member, parent_kind, source in memberships:
        target = by_id.get(parent)
        if target is None:
            target = {
                "id": parent,
                "kind": parent_kind,
                "links": [],
                "source": source,
                "attributes": {},
            }
            artifacts.append(target)
            by_id[parent] = target
        link = f"contains:{member}"
        if link not in target["links"]:
            target["links"].append(link)

    return sorted(artifacts, key=lambda a: a["id"])


def backstage_entities(
    artifacts: Iterable[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Convert AMARK artifacts to Backstage catalog entities.

    Returns ``(entities, skipped_ids)``. ``contains`` links on systems become
    ``spec.system`` on the members; usage links become ``dependsOn`` refs;
    ``exposes``/``consumes`` become ``providesApis``/``consumesApis``.
    """
    merged = merge_artifacts_by_id(artifacts)

    system_of: Dict[str, str] = {}
    inverse_dependencies: Dict[str, List[str]] = {}
    for artifact_id, artifact in merged.items():
        for relation, target in iter_links(artifact["links"]):
            if relation in INVERSE_RELATIONSHIPS:
                mapping = BACKSTAGE_EXPORT_KINDS.get(artifact["kind"])
                if mapping:
                    inverse_dependencies.setdefault(target, []).append(
                        f"{mapping[0].lower()}:{artifact_id.lower()}")
    for artifact_id, artifact in merged.items():
        if (artifact.get("kind") or "").lower() == "system":
            for relation, target in iter_links(artifact["links"]):
                if relation == "contains":
                    system_of.setdefault(target, artifact_id)

    entities: List[Dict[str, Any]] = []
    skipped: List[str] = []
    for artifact_id in sorted(merged):
        artifact = merged[artifact_id]
        kind = (artifact.get("kind") or "").lower()
        mapping = BACKSTAGE_EXPORT_KINDS.get(kind)
        if mapping is None:
            skipped.append(artifact_id)
            continue
        bs_kind, bs_type = mapping
        attrs = artifact.get("attributes") or {}

        metadata: Dict[str, Any] = {"name": artifact_id.lower()}
        text = attrs.get("text")
        if isinstance(text, str) and text:
            metadata["description"] = text

        spec: Dict[str, Any] = {}
        if bs_type:
            spec["type"] = bs_type
        owner = attrs.get("owner")
        spec["owner"] = owner if isinstance(owner, str) and owner else "unknown"
        if bs_kind in ("Component", "API"):
            lifecycle = attrs.get("lifecycle")
            lifecycle = normalize_name(lifecycle) if isinstance(lifecycle, str) else ""
            spec["lifecycle"] = _BACKSTAGE_LIFECYCLE.get(lifecycle, lifecycle) or "unknown"
        if bs_kind == "API":
            # Backstage requires spec.definition; AMARK does not carry API payloads.
            spec["definition"] = "n/a (exported from Architecture Markup)"

        depends: List[str] = list(inverse_dependencies.get(artifact_id, []))
        provides: List[str] = []
        consumes: List[str] = []
        for relation, target in iter_links(artifact["links"]):
            target_name = target.lower()
            if relation == "exposes":
                provides.append(target_name)
            elif relation == "consumes":
                consumes.append(target_name)
            elif relation in ("contains", "documents") or relation in INVERSE_RELATIONSHIPS:
                continue  # membership is spec.system; documentation links have no ref
            else:
                target_kind = (merged.get(target, {}).get("kind") or "").lower()
                target_mapping = BACKSTAGE_EXPORT_KINDS.get(target_kind)
                ref_kind = target_mapping[0].lower() if target_mapping else "component"
                depends.append(f"{ref_kind}:{target_name}")
        if provides:
            spec["providesApis"] = sorted(set(provides))
        if consumes:
            spec["consumesApis"] = sorted(set(consumes))
        if depends:
            spec["dependsOn"] = sorted(set(depends))
        if artifact_id in system_of:
            spec["system"] = system_of[artifact_id].lower()

        entities.append({
            "apiVersion": "backstage.io/v1alpha1",
            "kind": bs_kind,
            "metadata": metadata,
            "spec": spec,
        })
    return entities, skipped


def render_backstage_yaml(entities: List[Dict[str, Any]]) -> str:
    """Serialize entities as a multi-document catalog-info YAML stream."""
    if _yaml is None:  # pragma: no cover
        raise RuntimeError("PyYAML is required for Backstage output")
    documents = [
        _yaml.safe_dump(entity, sort_keys=False, default_flow_style=False)
        for entity in entities
    ]
    return "---\n" + "---\n".join(documents)


def collect_backstage_documents(paths: Sequence[str]) -> List[Tuple[str, Dict[str, Any]]]:
    """Find and parse Backstage entities in the given files or directories.

    A directory is searched for files named ``catalog-info.yaml``/``.yml`` (the
    Backstage convention, symlinks skipped); a file is parsed as-is. Only YAML
    documents whose ``apiVersion`` starts with ``backstage.io/`` count.
    """
    # Absolute path -> source label. Like `scan`, a label is relative to the
    # directory given (or is the file's name), so the index does not depend on
    # where the checkout lives.
    files: Dict[Path, str] = {}
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for dirpath, dirnames, filenames in os.walk(path, followlinks=False):
                dirnames[:] = sorted(name for name in dirnames if name not in VCS_DIRS
                                     and not (Path(dirpath) / name).is_symlink())
                for filename in sorted(filenames):
                    if filename.lower() in ("catalog-info.yaml", "catalog-info.yml"):
                        candidate = Path(dirpath) / filename
                        if not candidate.is_symlink():
                            files.setdefault(candidate.absolute(),
                                             candidate.relative_to(path).as_posix())
        elif path.is_file():
            files.setdefault(path.absolute(), path.name)
        else:
            raise ValueError(f"no such file or directory: {path}")

    documents: List[Tuple[str, Dict[str, Any]]] = []
    for file_path in sorted(files):
        if file_path.is_symlink() or not file_path.is_file():
            raise ValueError(f"catalog must be a regular file, not a symlink: {file_path}")
        if file_path.stat().st_size > MAX_FILE_BYTES:
            raise ValueError(f"catalog larger than {MAX_FILE_BYTES} bytes: {file_path}")
        try:
            text = file_path.read_text(encoding="utf-8-sig")
        except (UnicodeDecodeError, OSError) as exc:
            raise ValueError(f"cannot read catalog {file_path}: {exc}") from exc
        try:
            parsed = _load_yaml_all(text)
        except Exception as exc:
            raise ValueError(f"cannot parse catalog {file_path}: {exc}") from exc
        for number, doc in enumerate(parsed, 1):
            if (
                isinstance(doc, dict)
                and str(doc.get("apiVersion", "")).startswith("backstage.io/")
            ):
                documents.append((f"{files[file_path]}#document-{number}", doc))
    return documents


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point. Turns the failures worth reporting into one message and
    exit 2, so no command can answer confidently about something it never
    managed to read."""
    try:
        return _dispatch(argv)
    except (ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


# Command -> (default format, accepted formats) for `--format`.
OUTPUT_FORMATS = {
    "scan": ("text", {"text", "json"}),
    "tech": ("text", {"text", "json"}),
    "impact": ("text", {"text", "json"}),
    "merge": ("json", {"json", "graph", "c4", "archimate", "backstage"}),
    "export": ("archimate", {"archimate", "backstage"}),
}


def _dispatch(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="amark")
    parser.add_argument("command", nargs="?", default="scan")
    parser.add_argument("paths", nargs="*", help="path to scan, or index files for merge")
    parser.add_argument(
        "-o", "--output",
        help="exact output path for c4/merge/export/import; `-` writes to stdout. "
             "Omit to use the default directory.",
    )
    parser.add_argument(
        "--out-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        metavar="DIR",
        help=f"directory for generated documents when -o is omitted "
             f"(default: {DEFAULT_OUTPUT_DIR}, relative to the working directory)",
    )
    parser.add_argument(
        "--format",
        choices=["text", "json", "graph", "c4", "archimate", "backstage"],
        default=None,
        help="output format (scan, tech, impact: text or json; merge; export), "
             "or source format for import",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="treat all producer-conformance warnings and dangling links as errors (validate, merge)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="print scan diagnostics (skipped/malformed files) to stderr; on by default",
    )
    parser.add_argument(
        "--include-generated",
        action="store_true",
        help="include machine-written artifacts (amark-generated-by) in the scan; "
             "excluded by default so a tool does not read back its own output",
    )
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="suppress scan diagnostics",
    )
    # `command` and `paths` are adjacent optional positionals, and argparse can
    # only fill them from contiguous runs of arguments. That makes the natural
    # `amark validate --strict .` fail with "unrecognized arguments: ." because
    # the path arrives after the flag, in a second run. Accept the leftovers as
    # paths instead, while still rejecting genuinely unknown options.
    args, extra = parser.parse_known_args(list(argv) if argv is not None else None)
    unknown_options = [item for item in extra if item.startswith("-") and item != "-"]
    if unknown_options:
        parser.error("unrecognized arguments: " + " ".join(unknown_options))
    args.paths = list(args.paths) + [item for item in extra if item not in unknown_options]
    if args.command in OUTPUT_FORMATS:
        default, allowed = OUTPUT_FORMATS[args.command]
        if args.format is None:
            args.format = default
        if args.format not in allowed:
            raise ValueError(f"{args.command} cannot write --format {args.format}; "
                             f"choose {' or '.join(sorted(allowed))}")
    elif args.format is not None and args.command != "import":
        raise ValueError(f"{args.command} has no --format option")

    # Diagnostics are on by default (--verbose is accepted for explicitness);
    # --quiet turns them off. They go to stderr, so piped output stays clean.
    verbose = not args.quiet

    def scan(path: Path) -> list:
        # A path that is not there is a mistake, not an empty repository. Left
        # unchecked, a typo in a CI script makes `validate` print "Validation
        # passed" and exit 0 - a gate that guards nothing.
        if not path.exists():
            raise ValueError(
                f"no such file or directory: {path}\n"
                f"       amark scans a directory, or reads an index file written "
                f"by `amark scan --format json` or `amark merge`."
            )
        if not path.is_dir():
            raise ValueError(
                f"not a directory: {path}\n"
                f"       {args.command} scans a directory. To read an index file, "
                f"use `amark impact`, `amark tech` or `amark merge`."
            )
        diagnostics: list = []
        artifacts = scan_repository(
            path, diagnostics=diagnostics, include_generated=args.include_generated)
        if verbose:
            for entry in diagnostics:
                print(f"NOTE: {entry}", file=sys.stderr)
            if not artifacts:
                print(
                    f"NOTE: no AMARK metadata found in {path}. Nothing here carries "
                    f"amark-id/amark-kind yet, or an .amarkignore excludes it.",
                    file=sys.stderr,
                )
        return artifacts

    root = Path(args.paths[0]) if args.paths else Path(".")
    if args.command in SINGLE_ROOT_COMMANDS and len(args.paths) > 1:
        # Quietly using the first path would let `validate a b` pass on `a` alone.
        raise ValueError(
            f"{args.command} takes one directory, got {len(args.paths)}: "
            f"{', '.join(args.paths)}"
        )

    if args.command == "init":
        init_repository(root)
        print(f"Initialized Architecture Markup project in {root}")
        return 0

    if args.command == "scan":
        artifacts = scan(root)
        if args.format == "json":
            # YAML turns `amark-reviewed: 2026-01-05` into a date; to_json() strings it.
            print(to_json(artifacts))
            return 0
        for artifact in artifacts:
            print(f"{artifact['id']} | {artifact['kind']} | {artifact['source']}")
        return 0

    if args.command == "validate":
        artifacts = scan(root)
        errors = validate_artifacts(artifacts, require_definitions=False)
        warnings = (
            find_undefined_ids(artifacts)
            + find_dangling_links(artifacts)
            + find_name_warnings(artifacts)
            + find_attribute_warnings(artifacts)
        )

        if args.strict:
            errors = errors + warnings
            warnings = []

        for warning in warnings:
            print(f"WARNING: {warning}")
        for error in errors:
            print(f"ERROR: {error}")

        if errors:
            return 1
        if warnings:
            print("Validation passed (with warnings)")
        else:
            print("Validation passed")
        return 0

    if args.command == "graph":
        artifacts = scan(root)
        edges = build_graph(artifacts)
        if edges:
            for edge in edges:
                print(edge)
            return 0
        print("No graph relationships found")
        return 0

    if args.command == "tech":
        artifacts = collect_artifacts(args.paths or ["."], scan)
        inventory = build_tech_inventory(artifacts)
        if args.format == "json":
            print(to_json(inventory))
            return 0
        if not inventory:
            print("No technology metadata found (amark-technology)")
            return 0
        width = max(len(tech) for tech in inventory)
        for tech in sorted(inventory):
            print(f"{tech.ljust(width)}  {', '.join(inventory[tech])}")
        return 0

    if args.command == "impact":
        if not args.paths:
            print(
                "ERROR: impact needs an artifact id.\n"
                "       amark impact BE-ORDERS                     # this repository\n"
                "       amark impact BE-ORDERS docs/architecture-markup/index.json\n"
                "                                                  # the whole estate",
                file=sys.stderr,
            )
            return 2
        target_id = args.paths[0]
        # Everything after the id is a source: a directory to scan, or an index
        # file from `scan --format json` / `merge`. Indexes are how a cross-repo answer
        # is reached at all - see collect_artifacts().
        sources = args.paths[1:] or ["."]
        artifacts = collect_artifacts(sources, scan)
        report = build_impact(artifacts, target_id)
        if args.format == "json":
            print(to_json(report))
        else:
            print(format_impact(report))
            if not report["defined"]:
                # stdout is buffered and stderr is not, so without this the hint
                # lands above the report it is explaining.
                sys.stdout.flush()
                # The commonest cause by far: the id is defined in a repository
                # that was not part of this scan.
                near = difflib.get_close_matches(
                    normalize_id(target_id),
                    sorted(merge_artifacts_by_id(artifacts)), n=3, cutoff=0.6)
                print(
                    f"\nSearched {len(merge_artifacts_by_id(artifacts))} artifact(s) "
                    f"from: {', '.join(sources)}",
                    file=sys.stderr)
                if near:
                    print(f"Did you mean: {', '.join(near)}?", file=sys.stderr)
                print(
                    "If the id belongs to another repository, ask the merged "
                    "index instead:\n"
                    "  amark merge idx/*.json\n"
                    "  amark impact "
                    f"{target_id} docs/architecture-markup/index.json",
                    file=sys.stderr)
        return 0 if report["defined"] else 1

    if args.command == "c4":
        artifacts = scan(root)
        errors = validate_artifacts(artifacts, require_definitions=False)
        if errors:
            for error in errors:
                print(f"ERROR: {error}", file=sys.stderr)
            return 1
        for warning in find_undefined_ids(artifacts):
            print(f"WARNING: {warning}", file=sys.stderr)
        document = build_c4(artifacts)
        destination = resolve_output(args, "c4")
        if destination is None:
            print(document)
            return 0
        write_document(destination, document, "C4 document")
        return 0

    if args.command == "export":
        artifacts = scan(root)
        errors = validate_artifacts(artifacts, require_definitions=False)
        if errors:
            for error in errors:
                print(f"ERROR: {error}", file=sys.stderr)
            return 1
        for warning in find_undefined_ids(artifacts):
            print(f"WARNING: {warning}", file=sys.stderr)
        if args.format == "backstage":
            entities, skipped = backstage_entities(artifacts)
            for artifact_id in skipped:
                print(f"NOTE: {artifact_id} has no Backstage entity mapping; skipped",
                      file=sys.stderr)
            document = render_backstage_yaml(entities)
            label = "Backstage catalog"
        else:
            document = build_archimate(artifacts)  # default export format
            label = "ArchiMate model"
        destination = resolve_output(
            args, "backstage" if args.format == "backstage" else "archimate")
        if destination is None:
            print(document)
            return 0
        write_document(destination, document, label)
        return 0

    if args.command == "import":
        if args.format != "backstage":
            print(
                f"ERROR: import cannot read --format {args.format or '(none)'}.\n"
                "       Only 'backstage' is supported: amark import --format backstage <path>",
                file=sys.stderr,
            )
            return 2
        if not args.paths:
            print(
                "ERROR: import needs something to read.\n"
                "       amark import --format backstage <catalog-info.yaml or a directory>",
                file=sys.stderr,
            )
            return 2
        documents = collect_backstage_documents(args.paths)
        artifacts = artifacts_from_backstage(documents)
        if not artifacts:
            raise ValueError("no importable Backstage architecture entities found in the input")
        output_text = to_json(artifacts)
        destination = resolve_output(args, "json")
        if destination is None:
            print(output_text)
        else:
            write_document(destination, output_text,
                           f"AMARK index ({len(artifacts)} artifacts)")
        return 0

    if args.command == "merge":
        if not args.paths:
            print(
                "ERROR: merge needs one or more index files.\n"
                "       Write one per repository first:\n"
                "         for r in */; do amark scan \"$r\" --format json -q > \"idx/${r%/}.json\"; done\n"
                "         amark merge idx/*.json --strict",
                file=sys.stderr,
            )
            return 2
        indexes: List[Tuple[str, List[Dict[str, Any]]]] = []
        for file in args.paths:
            indexes.append((file, load_index(Path(file))))

        # Validate the original candidates, before merging can discard a missing
        # id, a malformed link, or two definitions inside a single input index.
        candidates = [
            {**artifact, "source": f"{label}::{artifact.get('source', f'artifact {number}')}"}
            for label, items in indexes
            for number, artifact in enumerate(items, 1)
        ]
        corpus_errors = validate_artifacts(candidates)
        corpus_warnings = (
            find_dangling_links(candidates)
            + find_name_warnings(candidates)
            + find_attribute_warnings(candidates)
        )
        if args.strict:
            corpus_errors += corpus_warnings
            corpus_warnings = []
        for warning in corpus_warnings:
            print(f"WARNING: {warning}", file=sys.stderr)
        for error in corpus_errors:
            print(f"ERROR: {error}", file=sys.stderr)
        merged, collisions = merge_indexes(indexes)
        for artifact_id, labels in collisions:
            print(f"COLLISION: id {artifact_id} defined in {', '.join(labels)}", file=sys.stderr)
        if collisions or corpus_errors:
            return 1

        if args.format == "graph":
            output_text = "\n".join(build_graph(merged))
        elif args.format == "c4":
            output_text = build_c4(merged)
        elif args.format == "archimate":
            output_text = build_archimate(merged)
        elif args.format == "backstage":
            entities, skipped = backstage_entities(merged)
            for artifact_id in skipped:
                print(f"NOTE: {artifact_id} has no Backstage entity mapping; skipped",
                      file=sys.stderr)
            output_text = render_backstage_yaml(entities)
        else:
            output_text = to_json(merged)

        destination = resolve_output(args, args.format)
        if destination is None:
            print(output_text)
        else:
            write_document(destination, output_text, f"merged {args.format}")
        return 0

    suggestion = difflib.get_close_matches(args.command, COMMANDS, n=1, cutoff=0.5)
    message = f"unknown command '{args.command}'"
    if suggestion:
        message += f". Did you mean '{suggestion[0]}'?"
    message += f"\n       Commands: {', '.join(COMMANDS)}"
    print(f"ERROR: {message}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
