from __future__ import annotations

from pathlib import Path
from html.parser import HTMLParser
from typing import Any, Dict, Iterable, Iterator, List, Optional, Tuple
from itertools import dropwhile
import fnmatch
import json
import os
import re
import stat

try:
    import yaml
    from yaml.events import AliasEvent
except ImportError:  # pragma: no cover
    yaml = None
    AliasEvent = None

# Files larger than this are skipped during discovery (spec Section 10, resource bounds).
# AMARK metadata lives in small front-matter blocks or a one-line marker; this only
# excludes pathologically large files.
MAX_FILE_BYTES = 5_000_000

# Version-control storage directories are never descended into (spec Section 8.1):
# they hold the repository's history, not the files the corpus is made of.
VCS_DIRS = frozenset({".git", ".hg", ".svn", "_darcs"})

# Comment syntax per host language (spec Section 6.4: the identity marker is only
# a declaration when it sits inside a comment *in the host language*). Entries are
# (extensions, line-comment leaders, block-comment delimiters). A "#" inside an
# HTML text node is not a comment, which is why this is keyed by extension rather
# than matched against one permissive set.
COMMENT_SYNTAX: Tuple[Tuple[frozenset, Tuple[str, ...], Tuple[Tuple[str, str], ...]], ...] = (
    (frozenset({".html", ".htm", ".xml", ".svg", ".xhtml", ".vue", ".xsl"}),
     (), (("<!--", "-->"),)),
    # .yml/.yaml reach the marker binding only when the file carries no top-level
    # amark- keys - the infrastructure case the spec calls out in Section 6.3.
    (frozenset({".py", ".rb", ".sh", ".bash", ".zsh", ".ps1", ".pl", ".r", ".tf",
                ".tfvars", ".toml", ".ini", ".cfg", ".mk", ".nix", ".ex", ".exs",
                ".yml", ".yaml", ".dockerfile", ".gitconfig", ".conf", ".properties"}),
     ("#",), ()),
    (frozenset({".c", ".h", ".cpp", ".hpp", ".cc", ".cs", ".java", ".js", ".mjs",
                ".cjs", ".ts", ".tsx", ".jsx", ".go", ".rs", ".swift", ".kt", ".kts",
                ".scala", ".dart", ".bicep", ".proto", ".gradle", ".groovy", ".zig"}),
     ("//",), (("/*", "*/"),)),
    (frozenset({".css", ".scss", ".less"}), ("//",), (("/*", "*/"),)),
    (frozenset({".php"}), ("//", "#"), (("/*", "*/"),)),
    (frozenset({".sql", ".lua", ".adb", ".ads"}), ("--",), (("/*", "*/"),)),
    (frozenset({".hs", ".elm"}), ("--",), (("{-", "-}"),)),
    (frozenset({".razor", ".cshtml"}), ("//",), (("@*", "*@"), ("<!--", "-->"), ("/*", "*/"))),
    (frozenset({".ml", ".mli"}), (), (("(*", "*)"),)),
    (frozenset({".fs", ".fsi", ".fsx"}), ("//",), (("(*", "*)"),)),
    (frozenset({".pas", ".dpr", ".lpr"}), ("//",), (("{", "}"), ("(*", "*)"))),
    (frozenset({".f", ".for", ".f90", ".f95", ".f03", ".f08"}), ("!",), ()),
    (frozenset({".m", ".mm"}), ("//", "%"), (("/*", "*/"),)),
    (frozenset({".cbl", ".cob", ".cpy"}), ("*>",), ()),
    (frozenset({".bat", ".cmd"}), ("::", "REM ", "rem ", "Rem ", "@REM ", "@rem "), ()),
    (frozenset({".lisp", ".clj", ".cljs", ".el", ".scm", ".asm", ".s"}), (";",), ()),
    (frozenset({".erl", ".tex", ".mat"}), ("%",), ()),
    (frozenset({".vb", ".vbs", ".bas"}), ("'",), ()),
)

# For an extension with no entry above, accept the leaders shared by most
# languages rather than refusing the marker outright - an unknown extension
# should not silently lose an artifact.
DEFAULT_LINE_LEADERS: Tuple[str, ...] = ("#", "//", "--", ";")
DEFAULT_BLOCK_DELIMITERS: Tuple[Tuple[str, str], ...] = (("/*", "*/"), ("<!--", "-->"))

