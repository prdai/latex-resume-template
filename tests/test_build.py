from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

import build


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Reduced p99 latency by 40%", r"Reduced p99 latency by 40\%"),
        ("R&D & Infrastructure", r"R\&D \& Infrastructure"),
        ("Saved $50k/yr on AWS", r"Saved \$50k/yr on AWS"),
        ("C# and F# services", r"C\# and F\# services"),
        ("snake_case_var", r"snake\_case\_var"),
        ("~100k requests/s", r"\textasciitilde{}100k requests/s"),
        ("O(2^n)", r"O(2\textasciicircum{}n)"),
        (r"C:\Users\dev", r"C:\textbackslash{}Users\textbackslash{}dev"),
        ("{a, b}", r"\{a, b\}"),
        ("Track A | 1st Place", r"Track A \textbar{} 1st Place"),
        ("2023 -- 2025", "2023 -- 2025"),
    ],
)
def test_escape_latex(raw: str, expected: str) -> None:
    assert build.escape_latex(raw) == expected


def test_escape_latex_line_braces_leading_bracket() -> None:
    assert build.escape_latex_line("[Remote] Senior Engineer") == "{[Remote] Senior Engineer}"
    assert build.escape_latex_line("Senior Engineer [Remote]") == "Senior Engineer [Remote]"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("https://example.com/a_b?x=1&y=2", "https://example.com/a_b?x=1&y=2"),
        ("https://example.com/page#section", r"https://example.com/page\#section"),
        ("https://example.com/100%20done", r"https://example.com/100\%20done"),
    ],
)
def test_escape_url(raw: str, expected: str) -> None:
    assert build.escape_url(raw) == expected


def test_empty_and_missing_sections_are_omitted(tmp_path: Path) -> None:
    resume_yaml = tmp_path / "resume.yaml"
    resume_yaml.write_text(
        yaml.safe_dump(
            {
                "header": {"name": "Jane Doe", "links": [{"label": "jane@example.com", "url": "mailto:jane@example.com"}]},
                "experience": [{"role": "Engineer", "company": "Acme", "dates": "2024 -- Present", "bullets": ["Built API."]}],
                "projects": {"items": []},
                "certifications": [],
            }
        ),
        encoding="utf-8",
    )

    data = build.load_resume(resume_yaml)
    tex = build.render_tex(data)

    assert r"\section*{Experience}" in tex
    assert r"\section*{Projects" not in tex
    assert r"\section*{Certifications" not in tex
    assert r"\section*{Referees}" not in tex


def test_custom_section_order_and_bare_list_shapes(tmp_path: Path) -> None:
    resume_yaml = tmp_path / "resume.yaml"
    resume_yaml.write_text(
        yaml.safe_dump(
            {
                "header": {"name": "Jane Doe"},
                "section_order": ["projects", "experience"],
                "experience": [{"role": "SWE", "dates": "2024"}],
                "projects": [{"name": "Tool", "dates": "2025", "bullets": ["Fast CLI."]}],
            }
        ),
        encoding="utf-8",
    )

    data = build.load_resume(resume_yaml)
    tex = build.render_tex(data)

    assert tex.index(r"\section*{Projects}") < tex.index(r"\section*{Experience}")


def test_missing_file_raises_helpful_error(tmp_path: Path) -> None:
    missing = tmp_path / "resume.yaml"
    with pytest.raises(FileNotFoundError, match="resume.example.yaml"):
        build.load_resume(missing)


@pytest.mark.parametrize(
    ("content", "exc_type", "pattern"),
    [
        ("- not-a-mapping\n", TypeError, "YAML mapping"),
        ("header: {}\n", ValueError, "header.name"),
        ("header:\n  name: Ada\nsection_order:\n  - bogus\n", ValueError, "Unknown section"),
        ("header:\n  name: Ada\nexperience: invalid\n", TypeError, "Section 'experience'"),
    ],
)
def test_load_resume_validation_errors(
    tmp_path: Path, content: str, exc_type: type[Exception], pattern: str
) -> None:
    path = tmp_path / "bad.yaml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(exc_type, match=pattern):
        build.load_resume(path)


def test_example_yaml_matches_checked_in_template() -> None:
    data = build.load_resume(build.EXAMPLE_INPUT)
    rendered = build.render_tex(data)
    assert rendered == build.EXAMPLE_OUTPUT.read_text(encoding="utf-8")


@pytest.mark.skipif(shutil.which("tectonic") is None, reason="tectonic not installed")
def test_special_chars_and_odd_referees_compile_to_pdf(tmp_path: Path) -> None:
    resume_yaml = tmp_path / "resume.yaml"
    resume_yaml.write_text(
        yaml.safe_dump(
            {
                "header": {
                    "name": "Ada O'Connor & Co.",
                    "links": [
                        {"label": "ada_dev@example.com", "url": "mailto:ada_dev@example.com"},
                        {"label": "github.com/ada_dev", "url": "https://github.com/ada_dev#top"},
                        {"label": "Remote / UTC+0"},
                    ],
                },
                "experience": [
                    {
                        "role": "Staff Engineer",
                        "company": "R&D Systems",
                        "dates": "2023 -- Present",
                        "bullets": [
                            "Cut latency by 45% (~120ms -> 65ms) saving $120k/yr on C# & snake_case_jobs.",
                            "Handled 2^16 concurrent streams across Track A | Track B.",
                        ],
                    }
                ],
                "education": [
                    {
                        "institution": "Test University",
                        "degree": "[BSc] Computer Science",
                        "dates": "2019 -- 2023",
                    }
                ],
                "referees": [
                    {"name": "Ref One", "lines": ["[Lead] Infra"], "email": "one@example.com"},
                    {"name": "Ref Two", "lines": ["VP Eng"], "mobile": "+1-555-0100"},
                    {"name": "Ref Three", "lines": ["Advisor"], "telephone": "+1-555-0101"},
                ],
            }
        ),
        encoding="utf-8",
    )

    tex_path = tmp_path / "resume.tex"
    rc = build.main(["--input", str(resume_yaml), "--output", str(tex_path), "--engine", "tectonic"])
    assert rc == 0
    pdf_path = tmp_path / "resume.pdf"
    assert pdf_path.is_file()
    assert pdf_path.stat().st_size > 1000
