# ImageGen Streamlit

A local Streamlit app and CLI for image generation and image editing through OpenAI-compatible image APIs.

The app is designed for users who want a small desktop-style interface instead of driving image generation through an agent. It supports custom API base URLs, API keys, models, aspect ratios, multiple reference images, batch generation, local history, and download previews.

## Features

- Text-to-image generation
- Image-to-image editing with multiple reference images
- Reference image upload by click, drag-and-drop, or `Ctrl+V` paste
- Batch generation from one prompt per line
- Local generation history with previews and downloads
- Custom Base URL, API key, model, size, quality, format, background, and moderation
- OpenAI SDK with `curl.exe` fallback for providers whose TLS gateway does not work with Python/httpx
- CLI workflow for generation, editing, batch jobs, and chroma-key background removal

## Quick Start

```bash
python -m pip install -r requirements.txt
copy scripts\config.example.json scripts\config.json
python -m streamlit run scripts\streamlit_app.py
```

Then open:

```text
http://127.0.0.1:8501
```

On Windows, you can also double-click:

```text
启动ImageGen.bat
```

The batch file starts Streamlit and opens the browser automatically.

## Configuration

Create a local config file:

```bash
copy scripts\config.example.json scripts\config.json
```

Then edit `scripts/config.json`:

```json
{
  "base_url": "https://api.openai.com/v1",
  "api_key": "",
  "model": "gpt-image-2",
  "size": "1024x1024",
  "quality": "medium"
}
```

You can also use environment variables:

- `OPENAI_BASE_URL`
- `OPENAI_API_KEY`
- `IMAGE_GEN_MODEL`
- `IMAGE_GEN_SIZE`
- `IMAGE_GEN_QUALITY`

`scripts/config.json` is ignored by Git so real API keys do not get committed.

## Streamlit App

The app has four tabs:

- `文生图`: generate images from text prompts
- `图生图`: upload or paste one or more reference images and edit/generate from them
- `批量生成`: generate many prompts in sequence
- `历史`: view local generation history and download previous outputs

Generated images and history are saved under:

```text
output/streamlit/
```

This directory is ignored by Git.

Use `保存连接设置` in the sidebar to persist Base URL, API key, and model to `scripts/config.json`. Use `保存设置` to persist the full local configuration, including size, quality, and output format.

## CLI Usage

Generate:

```bash
python scripts/image_gen.py generate ^
  --prompt "A simple red apple on a clean white background" ^
  --size 1024x1024 ^
  --out output/imagegen/apple.png
```

Edit:

```bash
python scripts/image_gen.py edit ^
  --image input.png ^
  --prompt "Replace the background with a warm sunset" ^
  --out output/imagegen/edited.png
```

Batch:

```bash
python scripts/image_gen.py generate-batch ^
  --input prompts.jsonl ^
  --out-dir output/imagegen/batch
```

See [references/cli.md](references/cli.md) for the full CLI reference.

## Security

Do not commit real API keys. This repository ignores common local secret files, including:

- `scripts/config.json`
- `.env`
- `.env.*`

If you accidentally commit a key, revoke it immediately from your API provider and rewrite the Git history before publishing.

## License

MIT License. See [LICENSE](LICENSE).
