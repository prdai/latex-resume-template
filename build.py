#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "jinja2>=3.1,<4",
#   "pyyaml>=6.0,<7",
# ]
# ///
"""Render a YAML resume into LaTeX and optionally compile it to PDF."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import jinja2
import yaml

REPO_ROOT = Path(__file__).resolve().parent
TEMPLATE_DIR = REPO_ROOT / "templates"
TEMPLATE_NAME = "resume.tex.j2"
DEFAULT_INPUT = REPO_ROOT / "resume.yaml"
DEFAULT_OUTPUT = REPO_ROOT / "resume.tex"
EXAMPLE_INPUT = REPO_ROOT / "resume.example.yaml"
EXAMPLE_OUTPUT = REPO_ROOT / "template.tex"

LATEX_ENGINES = ("tectonic", "pdflatex", "xelatex", "lualatex")

SECTION_TITLES: dict[str, str] = {
    "experience": "Experience",
    "education": "Education",
    "projects": "Projects",
    "certifications": "Certifications",
    "honors_and_awards": "Honors and Awards",
    "publications": "Publications",
    "volunteer": "Volunteer",
    "referees": "Referees",
}
DEFAULT_SECTION_ORDER = tuple(SECTION_TITLES.keys())

LATEX_ESCAPE_MAP: dict[str, str] = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "&": r"\&",
    "#": r"\#",
    "%": r"\%",
    "_": r"\_",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
    "|": r"\textbar{}",
}
LATEX_ESCAPE_RE = re.compile("|".join(re.escape(k) for k in LATEX_ESCAPE_MAP))


def escape_latex(value: object) -> str:
    return LATEX_ESCAPE_RE.sub(lambda m: LATEX_ESCAPE_MAP[m.group(0)], str(value))


def escape_latex_line(value: object) -> str:
    escaped = escape_latex(value)
    # Bracing a leading '[' stops LaTeX's '\\' from parsing it as an optional spacing argument.
    return f"{{{escaped}}}" if escaped.startswith("[") else escaped


def escape_url(value: object) -> str:
    # hyperref handles '_', '&', '~' natively inside \href; only '%', '#', and braces break TeX parsing.
    text = str(value)
    return (
        text.replace("\\", r"\textbackslash{}")
        .replace("%", r"\%")
        .replace("#", r"\#")
        .replace("{", r"\{")
        .replace("}", r"\}")
    )


def _normalize_links(raw: Any, context: str) -> list[dict[str, str]]:
    if not raw:
        return []
    if not isinstance(raw, list):
        raise TypeError(f"{context} must be a list of {{label, url}} entries")
    links: list[dict[str, str]] = []
    for idx, entry in enumerate(raw):
        if not isinstance(entry, dict) or not entry.get("label"):
            raise ValueError(f"{context}[{idx}] must be a mapping with a 'label' key")
        item: dict[str, str] = {"label": str(entry["label"])}
        if entry.get("url"):
            item["url"] = str(entry["url"])
        links.append(item)
    return links


def _normalize_referee(entry: Any, idx: int) -> dict[str, Any]:
    if not isinstance(entry, dict) or not entry.get("name"):
        raise ValueError(f"referees[{idx}] must be a mapping with a 'name' key")
    contacts: list[dict[str, str]] = []
    if entry.get("email"):
        email = str(entry["email"])
        contacts.append({"label": "Email", "value": email, "url": f"mailto:{email}"})
    if entry.get("telephone"):
        contacts.append({"label": "Telephone", "value": str(entry["telephone"])})
    if entry.get("mobile"):
        contacts.append({"label": "Mobile", "value": str(entry["mobile"])})
    for extra in entry.get("contacts") or []:
        if not isinstance(extra, dict) or not extra.get("label") or not extra.get("value"):
            raise ValueError(f"referees[{idx}].contacts items require 'label' and 'value'")
        contact = {"label": str(extra["label"]), "value": str(extra["value"])}
        if extra.get("url"):
            contact["url"] = str(extra["url"])
        contacts.append(contact)
    raw_lines = entry.get("lines") or []
    if not isinstance(raw_lines, list):
        raise TypeError(f"referees[{idx}].lines must be a list of strings")
    return {
        "name": str(entry["name"]),
        "lines": [str(line) for line in raw_lines],
        "contacts": contacts,
    }


def _normalize_section(kind: str, raw: Any) -> dict[str, Any] | None:
    if not raw:
        return None

    title = SECTION_TITLES[kind]
    link: dict[str, str] | None = None
    items: Any

    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict):
        if raw.get("title"):
            title = str(raw["title"])
        raw_link = raw.get("link")
        if raw_link:
            if not isinstance(raw_link, dict) or not raw_link.get("label") or not raw_link.get("url"):
                raise ValueError(f"{kind}.link must be a mapping with 'label' and 'url'")
            link = {"label": str(raw_link["label"]), "url": str(raw_link["url"])}
        items = raw.get("items") or []
    else:
        raise TypeError(f"Section '{kind}' must be a list or a mapping with 'items'")

    if not isinstance(items, list):
        raise TypeError(f"Section '{kind}.items' must be a list")
    if not items:
        return None

    if kind == "referees":
        normalized_items = [_normalize_referee(item, idx) for idx, item in enumerate(items)]
    else:
        normalized_items = items

    return {"kind": kind, "title": title, "link": link, "entries": normalized_items}


def load_resume(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(
            f"Resume data file not found: {path}\n"
            f"Copy {EXAMPLE_INPUT.name} to {DEFAULT_INPUT.name}, or pass --example to build {EXAMPLE_OUTPUT.name}."
        )
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid YAML in {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise TypeError(f"Expected a YAML mapping at the root of {path}")

    raw_header = raw.get("header")
    if not isinstance(raw_header, dict) or not raw_header.get("name"):
        raise ValueError(f"{path} must define 'header.name'")

    header = {
        "name": str(raw_header["name"]),
        "links": _normalize_links(raw_header.get("links"), "header.links"),
    }

    order = raw.get("section_order") or list(DEFAULT_SECTION_ORDER)
    if not isinstance(order, list):
        raise TypeError("section_order must be a list of section names")
    unknown = [name for name in order if name not in SECTION_TITLES]
    if unknown:
        valid = ", ".join(DEFAULT_SECTION_ORDER)
        raise ValueError(f"Unknown section(s) in section_order: {', '.join(unknown)}. Valid: {valid}")

    sections: list[dict[str, Any]] = []
    for kind in order:
        section = _normalize_section(kind, raw.get(kind))
        if section is not None:
            sections.append(section)

    return {"header": header, "sections": sections}


def create_jinja_env(template_dir: Path = TEMPLATE_DIR) -> jinja2.Environment:
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(template_dir)),
        block_start_string="<%",
        block_end_string="%>",
        variable_start_string="<<",
        variable_end_string=">>",
        comment_start_string="<#",
        comment_end_string="#>",
        autoescape=False,
        trim_blocks=False,
        lstrip_blocks=False,
        keep_trailing_newline=True,
    )
    env.filters["tex"] = escape_latex
    env.filters["tex_line"] = escape_latex_line
    env.filters["tex_brace"] = escape_latex_line
    env.filters["url"] = escape_url
    return env


def render_tex(data: dict[str, Any], template_dir: Path = TEMPLATE_DIR) -> str:
    env = create_jinja_env(template_dir)
    template = env.get_template(TEMPLATE_NAME)
    return template.render(**data)


def find_engine(preferred: str | None = None) -> str:
    if preferred:
        if shutil.which(preferred) is None:
            raise RuntimeError(
                f"Requested LaTeX engine '{preferred}' was not found on PATH. "
                f"Install it or pass --tex-only to skip PDF compilation."
            )
        return preferred
    for engine in LATEX_ENGINES:
        if shutil.which(engine) is not None:
            return engine
    raise RuntimeError(
        f"No LaTeX engine found on PATH (tried: {', '.join(LATEX_ENGINES)}). "
        f"Install tectonic or TeX Live, or pass --tex-only."
    )


def compile_pdf(tex_path: Path, engine: str) -> Path:
    out_dir = tex_path.parent
    if engine == "tectonic":
        cmd = [engine, "-o", str(out_dir), str(tex_path)]
    else:
        cmd = [engine, "-interaction=nonstopmode", "-halt-on-error", f"-output-directory={out_dir}", str(tex_path)]

    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        details = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"{engine} failed compiling {tex_path} (exit {result.returncode}):\n{details}")
    return tex_path.with_suffix(".pdf")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render a YAML resume to LaTeX and PDF.")
    parser.add_argument(
        "-i",
        "--input",
        type=Path,
        help="Input YAML file (default: resume.yaml, or resume.example.yaml with --example).",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output .tex file (default: <input-stem>.tex, or template.tex with --example).",
    )
    parser.add_argument(
        "--example",
        action="store_true",
        help="Build template.tex and template.pdf from resume.example.yaml.",
    )
    parser.add_argument(
        "--tex-only",
        action="store_true",
        help="Generate the .tex file without compiling a PDF.",
    )
    parser.add_argument(
        "--engine",
        choices=LATEX_ENGINES,
        help="LaTeX engine to use (default: first available on PATH).",
    )
    return parser.parse_args(argv)


def resolve_paths(args: argparse.Namespace) -> tuple[Path, Path]:
    if args.example:
        input_path = args.input or EXAMPLE_INPUT
        output_path = args.output or EXAMPLE_OUTPUT
        return input_path, output_path
    input_path = args.input or DEFAULT_INPUT
    output_path = args.output or input_path.with_suffix(".tex")
    return input_path, output_path


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    input_path, output_path = resolve_paths(args)

    try:
        data = load_resume(input_path)
        rendered = render_tex(data)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered, encoding="utf-8")
        print(f"Wrote {output_path}")

        if args.tex_only:
            return 0

        engine = find_engine(args.engine)
        pdf_path = compile_pdf(output_path, engine)
        print(f"Built {pdf_path} with {engine}")
        return 0
    except (FileNotFoundError, TypeError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
