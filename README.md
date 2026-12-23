# LaTeX Resume Template

A LaTeX resume template driven by a YAML data file, with a standalone `template.tex` kept in sync for Overleaf and direct TeX compilation.

## Quick start (YAML)

Personal resume files (`resume.yaml`, `resume-*.yaml`, and their generated `.tex` and `.pdf` outputs) are gitignored so template updates can be pulled without exposing personal details or hitting merge conflicts.

Prerequisites: [uv](https://docs.astral.sh/uv/) and a LaTeX engine on `PATH` (`tectonic`, `pdflatex`, `xelatex`, or `lualatex`).

1. Copy the example data file:
   ```bash
   cp resume.example.yaml resume.yaml
   ```
2. Edit `resume.yaml` with your details. Omit any section or leave its list empty to exclude it.
3. Build `resume.tex` and `resume.pdf`:
   ```bash
   uv run build.py
   ```

### Build options

| Command | Effect |
|---|---|
| `uv run build.py` | Renders `resume.yaml` to `resume.tex` and compiles `resume.pdf` |
| `uv run build.py --tex-only` | Renders `resume.tex` without compiling a PDF |
| `uv run build.py -i resume-backend.yaml` | Renders a tailored YAML file to `resume-backend.tex` and `resume-backend.pdf` |
| `uv run build.py --engine pdflatex` | Forces a specific LaTeX engine instead of auto-detecting |
| `uv run build.py --example` | Regenerates `template.tex` and `template.pdf` from `resume.example.yaml` |

## Quick start (LaTeX only / Overleaf)

If you prefer editing LaTeX directly without Python or `uv`, open `template.tex` in Overleaf or compile it locally:

```bash
tectonic template.tex
# or: pdflatex template.tex
```

## Sections

| Key | Heading | Notes |
|---|---|---|
| `experience` | Experience | Roles, companies, dates, and bullets |
| `education` | Education | Institutions, affiliations, degrees, honors, and sub-items |
| `projects` | Projects | Optional section link, project links, dates, and bullets |
| `certifications` | Certifications | Optional section link, credential links, and dates |
| `honors_and_awards` | Honors and Awards | Optional section link, links, dates, and optional context bullets |
| `publications` | Publications | Hanging-indent citations with venue and links |
| `volunteer` | Volunteer | Optional section link, role, organization, dates, and bullets |
| `referees` | Referees | Two-column reference blocks |

Sections appear in the order above by default. Add a top-level `section_order` list in `resume.yaml` to reorder them. Any section accepts either a plain list of entries or a mapping with `title`, `link`, and `items`.

## Example

See [template.pdf](template.pdf) for the compiled output of [resume.example.yaml](resume.example.yaml).

## Guidelines

See [GUIDELINES.md](GUIDELINES.md) for recommendations on writing technical resume content with this template.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for how to report issues, suggest improvements, or submit pull requests.

## License

MIT License