if yaml is not None:

    class _SafeNoAliasLoader(yaml.SafeLoader):
        """SafeLoader that also rejects YAML aliases.

        `yaml.safe_load` prevents code execution, but still expands anchors/aliases,
        which lets a tiny crafted file blow up exponentially in memory (the
        "billion laughs" DoS). AMARK metadata never needs aliases, so we forbid them
        when parsing untrusted repository content.
        """

        def compose_node(self, parent, index):  # type: ignore[override]
            if self.check_event(AliasEvent):
                raise yaml.YAMLError("YAML aliases are not permitted in AMARK metadata")
            return super().compose_node(parent, index)

        def construct_yaml_int(self, node):  # type: ignore[override]
            # YAML 1.2: `017` is decimal and octal is written `0o17`.
            value = self.construct_scalar(node)
            if value[:2] in ("0o", "0x"):
                return int(value[2:], 8 if value[1] == "o" else 16)
            return int(value)

    # PyYAML implements YAML 1.1, where `NO`, `on` and `2026-01-05` are not
    # strings. The spec cites YAML 1.2 (Section 6.2), so plain scalars resolve
    # by the 1.2 core schema instead; everything else stays a string.
    _SafeNoAliasLoader.yaml_implicit_resolvers = {}
    for _tag, _pattern, _first in (
        ("bool", r"^(?:true|True|TRUE|false|False|FALSE)$", "tTfF"),
        ("int", r"^(?:[-+]?[0-9]+|0o[0-7]+|0x[0-9a-fA-F]+)$", "-+0123456789"),
        ("float", r"^(?:[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)(?:[eE][-+]?[0-9]+)?"
                  r"|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))$", "-+.0123456789"),
        ("null", r"^(?:~|null|Null|NULL|)$", ["~", "n", "N", ""]),
    ):
        _SafeNoAliasLoader.add_implicit_resolver(
            f"tag:yaml.org,2002:{_tag}", re.compile(_pattern), list(_first))
    _SafeNoAliasLoader.add_constructor(
        "tag:yaml.org,2002:int", _SafeNoAliasLoader.construct_yaml_int)
    del _tag, _pattern, _first

    def _load_yaml(text: str) -> Any:
        return yaml.load(text, Loader=_SafeNoAliasLoader)

    def _load_yaml_all(text: str) -> List[Any]:
        """All documents of a multi-document YAML stream (same safe loader)."""
        return list(yaml.load_all(text, Loader=_SafeNoAliasLoader))

else:  # pragma: no cover

    def _load_yaml(text: str) -> Any:
        return None

    def _load_yaml_all(text: str) -> List[Any]:
        return []


# Spec Section 5.5: the separator is WSP (space/tab), never a line break, and the
# id is the grammar below - so a trailing "-->" is not swallowed into the id.
AMARK_ID_PATTERN = re.compile(
    r"\bamark:id(?:[ \t]*=[ \t]*|[ \t]+)([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)(?![A-Za-z0-9_.-])",
    re.IGNORECASE)

# Id grammar (spec section 5.2): US-ASCII alphanumeric segments joined by
# single hyphens; no leading/trailing/double hyphen.
ID_GRAMMAR = re.compile(r"^[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*$")

# Name grammar (spec Section 5.3), applied to the canonical (lower-cased) form. A
# registered name is `lc-start *( lc / DIGIT / "_" )`; a private name is the `x-`
# prefix or a reverse-DNS namespace followed by `1*( lc / DIGIT / "_" / "-" )`.
NAME_GRAMMAR = re.compile(r"^[a-z][a-z0-9_]*$")
PRIVATE_NAME_GRAMMAR = re.compile(
    r"^(?:x-|[a-z][a-z0-9-]*(?:\.[a-z][a-z0-9-]*)*\.)[a-z0-9_-]+$"
)

# US-ASCII case folding only (spec section 7): never Unicode/locale case mapping.
_ASCII_UPPER = str.maketrans("abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ")
_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")

