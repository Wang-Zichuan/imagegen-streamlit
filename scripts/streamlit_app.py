#!/usr/bin/env python3
"""Streamlit UI for the image generation skill."""

from __future__ import annotations

import base64
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any, Dict, List, NamedTuple, Optional, Tuple
import urllib.parse

import streamlit as st
import streamlit.components.v1 as components

import image_gen


APP_DIR = Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "config.json"
OUTPUT_DIR = APP_DIR.parent / "output" / "streamlit"
HISTORY_PATH = OUTPUT_DIR / "history.json"
CLIPBOARD_COMPONENT_DIR = APP_DIR / "clipboard_image_component"
clipboard_image = components.declare_component(
    "clipboard_image",
    path=str(CLIPBOARD_COMPONENT_DIR),
)

RATIO_PRESETS: Dict[str, Tuple[int, int]] = {
    "1:1": (1024, 1024),
    "4:3": (1280, 960),
    "3:4": (960, 1280),
    "16:9": (1536, 864),
    "9:16": (864, 1536),
    "3:2": (1536, 1024),
    "2:3": (1024, 1536),
    "21:9": (1792, 768),
    "自定义": (1024, 1024),
}

USE_CASES = [
    "",
    "photorealistic-natural",
    "product-mockup",
    "ui-mockup",
    "infographic-diagram",
    "scientific-educational",
    "ads-marketing",
    "productivity-visual",
    "logo-brand",
    "illustration-story",
    "stylized-concept",
    "historical-scene",
]


class ReferenceImage(NamedTuple):
    name: str
    data: bytes


class ImageResult(NamedTuple):
    images: List[bytes]
    transport: str


class SavedImage(NamedTuple):
    path: Path
    data: bytes


def inject_style() -> None:
    st.markdown(
        """
        <style>
          :root {
            --app-bg: #f6f7fb;
            --panel: #ffffff;
            --ink: #101828;
            --muted: #667085;
            --line: #e4e7ec;
            --accent: #ef4444;
            --accent-2: #0ea5e9;
          }

          .stApp {
            background:
              radial-gradient(circle at 18% 0%, rgba(239, 68, 68, 0.10), transparent 28rem),
              radial-gradient(circle at 90% 10%, rgba(14, 165, 233, 0.10), transparent 30rem),
              var(--app-bg);
          }

          [data-testid="stSidebar"] {
            background: rgba(255, 255, 255, 0.82);
            border-right: 1px solid rgba(228, 231, 236, 0.9);
            backdrop-filter: blur(18px);
          }

          [data-testid="stSidebar"] h2,
          [data-testid="stSidebar"] h3 {
            letter-spacing: 0;
          }

          .block-container {
            max-width: 1180px;
            padding-top: 3rem;
          }

          .hero {
            align-items: end;
            display: flex;
            gap: 20px;
            justify-content: space-between;
            margin-bottom: 22px;
          }

          .hero h1 {
            color: var(--ink);
            font-size: clamp(34px, 5vw, 58px);
            letter-spacing: 0;
            line-height: 1;
            margin: 0;
          }

          .hero p {
            color: var(--muted);
            font-size: 15px;
            margin: 10px 0 0;
          }

          .status-chip {
            background: #101828;
            border-radius: 999px;
            color: #fff;
            font-size: 13px;
            font-weight: 650;
            padding: 10px 14px;
            white-space: nowrap;
          }

          [data-testid="stTabs"] [role="tablist"] {
            border-bottom: 1px solid var(--line);
            gap: 10px;
          }

          [data-testid="stTabs"] button[role="tab"] {
            border-radius: 12px 12px 0 0;
            font-weight: 650;
            padding: 12px 18px;
          }

          [data-testid="stTextArea"] textarea,
          [data-testid="stTextInput"] input,
          [data-testid="stNumberInput"] input,
          [data-testid="stSelectbox"] div[data-baseweb="select"] > div {
            border-radius: 14px;
          }

          .stButton button,
          .stDownloadButton button {
            border-radius: 14px;
            font-weight: 700;
            min-height: 44px;
          }

          .stButton button[kind="primary"] {
            background: linear-gradient(135deg, var(--accent), #fb7185);
            border: 0;
            box-shadow: 0 12px 28px rgba(239, 68, 68, 0.22);
          }

          .section-card {
            background: var(--panel);
            border: 1px solid var(--line);
            border-radius: 18px;
            padding: 18px;
          }

          .section-title {
            color: var(--ink);
            font-size: 17px;
            font-weight: 750;
            margin: 0 0 6px;
          }

          .section-subtitle {
            color: var(--muted);
            font-size: 13px;
            margin: 0 0 14px;
          }

          .uploaded-pill {
            background: #f9fafb;
            border: 1px solid var(--line);
            border-radius: 999px;
            color: #344054;
            display: inline-block;
            font-size: 12px;
            margin: 4px 6px 4px 0;
            padding: 7px 10px;
          }

          .history-meta {
            color: var(--muted);
            font-size: 12px;
            line-height: 1.55;
          }
        </style>
        """,
        unsafe_allow_html=True,
    )


