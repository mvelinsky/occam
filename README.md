# Occam

**Tired of your agents writing docs that larp as a movie trailer?**

Syntax-tree linter for technical prose, Typst papers, and UI microcopy.

Occam extracts text slots from Markdown, Typst, and `data-occam` UI components, parses each sentence into a `spaCy` dependency tree, and checks structural rules in ~55 ms via a loopback daemon.

## Installation

```bash
uv tool install occam-lint
```

On first run in an interactive terminal, Occam asks whether to download the tiny CPU model (`en_core_web_sm`, ~13 MB) or the transformer model (`en_core_web_trf`, ~460 MB + PyTorch) from Explosion's GitHub releases into `~/.cache/occam/models`. Non-interactive CI runs default to `en_core_web_sm`.

## Usage

```bash
occam check README.md docs/ src/
occam check --strict -f compact .
occam parse src/TelemetryPage.tsx
occam explain "Each model produces fewer tells."
occam rules --expand
occam ui
```

## File Routing

- `.md`, `.mdx`, `.txt` — Markdown headings and body paragraphs (`rules/prose.yaml`).
- `.typ` — Typst headings, `#figure` captions, and technical prose (`rules/prose.yaml`, `rules/typst.yaml`).
- `.tsx`, `.jsx`, `.vue`, `.svelte`, `.html` — Elements carrying `data-occam` attributes (`rules/ui.yaml`, `rules/prose.yaml`).

## License

MIT