# Registered value spaces (spec Appendix A and B). Custom values must be
# namespaced (spec section 9.3); these occupy the un-namespaced space.
REGISTERED_KINDS = {
    # Software / runtime
    "system", "component", "backend", "frontend", "api", "database", "storage",
    "queue", "library", "pipeline", "test", "external", "resource",
    # Documentation / logical / general architecture (tech-agnostic)
    "document", "decision", "requirement", "capability", "event", "person",
}
REGISTERED_RELATIONSHIPS = {
    "depends_on", "contains", "exposes", "consumes", "calls", "called_by",
    "implements", "implemented_by", "persists_to", "reads_from", "writes_to",
    "publishes_to", "subscribes_to", "reads_secrets_from", "integrates_with",
    "documents",
}
# Registered lifecycle values (spec section 3.9). `production` is an alias of
# `active`, kept for Backstage compatibility.
REGISTERED_LIFECYCLES = {
    "planned", "experimental", "active", "production", "deprecated", "retired",
}


def normalize_id(value: Any) -> str:
    """Canonical form of an id: case-insensitive, stored upper-case (ASCII only).

    Applied to every artifact id and every link target so that `be-orders`,
    `BE-Orders` and `BE-ORDERS` are one and the same artifact everywhere.
    """
    if not value:
        return ""
    return str(value).strip().translate(_ASCII_UPPER)


def normalize_name(value: Any) -> str:
    """Canonical form of a kind or relationship name: lower-case (ASCII only)."""
    if not value:
        return ""
    return str(value).strip().translate(_ASCII_LOWER)


def is_namespaced_name(name: str) -> bool:
    """True if a kind/relationship name is a well-formed private name (spec Section 5.3/Section 9.3):
    the experimental `x-` prefix or a reverse-DNS namespace. Matched against the
    canonical (lower-cased) form, so a malformed name (`foo.`, `.bar`, `9x.y`) is
    not treated as namespaced and is surfaced as a producer-conformance warning."""
    return bool(PRIVATE_NAME_GRAMMAR.match(name))


IGNORE_FILE = ".amarkignore"


def _resolves_inside(path: Path, root: Path) -> bool:
    """True if `path`, with links and junctions resolved, lies inside `root`."""
    try:
        path.resolve().relative_to(root)
    except (OSError, ValueError):
        return False
    return True


def load_ignore_patterns(root: Path) -> List[str]:
    """Patterns from the scanned tree's ``.amarkignore`` (spec Section 8.1.1).

    A repository may hold marked-up files that are not part of its own
    architecture - fixtures, generated example repositories, vendored code,
    documentation demonstrating the format. Excluding them is a property of the
    scan, so the file is read from the scan root and nowhere else.
    """
    try:
        path = root / IGNORE_FILE
        if path.is_symlink():
            raise ValueError(f"{path} must not be a symbolic link")
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_FILE_BYTES:
            raise ValueError(f"{path} must be a regular file smaller than {MAX_FILE_BYTES} bytes")
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return []
    return [
        stripped
        for stripped in (line.strip() for line in lines)
        if stripped and not stripped.startswith("#")
    ]


def is_ignored(relative_posix: str, patterns: Iterable[str]) -> bool:
    """True if a root-relative POSIX path matches an exclusion pattern.

    ``fnmatch``'s ``*`` spans separators, so ``samples/`` matching
    ``samples/orders/README.md`` needs only the directory-contents form.
    """
    for pattern in patterns:
        trimmed = pattern.rstrip("/").lstrip("/")
        if not trimmed:
            continue
        if fnmatch.fnmatchcase(relative_posix, trimmed) or fnmatch.fnmatchcase(
            relative_posix, trimmed + "/*"
        ):
            return True
    return False


def parse_markdown_front_matter(text: str) -> Optional[Dict[str, Any]]:
    """Return the YAML front-matter mapping, or None.

    The block starts on the first line (a line that is exactly ``---``) and ends on
    the next such line. The closing delimiter may be terminated by EOF rather than a
    newline (spec section 6.2).
    """
    if yaml is None:
        return None

    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return None

    for index in range(1, len(lines)):
        if lines[index] == "---":
            block = "\n".join(lines[1:index])
            try:
                metadata = _load_yaml(block) or {}
            except Exception:
                return None  # malformed YAML or a rejected alias -> no metadata
            return metadata if isinstance(metadata, dict) else None

    return None


# Core artifact keys; every other `amark-` key is a custom attribute (spec 3.6).
CORE_KEYS = {"amark-id", "amark-kind", "amark-links", "amark-artifacts"}


