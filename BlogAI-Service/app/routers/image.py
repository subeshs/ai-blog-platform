import os
import re
import time
import random
import logging
import base64
import urllib.parse
from typing import Optional
import httpx
from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel, Field
from app.auth import get_current_auth

logger = logging.getLogger("blog_ai_service.image_router")

router = APIRouter(
    prefix="/api",
    tags=["image"],
    dependencies=[Depends(get_current_auth)],
)

UPLOADS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "uploads"))
HERO_IMAGES_DIR = os.path.join(UPLOADS_DIR, "hero_images")
os.makedirs(HERO_IMAGES_DIR, exist_ok=True)


class GenerateImageRequest(BaseModel):
    prompt: str = Field(..., min_length=3, max_length=2000, description="Visual descriptive prompt for image generation")
    provider: Optional[str] = Field("pollinations", description="Image provider: gemini, openai, huggingface, stability, pollinations, custom")
    api_key: Optional[str] = Field(None, description="Ephemeral client-side API key (never stored on backend)")
    model: Optional[str] = Field(None, description="Model identifier (e.g. dall-e-3, gemini-2.5-flash-image, etc.)")
    width: Optional[int] = Field(1200, ge=256, le=2048)
    height: Optional[int] = Field(630, ge=256, le=2048)
    save_local: Optional[bool] = Field(None, description="Download and persist image locally tagged to article")
    article_title: Optional[str] = Field(None, description="Article title/slug to tag filename")
    custom_endpoint: Optional[str] = Field(None, description="Custom endpoint URL for self-hosted / proxy")


class GenerateImageResponse(BaseModel):
    image_url: str
    prompt: str
    provider: str
    model: str
    is_local: bool = False
    filename: Optional[str] = None


def _slugify(text: str) -> str:
    cleaned = re.sub(r'[^a-zA-Z0-9]+', '-', text.strip().lower()).strip('-')
    return cleaned[:40] or "article"


def _save_local_image(image_bytes: bytes, article_title: Optional[str], ext: str = "png") -> str:
    slug = _slugify(article_title or "hero")
    timestamp = int(time.time())
    rand_suffix = random.randint(100, 999)
    filename = f"hero_{slug}_{timestamp}_{rand_suffix}.{ext}"
    os.makedirs(HERO_IMAGES_DIR, exist_ok=True)
    filepath = os.path.join(HERO_IMAGES_DIR, filename)
    with open(filepath, "wb") as f:
        f.write(image_bytes)
    logger.info("Saved local hero image: %s (%d bytes)", filename, len(image_bytes))
    return filename


async def _generate_gemini(prompt: str, api_key: str, model: str) -> tuple[bytes, str]:
    model_name = model or "gemini-2.5-flash-image"
    if not model_name.startswith("models/"):
        model_endpoint = f"models/{model_name}"
    else:
        model_endpoint = model_name

    url = f"https://generativelanguage.googleapis.com/v1beta/{model_endpoint}:generateContent?key={api_key.strip()}"
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [
            {
                "parts": [
                    {
                        "text": f"Generate a cinematic, photorealistic widescreen 16:9 editorial hero image for an article. Visual description: {prompt}"
                    }
                ]
            }
        ]
    }

    async with httpx.AsyncClient(timeout=90.0) as client:
        res = await client.post(url, headers=headers, json=payload)
        if res.status_code != 200:
            err_detail = f"Gemini status {res.status_code}."
            try:
                err_json = res.json()
                err_detail = err_json.get("error", {}).get("message", err_detail)
            except Exception:
                err_detail = res.text[:200]
            raise HTTPException(status_code=res.status_code, detail=f"Google Gemini Error: {err_detail}")

        data = res.json()
        for cand in data.get("candidates", []):
            for part in cand.get("content", {}).get("parts", []):
                if "inlineData" in part:
                    b64_data = part["inlineData"].get("data", "")
                    mime = part["inlineData"].get("mimeType", "image/png")
                    ext = "jpg" if "jpeg" in mime.lower() else "png"
                    return base64.b64decode(b64_data), ext

        raise HTTPException(
            status_code=502,
            detail="Gemini API responded without image bytes. Make sure your project has image generation access.",
        )


