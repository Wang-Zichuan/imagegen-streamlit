---
name: imagegen
description: "Generate or edit images via CLI using any OpenAI-compatible API. Use when the user wants to create new images, edit existing ones, make transparent backgrounds, generate batch assets, produce mockups, illustrations, concept art, product photos, or UI wireframes. This skill supports custom API base URLs and models — use it whenever image generation is needed. Do NOT use for SVG/vector editing, simple diagrams better done as code, or tasks where the user clearly wants deterministic code-native output instead of a bitmap."
---

# Image Generation Skill

Generate or edit images via any OpenAI-compatible API. Configure your endpoint, API key, and model locally.

## Streamlit App

This project also includes a local Streamlit app for direct user operation, so image generation does not need to be driven by an agent.

Run from the skill root:

```bash
python -m streamlit run scripts\streamlit_app.py
```

The app supports:
- Custom Base URL, API Key, and model
- Preset aspect ratios plus custom width/height
- Quality, output format, background, moderation, and image count
- Structured prompt fields and prompt augmentation preview
- Text-to-image and image-to-image modes
- Multiple reference images for image-to-image, including click upload, drag-and-drop, and Ctrl+V paste
- Batch generation from one prompt per line
- Local generation history with previews and downloads
- In-browser preview and download

Install dependencies if needed:

```bash
python -m pip install -r requirements.txt
```

## Skill Installation Path

All relative paths in this file (`scripts/`, `references/`, `assets/`) are relative to this project root. If you install the skill into an agent-specific skills directory, use that installation path as the root.

---

## 🧠 AI Agent usage guide

### How to reference skill files

| What | Path |
|---|---|
| Skill root | `<project-root>` |
| Main script | `<project-root>/scripts/image_gen.py` |
| Config | `<project-root>/scripts/config.json` |
| Chroma-key removal | `<project-root>/scripts/remove_chroma_key.py` |
| Reference docs | `<project-root>/references/*.md` |

### Two ways to run scripts

**Option A — Run from the project root:**

```bash
python scripts/image_gen.py generate --prompt "your prompt" --out output/image.png
```

**Option B — Use copy_skill_resources to bring scripts into workspace (for read/modify):**

Agent tool: `copy_skill_resources` with `skillPath="imagegen"` copies scripts/references/assets to workspace.

### Accessing reference files

Read reference files from the absolute path:
```bash
cat references/prompting.md
```
Or use your agent's file-reading tool with the installed skill path.

---

## Python Environment

Use Python 3.10+ with the dependencies in `requirements.txt`.

```bash
python -m pip install -r requirements.txt
python scripts/image_gen.py generate --prompt "..." --out output/image.png
```

> Image generation can take 60-120 seconds depending on the provider.

## Quick Start

```bash
python scripts/image_gen.py generate --prompt "your prompt" --out output/image.png

# Edit an image
python scripts/image_gen.py edit --image input.png --prompt "change background" --out output/edited.png
```

Set `OPENAI_API_KEY`, or create `scripts/config.json` from `scripts/config.example.json`.

## Configuration

Configure via `scripts/config.json` (ignored by Git) or environment variables:
- **Base URL:** `OPENAI_BASE_URL` or `base_url`
- **Model:** `IMAGE_GEN_MODEL` or `model`
- **API Key:** `OPENAI_API_KEY` or `api_key`
- **Size:** 1024x1024
- **Quality:** medium

Never commit a real API key. Use `scripts/config.example.json` as the public template.

## Structured prompt via CLI flags

Script supports structured fields as CLI flags for better results:
```bash
python scripts/image_gen.py generate \
  --prompt "Abaqus UEL subroutine mechanism" \
  --use-case infographic-diagram \
  --style "clean technical infographic, flat vector" \
  --composition "vertical flowchart, top-to-bottom" \
  --out output/diagram.png
```

Available flags: --use-case, --scene, --subject, --style, --composition, --lighting, --palette, --materials, --text, --constraints, --negative. Use --no-augment to disable augmentation.

## Transparent image workflow