def load_config() -> Dict[str, str]:
    if not CONFIG_PATH.exists():
        return {}
    try:
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return {str(k): str(v) for k, v in raw.items() if v is not None}


def save_config(settings: Dict[str, Any]) -> None:
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    config = {
        "base_url": settings.get("base_url", ""),
        "api_key": settings.get("api_key", ""),
        "model": settings.get("model", ""),
        "size": settings.get("size", "1024x1024"),
        "quality": settings.get("quality", "medium"),
        "output_format": settings.get("output_format", "png"),
    }
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def save_connection_config(*, base_url: str, api_key: str, model: str) -> None:
    config = load_config()
    config.update(
        {
            "base_url": normalize_api_base(base_url),
            "api_key": api_key.strip(),
            "model": model.strip(),
        }
    )
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def load_history() -> List[Dict[str, Any]]:
    if not HISTORY_PATH.exists():
        return []
    try:
        raw = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []
    return raw if isinstance(raw, list) else []


def write_history(entries: List[Dict[str, Any]]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(json.dumps(entries[:300], ensure_ascii=False, indent=2), encoding="utf-8")


def add_history_entry(
    *,
    mode: str,
    prompt: str,
    images: List[SavedImage],
    settings: Dict[str, Any],
    transport: str,
    reference_names: Optional[List[str]] = None,
) -> None:
    entries = load_history()
    entries.insert(
        0,
        {
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "mode": mode,
            "prompt": prompt,
            "model": settings["model"],
            "size": settings["size"],
            "quality": settings["quality"],
            "output_format": settings["output_format"],
            "transport": transport,
            "references": reference_names or [],
            "images": [str(item.path) for item in images],
        },
    )
    write_history(entries)


def data_url_to_reference(payload: Dict[str, Any]) -> Optional[ReferenceImage]:
    data_url = str(payload.get("dataUrl", ""))
    if "," not in data_url:
        return None
    header, encoded = data_url.split(",", 1)
    if not header.startswith("data:image/"):
        return None
    try:
        raw = base64.b64decode(encoded)
    except Exception:
        return None
    name = str(payload.get("name") or "clipboard-image.png")
    return ReferenceImage(name=name, data=raw)


def pasted_payload_to_references(payload: Optional[Dict[str, Any]]) -> List[ReferenceImage]:
    if not payload:
        return []
    if isinstance(payload.get("images"), list):
        references: List[ReferenceImage] = []
        for item in payload["images"]:
            if isinstance(item, dict):
                reference = data_url_to_reference(item)
                if reference is not None:
                    references.append(reference)
        return references

    data_url = str(payload.get("dataUrl", ""))
    if "," not in data_url:
        return []
    header, encoded = data_url.split(",", 1)
    if not header.startswith("data:image/"):
        return []
    try:
        raw = base64.b64decode(encoded)
    except Exception:
        return []
    name = str(payload.get("name") or "clipboard-image.png")
    return [ReferenceImage(name=name, data=raw)]


def normalize_api_base(base_url: str) -> str:
    return base_url.strip().rstrip("/")


def parse_size(size: str) -> Optional[Tuple[int, int]]:
    if "x" not in size:
        return None
    width, height = size.lower().split("x", 1)
    if not width.isdigit() or not height.isdigit():
        return None
    return int(width), int(height)


def make_size_selector(default_size: str = "1024x1024") -> str:
    preset_names = list(RATIO_PRESETS.keys())
    parsed_default = parse_size(default_size)
    default_preset = "自定义"
    if parsed_default is not None:
        for name, size in RATIO_PRESETS.items():
            if name != "自定义" and size == parsed_default:
                default_preset = name
                break
    preset = st.sidebar.selectbox(
        "比例",
        preset_names,
        index=preset_names.index(default_preset),
    )
    default_width, default_height = RATIO_PRESETS[preset]
    if preset == "自定义" and parsed_default is not None:
        default_width, default_height = parsed_default

    if preset == "自定义":
        col_w, col_h = st.sidebar.columns(2)
        with col_w:
            width = st.number_input("宽度", min_value=256, max_value=3840, value=default_width, step=16)
        with col_h:
            height = st.number_input("高度", min_value=256, max_value=3840, value=default_height, step=16)
        width = int(round(width / 16) * 16)
        height = int(round(height / 16) * 16)
        st.sidebar.caption(f"已自动对齐为 16 的倍数：{width}x{height}")
        return f"{width}x{height}"

    st.sidebar.caption(f"尺寸：{default_width}x{default_height}")
    return f"{default_width}x{default_height}"


def build_prompt(prompt: str, fields: Dict[str, Optional[str]], augment: bool) -> str:
    return image_gen._augment_prompt_fields(augment, prompt, fields)


def response_to_images(response: Any) -> List[bytes]:
    return [image_gen._extract_image_bytes(item) for item in response.data]


def response_json_to_images(response: Dict[str, Any]) -> List[bytes]:
    images: List[bytes] = []
    for item in response.get("data", []):
        if item.get("b64_json"):
            images.append(base64.b64decode(item["b64_json"]))
            continue
        if item.get("url"):
            images.append(download_url_with_curl(item["url"]))
            continue
        raise RuntimeError("API response has no image data.")
    return images


def should_retry_with_curl(exc: Exception) -> bool:
    text = f"{exc.__class__.__name__}: {exc}"
    markers = [
        "Connection error",
        "ConnectError",
        "EOF occurred in violation of protocol",
        "SSL connection could not be established",
    ]
    return any(marker.lower() in text.lower() for marker in markers)


def curl_json_request(url: str, payload: Dict[str, Any], api_key: str) -> Dict[str, Any]:
    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".json", encoding="utf-8") as payload_file:
        json.dump(payload, payload_file, ensure_ascii=False)
        payload_path = Path(payload_file.name)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as response_file:
        response_path = Path(response_file.name)

    try:
        command = [
            "curl.exe",
            "-sS",
            "-X",
            "POST",
            url,
            "-H",
            f"Authorization: Bearer {api_key}",
            "-H",
            "Content-Type: application/json",
            "--data-binary",
            f"@{payload_path}",
            "-o",
            str(response_path),
            "-w",
            "%{http_code}",
        ]
        completed = subprocess.run(command, capture_output=True, text=True, timeout=180)
        body = response_path.read_text(encoding="utf-8", errors="replace")
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip() or "curl request failed")
        status_code = int((completed.stdout or "0").strip() or "0")
        if status_code >= 400:
            raise RuntimeError(format_api_error(status_code, body))
        return json.loads(body)
    finally:
        payload_path.unlink(missing_ok=True)
        response_path.unlink(missing_ok=True)