async def _generate_openai(prompt: str, api_key: str, model: str, width: int, height: int) -> bytes:
    model_name = model or "dall-e-3"
    size = "1024x1024"
    if model_name == "dall-e-3":
        size = "1792x1024" if width > height else "1024x1024"

    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model_name,
        "prompt": prompt,
        "n": 1,
        "size": size,
        "response_format": "url",
    }

    async with httpx.AsyncClient(timeout=75.0) as client:
        res = await client.post("https://api.openai.com/v1/images/generations", headers=headers, json=payload)
        if res.status_code != 200:
            err_detail = "Failed to generate image via OpenAI."
            try:
                err_json = res.json()
                err_detail = err_json.get("error", {}).get("message", err_detail)
            except Exception:
                pass
            raise HTTPException(status_code=res.status_code, detail=f"OpenAI API Error: {err_detail}")

        data = res.json()
        temp_url = data["data"][0]["url"]

        dl_res = await client.get(temp_url)
        if dl_res.status_code != 200:
            raise HTTPException(status_code=502, detail="Failed to download generated image from OpenAI CDN.")
        return dl_res.content


async def _generate_huggingface(prompt: str, api_key: str, model: str) -> tuple[bytes, str]:
    model_name = model or "black-forest-labs/FLUX.1-schnell"
    url = f"https://api-inference.huggingface.co/models/{model_name}"
    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "Content-Type": "application/json",
    }
    payload = {"inputs": prompt}

    async with httpx.AsyncClient(timeout=90.0) as client:
        res = await client.post(url, headers=headers, json=payload)
        if res.status_code != 200:
            err_detail = f"Hugging Face status {res.status_code}."
            try:
                err_json = res.json()
                if "error" in err_json:
                    err_detail = err_json["error"]
            except Exception:
                err_detail = res.text[:200]
            raise HTTPException(status_code=res.status_code, detail=f"Hugging Face Error: {err_detail}")

        content_type = res.headers.get("content-type", "image/png")
        ext = "jpg" if "jpeg" in content_type else "png"
        return res.content, ext


async def _generate_stability(prompt: str, api_key: str, model: str) -> tuple[bytes, str]:
    model_name = model or "core"
    endpoint = "https://api.stability.ai/v2beta/stable-image/generate/core"
    if "sd3" in model_name.lower():
        endpoint = "https://api.stability.ai/v2beta/stable-image/generate/sd3"

    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "Accept": "image/*",
    }
    data = {
        "prompt": prompt,
        "aspect_ratio": "16:9",
        "output_format": "png",
    }
    if "sd3" in model_name.lower():
        data["model"] = model_name

    async with httpx.AsyncClient(timeout=90.0) as client:
        res = await client.post(endpoint, headers=headers, data=data)
        if res.status_code != 200:
            err_detail = f"Stability AI status {res.status_code}."
            try:
                err_json = res.json()
                err_detail = err_json.get("errors", [res.text[:200]])[0]
            except Exception:
                err_detail = res.text[:200]
            raise HTTPException(status_code=res.status_code, detail=f"Stability AI Error: {err_detail}")

        return res.content, "png"


async def _generate_custom(prompt: str, endpoint: str, api_key: Optional[str], model: str) -> tuple[bytes, str]:
    if not endpoint:
        raise HTTPException(status_code=400, detail="Custom endpoint URL is required for Custom Provider.")

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key.strip()}"

    payload = {
        "prompt": prompt,
        "model": model or "default",
        "size": "1024x1024",
        "n": 1,
    }

    async with httpx.AsyncClient(timeout=90.0) as client:
        res = await client.post(endpoint, headers=headers, json=payload)
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=f"Custom API Error: {res.text[:200]}")

        content_type = res.headers.get("content-type", "")
        if "image" in content_type:
            ext = "jpg" if "jpeg" in content_type else "png"
            return res.content, ext

        try:
            data = res.json()
            if "data" in data and len(data["data"]) > 0:
                item = data["data"][0]
                if "url" in item:
                    dl = await client.get(item["url"])
                    return dl.content, "png"
                elif "b64_json" in item:
                    return base64.b64decode(item["b64_json"]), "png"
        except Exception:
            pass

        raise HTTPException(status_code=502, detail="Custom endpoint did not return valid image binary or OpenAI format.")