### Chroma-key + local removal (default)
```bash
python scripts/image_gen.py generate \
  --prompt "Subject on flat solid #00ff00 chroma-key background" \
  --out tmp/subject.png

python scripts/remove_chroma_key.py --input tmp/subject.png --out output/final.png \
  --auto-key border --soft-matte --despill
```

Key color: default #00ff00 (green), use #ff00ff for green subjects.

## Prompt structure
```
Use case: <taxonomy slug>
Primary request: <main prompt>
Style/medium: <photo/illustration/3D/etc>
Composition/framing: <wide/close/top-down>
Lighting/mood: <lighting + mood>
Constraints: <must keep / must avoid>
```

## Use-case taxonomy

### Generate

| Slug | Description |
| ---- | ----------- |
| photorealistic-natural | Candid/editorial scenes with real texture |
| product-mockup | Product/packaging shots, catalog imagery |
| ui-mockup | App/web interface mockups and wireframes |
| infographic-diagram | Diagrams/infographics with structured layout |
| scientific-educational | Classroom explainers and learning visuals |
| ads-marketing | Campaign concepts and ad creatives |
| productivity-visual | Slides, charts, data-heavy business visuals |
| logo-brand | Logo/mark exploration, vector-friendly |
| illustration-story | Comics, children's book art, narrative scenes |
| stylized-concept | Style-driven concept art, 3D renders |
| historical-scene | Period-accurate/world-knowledge scenes |

### Edit

| Slug | Description |
| ---- | ----------- |
| text-localization | Translate/replace in-image text, preserve layout |
| identity-preserve | Try-on, person-in-scene; lock face/body/pose |
| precise-object-edit | Remove/replace a specific element |
| lighting-weather | Time-of-day/season/atmosphere changes only |
| background-extraction | Transparent background / clean cutout |
| style-transfer | Apply reference style while changing subject |
| compositing | Multi-image insert/merge with matched lighting |
| sketch-to-render | Drawing/line art to photoreal render |

## Prompt augmentation rules

- If the user prompt is already detailed: normalize without adding creative requirements.
- If the user prompt is generic: add tasteful augmentation only when it improves quality.
- **Allowed:** composition hints, polish level, layout guidance, scene concreteness.
- **Not allowed:** extra characters/objects, brand names, arbitrary placement.

## Prompting best practices

- Structure: scene/backdrop -> subject -> details -> constraints
- Include intended use to set polish level
- Quote exact text and require verbatim rendering
- For edits, repeat invariants every iteration

## Dependencies

Requires `openai`, `pillow`, and optionally `streamlit`:
```bash
python -m pip install -r requirements.txt
```
Verify: `python -c "import openai; from PIL import Image; import streamlit; print('OK')"`

## Reference files

- references/prompting.md — Prompting principles and tactics
- references/sample-prompts.md — Copy/paste prompt recipes
- references/cli.md — Full CLI reference
- references/image-api.md — API parameter reference
- scripts/remove_chroma_key.py — Chroma-key background removal

Read them from the project root, for example: `cat references/prompting.md`

## Lessons Learned

### Python environment mismatch
**Symptom:** openai SDK not installed error despite being installed.
**Fix:** Install dependencies into the same Python environment used to launch the app or CLI.

### Relative script path fails outside the project root
**Symptom:** `$PYTHON scripts/image_gen.py` fails because workspace cwd != skill root.
**Fix:** Run commands from the project root or use an absolute script path:
```bash
python scripts/image_gen.py generate --prompt "..." --out output/image.png
```

### Long API call timeouts
**Symptom:** bash command times out before API returns (60-120s).
**Fix:** Always use background=true for generate/edit. Check output file asynchronously.

### Model-specific constraints
- gpt-image-2 / gpt-image-2-reverse: NO --background transparent (use chroma-key). NO --input-fidelity.
- gpt-image-1.5: legacy sizes only, supports --background transparent.
**Check:** Effective model in scripts/config.json, not code default.

### Agent looked in wrong skill directory
**Symptom:** Agent searched another skills directory instead of this project.
**Fix:** Use the actual installed skill path as the project root.