def _leaders_for(suffix: str) -> Tuple[Tuple[str, ...], Tuple[Tuple[str, str], ...]]:
    """Line-comment leaders and block-comment delimiters for a file extension."""
    for extensions, line, block in COMMENT_SYNTAX:
        if suffix in extensions:
            return line, block
    return DEFAULT_LINE_LEADERS, DEFAULT_BLOCK_DELIMITERS


def _comment_texts(text: str, suffix: str) -> Iterator[str]:
    """Walk comments in order, skipping quoted strings across line boundaries.

    This is a small lexer for the supported comment conventions, not a parser
    for every language. Triple quotes and backticks prevent common multiline
    examples from becoming false identity declarations.
    """
    leaders, blocks = _leaders_for(suffix)
    if not leaders and blocks == (("<!--", "-->"),):
        # Apostrophes in HTML text are not string delimiters. The standard
        # tokenizer also keeps comment-looking text inside attributes inert.
        class Comments(HTMLParser):
            def handle_comment(self, data):
                comments.append(data)
        comments: List[str] = []
        parser = Comments()
        parser.feed(text)
        parser.close()
        yield from comments
        return
    index = 0
    while index < len(text):
        leader = next((value for value in leaders if text.startswith(value, index)), None)
        if leader:
            end = text.find("\n", index)
            if end == -1:
                end = len(text)
            yield text[index + len(leader):end]
            index = end
            continue
        block = next((pair for pair in blocks if text.startswith(pair[0], index)), None)
        if block:
            opener, closer = block
            start = index + len(opener)
            end = text.find(closer, start)
            if end == -1:
                end = len(text)
            yield text[start:end]
            index = end + len(closer)
            continue
        char = text[index]
        if char in ("'", '"', "`"):
            quote = char * 3 if text.startswith(char * 3, index) else char
            # A single ' or " string ends at the line break: an apostrophe in
            # prose (YAML `it's`), a Rust lifetime or a Lisp quote is not a
            # string, and must not hide every later comment.
            one_line = quote in ("'", '"')
            index += len(quote)
            while index < len(text):
                if text[index] == "\\":
                    index += 2
                elif text.startswith(quote, index):
                    index += len(quote)
                    break
                elif one_line and text[index] == "\n":
                    break
                else:
                    index += 1
            continue
        index += 1


def parse_source_identity(text: str, suffix: str = "") -> Optional[Dict[str, Any]]:
    """Extract the first identity marker inside a host-language comment (6.4)."""
    if "amark:id" not in text.lower():
        return None
    for comment in _comment_texts(text, suffix.lower()):
        match = AMARK_ID_PATTERN.search(comment)
        if match:
            return {"id": match.group(1), "kind": "", "links": [], "attributes": {}}
    return None


def amark_fields(mapping: Any) -> Optional[Dict[str, Any]]:
    """Extract an AMARK artifact from a mapping's ``amark-`` prefixed keys.

    The ``amark-`` prefix keeps AMARK metadata from colliding with a file's own
    top-level keys (for example a static-site generator's ``id`` or a Kubernetes
    ``kind:``). Every ``amark-`` key that is not `id`/`kind`/`links` is preserved as
    a custom attribute (with the prefix stripped), so plugins and organizations can
    extend AMARK without a spec change. Returns None if the mapping carries no AMARK
    metadata.
    """
    if not isinstance(mapping, dict):
        return None
    if "amark-id" not in mapping and "amark-kind" not in mapping:
        return None
    attributes = {
        key[len("amark-"):]: value
        for key, value in mapping.items()
        if isinstance(key, str) and key.startswith("amark-") and key not in CORE_KEYS
    }
    return {
        "id": mapping.get("amark-id", ""),
        "kind": mapping.get("amark-kind", ""),
        "links": [] if mapping.get("amark-links") is None else mapping["amark-links"],
        "attributes": attributes,
    }


def parse_yaml_identity(text: str) -> Optional[Dict[str, Any]]:
    """Read the AMARK artifact from a YAML document's top-level ``amark-`` keys."""
    if yaml is None:
        return None

    try:
        metadata = _load_yaml(text)
    except Exception:
        return None
    return amark_fields(metadata)


def parse_yaml_artifacts(text: str) -> List[Tuple[int, Dict[str, Any]]]:
    try:
        documents = _load_yaml_all(text)
    except Exception:
        return []
    found = []
    for position, document in enumerate(documents, 1):
        artifact = amark_fields(document)
        if artifact is not None:
            found.append((position, artifact))
    return found


