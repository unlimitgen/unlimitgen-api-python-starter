#!/usr/bin/env python3
"""Zero-dependency Python 3.10+ starter for the public UnlimitGen HTTP API.

Defaults to offline --dry-run mode (0 network calls) so it can be verified safely
in CI or local environments without an API key.
"""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import os
import re
import sys
from typing import Any
from urllib import error, parse, request
import uuid

API_BASE_URL = "https://api.unlimitgen.com/v1"
DOCS_BASE_URL = "https://unlimitgen.com/docs/api"
KEY_PREFIX = "ug_"
KEY_PATTERN = re.compile(r"^ug_[A-Za-z0-9_-]{8,128}$")
IDEMPOTENCY_PATTERN = re.compile(r"^[A-Za-z0-9_.:-]{8,128}$")

VALID_OPERATIONS = ("chat", "image", "speech", "transcription", "video")

CATALOG_MODELS: dict[str, tuple[str, ...]] = {
    "image": (
        "nano-banana-3",
        "nano-banana-2.1",
        "nano-banana-pro",
        "nano-banana-2-lite",
        "chatgpt-image-2.6-fast",
        "chatgpt-image-2.6-thinking",
    ),
    "speech": (
        "eleven_v4",
        "eleven_v4_turbo",
        "gemini-3.8-flash-tts",
    ),
    "transcription": ("gemini-3.5-transcribe",),
    "video": (
        "gemini-omni-1.2-flash",
        "veo-3.1-lite",
    ),
    "text": (
        "gemini-4-hydrogen",
        "gemini-3.5-flash-lite",
        "gpt-6.1-terra",
        "claude-sonnet-5-5",
        "claude-haiku-5-5",
    ),
}


@dataclass(frozen=True)
class PlanQuota:
    plan_id: str
    name: str
    price_rub: int
    period_days: int
    images_per_hour: int
    speech_chars_per_hour: int
    transcription_minutes_per_hour: int
    text_tokens_per_hour: int
    video_credits_per_period: int
    parallelism: int


PLANS: dict[str, PlanQuota] = {
    "creator": PlanQuota(
        plan_id="creator",
        name="Creator",
        price_rub=2990,
        period_days=30,
        images_per_hour=125,
        speech_chars_per_hour=200_000,
        transcription_minutes_per_hour=30,
        text_tokens_per_hour=200_000,
        video_credits_per_period=60,
        parallelism=5,
    ),
    "pro": PlanQuota(
        plan_id="pro",
        name="Pro",
        price_rub=4990,
        period_days=30,
        images_per_hour=500,
        speech_chars_per_hour=500_000,
        transcription_minutes_per_hour=60,
        text_tokens_per_hour=500_000,
        video_credits_per_period=150,
        parallelism=15,
    ),
    "business": PlanQuota(
        plan_id="business",
        name="Business",
        price_rub=12000,
        period_days=30,
        images_per_hour=1000,
        speech_chars_per_hour=1_000_000,
        transcription_minutes_per_hour=240,
        text_tokens_per_hour=2_000_000,
        video_credits_per_period=600,
        parallelism=25,
    ),
}


def validate_api_key_format(api_key: str) -> bool:
    """Validate UnlimitGen customer API key shape (prefix ug_, no whitespace)."""
    return bool(api_key) and bool(KEY_PATTERN.fullmatch(api_key))


def new_idempotency_key() -> str:
    """Generate a UUIDv4 compatible with the UnlimitGen Idempotency-Key header."""
    value = str(uuid.uuid4())
    if not IDEMPOTENCY_PATTERN.fullmatch(value):
        raise ValueError("Generated Idempotency-Key does not satisfy UnlimitGen contract")
    return value


def _endpoint(path: str, query: dict[str, str] | None = None) -> str:
    url = f"{API_BASE_URL}/{path.lstrip('/')}"
    if query:
        url = f"{url}?{parse.urlencode(query)}"
    parsed = parse.urlparse(url)
    if parsed.scheme != "https" or parsed.netloc != "api.unlimitgen.com":
        raise ValueError(f"Refusing non-UnlimitGen API URL: {url}")
    return url


def build_models_request(operation: str = "chat") -> dict[str, Any]:
    if operation not in VALID_OPERATIONS:
        raise ValueError(f"Unsupported operation: {operation}")
    return {
        "method": "GET",
        "url": _endpoint("models", {"operation": operation}),
        "headers": {
            "Authorization": "Bearer $UNLIMITGEN_API_KEY",
            "Accept": "application/json",
        },
        "body": None,
    }


