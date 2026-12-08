#!/usr/bin/env python3
"""Minimal Less compiler for this project: imports, variables, mixins(), nesting."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "style.less"
OUT = ROOT / "style.css"


def read_less(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    out = []
    for line in text.splitlines():
        m = re.match(r'\s*@import\s+"([^"]+)";?\s*$', line)
        if m:
            rel = m.group(1)
            if not rel.endswith(".less"):
                rel += ".less"
            imported = (path.parent / rel).resolve()
            out.append(read_less(imported))
        else:
            out.append(line)
    return "\n".join(out) + "\n"


def strip_comments(src: str) -> str:
    src = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    lines = []
    for line in src.splitlines():
        if line.strip().startswith("//"):
            continue
        lines.append(line)
    return "\n".join(lines)


def extract_variables(src: str):
    vars_ = {}
    rest = []
    for line in src.splitlines():
        m = re.match(r"^(@[\w-]+):\s*(.+?);\s*$", line.strip())
        if m and not line.strip().startswith("@media") and not line.strip().startswith("@import"):
            vars_[m.group(1)] = m.group(2).strip()
        else:
            rest.append(line)
    # resolve vars in vars
    for _ in range(5):
        for k, v in list(vars_.items()):
            vars_[k] = replace_vars(v, vars_)
    return vars_, "\n".join(rest)


def replace_vars(text: str, vars_):
    def repl(m):
        name = m.group(0)
        return vars_.get(name, name)
    return re.sub(r"@[\w-]+", repl, text)


def extract_mixins(src: str):
    mixins = {}
    pattern = re.compile(r"^(\.[\w-]+)\(\)\s*\{", re.M)

    def find_block_end(s, start_brace):
        depth = 0
        i = start_brace
        while i < len(s):
            if s[i] == "{":
                depth += 1
            elif s[i] == "}":
                depth -= 1
                if depth == 0:
                    return i
            i += 1
        return -1

    while True:
        m = pattern.search(src)
        if not m:
            break
        brace = src.find("{", m.start())
        end = find_block_end(src, brace)
        body = src[brace + 1 : end]
        mixins[m.group(1)] = body.strip()
        src = src[: m.start()] + src[end + 1 :]
    return mixins, src


def expand_mixin_calls(src: str, mixins: dict) -> str:
    for name, body in mixins.items():
        src = re.sub(re.escape(name) + r"\(\);?", body, src)
    return src


def tokenize_rules(src: str):
    """Expand nested CSS/Less into flat rules."""
    src = src.strip()
    rules = []

    def parse_block(text, parent_selectors):
        i = 0
        n = len(text)
        buf = ""
        while i < n:
            ch = text[i]
            if ch == "{":
                selector = buf.strip()
                buf = ""
                depth = 1
                i += 1
                start = i
                while i < n and depth:
                    if text[i] == "{":
                        depth += 1
                    elif text[i] == "}":
                        depth -= 1
                    i += 1
                inner = text[start : i - 1]
                combined = combine(parent_selectors, selector)
                decls, nested = split_decls_and_nested(inner)
                if decls.strip():
                    rules.append((combined, decls.strip()))
                parse_block(nested, combined)
                continue
            buf += ch
            i += 1
        leftover = buf.strip()
        if leftover and parent_selectors:
            rules.append((parent_selectors, leftover))

    def combine(parents, selector):
        if not parents:
            return selector
        parts = []
        for p in split_selectors(parents):
            for s in split_selectors(selector):
                if s.startswith("&"):
                    parts.append(p + s[1:])
                elif s.startswith("@media"):
                    parts.append(s)
                else:
                    parts.append(p + " " + s)
        return ",\n".join(parts)

    def split_selectors(sel):
        # don't split @media
        if sel.strip().startswith("@media"):
            return [sel.strip()]
        return [s.strip() for s in sel.split(",") if s.strip()]

    def split_decls_and_nested(inner):
        decls = []
        nested_parts = []
        i = 0
        n = len(inner)
        buf = ""
        while i < n:
            if inner[i] == "{":
                # selector was in buf; this is nested
                depth = 1
                j = i + 1
                while j < n and depth:
                    if inner[j] == "{":
                        depth += 1
                    elif inner[j] == "}":
                        depth -= 1
                    j += 1
                nested_parts.append(buf + inner[i:j])
                buf = ""
                i = j
                continue
            buf += inner[i]
            i += 1
        # remaining buf is declarations
        decls_text = buf
        return decls_text, "".join(nested_parts)

    parse_block(text, "")
    return rules


def split_decls_and_nested(inner):
    pass


def nest_expand(src: str) -> str:
    # wrap in fake root so parser can handle top-level
    rules = []

    def parse(text, parents):
        i = 0
        n = len(text)
        buf = []
        while i < n:
            ch = text[i]
            if ch == "{":
                selector = "".join(buf).strip()
                buf = []
                depth = 1
                i += 1
                start = i
                while i < n and depth:
                    if text[i] == "{":
                        depth += 1
                    elif text[i] == "}":
                        depth -= 1
                    i += 1
                inner = text[start : i - 1]
                combined = combine_sel(parents, selector)
                decls, nested = extract_inner(inner)
                if combined.startswith("@media"):
                    # media query: parse inner with empty parent, wrap later
                    inner_rules = []
                    collect = []
                    parse_media(inner, collect)
                    rules.append(("__MEDIA__" + combined, collect))
                else:
                    if decls.strip():
                        rules.append((combined, normalize_decls(decls)))
                    parse(nested, combined)
                continue
            buf.append(ch)
            i += 1

    def parse_media(inner, collect):
        # reuse parse into collect
        local = []
        def p(text, parents):
            i = 0
            n = len(text)
            buf = []
            while i < n:
                ch = text[i]
                if ch == "{":
                    selector = "".join(buf).strip()
                    buf = []
                    depth = 1
                    i += 1
                    start = i
                    while i < n and depth:
                        if text[i] == "{":
                            depth += 1
                        elif text[i] == "}":
                            depth -= 1
                        i += 1
                    block = text[start : i - 1]
                    combined = combine_sel(parents, selector)
                    decls, nested = extract_inner(block)
                    if decls.strip():
                        local.append((combined, normalize_decls(decls)))
                    p(nested, combined)
                    continue
                buf.append(ch)
                i += 1
        p(inner, "")
        collect.extend(local)

    def combine_sel(parents, selector):
        if not parents:
            return selector
        out = []
        for p in split_sel(parents):
            for s in split_sel(selector):
                if "&" in s:
                    out.append(s.replace("&", p))
                else:
                    out.append(p + " " + s)
        return ", ".join(out)

    def split_sel(sel):
        return [x.strip() for x in sel.split(",") if x.strip()]

    def extract_inner(inner):
        decls = []
        nested = []
        i = 0
        n = len(inner)
        buf = []
        while i < n:
            if inner[i] == "{":
                depth = 1
                j = i + 1
                while j < n and depth:
                    if inner[j] == "{":
                        depth += 1
                    elif inner[j] == "}":
                        depth -= 1
                    j += 1
                sofar = "".join(buf)
                last_semi = sofar.rfind(";")
                if last_semi >= 0:
                    decls.append(sofar[: last_semi + 1])
                    selector_part = sofar[last_semi + 1 :]
                else:
                    selector_part = sofar
                nested.append(selector_part + inner[i:j])
                buf = []
                i = j
                continue
            buf.append(inner[i])
            i += 1
        decls.append("".join(buf))
        return "".join(decls), "".join(nested)

    def normalize_decls(d):
        lines = []
        for part in d.split(";"):
            part = part.strip()
            if part:
                lines.append("    " + part + ";")
        return "\n".join(lines)

    parse(src, "")
    chunks = []
    for sel, body in rules:
        if sel.startswith("__MEDIA__"):
            mq = sel[len("__MEDIA__") :]
            inner_css = []
            for s, d in body:
                inner_css.append(f"  {s} {{\n{indent(d, 2)}\n  }}")
            chunks.append(f"{mq} {{\n" + "\n\n".join(inner_css) + "\n}")
        else:
            chunks.append(f"{sel} {{\n{body}\n}}")
    return "\n\n".join(chunks) + "\n"


def indent(text, spaces):
    pad = " " * spaces
    return "\n".join(pad + line if line.strip() else line for line in text.splitlines())


def main():
    src = read_less(ENTRY)
    src = strip_comments(src)
    vars_, src = extract_variables(src)
    mixins, src = extract_mixins(src)
    src = expand_mixin_calls(src, mixins)
    src = replace_vars(src, vars_)
    # leftover mixin defs with params like .laptop(@rules) — drop them
    src = re.sub(r"\.(laptop|tablet|phone)\(@rules\)\s*\{.*?\n\}", "", src, flags=re.S)
    css = nest_expand(src)
    OUT.write_text(css, encoding="utf-8")
    print(f"Wrote {OUT} ({len(css)} bytes)")


if __name__ == "__main__":
    main()