def curl_multipart_request(
    url: str,
    payload: Dict[str, Any],
    image_paths: List[Path],
    api_key: str,
) -> Dict[str, Any]:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as response_file:
        response_path = Path(response_file.name)

    command = [
        "curl.exe",
        "-sS",
        "-X",
        "POST",
        url,
        "-H",
        f"Authorization: Bearer {api_key}",
    ]
    for key, value in payload.items():
        if value is not None:
            command.extend(["-F", f"{key}={value}"])
    for path in image_paths:
        command.extend(["-F", f"image=@{path}"])
    command.extend(["-o", str(response_path), "-w", "%{http_code}"])

    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=180)
        body = response_path.read_text(encoding="utf-8", errors="replace")
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip() or "curl request failed")
        status_code = int((completed.stdout or "0").strip() or "0")
        if status_code >= 400:
            raise RuntimeError(format_api_error(status_code, body))
        return json.loads(body)
    finally:
        response_path.unlink(missing_ok=True)


def download_url_with_curl(url: str) -> bytes:
    with tempfile.NamedTemporaryFile(delete=False) as response_file:
        response_path = Path(response_file.name)
    try:
        completed = subprocess.run(
            ["curl.exe", "-sS", "-L", url, "-o", str(response_path)],
            capture_output=True,
            text=True,
            timeout=180,
        )
        if completed.returncode != 0:
            raise RuntimeError(completed.stderr.strip() or "Failed to download image URL")
        return response_path.read_bytes()
    finally:
        response_path.unlink(missing_ok=True)