async def _generate_pollinations(
    prompt: str,
    api_key: Optional[str],
    model: str,
    width: int,
    height: int,
    save_local: bool,
    article_title: Optional[str],
    base_url: str,
) -> tuple[str, bool, Optional[str]]:
    seed = random.randint(1000, 999999)
    encoded = urllib.parse.quote(prompt)
    model_param = model or "flux"
    key_param = f"&key={api_key.strip()}" if api_key else ""
    remote_url = f"https://image.pollinations.ai/prompt/{encoded}?width={width}&height={height}&nologo=true&seed={seed}&model={model_param}{key_param}"

    if not save_local:
        return remote_url, False, None

    headers = {"User-Agent": "Mozilla/5.0"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key.strip()}"

    async with httpx.AsyncClient(timeout=80.0) as client:
        try:
            res = await client.get(remote_url, headers=headers)
        except httpx.TimeoutException:
            raise HTTPException(
                status_code=504,
                detail="Pollinations AI request timed out. Please try again or switch to Gemini / OpenAI / Hugging Face.",
            )

        if res.status_code == 402:
            raise HTTPException(
                status_code=402,
                detail="Pollinations AI returned HTTP 402 (Payment Required). Please provide a paid API key or switch to Gemini / OpenAI / Hugging Face in Image Settings.",
            )
        if res.status_code != 200:
            raise HTTPException(
                status_code=res.status_code,
                detail=f"Pollinations AI returned error ({res.status_code}). Please switch provider or add an API key.",
            )

        filename = _save_local_image(res.content, article_title, ext="png")
        local_url = f"{base_url}/uploads/hero_images/{filename}"
        return local_url, True, filename