def parse_artifact_list(mapping: Any) -> Optional[List[Tuple[int, Dict[str, Any]]]]:
    if not isinstance(mapping, dict):
        return None
    entries = mapping.get("amark-artifacts")
    if not isinstance(entries, list):
        return None
    found = []
    for position, entry in enumerate(entries, 1):
        artifact = amark_fields(entry)
        if artifact is None:
            artifact = {"id": "", "kind": "", "links": [], "attributes": {}}
        found.append((position, artifact))
    return found


def front_matter_after_first(text: str) -> Optional[Dict[str, Any]]:
    lines = text.splitlines()
    after_first = lines[lines.index("---", 1) + 1:]
    following = list(dropwhile(lambda line: not line.strip(), after_first))
    return parse_markdown_front_matter("\n".join(following))


def numbered_sources(rel: str, found: List[Tuple[int, Dict[str, Any]]]) -> List[Tuple[str, Dict[str, Any]]]:
    return [(f"{rel}#{position}", artifact) for position, artifact in found]


def parse_json_identity(text: str) -> Optional[Dict[str, Any]]:
    """Read the AMARK artifact from a JSON object's top-level ``amark-`` keys.

    The JSON binding (spec section 6.5) mirrors the YAML one, for comment-less
    host formats (CloudFormation/ARM JSON templates, package manifests). A file
    that is not a JSON object, or carries no ``amark-`` keys, has no metadata;
    there is no marker fallback because JSON has no comments.
    """
    try:
        metadata = json.loads(text)
    except (ValueError, RecursionError):
        return None
    return amark_fields(metadata)