def build_usage_request() -> dict[str, Any]:
    return {
        "method": "GET",
        "url": _endpoint("usage"),
        "headers": {
            "Authorization": "Bearer $UNLIMITGEN_API_KEY",
            "Accept": "application/json",
        },
        "body": None,
    }


def build_chat_request(
    model: str,
    prompt: str,
    idempotency_key: str | None = None,
    max_tokens: int = 512,
) -> dict[str, Any]:
    if model not in CATALOG_MODELS["text"]:
        raise ValueError(f"Unknown text model: {model}")
    if not prompt.strip():
        raise ValueError("Prompt must be non-empty")
    key = idempotency_key or new_idempotency_key()
    if not IDEMPOTENCY_PATTERN.fullmatch(key):
        raise ValueError("Invalid Idempotency-Key format")
    return {
        "method": "POST",
        "url": _endpoint("chat/completions"),
        "headers": {
            "Authorization": "Bearer $UNLIMITGEN_API_KEY",
            "Idempotency-Key": key,
            "Content-Type": "application/json",
        },
        "body": {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
        },
    }


def build_image_request(
    prompt: str,
    model: str = "nano-banana-3",
    size: str = "1024x1024",
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    if model not in CATALOG_MODELS["image"]:
        raise ValueError(f"Unknown image model: {model}")
    if not prompt.strip():
        raise ValueError("Prompt must be non-empty")
    key = idempotency_key or new_idempotency_key()
    if not IDEMPOTENCY_PATTERN.fullmatch(key):
        raise ValueError("Invalid Idempotency-Key format")
    return {
        "method": "POST",
        "url": _endpoint("images/generations"),
        "headers": {
            "Authorization": "Bearer $UNLIMITGEN_API_KEY",
            "Idempotency-Key": key,
            "Content-Type": "application/json",
        },
        "body": {
            "model": model,
            "prompt": prompt,
            "size": size,
        },
    }


def build_request_status_request(request_id: str) -> dict[str, Any]:
    if not IDEMPOTENCY_PATTERN.fullmatch(request_id):
        raise ValueError("Invalid request_id")
    return {
        "method": "GET",
        "url": _endpoint(f"requests/{parse.quote(request_id, safe='')}"),
        "headers": {
            "Authorization": "Bearer $UNLIMITGEN_API_KEY",
            "Accept": "application/json",
        },
        "body": None,
    }


def check_hourly_quota(
    plan_id: str,
    *,
    images: int = 0,
    speech_chars: int = 0,
    transcription_minutes: int = 0,
    text_tokens: int = 0,
    video_credits: int = 0,
    parallel_tasks: int = 1,
) -> dict[str, Any]:
    if plan_id not in PLANS:
        raise ValueError(f"Unknown plan: {plan_id}")
    plan = PLANS[plan_id]
    checks = {
        "images_per_hour": (images, plan.images_per_hour),
        "speech_chars_per_hour": (speech_chars, plan.speech_chars_per_hour),
        "transcription_minutes_per_hour": (
            transcription_minutes,
            plan.transcription_minutes_per_hour,
        ),
        "text_tokens_per_hour": (text_tokens, plan.text_tokens_per_hour),
        "video_credits_per_period": (video_credits, plan.video_credits_per_period),
        "parallelism": (parallel_tasks, plan.parallelism),
    }
    exceeded = [metric for metric, (requested, limit) in checks.items() if requested > limit]
    utilization = {
        metric: {
            "requested": requested,
            "limit": limit,
            "remaining": max(limit - requested, 0),
            "fits": requested <= limit,
        }
        for metric, (requested, limit) in checks.items()
    }
    return {
        "plan": asdict(plan),
        "fits": len(exceeded) == 0,
        "exceeded": exceeded,
        "utilization": utilization,
    }


def execute_live_request(spec: dict[str, Any], api_key: str, timeout: int = 30) -> dict[str, Any]:
    if not validate_api_key_format(api_key):
        raise ValueError("UNLIMITGEN_API_KEY must start with 'ug_' and contain 8-128 valid chars")
    headers = dict(spec["headers"])
    headers["Authorization"] = f"Bearer {api_key}"
    data = json.dumps(spec["body"]).encode("utf-8") if spec["body"] is not None else None
    req = request.Request(spec["url"], data=data, headers=headers, method=spec["method"])
    try:
        with request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return {
                "ok": True,
                "status": resp.status,
                "network_calls": 1,
                "response": json.loads(raw) if raw else None,
            }
    except error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        return {
            "ok": False,
            "status": exc.code,
            "network_calls": 1,
            "error_body": raw,
        }


def run_offline_self_check(args: argparse.Namespace) -> dict[str, Any]:
    synthetic_valid_key = KEY_PREFIX + ("0" * 16)
    synthetic_invalid_keys = ["", "sk-invalid", "ug_short", KEY_PREFIX + "bad space"]
    key_validation = {
        "valid_sample_accepted": validate_api_key_format(synthetic_valid_key),
        "invalid_samples_rejected": all(
            not validate_api_key_format(sample) for sample in synthetic_invalid_keys
        ),
    }

    models_req = build_models_request(operation=args.operation)
    usage_req = build_usage_request()
    chat_req = build_chat_request(
        model=args.chat_model,
        prompt=args.prompt,
    )
    image_req = build_image_request(
        prompt=args.image_prompt,
        model=args.image_model,
    )
    status_req = build_request_status_request(chat_req["headers"]["Idempotency-Key"])

    quota_report = check_hourly_quota(
        args.plan,
        images=args.images,
        speech_chars=args.speech_chars,
        transcription_minutes=args.transcription_minutes,
        text_tokens=args.text_tokens,
        video_credits=args.video_credits,
        parallel_tasks=args.parallel,
    )
    all_plans_verified = all(
        check_hourly_quota(pid, images=10, text_tokens=5000, parallel_tasks=1)["fits"]
        for pid in ("creator", "pro", "business")
    )

    checks_passed = (
        key_validation["valid_sample_accepted"]
        and key_validation["invalid_samples_rejected"]
        and models_req["url"] == f"{API_BASE_URL}/models?operation={args.operation}"
        and chat_req["url"] == f"{API_BASE_URL}/chat/completions"
        and image_req["url"] == f"{API_BASE_URL}/images/generations"
        and image_req["body"]["model"] == args.image_model
        and bool(IDEMPOTENCY_PATTERN.fullmatch(chat_req["headers"]["Idempotency-Key"]))
        and bool(IDEMPOTENCY_PATTERN.fullmatch(image_req["headers"]["Idempotency-Key"]))
        and all_plans_verified
    )

    return {
        "ok": checks_passed,
        "mode": "dry-run",
        "network_calls": 0,
        "api_base_url": API_BASE_URL,
        "docs_url": DOCS_BASE_URL,
        "billing": {
            "provider": "Antilopay",
            "method": "СБП (QR / ссылка)",
            "period_days": 30,
            "auto_renewal": False,
        },
        "key_validation": key_validation,
        "requests": {
            "models": models_req,
            "usage": usage_req,
            "chat": chat_req,
            "image": image_req,
            "request_status": status_req,
        },
        "quota_check": quota_report,
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="UnlimitGen HTTP API Python starter (stdlib-only, offline --dry-run by default)."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=True,
        help="Run offline validation and request assembly without making network calls (default).",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Execute a live HTTP request using UNLIMITGEN_API_KEY.",
    )
    parser.add_argument(
        "--action",
        choices=("models", "usage", "chat", "image"),
        default="models",
        help="Endpoint to invoke in --live mode.",
    )
    parser.add_argument("--operation", choices=VALID_OPERATIONS, default="chat")
    parser.add_argument("--chat-model", default="claude-sonnet-5-5")
    parser.add_argument("--image-model", default="nano-banana-3")
    parser.add_argument("--prompt", default="Назови три идеи для обложки статьи про AI-автоматизацию.")
    parser.add_argument(
        "--image-prompt",
        default="Минималистичная студийная фотография керамической чашки на тёплом льняном фоне, мягкий дневной свет.",
    )
    parser.add_argument("--plan", choices=tuple(PLANS.keys()), default="creator")
    parser.add_argument("--images", type=int, default=40)
    parser.add_argument("--speech-chars", type=int, default=25000)
    parser.add_argument("--transcription-minutes", type=int, default=10)
    parser.add_argument("--text-tokens", type=int, default=50000)
    parser.add_argument("--video-credits", type=int, default=5)
    parser.add_argument("--parallel", type=int, default=3)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.live:
        api_key = os.environ.get("UNLIMITGEN_API_KEY", "")
        if not validate_api_key_format(api_key):
            print(
                json.dumps(
                    {
                        "ok": False,
                        "network_calls": 0,
                        "error": "Set UNLIMITGEN_API_KEY with a valid ug_ key before using --live.",
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 2
        if args.action == "models":
            spec = build_models_request(args.operation)
        elif args.action == "usage":
            spec = build_usage_request()
        elif args.action == "chat":
            spec = build_chat_request(args.chat_model, args.prompt)
        else:
            spec = build_image_request(args.image_prompt, model=args.image_model)
        result = execute_live_request(spec, api_key)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1

    report = run_offline_self_check(args)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