def format_api_error(status_code: int, body: str) -> str:
    try:
        parsed = json.loads(body)
        message = parsed.get("error", {}).get("message") or parsed.get("message") or body
    except Exception:
        message = body
    return f"API request failed with HTTP {status_code}: {message}"


def endpoint_url(base_url: str, path: str) -> str:
    base = (base_url or "https://api.openai.com/v1").rstrip("/")
    return urllib.parse.urljoin(base + "/", path.lstrip("/"))


def save_images(images: List[bytes], output_format: str, *, mode: str = "image") -> List[SavedImage]:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    saved: List[SavedImage] = []
    ext = "jpg" if output_format == "jpeg" else output_format
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    for index, image_bytes in enumerate(images, start=1):
        path = OUTPUT_DIR / f"{stamp}_{mode}_{index}.{ext}"
        path.write_bytes(image_bytes)
        saved.append(SavedImage(path=path, data=image_bytes))
    return saved


def render_gallery(
    images: List[bytes],
    output_format: str,
    *,
    mode: str = "image",
    save: bool = True,
) -> List[SavedImage]:
    if not images:
        return []

    saved = save_images(images, output_format, mode=mode) if save else [
        SavedImage(Path(f"image_{index}.{output_format}"), image_bytes)
        for index, image_bytes in enumerate(images, start=1)
    ]
    cols = st.columns(min(3, len(images)))
    for index, item in enumerate(saved, start=1):
        with cols[(index - 1) % len(cols)]:
            st.image(item.data, use_container_width=True)
            st.download_button(
                "下载图片",
                data=item.data,
                file_name=item.path.name,
                mime=f"image/{output_format}",
                key=f"download-{index}-{base64.b64encode(str(item.path).encode()).decode()}",
            )
            st.caption(str(item.path))
    return saved