def scan_repository(
    root: Path | str,
    diagnostics: Optional[List[str]] = None,
    include_generated: bool = False,
) -> List[Dict[str, Any]]:
    """Scan a directory tree and return the artifacts it declares.

    When ``diagnostics`` is a list, human-readable notes are appended for files
    that were skipped (unreadable, oversized, not UTF-8) or that look like they
    carry AMARK metadata but yielded no artifact (malformed front matter, a
    malformed YAML/JSON document, an unparsable marker) - the silent-by-design
    skips of spec section 8.6, surfaced for troubleshooting.
    """
    root_path = Path(root)
    if not root_path.is_dir():
        raise ValueError(f"not a directory: {root_path}")
    artifacts: List[Dict[str, Any]] = []

    def note(message: str) -> None:
        if diagnostics is not None:
            diagnostics.append(message)

    # Discovery (spec section 8.1 / 10): do not descend into symlinked directories
    # (os.walk followlinks=False) and skip symlinked files, so no scan escapes the
    # repository root through a link.
    ignore_patterns = load_ignore_patterns(root_path)

    resolved_root = root_path.resolve()
    file_paths: List[Path] = []
    def walk_error(error: OSError) -> None:
        raise error

    for dirpath, dirnames, filenames in os.walk(root_path, followlinks=False, onerror=walk_error):
        # A VCS store holds the repository's history, not its files (spec 8.1).
        # Descending into it walks every loose object, emits one skip diagnostic
        # per object, and would surface metadata from past states of the repo.
        dirnames[:] = sorted(name for name in dirnames if name not in VCS_DIRS)
        # A Windows junction is not a symlink to os.walk before Python 3.12, so
        # prune every directory that resolves outside the root (spec 8.1).
        dirnames[:] = [
            name for name in dirnames
            if _resolves_inside(Path(dirpath) / name, resolved_root)
        ]
        if ignore_patterns:
            # Prune excluded directories (spec 8.1.1) rather than filtering their
            # files afterwards, so an excluded tree is never walked at all.
            kept = []
            for name in dirnames:
                relative = (Path(dirpath) / name).relative_to(root_path).as_posix()
                if is_ignored(relative, ignore_patterns):
                    note(f"excluded by .amarkignore: {relative}/")
                else:
                    kept.append(name)
            dirnames[:] = kept
        for name in filenames:
            file_paths.append(Path(dirpath) / name)

    for file_path in sorted(file_paths):
        if file_path.is_dir() or file_path.is_symlink():
            continue
        rel = str(file_path.relative_to(root_path))

        if ignore_patterns and is_ignored(file_path.relative_to(root_path).as_posix(),
                                          ignore_patterns):
            note(f"excluded by .amarkignore: {rel}")
            continue

        # Skip pathologically large files (spec Section 10, resource bounds).
        try:
            file_stat = file_path.stat()
            if not stat.S_ISREG(file_stat.st_mode):
                note(f"skipped (not a regular file): {rel}")
                continue
            if file_stat.st_size > MAX_FILE_BYTES:
                note(f"skipped (larger than {MAX_FILE_BYTES} bytes): {rel}")
                continue
        except OSError as exc:
            note(f"skipped (unreadable: {exc.__class__.__name__}): {rel}")
            continue

        # Skip files that are not valid UTF-8 rather than mangling bytes (spec 8.6).
        # `utf-8-sig` transparently strips a leading BOM so it does not defeat the
        # front-matter delimiter check; it is a no-op on BOM-less UTF-8.
        try:
            text = file_path.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            note(f"skipped (not valid UTF-8): {rel}")
            continue
        except OSError as exc:
            note(f"skipped (unreadable: {exc.__class__.__name__}): {rel}")
            continue
        artifact: Optional[Dict[str, Any]] = None
        candidates: List[Tuple[str, Dict[str, Any]]] = []
        suffix = file_path.suffix.lower()
        if suffix in {".md", ".markdown"}:
            front_matter = parse_markdown_front_matter(text)
            whole_file = amark_fields(front_matter)
            listed = parse_artifact_list(front_matter)
            if whole_file is not None:
                candidates.append((rel, whole_file))
            candidates += numbered_sources(rel, listed or [])
            if listed is None and isinstance(front_matter, dict) and "amark-artifacts" in front_matter:
                note(f"amark-artifacts is not a list, no artifact extracted: {rel}")
            elif not candidates and text.startswith("---") and "amark-" in text:
                note(
                    "front matter with amark- keys yielded no artifact "
                    f"(malformed YAML or unterminated block?): {rel}"
                )
            elif whole_file is not None and amark_fields(front_matter_after_first(text)) is not None:
                note(
                    "only the first front matter block is read; list several "
                    f"artifacts under amark-artifacts instead: {rel}"
                )
        elif suffix in {".yml", ".yaml"}:
            documents = parse_yaml_artifacts(text)
            if len(documents) == 1:
                artifact = documents[0][1]
            else:
                candidates = numbered_sources(rel, documents)
            if not documents:
                # Infrastructure files may carry an identity-only comment marker.
                artifact = parse_source_identity(text, suffix)
            if artifact is None and not candidates and "amark-" in text:
                note(
                    "amark- keys present but no artifact extracted "
                    f"(malformed YAML or not a top-level mapping?): {rel}"
                )
        elif suffix == ".json":
            artifact = parse_json_identity(text)
            if artifact is None and "amark-" in text:
                note(
                    "amark- keys present but no artifact extracted "
                    f"(malformed JSON or not an object?): {rel}"
                )
        else:
            artifact = parse_source_identity(text, suffix)
            if artifact is None and "amark:id" in text.lower():
                note(
                    "amark:id text present but not a declaration "
                    f"(not inside a host-language comment, or bad characters in "
                    f"the id?): {rel}"
                )

        if artifact is not None:
            candidates.append((rel, artifact))
        for source, artifact in candidates:
            if isinstance(artifact.get("id"), str):
                artifact["id"] = normalize_id(artifact["id"])
            if isinstance(artifact.get("kind"), str):
                artifact["kind"] = normalize_name(artifact["kind"])
            links = artifact.get("links")
            if isinstance(links, list):
                # Preserve malformed input for validation; canonicalize valid links
                # and keep one of each (spec 3.4: duplicates are a single link).
                canonical_links: List[Any] = []
                seen_links = set()
                for link in links:
                    pair = parse_link(link)
                    if pair is None:
                        canonical_links.append(link)
                    elif pair not in seen_links:
                        seen_links.add(pair)
                        canonical_links.append(f"{pair[0]}:{pair[1]}")
                artifact["links"] = canonical_links
            artifact["source"] = source

            # Machine-written declarations are excluded from discovery by default
            # (spec Section 3.11). Without this a consumer reads back what it just
            # wrote: generating an architecture document into a repository changes
            # the artifact count of the next scan of that same repository, so the
            # same command on unchanged sources gives two different answers.
            generated_by = artifact.get("attributes", {}).get("generated-by")
            if not include_generated and isinstance(generated_by, str) and generated_by.strip():
                note(f"excluded (generated by "
                     f"{(artifact['attributes'])['generated-by']}): {source}")
                continue

            artifacts.append(artifact)

    return artifacts


