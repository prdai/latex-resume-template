# Contributing

## Ways to contribute

- **Bug fixes**: broken macros, misaligned spacing, escaping issues, or LaTeX compilation errors.
- **Template improvements**: layout adjustments, new section variants, or cleaner defaults in `templates/resume.tex.j2`.
- **Documentation**: clearer instructions, examples, or guidance in `README.md` and `GUIDELINES.md`.
- **Compatibility**: testing with Tectonic, TeX Live, MiKTeX, and Overleaf.

## Getting started

1. Fork this repository.
2. Create a feature branch from `main`:
   ```bash
   git checkout -b feat/your-change
   ```
3. Edit `templates/resume.tex.j2`, `resume.example.yaml`, or `build.py`. Do not hand-edit `template.tex`, because it is generated from `resume.example.yaml`.
4. Regenerate `template.tex` and `template.pdf` and run tests:
   ```bash
   uv run build.py --example
   uv run --with pytest --with jinja2 --with pyyaml python -m pytest -v
   ```
5. Open a pull request against `main` with a short description of what changed, why, and how it was verified.

## Pull request guidelines

- Keep PRs focused on one change.
- Commit updated `template.tex` and `template.pdf` whenever `templates/resume.tex.j2` or `resume.example.yaml` changes.
- Update `README.md` or `GUIDELINES.md` when behavior or usage changes.

## Reporting issues

Open a GitHub issue with:
- Expected behavior.
- Observed behavior and exact error output.
- LaTeX engine (`tectonic`, TeX Live, MiKTeX, Overleaf) and version.
- A minimal YAML or LaTeX snippet that reproduces the issue.

## Code style

- Keep placeholder values in `resume.example.yaml` inside `[square brackets]` so they remain easy to spot and replace.
- Avoid LaTeX packages that are missing from standard TeX Live and Tectonic bundles.
- Keep `build.py` typed and covered by unit tests in `tests/test_build.py`.

## License

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