@router.post("/generate-image", response_model=GenerateImageResponse)
async def generate_image(payload: GenerateImageRequest, request: Request):
    """
    Configurable on-demand AI Hero Image generation supporting multiple providers:
    - Google Gemini (Imagen & Flash Image)
    - OpenAI DALL-E 3 / DALL-E 2
    - Hugging Face FLUX.1 / SDXL
    - Stability AI SD 3.5 / Core
    - Pollinations AI
    - Custom Endpoint
    """
    clean_prompt = payload.prompt.strip()
    if not clean_prompt:
        raise HTTPException(status_code=400, detail="Prompt must not be empty.")

    provider = (payload.provider or "pollinations").lower()
    base_url = str(request.base_url).rstrip("/")

    if payload.save_local is not None:
        save_local = payload.save_local
    else:
        save_local = bool(payload.api_key) or provider in ("gemini", "openai", "huggingface", "stability", "custom")

    # 1. Google Gemini
    if provider == "gemini":
        if not payload.api_key:
            raise HTTPException(
                status_code=400,
                detail="Google Gemini API key is required. Please open Image Provider Settings and supply your Gemini API key.",
            )
        model = payload.model or "gemini-2.5-flash-image"
        img_bytes, ext = await _generate_gemini(clean_prompt, payload.api_key, model)
        if save_local:
            filename = _save_local_image(img_bytes, payload.article_title, ext=ext)
            return GenerateImageResponse(
                image_url=f"{base_url}/uploads/hero_images/{filename}",
                prompt=clean_prompt,
                provider=f"Google Gemini ({model})",
                model=model,
                is_local=True,
                filename=filename,
            )
        else:
            b64 = base64.b64encode(img_bytes).decode("utf-8")
            mime = "image/jpeg" if ext == "jpg" else "image/png"
            return GenerateImageResponse(
                image_url=f"data:{mime};base64,{b64}",
                prompt=clean_prompt,
                provider=f"Google Gemini ({model})",
                model=model,
                is_local=False,
            )

    # 2. OpenAI
    elif provider == "openai":
        if not payload.api_key:
            raise HTTPException(
                status_code=400,
                detail="OpenAI API key is required. Please open Image Provider Settings and supply your OpenAI API key.",
            )
        model = payload.model or "dall-e-3"
        img_bytes = await _generate_openai(
            clean_prompt, payload.api_key, model, payload.width or 1200, payload.height or 630
        )
        if save_local:
            filename = _save_local_image(img_bytes, payload.article_title, ext="png")
            return GenerateImageResponse(
                image_url=f"{base_url}/uploads/hero_images/{filename}",
                prompt=clean_prompt,
                provider=f"OpenAI {model}",
                model=model,
                is_local=True,
                filename=filename,
            )
        else:
            b64 = base64.b64encode(img_bytes).decode("utf-8")
            return GenerateImageResponse(
                image_url=f"data:image/png;base64,{b64}",
                prompt=clean_prompt,
                provider=f"OpenAI {model}",
                model=model,
                is_local=False,
            )

    # 3. Hugging Face
    elif provider == "huggingface":
        if not payload.api_key:
            raise HTTPException(
                status_code=400,
                detail="Hugging Face User Access Token is required. Please open Image Provider Settings and enter your 'hf_...' token.",
            )
        model = payload.model or "black-forest-labs/FLUX.1-schnell"
        img_bytes, ext = await _generate_huggingface(clean_prompt, payload.api_key, model)
        if save_local:
            filename = _save_local_image(img_bytes, payload.article_title, ext=ext)
            return GenerateImageResponse(
                image_url=f"{base_url}/uploads/hero_images/{filename}",
                prompt=clean_prompt,
                provider=f"Hugging Face ({model.split('/')[-1]})",
                model=model,
                is_local=True,
                filename=filename,
            )
        else:
            b64 = base64.b64encode(img_bytes).decode("utf-8")
            mime = "image/jpeg" if ext == "jpg" else "image/png"
            return GenerateImageResponse(
                image_url=f"data:{mime};base64,{b64}",
                prompt=clean_prompt,
                provider=f"Hugging Face ({model.split('/')[-1]})",
                model=model,
                is_local=False,
            )

    # 4. Stability AI
    elif provider == "stability":
        if not payload.api_key:
            raise HTTPException(
                status_code=400,
                detail="Stability AI API key is required. Please open Image Provider Settings and supply your Stability API key.",
            )
        model = payload.model or "core"
        img_bytes, ext = await _generate_stability(clean_prompt, payload.api_key, model)
        if save_local:
            filename = _save_local_image(img_bytes, payload.article_title, ext=ext)
            return GenerateImageResponse(
                image_url=f"{base_url}/uploads/hero_images/{filename}",
                prompt=clean_prompt,
                provider=f"Stability AI ({model})",
                model=model,
                is_local=True,
                filename=filename,
            )
        else:
            b64 = base64.b64encode(img_bytes).decode("utf-8")
            return GenerateImageResponse(
                image_url=f"data:image/png;base64,{b64}",
                prompt=clean_prompt,
                provider=f"Stability AI ({model})",
                model=model,
                is_local=False,
            )

    # 5. Custom Endpoint
    elif provider == "custom":
        model = payload.model or "custom"
        img_bytes, ext = await _generate_custom(
            clean_prompt, payload.custom_endpoint or "", payload.api_key, model
        )
        if save_local:
            filename = _save_local_image(img_bytes, payload.article_title, ext=ext)
            return GenerateImageResponse(
                image_url=f"{base_url}/uploads/hero_images/{filename}",
                prompt=clean_prompt,
                provider=f"Custom ({model})",
                model=model,
                is_local=True,
                filename=filename,
            )
        else:
            b64 = base64.b64encode(img_bytes).decode("utf-8")
            mime = "image/jpeg" if ext == "jpg" else "image/png"
            return GenerateImageResponse(
                image_url=f"data:{mime};base64,{b64}",
                prompt=clean_prompt,
                provider=f"Custom ({model})",
                model=model,
                is_local=False,
            )

    # 6. Pollinations AI
    elif provider == "pollinations":
        model = payload.model or "flux"
        final_url, is_local, filename = await _generate_pollinations(
            clean_prompt,
            payload.api_key,
            model,
            payload.width or 1200,
            payload.height or 630,
            save_local,
            payload.article_title,
            base_url,
        )
        return GenerateImageResponse(
            image_url=final_url,
            prompt=clean_prompt,
            provider="Pollinations AI",
            model=model,
            is_local=is_local,
            filename=filename,
        )

    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image provider '{payload.provider}'. Supported: gemini, openai, huggingface, stability, pollinations, custom.",
        )