def validate_artifacts(
    artifacts: List[Dict[str, Any]], require_definitions: bool = True
) -> List[str]:
    """Return errors that make a corpus non-conforming (spec section 8.4).

    Errors: an extracted artifact with no id; an id that violates the grammar;
    an id that has no definition (no `kind` anywhere); and an id collision (two or
    more definitions of the same canonical id). Identity declarations (source
    markers with no kind) are not errors on their own - they are partial artifacts
    merged with a definition of the same id (spec section 8.3).

    A single repository is not a complete corpus: its marker's definition may live
    in another repository. Pass `require_definitions=False` there and report
    `find_undefined_ids()` as warnings instead.
    """
    errors: List[str] = []
    definitions: Dict[str, List[str]] = {}
    all_ids: Dict[str, str] = {}
    grammar_checked: set = set()

    for artifact in artifacts:
        raw_id = artifact.get("id", "")
        artifact_id = normalize_id(raw_id)
        source = artifact.get("source", "unknown")
        if not isinstance(raw_id, str):
            errors.append(f"amark-id must be a string in {source}")
        if not artifact_id:
            errors.append(f"missing id in {source}")
            continue
        all_ids.setdefault(artifact_id, source)
        if artifact_id not in grammar_checked:
            grammar_checked.add(artifact_id)
            if not ID_GRAMMAR.match(artifact_id):
                errors.append(f"invalid id {raw_id!r} in {source}")
        links = artifact.get("links")
        if links is not None and not isinstance(links, list):
            errors.append(f"amark-links must be a list in {source}")
        elif isinstance(links, list):
            for index, link in enumerate(links, 1):
                pair = parse_link(link)
                if pair is None:
                    errors.append(f"invalid link {index} in {source}: expected relation:TARGET "
                                  "or a single-entry string mapping")
                else:
                    relation, target = pair
                    if not (NAME_GRAMMAR.fullmatch(relation) or is_namespaced_name(relation)):
                        errors.append(f"invalid relationship {relation!r} in {source}")
                    if not ID_GRAMMAR.fullmatch(target):
                        errors.append(f"invalid link target {target!r} in {source}")
        kind = artifact.get("kind", "")
        if not isinstance(kind, str):
            errors.append(f"amark-kind must be a string in {source}")
        if normalize_name(kind):
            definitions.setdefault(artifact_id, []).append(source)

    sources_seen = {a.get("source") for a in artifacts if isinstance(a.get("source"), str)}
    for source in sorted(sources_seen):
        if "#" not in source and any(other.startswith(source + "#") for other in sources_seen):
            errors.append(f"both amark-id and amark-artifacts at the top of {source}")

    for artifact_id in sorted(all_ids):
        # Count distinct source files: one physical definition listed twice (e.g. an
        # absent `source` defaulting to the same string) is not a collision.
        sources = sorted(set(definitions.get(artifact_id, [])))
        if not sources:
            if require_definitions:
                errors.append(f"missing kind for {artifact_id} in {all_ids[artifact_id]}")
        elif len(sources) > 1:
            errors.append(f"id collision: {artifact_id} defined in {', '.join(sources)}")

    return errors


def find_undefined_ids(artifacts: List[Dict[str, Any]]) -> List[str]:
    """Return one warning per id that no artifact gives a `kind` (spec section 8.4)."""
    first_source: Dict[str, str] = {}
    defined: set = set()
    for artifact in artifacts:
        artifact_id = normalize_id(artifact.get("id", ""))
        if not artifact_id:
            continue
        first_source.setdefault(artifact_id, artifact.get("source", "unknown"))
        kind = artifact.get("kind", "")
        if isinstance(kind, str) and normalize_name(kind):
            defined.add(artifact_id)
    return [
        f"missing kind for {artifact_id} in {first_source[artifact_id]} "
        "(define it here or in another repository)"
        for artifact_id in sorted(first_source)
        if artifact_id not in defined
    ]


