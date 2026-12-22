#!/usr/bin/env python3
"""NM-012 for declared TS/JS function names only; must not import tree-sitter.

Data, type and accessor names go to the name judge and review: no pattern separates
an established field such as `createdBy` from a coined one.
"""

from __future__ import annotations

import re

CAMEL_TRAILING_PREPOSITION = re.compile(
    r"(?P<head>.*[a-z0-9])(?P<preposition>For|Of|By|With|From|To|In|On|At)$"
)
SNAKE_TRAILING_PREPOSITION = re.compile(
    r"(?P<head>.*[A-Za-z0-9])_(?P<preposition>for|of|by|with|from|to|in|on|at)$",
    re.IGNORECASE,
)
LAST_WORD = re.compile(r"([A-Za-z][a-z0-9]*|[A-Z0-9]+)$")

FUNCTION_DECLARATIONS = {
    "function_declaration",
    "generator_function_declaration",
    "method_definition",
    "method_signature",
    "abstract_method_signature",
}
FUNCTION_HOLDERS = {"variable_declarator", "public_field_definition", "field_definition"}
NM_012_DECLARATION_TYPES = FUNCTION_DECLARATIONS | FUNCTION_HOLDERS
FUNCTION_VALUES = {"arrow_function", "function_expression", "function", "generator_function"}
NAME_FIELDS = ("name", "property")
NAME_NODE_TYPES = {"identifier", "property_identifier", "private_property_identifier"}
ACCESSOR_KEYWORDS = {"get", "set"}

NATIVESCRIPT_PAGE_EVENT = re.compile(r"(?:on)?navigat(?:ing|ed)(?:To|From)$", re.IGNORECASE)

PARTICLE_PREPOSITIONS = {"in", "on"}
PHRASAL_VERBS = {
    "sign", "log", "opt", "plug", "check", "add", "turn", "switch", "zoom",
    "built", "drop", "walk", "is",
}


def check_declaration_name(node, file_path: str) -> list[str]:
    if not _declares_function(node):
        return []
    name_node = _declared_name_node(node)
    if name_node is None:
        return []
    name = name_node.text.decode("utf-8", errors="replace")
    preposition = trailing_preposition(name)
    if preposition is None:
        return []
    line = name_node.start_point[0] + 1
    return [
        f"{file_path}:{line} — NM-012: `{name}` ends in the preposition "
        f"`{preposition}`; drop it and let the arguments carry the meaning"
    ]


def trailing_preposition(name: str) -> str | None:
    match = CAMEL_TRAILING_PREPOSITION.match(name) or SNAKE_TRAILING_PREPOSITION.match(name)
    if match is None or NATIVESCRIPT_PAGE_EVENT.match(name):
        return None
    preposition = match.group("preposition")
    if _is_particle(preposition, _last_word(match.group("head"))):
        return None
    return preposition


def _declares_function(node) -> bool:
    if node.type in FUNCTION_DECLARATIONS:
        return not any(child.type in ACCESSOR_KEYWORDS for child in node.children)
    value = node.child_by_field_name("value")
    return value is not None and value.type in FUNCTION_VALUES


def _declared_name_node(node):
    for field in NAME_FIELDS:
        name_node = node.child_by_field_name(field)
        if name_node is not None:
            return name_node if name_node.type in NAME_NODE_TYPES else None
    return None


def _last_word(head: str) -> str:
    snake_word = head.rsplit("_", 1)[-1]
    match = LAST_WORD.search(snake_word)
    return (match.group(1) if match else snake_word).lower()


def _is_particle(preposition: str, last_word: str) -> bool:
    if preposition.lower() not in PARTICLE_PREPOSITIONS:
        return False
    return last_word in PHRASAL_VERBS or last_word.endswith("ed")
