"""Utilities for locating a named function in JavaScript source code."""

import re


def mask_non_code(source):
    masked = list(source)
    contexts = [["code", 0]]
    index = 0

    def hide(start, finish):
        masked[start:finish] = (
            "\n" if character == "\n" else " "
            for character in source[start:finish]
        )

    while index < len(source):
        context = contexts[-1]
        kind = context[0]

        if kind == "template":
            if source[index] == "\\":
                finish = min(index + 2, len(source))
                hide(index, finish)
                index = finish
            elif source[index] == "`":
                hide(index, index + 1)
                contexts.pop()
                index += 1
            elif source.startswith("${", index):
                hide(index, index + 1)
                contexts.append(["template_expression", 1])
                index += 2
            else:
                hide(index, index + 1)
                index += 1
            continue

        if source.startswith("//", index):
            finish = source.find("\n", index + 2)
            if finish == -1:
                finish = len(source)
            hide(index, finish)
            index = finish
            continue

        if source.startswith("/*", index):
            finish = source.find("*/", index + 2)
            if finish == -1:
                raise RuntimeError("unterminated JavaScript block comment")
            finish += 2
            hide(index, finish)
            index = finish
            continue

        if source[index] in ("'", '"'):
            quote = source[index]
            start = index
            index += 1
            while index < len(source):
                if source[index] == "\\":
                    index = min(index + 2, len(source))
                elif source[index] == quote:
                    index += 1
                    break
                elif source[index] in ("\n", "\r"):
                    raise RuntimeError("unterminated JavaScript string")
                else:
                    index += 1
            else:
                raise RuntimeError("unterminated JavaScript string")
            hide(start, index)
            continue

        if source[index] == "`":
            hide(index, index + 1)
            contexts.append(["template", 0])
            index += 1
            continue

        if kind == "template_expression":
            if source[index] == "{":
                context[1] += 1
            elif source[index] == "}":
                context[1] -= 1
                if context[1] == 0:
                    contexts.pop()

        index += 1

    if len(contexts) != 1:
        raise RuntimeError("unterminated JavaScript template literal")

    return "".join(masked)


def find_function(source, name):
    masked = mask_non_code(source)
    pattern = re.compile(
        rf"\bfunction\s+{re.escape(name)}\s*\(\s*\)\s*\{{"
    )
    matches = list(pattern.finditer(masked))
    if len(matches) != 1:
        raise RuntimeError(
            f"expected exactly one {name} function, found {len(matches)}"
        )

    match = matches[0]
    opening_brace = masked.rfind("{", match.start(), match.end())
    depth = 0
    finish = None
    for index in range(opening_brace, len(masked)):
        if masked[index] == "{":
            depth += 1
        elif masked[index] == "}":
            depth -= 1
            if depth == 0:
                finish = index + 1
                break
    if finish is None:
        raise RuntimeError(f"unterminated {name} function")

    return match.start(), finish
