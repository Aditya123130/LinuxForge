"""Strict, bounded YAML loading for experiment definitions (CORE-001, NEG-02).

Rules (all fail closed with DefinitionError):
* document size <= MAX_BYTES, UTF-8 only, exactly one document;
* only the YAML core tags str/int/float/bool/null/seq/map (``!!python/...``, timestamps,
  binary, sets and custom tags are rejected before construction);
* no anchors or aliases (prevents alias-expansion attacks);
* no duplicate mapping keys; keys must be strings;
* nesting depth <= MAX_DEPTH and total nodes <= MAX_NODES.
Construction uses ``yaml.SafeLoader`` only; nothing is ever executed or imported.
"""

from __future__ import annotations

from typing import Any

import yaml

from linuxforge.core.errors import DefinitionError

MAX_BYTES = 64 * 1024
MAX_DEPTH = 12
MAX_NODES = 4000

_ALLOWED_TAGS = frozenset(
    {
        "tag:yaml.org,2002:str",
        "tag:yaml.org,2002:int",
        "tag:yaml.org,2002:float",
        "tag:yaml.org,2002:bool",
        "tag:yaml.org,2002:null",
        "tag:yaml.org,2002:seq",
        "tag:yaml.org,2002:map",
    }
)


def _walk(node: yaml.Node, depth: int, seen: set[int], counter: list[int], source: str) -> None:
    if depth > MAX_DEPTH:
        raise DefinitionError(f"nesting deeper than {MAX_DEPTH} levels", source)
    if id(node) in seen:
        raise DefinitionError("YAML anchors/aliases are not allowed", source)
    seen.add(id(node))
    counter[0] += 1
    if counter[0] > MAX_NODES:
        raise DefinitionError(f"more than {MAX_NODES} YAML nodes", source)
    if node.tag not in _ALLOWED_TAGS:
        raise DefinitionError(f"YAML tag {node.tag!r} is not allowed (line {node.start_mark.line + 1})", source)
    if isinstance(node, yaml.MappingNode):
        keys: set[str] = set()
        for key_node, value_node in node.value:
            if not isinstance(key_node, yaml.ScalarNode) or key_node.tag != "tag:yaml.org,2002:str":
                raise DefinitionError(f"mapping keys must be strings (line {key_node.start_mark.line + 1})", source)
            if key_node.value in keys:
                raise DefinitionError(f"duplicate key {key_node.value!r} (line {key_node.start_mark.line + 1})", source)
            keys.add(key_node.value)
            _walk(key_node, depth + 1, seen, counter, source)
            _walk(value_node, depth + 1, seen, counter, source)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            _walk(item, depth + 1, seen, counter, source)


def _check_event_depth(text: str, source: str) -> None:
    """Bound nesting on the event stream before composition.

    PyYAML's composer is recursive, so a small but deeply nested document (e.g. 30 000 ``[``) would
    raise RecursionError before ``_walk`` runs (D1-DEF-006). The parser itself is iterative.
    """
    depth = 0
    for event in yaml.parse(text, Loader=yaml.SafeLoader):
        if isinstance(event, (yaml.SequenceStartEvent, yaml.MappingStartEvent)):
            depth += 1
            if depth > MAX_DEPTH:
                raise DefinitionError(f"nesting deeper than {MAX_DEPTH} levels", source)
        elif isinstance(event, (yaml.SequenceEndEvent, yaml.MappingEndEvent)):
            depth -= 1


def load_strict(data: bytes, source: str = "<input>") -> Any:
    """Parse one YAML document under the rules above and return plain Python data."""
    if len(data) > MAX_BYTES:
        raise DefinitionError(f"document larger than {MAX_BYTES} bytes", source)
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise DefinitionError("document is not valid UTF-8", source) from exc
    try:
        _check_event_depth(text, source)
    except yaml.YAMLError as exc:
        raise _malformed(exc, source) from exc
    loader = yaml.SafeLoader(text)
    try:
        node = loader.get_single_node()
        if node is None:
            raise DefinitionError("document is empty", source)
        _walk(node, 0, set(), [0], source)
        return loader.construct_document(node)
    except yaml.YAMLError as exc:
        raise _malformed(exc, source) from exc
    finally:
        loader.dispose()


def _malformed(exc: yaml.YAMLError, source: str) -> DefinitionError:
    mark = getattr(exc, "problem_mark", None)
    where = f" (line {mark.line + 1})" if mark is not None else ""
    problem = getattr(exc, "problem", None) or exc.__class__.__name__
    return DefinitionError(f"malformed YAML: {problem}{where}", source)