def parse_link(link: Any) -> Optional[Tuple[str, str]]:
    """Parse exactly one of the two link forms in spec Section 5.4."""
    if isinstance(link, str) and ":" in link:
        relation, target = link.split(":", 1)
    elif isinstance(link, dict) and len(link) == 1:
        relation, target = next(iter(link.items()))
        if not isinstance(relation, str) or not isinstance(target, str):
            return None
    else:
        return None
    relation, target = normalize_name(relation), normalize_id(target)
    return (relation, target) if relation and target else None


def iter_links(links: Any) -> Iterator[Tuple[str, str]]:
    """Yield (relation, target) pairs from either link form.

    A link is either the string ``relation:TARGET`` or the mapping
    ``{relation: target}``. Relations are canonicalized lower-case, targets
    canonicalized upper-case.
    """
    if not isinstance(links, list):
        return
    seen = set()
    for link in links:
        pair = parse_link(link)
        if pair is not None and pair not in seen:
            seen.add(pair)
            yield pair


def find_name_warnings(artifacts: List[Dict[str, Any]]) -> List[str]:
    """Return one warning per kind/relationship that is neither registered nor
    namespaced (spec section 9.3). Consumers accept such names as opaque, so these
    are producer-conformance warnings, not errors (promoted under strict mode)."""
    warnings: List[str] = []
    for artifact in artifacts:
        artifact_id = normalize_id(artifact.get("id", "")) or "?"
        source = artifact.get("source", "unknown")
        kind = normalize_name(artifact.get("kind", ""))
        if kind and kind not in REGISTERED_KINDS and not is_namespaced_name(kind):
            warnings.append(
                f"{artifact_id} uses unregistered, non-namespaced kind {kind!r} in {source}"
            )
        seen: set = set()
        for relation, _target in iter_links(artifact.get("links", [])):
            if relation in seen:
                continue
            seen.add(relation)
            if relation not in REGISTERED_RELATIONSHIPS and not is_namespaced_name(relation):
                warnings.append(
                    f"{artifact_id} uses unregistered, non-namespaced relationship "
                    f"{relation!r} in {source}"
                )
    return warnings


def find_attribute_warnings(artifacts: List[Dict[str, Any]]) -> List[str]:
    """Producer-conformance warnings for the registered optional fields.

    `amark-text`, `amark-owner`, and `amark-technology` must be strings (spec
    3.7/3.8/3.10); a present `amark-lifecycle` should carry a registered value
    (spec 3.9) - unregistered values are accepted as opaque but warned about,
    like unregistered names.
    """
    warnings: List[str] = []
    for artifact in artifacts:
        artifact_id = normalize_id(artifact.get("id", "")) or "?"
        source = artifact.get("source", "unknown")
        attributes = artifact.get("attributes") or {}
        for field in ("text", "owner", "technology", "generated-by"):
            value = attributes.get(field)
            if field in attributes and not isinstance(value, str):
                warnings.append(
                    f"{artifact_id} has non-string amark-{field} in {source}"
                )
            elif field == "owner" and isinstance(value, str) and not value.strip():
                warnings.append(f"{artifact_id} has empty amark-owner in {source}")
        lifecycle = attributes.get("lifecycle")
        if "lifecycle" in attributes:
            if not isinstance(lifecycle, str):
                warnings.append(
                    f"{artifact_id} has non-string amark-lifecycle in {source}"
                )
            elif normalize_name(lifecycle) not in REGISTERED_LIFECYCLES:
                warnings.append(
                    f"{artifact_id} uses unregistered lifecycle {lifecycle!r} in {source}"
                )
    return warnings


def find_dangling_links(artifacts: List[Dict[str, Any]]) -> List[str]:
    """Return one message per link that targets an id no artifact defines.

    Within a single repository this is expected for external/catalog ids defined
    elsewhere, so callers treat these as warnings by default. Across a merged
    global index every target should resolve, so they can be promoted to errors.
    """
    defined = {normalize_id(a.get("id", "")) for a in artifacts if a.get("id")}
    warnings: List[str] = []
    for artifact in artifacts:
        artifact_id = normalize_id(artifact.get("id", ""))
        source = artifact.get("source", "unknown")
        seen = set()
        for relation, target in iter_links(artifact.get("links", [])):
            if target and target not in defined and target not in seen:
                seen.add(target)
                warnings.append(
                    f"{artifact_id or '?'} links to undefined id {target} ({relation}) in {source}"
                )
    return warnings