def render_reference_picker(key_prefix: str) -> List[ReferenceImage]:
    st.markdown('<p class="section-title">参考图片</p>', unsafe_allow_html=True)
    st.markdown(
        '<p class="section-subtitle">支持普通上传，也支持复制图片后直接 Ctrl+V 粘贴。</p>',
        unsafe_allow_html=True,
    )
    pasted_payload = clipboard_image(key=f"{key_prefix}-clipboard")
    references = pasted_payload_to_references(pasted_payload)

    if references:
        st.markdown(
            "".join(
                f'<span class="uploaded-pill">{index}. {ref.name}</span>'
                for index, ref in enumerate(references, start=1)
            ),
            unsafe_allow_html=True,
        )
        preview_cols = st.columns(min(4, len(references)))
        for index, ref in enumerate(references):
            with preview_cols[index % len(preview_cols)]:
                st.image(ref.data, use_container_width=True)
    return references


def connection_panel(config: Dict[str, str]) -> Dict[str, Any]:
    st.sidebar.header("连接")
    base_url = st.sidebar.text_input(
        "Base URL",
        value=config.get("base_url") or os.getenv("OPENAI_BASE_URL", ""),
        placeholder="https://api.openai.com/v1",
    )
    api_key = st.sidebar.text_input(
        "API Key",
        value=config.get("api_key") or os.getenv("OPENAI_API_KEY", ""),
        type="password",
    )
    model = st.sidebar.text_input(
        "模型",
        value=config.get("model") or os.getenv("IMAGE_GEN_MODEL", image_gen.DEFAULT_MODEL),
    )
    if st.sidebar.button("保存连接设置", use_container_width=True):
        save_connection_config(base_url=base_url, api_key=api_key, model=model)
        st.sidebar.success(f"已保存连接设置到 {CONFIG_PATH}")

    st.sidebar.header("输出")
    size = make_size_selector(config.get("size", "1024x1024"))
    quality = st.sidebar.selectbox(
        "质量",
        ["medium", "low", "high", "auto"],
        index=["medium", "low", "high", "auto"].index(config.get("quality", "medium"))
        if config.get("quality", "medium") in {"medium", "low", "high", "auto"}
        else 0,
    )
    output_formats = ["png", "jpeg", "webp"]
    output_format = st.sidebar.selectbox(
        "格式",
        output_formats,
        index=output_formats.index(config.get("output_format", "png"))
        if config.get("output_format", "png") in output_formats
        else 0,
    )
    n = st.sidebar.number_input("数量", min_value=1, max_value=10, value=1, step=1)
    background = st.sidebar.selectbox("背景", ["默认", "opaque", "transparent", "auto"], index=0)
    moderation = st.sidebar.selectbox("审核", ["默认", "auto", "low"], index=0)

    settings = {
        "base_url": normalize_api_base(base_url),
        "api_key": api_key.strip(),
        "model": model.strip(),
        "size": size,
        "quality": quality,
        "output_format": output_format,
        "n": int(n),
        "background": None if background == "默认" else background,
        "moderation": None if moderation == "默认" else moderation,
    }
    if st.sidebar.button("保存设置", use_container_width=True):
        save_config(settings)
        st.sidebar.success(f"已保存到 {CONFIG_PATH}")
    return settings


def prompt_panel(key_prefix: str) -> Tuple[str, Dict[str, Optional[str]], bool]:
    prompt = st.text_area(
        "提示词",
        height=160,
        placeholder="描述你想生成或编辑的图片...",
        key=f"{key_prefix}-prompt",
    )
    with st.expander("结构化提示词", expanded=False):
        col_a, col_b = st.columns(2)
        with col_a:
            use_case = st.selectbox("用途", USE_CASES, index=0, key=f"{key_prefix}-use-case")
            subject = st.text_input("主体", key=f"{key_prefix}-subject")
            style = st.text_input("风格/媒介", key=f"{key_prefix}-style")
            palette = st.text_input("色彩", key=f"{key_prefix}-palette")
            constraints = st.text_area("约束", height=80, key=f"{key_prefix}-constraints")
        with col_b:
            scene = st.text_input("场景/背景", key=f"{key_prefix}-scene")
            composition = st.text_input("构图", key=f"{key_prefix}-composition")
            lighting = st.text_input("光线/氛围", key=f"{key_prefix}-lighting")
            text = st.text_input("画面文字", key=f"{key_prefix}-text")
            negative = st.text_area("避免", height=80, key=f"{key_prefix}-negative")

    augment = st.checkbox("启用提示词增强", value=True, key=f"{key_prefix}-augment")
    fields = {
        "use_case": use_case or None,
        "scene": scene or None,
        "subject": subject or None,
        "style": style or None,
        "composition": composition or None,
        "lighting": lighting or None,
        "palette": palette or None,
        "materials": None,
        "text": text or None,
        "constraints": constraints or None,
        "negative": negative or None,
    }
    return prompt.strip(), fields, augment


