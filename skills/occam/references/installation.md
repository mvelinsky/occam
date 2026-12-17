# Installing Occam

Read this file only after confirming `occam` is missing from `PATH` (`command not found`).

## 1. Install with `uv` (recommended)

```bash
uv tool install occam-lint
```

`occam-lint` bundles `en_core_web_sm` inside the wheel. No extra `spacy download` step or network access is needed after installation.

If `uv` is missing:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
uv tool install occam-lint
```

## 2. Alternative: `pipx`

```bash
pipx install occam-lint
```

## 3. Optional transformer model (`en_core_web_trf`)

Install only when higher dependency-parse accuracy is needed (~460 MB + PyTorch):

```bash
uv tool install "occam-lint[trf]"
occam model pull en_core_web_trf
```

## 4. Verify

```bash
occam --version
```
