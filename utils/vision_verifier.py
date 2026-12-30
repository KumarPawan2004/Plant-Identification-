"""Hybrid Multimodal Vision Verifier (Gemini REST API).

Provides Google Lens-style open-world visual verification alongside the local
Model 4 V4 CNN (best_cnn_optimized_v4.keras):
- Detects logos, text, people, vehicles, electronics, objects, and non-plants.
- Identifies plants accurately even on wide/cropped/watermarked/outdoor photos.
- Maps recognized plants onto the exact 90 canonical class names in class_names_v4.json
  when supported, or honestly reports an unsupported plant species.
- Uses only Python standard library + `requests` (already in requirements.txt).
- Never exposes or logs API keys; falls back cleanly to local Model 4 V4 if unconfigured,
  offline, or rate-limited.
"""

import base64
import io
import json
import logging
import os
import shutil
import ssl
import subprocess
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

import requests
from PIL import Image, ImageOps

logger = logging.getLogger(__name__)

GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def _encode_image_jpeg_b64(image_path, max_dim: int = 1024) -> str:
    with Image.open(image_path) as img:
        rgb = ImageOps.exif_transpose(img).convert("RGB")
        rgb.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _parse_json_object(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return json.loads(cleaned)


class VisionVerifier:
    """Optional Gemini Vision verifier/classifier for high-accuracy plant ID."""

    def __init__(self, class_names: list[str]):
        self.class_names = list(class_names)
        self._canonical_map = {name.lower(): name for name in self.class_names}
        self.api_key = os.getenv("GEMINI_API_KEY", "").strip()
        raw_model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip().strip('"').strip("'")
        if raw_model.startswith("models/"):
            raw_model = raw_model[len("models/"):]
        self.model = raw_model or "gemini-3.5-flash-lite"
        preferred_order = (
            "gemini-3.5-flash-lite",
            "gemini-3.1-flash-lite",
            "gemini-3-flash-preview",
            "gemini-2.5-flash-lite",
            "gemini-flash-latest",
        )
        # Skip deprecated gemini-2.5-flash as primary if still set in .env
        if self.model == "gemini-2.5-flash":
            self.model = "gemini-3.5-flash-lite"
        self.fallback_models = [m for m in preferred_order if m != self.model]
        self.mode = os.getenv("GEMINI_MODE", "always").strip().lower()
        if self.mode not in ("always", "hybrid", "fallback"):
            self.mode = "always"
        self.enabled_flag = os.getenv("ENABLE_GEMINI_VISION", "true").strip().lower() in (
            "1", "true", "yes", "on"
        )
        self.timeout = float(os.getenv("GEMINI_TIMEOUT_SECONDS", "10"))
        self.enabled = bool(self.enabled_flag and self.api_key)

        if not self.enabled_flag:
            self.status = "disabled"
        elif not self.api_key:
            self.status = "unconfigured (set GEMINI_API_KEY in .env)"
        else:
            self.status = f"active ({self.model}, mode={self.mode})"

    def should_verify(self, local_confidence_level: str | None = None, local_supported: bool = True) -> bool:
        if not self.enabled:
            return False
        if self.mode == "always":
            return True
        if not local_supported:
            return True
        if self.mode == "hybrid":
            return local_confidence_level in ("medium", "low", None)
        # fallback mode
        return local_confidence_level in ("low", None)

    def _build_prompt(self) -> str:
        class_list = ", ".join(self.class_names)
        return (
            "You are an expert botanist and computer vision verifier for a plant identification app.\n"
            "Analyze the uploaded image carefully.\n\n"
            "Rules:\n"
            "1. Decide if the image primarily shows a real plant, leaf, flower, fruit, or plant part.\n"
            "   Logos, icons, text, documents, screenshots, people, animals, cars, furniture, or\n"
            "   unrelated objects are NOT plants (set is_plant=false).\n"
            "2. If it IS a plant, identify the most accurate species (common_name and scientific_name)\n"
            "   based on leaf shape, midrib, venation, margin, texture, stem, flower, or fruit.\n"
            "3. Check if that plant matches one of these supported classes EXACTLY:\n"
            f"[{class_list}]\n"
            "   If it matches, set is_supported_class=true and matched_class to the exact string from the list.\n"
            "   If it is a real plant NOT in that list, set is_supported_class=false and matched_class=null.\n"
            "4. Give a confidence score (0-100) reflecting how visually certain you are.\n"
            "5. Keep reason concise (1 sentence describing the key visual features or why it is not a plant).\n"
            "6. Return ONLY valid JSON with this schema:\n"
            "{\n"
            '  "is_plant": boolean,\n'
            '  "is_supported_class": boolean,\n'
            '  "matched_class": string or null,\n'
            '  "common_name": string or null,\n'
            '  "scientific_name": string or null,\n'
            '  "confidence": number,\n'
            '  "reason": string,\n'
            '  "top_candidates": [{"plant_name": string, "confidence": number}]\n'
            "}"
        )

    def _post_json_via_curl(self, url: str, headers: dict, payload: dict) -> dict:
        """Fallback to OS curl.exe (uses Windows Schannel native TLS, no certifi needed)."""
        curl_exe = shutil.which("curl.exe") or shutil.which("curl")
        if not curl_exe:
            raise RuntimeError("curl executable not found")

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8") as data_f:
            json.dump(payload, data_f)
            data_path = Path(data_f.name)

        # Keep API key out of command-line arguments by writing headers to a temp file
        header_lines = [f"{k}: {v}" for k, v in headers.items()]
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as hdr_f:
            hdr_f.write("\n".join(header_lines))
            hdr_path = Path(hdr_f.name)

        try:
            proc = subprocess.run(
                [
                    curl_exe,
                    "-sS",
                    "--max-time",
                    str(int(max(5, self.timeout))),
                    "-X",
                    "POST",
                    "-H",
                    f"@{hdr_path}",
                    "--data-binary",
                    f"@{data_path}",
                    "-w",
                    "\n%{http_code}",
                    url,
                ],
                capture_output=True,
                text=True,
                timeout=self.timeout + 5,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"curl failed (code {proc.returncode}): {proc.stderr.strip()}")
            body, _, status_str = proc.stdout.rpartition("\n")
            status_code = int(status_str.strip()) if status_str.strip().isdigit() else 0
            if status_code < 200 or status_code >= 300:
                raise RuntimeError(f"Gemini HTTP {status_code}: {body[:200]}")
            return json.loads(body)
        finally:
            data_path.unlink(missing_ok=True)
            hdr_path.unlink(missing_ok=True)

    def _post_json(self, url: str, headers: dict, payload: dict) -> dict:
        """POST JSON using stdlib urllib with OS native TLS root certificates."""
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, context=ctx, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def analyze(self, image_path) -> dict | None:
        if not self.enabled:
            return None

        try:
            image_b64 = _encode_image_jpeg_b64(image_path)
            headers = {
                "Content-Type": "application/json",
                "x-goog-api-key": self.api_key,
            }
            prompt_text = self._build_prompt()

            data = None
            used_model = self.model
            last_error = None
            for candidate_model in [self.model, *self.fallback_models]:
                url = GEMINI_API_URL.format(model=candidate_model)
                gen_cfg = {
                    "temperature": 0.1,
                    "responseMimeType": "application/json",
                }
                if "2.5" in candidate_model and "lite" not in candidate_model:
                    gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
                payload = {
                    "contents": [
                        {
                            "parts": [
                                {"text": prompt_text},
                                {
                                    "inline_data": {
                                        "mime_type": "image/jpeg",
                                        "data": image_b64,
                                    }
                                },
                            ]
                        }
                    ],
                    "generationConfig": gen_cfg,
                }
                try:
                    data = self._post_json(url, headers, payload)
                    used_model = candidate_model
                    break
                except urllib.error.HTTPError as exc:
                    err_body = ""
                    try:
                        err_body = exc.read().decode("utf-8", errors="replace")[:240]
                    except Exception:
                        pass
                    logger.warning(
                        "Gemini model '%s' HTTP %s: %s",
                        candidate_model,
                        exc.code,
                        err_body,
                    )
                    last_error = exc
                    if exc.code in (400, 404, 429, 500, 503):
                        continue
                    raise

            if data is None:
                logger.warning("All Gemini Vision models failed; last error: %s", last_error)
                return None

            candidates = data.get("candidates") or []
            if not candidates:
                logger.warning("Gemini Vision returned no candidates")
                return None

            parts = candidates[0].get("content", {}).get("parts") or []
            raw_text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
            if not raw_text:
                logger.warning("Gemini Vision returned empty text")
                return None

            parsed = _parse_json_object(raw_text)

            is_plant = bool(parsed.get("is_plant", False))
            raw_matched = parsed.get("matched_class")
            canonical_match = None
            if isinstance(raw_matched, str) and raw_matched.strip():
                canonical_match = self._canonical_map.get(raw_matched.strip().lower())

            confidence = float(parsed.get("confidence", 0) or 0)
            confidence = round(max(0.0, min(100.0, confidence)), 2)

            top_candidates = []
            for item in (parsed.get("top_candidates") or [])[:3]:
                if not isinstance(item, dict):
                    continue
                pname = str(item.get("plant_name", "")).strip()
                if not pname:
                    continue
                pname_canonical = self._canonical_map.get(pname.lower(), pname)
                score = round(max(0.0, min(100.0, float(item.get("confidence", 0) or 0))), 2)
                top_candidates.append({"plant_name": pname_canonical, "confidence": score})

            return {
                "is_plant": is_plant,
                "is_supported_class": bool(is_plant and canonical_match is not None),
                "matched_class": canonical_match,
                "common_name": parsed.get("common_name"),
                "scientific_name": parsed.get("scientific_name"),
                "confidence": confidence,
                "reason": str(parsed.get("reason") or "").strip() or None,
                "top_candidates": top_candidates,
                "model": used_model,
            }
        except requests.HTTPError as exc:
            status_code = exc.response.status_code if exc.response is not None else "unknown"
            logger.warning(
                "Gemini Vision HTTP %s error; falling back to local model.",
                status_code,
            )
            return None
        except urllib.error.HTTPError as exc:
            logger.warning(
                "Gemini Vision HTTP %s error (urllib); falling back to local model.",
                exc.code,
            )
            return None
        except Exception as exc:
            logger.warning("Gemini Vision verification failed (%s); falling back to local model.", type(exc).__name__)
            return None