def validate_payload(payload: Dict[str, Any]) -> Optional[str]:
    try:
        image_gen._validate_generate_payload(payload)
        image_gen._validate_transparency(payload.get("background"), payload["output_format"])
        image_gen._validate_model_specific_options(
            model=payload["model"],
            background=payload.get("background"),
        )
    except SystemExit as exc:
        return str(exc)
    except Exception as exc:
        return str(exc)
    return None


def generation_payload(settings: Dict[str, Any], prompt: str) -> Dict[str, Any]:
    payload = {
        "model": settings["model"],
        "prompt": prompt,
        "n": settings["n"],
        "size": settings["size"],
        "quality": settings["quality"],
        "output_format": settings["output_format"],
        "background": settings["background"],
        "moderation": settings["moderation"],
    }
    return {key: value for key, value in payload.items() if value is not None}


def generate_image(settings: Dict[str, Any], prompt: str) -> ImageResult:
    client = image_gen._create_client(
        base_url=settings["base_url"] or None,
        api_key=settings["api_key"] or None,
    )
    payload = generation_payload(settings, prompt)
    try:
        result = client.images.generate(**payload)
        return ImageResult(response_to_images(result), "OpenAI SDK")
    except Exception as exc:
        if not should_retry_with_curl(exc):
            raise
        response = curl_json_request(
            endpoint_url(settings["base_url"], "/images/generations"),
            payload,
            settings["api_key"] or os.getenv("OPENAI_API_KEY", ""),
        )
        return ImageResult(response_json_to_images(response), "curl fallback")


def generate_batch(settings: Dict[str, Any], prompts: List[str]) -> Tuple[List[Tuple[str, ImageResult]], List[Tuple[str, str]]]:
    successes: List[Tuple[str, ImageResult]] = []
    failures: List[Tuple[str, str]] = []
    for prompt in prompts:
        try:
            successes.append((prompt, generate_image(settings, prompt)))
        except Exception as exc:
            failures.append((prompt, str(exc)))
    return successes, failures


def edit_image(settings: Dict[str, Any], prompt: str, references: List[ReferenceImage]) -> ImageResult:
    client = image_gen._create_client(
        base_url=settings["base_url"] or None,
        api_key=settings["api_key"] or None,
    )
    temp_paths: List[Path] = []
    try:
        for reference in references:
            suffix = Path(reference.name).suffix or ".png"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
                handle.write(reference.data)
                temp_paths.append(Path(handle.name))

        with image_gen._open_files(temp_paths) as image_files:
            payload = {
                "model": settings["model"],
                "prompt": prompt,
                "image": image_files if len(image_files) > 1 else image_files[0],
                "n": settings["n"],
                "size": settings["size"],
                "quality": settings["quality"],
                "output_format": settings["output_format"],
                "background": settings["background"],
                "moderation": settings["moderation"],
            }
            payload = {key: value for key, value in payload.items() if value is not None}
            try:
                result = client.images.edit(**payload)
                return ImageResult(response_to_images(result), "OpenAI SDK")
            except Exception as exc:
                if not should_retry_with_curl(exc):
                    raise
                curl_payload = dict(payload)
                curl_payload.pop("image", None)
                response = curl_multipart_request(
                    endpoint_url(settings["base_url"], "/images/edits"),
                    curl_payload,
                    temp_paths,
                    settings["api_key"] or os.getenv("OPENAI_API_KEY", ""),
                )
                return ImageResult(response_json_to_images(response), "curl fallback")
    finally:
        for path in temp_paths:
            try:
                path.unlink(missing_ok=True)
            except Exception:
                pass


def main() -> None:
    st.set_page_config(page_title="ImageGen", page_icon="🎨", layout="wide")
    inject_style()

    config = load_config()
    settings = connection_panel(config)

    st.markdown(
        """
        <div class="hero">
          <div>
            <h1>ImageGen</h1>
            <p>一个面向创作和参考图编辑的本地图片生成控制台。</p>
          </div>
          <div class="status-chip">OpenAI-compatible API</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_generate, tab_image, tab_batch, tab_history = st.tabs(["文生图", "图生图", "批量生成", "历史"])

    with tab_generate:
        prompt, fields, augment = prompt_panel("generate")
        final_prompt = build_prompt(prompt, fields, augment) if prompt else ""
        with st.expander("最终请求提示词", expanded=False):
            st.code(final_prompt or "请输入提示词", language="text")

        if st.button("生成图片", type="primary", disabled=not prompt):
            if not settings["api_key"] and not os.getenv("OPENAI_API_KEY"):
                st.error("请填写 API Key，或设置 OPENAI_API_KEY 环境变量。")
                return
            payload = {
                "model": settings["model"],
                "prompt": final_prompt,
                "n": settings["n"],
                "size": settings["size"],
                "quality": settings["quality"],
                "output_format": settings["output_format"],
                "background": settings["background"],
                "moderation": settings["moderation"],
            }
            payload = {key: value for key, value in payload.items() if value is not None}
            error = validate_payload(payload)
            if error:
                st.error(error)
                return
            with st.spinner("正在生成图片..."):
                try:
                    result = generate_image(settings, final_prompt)
                except Exception as exc:
                    st.error(f"生成失败：{exc}")
                    return
            st.caption(f"连接方式：{result.transport}")
            saved = render_gallery(result.images, settings["output_format"], mode="text")
            add_history_entry(
                mode="文生图",
                prompt=final_prompt,
                images=saved,
                settings=settings,
                transport=result.transport,
            )

    with tab_image:
        references = render_reference_picker("image")
        edit_prompt, edit_fields, edit_augment = prompt_panel("image")
        final_edit_prompt = build_prompt(edit_prompt, edit_fields, edit_augment) if edit_prompt else ""
        with st.expander("最终编辑提示词", expanded=False):
            st.code(final_edit_prompt or "请输入编辑提示词", language="text")

        if st.button("编辑图片", type="primary", disabled=not edit_prompt or not references):
            if not settings["api_key"] and not os.getenv("OPENAI_API_KEY"):
                st.error("请填写 API Key，或设置 OPENAI_API_KEY 环境变量。")
                return
            with st.spinner("正在编辑图片..."):
                try:
                    result = edit_image(settings, final_edit_prompt, references)
                except Exception as exc:
                    st.error(f"编辑失败：{exc}")
                    return
            st.caption(f"连接方式：{result.transport}")
            saved = render_gallery(result.images, settings["output_format"], mode="image")
            add_history_entry(
                mode="图生图",
                prompt=final_edit_prompt,
                images=saved,
                settings=settings,
                transport=result.transport,
                reference_names=[ref.name for ref in references],
            )

    with tab_batch:
        st.markdown('<p class="section-title">批量生成</p>', unsafe_allow_html=True)
        st.markdown(
            '<p class="section-subtitle">每行一个提示词。侧边栏里的“数量”会应用到每一行。</p>',
            unsafe_allow_html=True,
        )
        batch_prompts_raw = st.text_area(
            "批量提示词",
            height=220,
            placeholder="一行一个提示词\n赛博朋克风格的猫咪头像\n极简产品海报，白底...",
            key="batch-prompts",
        )
        batch_prompts = [line.strip() for line in batch_prompts_raw.splitlines() if line.strip()]
        st.caption(f"待生成任务：{len(batch_prompts)} 个；预计图片：{len(batch_prompts) * settings['n']} 张")
        if st.button("开始批量生成", type="primary", disabled=not batch_prompts):
            if not settings["api_key"] and not os.getenv("OPENAI_API_KEY"):
                st.error("请填写 API Key，或设置 OPENAI_API_KEY 环境变量。")
                return
            if len(batch_prompts) > 50:
                st.error("一次最多 50 条提示词，避免请求队列过长。")
                return
            progress = st.progress(0)
            successes: List[Tuple[str, ImageResult]] = []
            failures: List[Tuple[str, str]] = []
            for index, batch_prompt in enumerate(batch_prompts, start=1):
                progress.progress((index - 1) / len(batch_prompts), text=f"正在生成 {index}/{len(batch_prompts)}")
                try:
                    result = generate_image(settings, batch_prompt)
                    successes.append((batch_prompt, result))
                except Exception as exc:
                    failures.append((batch_prompt, str(exc)))
            progress.progress(1.0, text="批量生成完成")

            for prompt_text, result in successes:
                st.markdown(f"**{prompt_text}**")
                st.caption(f"连接方式：{result.transport}")
                saved = render_gallery(result.images, settings["output_format"], mode="batch")
                add_history_entry(
                    mode="批量生成",
                    prompt=prompt_text,
                    images=saved,
                    settings=settings,
                    transport=result.transport,
                )
            if failures:
                st.error(f"{len(failures)} 个任务失败")
                for prompt_text, message in failures:
                    st.caption(f"{prompt_text}: {message}")

    with tab_history:
        st.markdown('<p class="section-title">生成历史</p>', unsafe_allow_html=True)
        st.markdown(
            '<p class="section-subtitle">历史保存在本地 output/streamlit/history.json。</p>',
            unsafe_allow_html=True,
        )
        history = load_history()
        col_refresh, col_clear = st.columns([1, 1])
        with col_refresh:
            st.button("刷新历史", key="refresh-history")
        with col_clear:
            if st.button("清空历史", key="clear-history"):
                write_history([])
                st.rerun()
        if not history:
            st.info("还没有生成记录。")
        else:
            for entry_index, entry in enumerate(history[:80]):
                title = f"{entry.get('created_at', '')} · {entry.get('mode', '')} · {entry.get('model', '')}"
                with st.expander(title, expanded=entry_index == 0):
                    st.markdown(
                        f"<div class='history-meta'>尺寸：{entry.get('size')} · 质量：{entry.get('quality')} · 连接：{entry.get('transport')}</div>",
                        unsafe_allow_html=True,
                    )
                    if entry.get("references"):
                        st.caption("参考图：" + "、".join(entry["references"]))
                    st.code(entry.get("prompt", ""), language="text")
                    image_paths = [Path(raw) for raw in entry.get("images", [])]
                    existing_paths = [path for path in image_paths if path.exists()]
                    if not existing_paths:
                        st.warning("历史图片文件已不存在。")
                        continue
                    cols = st.columns(min(4, len(existing_paths)))
                    for image_index, path in enumerate(existing_paths):
                        with cols[image_index % len(cols)]:
                            data = path.read_bytes()
                            st.image(data, use_container_width=True)
                            st.download_button(
                                "下载",
                                data=data,
                                file_name=path.name,
                                mime=f"image/{entry.get('output_format', 'png')}",
                                key=f"history-download-{entry_index}-{image_index}",
                            )

    st.sidebar.divider()
    st.sidebar.caption(f"输出目录：{OUTPUT_DIR}")


if __name__ == "__main__":
    main()
