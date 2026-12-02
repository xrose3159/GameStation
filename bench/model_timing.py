"""Queue-independent model-time accounting.

Server measurements need an explicit, documented field mapping. Normalized
token costs need an explicit rate profile. Neither falls back to request wall
time, TTFT subtraction, unrelated probes, or an assumed token generation rate.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
from typing import Any


class ModelTimingError(RuntimeError):
    """This episode cannot be scored using the requested model-time policy."""


def _number(value: Any, name: str, *, positive: bool = False) -> float:
    if isinstance(value, bool):
        raise ValueError(f"Invalid {name}: boolean")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Missing or invalid {name}") from exc
    if not math.isfinite(result) or result < 0 or (positive and result == 0):
        raise ValueError(f"Invalid {name}: must be finite and {'positive' if positive else 'nonnegative'}")
    return result


def _tokens(usage: dict, name: str, *, default=None) -> int:
    value = _number(usage.get(name, default), name)
    if not value.is_integer():
        raise ValueError(f"Invalid {name}: token count must be an integer")
    return int(value)


class ModelTimingPolicy:
    def __init__(self, model: str, *, mode: str | None = None,
                 config_path: str | Path | None = None):
        self.model = model
        self.mode = mode or os.getenv("BENCH_MODEL_TIMING", "server")
        if self.mode not in {"server", "normalized"}:
            raise ValueError("Model timing must be server or normalized")
        path = config_path or os.getenv("BENCH_TIMING_CONFIG")
        self.profile = None
        self.digest = None
        if path:
            data = Path(path).read_bytes()
            config = json.loads(data)
            if config.get("schema_version") != 1:
                raise ValueError("Timing config must have schema_version=1")
            self.digest = hashlib.sha256(data).hexdigest()
            self.profile = config.get("models", {}).get(model, {}).get(self.mode)

    def metadata(self) -> dict:
        return {"timing_mode": self.mode, "timing_profile_sha256": self.digest,
                "model": self.model}

    def preflight(self) -> None:
        """Reject missing setup before making a paid request for a paused episode."""
        p = self.profile
        try:
            if not isinstance(p, dict) or not str(p.get("reference") or "").strip():
                raise ValueError(f"Configure a documented {self.mode} timing profile for {self.model}")
            if self.mode == "server":
                if p.get("excludes_queue") is not True or p.get("includes_reasoning") is not True:
                    raise ValueError("Confirm the server timer excludes queue time and includes hidden reasoning")
                names = ["inference_ms"] if p.get("inference_ms") else ["prefill_ms", "decode_ms"]
                for name in names + [n for n in ("queue_ms", "reasoning_ms") if n in p]:
                    source = p.get(name)
                    if not isinstance(source, str) or not source.startswith(("body.", "headers.")):
                        raise ValueError(f"Invalid server field mapping: {name}")
            else:
                self._normalized(p, {"prompt_tokens": 1, "completion_tokens": 1, "reasoning_tokens": 0})
        except (ValueError, TypeError) as exc:
            raise ModelTimingError(f"{exc}; use --timing-config with your verified profile") from exc

    def invalid(self, reason: str) -> dict:
        return {**self.metadata(), "timing_valid": False, "timing_source": "unavailable",
                "timing_error": reason, "delta_s": None, "model_time_s": None}

    def evaluate(self, *, body: dict, headers: dict, usage: dict) -> dict:
        try:
            profile = self.profile
            if not isinstance(profile, dict):
                raise ValueError(f"No {self.mode} timing profile for {self.model}; configure BENCH_TIMING_CONFIG")
            if not isinstance(profile.get("reference"), str) or not profile["reference"].strip():
                raise ValueError("Timing profile needs a reference describing its measurement/rate provenance")
            result = (self._server(profile, body, headers) if self.mode == "server"
                      else self._normalized(profile, usage))
            return {**self.metadata(), **result, "timing_valid": True,
                    "timing_reference": profile["reference"],
                    "includes_network_queue": False, "delta_s": result["model_time_s"]}
        except (ValueError, TypeError, KeyError, AttributeError) as exc:
            return self.invalid(str(exc))

    @staticmethod
    def _server(profile: dict, body: dict, headers: dict) -> dict:
        if profile.get("excludes_queue") is not True or profile.get("includes_reasoning") is not True:
            raise ValueError("Server profile must confirm excludes_queue=true and includes_reasoning=true")
        headers = {str(k).lower(): v for k, v in headers.items()}
        evidence = {}

        def seconds(name: str) -> float:
            source = profile.get(name)
            if not isinstance(source, str):
                raise ValueError(f"Missing server field mapping: {name}")
            if source.startswith("headers."):
                value = headers.get(source[len("headers."):].lower())
            elif source.startswith("body."):
                value = body
                for component in source[len("body."):].split("."):
                    value = value.get(component) if isinstance(value, dict) else None
            else:
                raise ValueError(f"{name} must map to headers.<name> or body.<path>")
            milliseconds = _number(value, name)
            evidence[name] = {"field": source, "ms": milliseconds}
            return milliseconds / 1000

        parts = {}
        if profile.get("inference_ms"):
            total = seconds("inference_ms")
        else:
            parts["model_prefill_s"] = seconds("prefill_ms")
            parts["model_decode_s"] = seconds("decode_ms")
            total = parts["model_prefill_s"] + parts["model_decode_s"]
        if total <= 0:
            raise ValueError("Server inference time must be positive")
        if profile.get("reasoning_ms"):
            parts["model_reasoning_s"] = seconds("reasoning_ms")
            if parts["model_reasoning_s"] > parts.get("model_decode_s", total):
                raise ValueError("Reasoning duration exceeds the inference/decode duration")
        if profile.get("queue_ms"):
            parts["server_queue_s"] = seconds("queue_ms")
        return {"timing_source": "server_inference", "timing_quality": "server_reported",
                "model_time_s": total, **parts, "timing_evidence": evidence}

    @staticmethod
    def _normalized(profile: dict, usage: dict) -> dict:
        # This is a reference-compute budget, not a measurement of this request.
        input_tokens = _tokens(usage, "prompt_tokens")
        output_tokens = _tokens(usage, "completion_tokens")
        cached = _tokens(usage, "cached_tokens", default=0) if usage.get("cached_tokens") is not None else 0
        if cached > input_tokens:
            raise ValueError("Cached tokens exceed input tokens")
        inclusive = profile.get("output_tokens_include_reasoning")
        if type(inclusive) is not bool:
            raise ValueError("Specify output_tokens_include_reasoning in the rate profile")
        reasoning = (_tokens(usage, "reasoning_tokens")
                     if usage.get("reasoning_tokens") is not None else None)
        if inclusive:
            if reasoning is not None and reasoning > output_tokens:
                raise ValueError("Reasoning tokens exceed inclusive output tokens")
            decode_tokens = output_tokens
        else:
            if reasoning is None:
                raise ValueError("Separate reasoning token count is required by this profile")
            decode_tokens = output_tokens + reasoning
        prefill_rate = _number(profile.get("prefill_tokens_per_second"), "prefill rate", positive=True)
        decode_rate = _number(profile.get("decode_tokens_per_second"), "decode rate", positive=True)
        cached_rate = _number(profile.get("cached_prefill_tokens_per_second", prefill_rate),
                              "cached prefill rate", positive=True)
        prefill = (input_tokens - cached) / prefill_rate + cached / cached_rate
        decode = decode_tokens / decode_rate
        if prefill + decode <= 0:
            raise ValueError("Normalized model time must be positive")
        return {"timing_source": "normalized_tokens", "timing_quality": "estimated",
                "model_time_s": prefill + decode, "model_prefill_s": prefill,
                "model_decode_s": decode,
                "model_reasoning_s": reasoning / decode_rate if reasoning is not None else None,
                "timing_evidence": {
                    "input_tokens": input_tokens, "cached_tokens": cached,
                    "decode_tokens_including_reasoning": decode_tokens,
                    "reasoning_tokens": reasoning, "output_tokens_include_reasoning": inclusive,
                    "prefill_tokens_per_second": prefill_rate,
                    "cached_prefill_tokens_per_second": cached_rate,
                    "decode_tokens_per_second": decode_rate,
                }}


MODEL_TIMING_FIELDS = (
    "model_time_s", "model_prefill_s", "model_decode_s", "model_reasoning_s",
    "server_queue_s", "timing_valid", "timing_source", "timing_quality",
    "timing_mode", "timing_profile_sha256", "timing_reference", "timing_evidence",
    "timing_error", "includes_network_queue", "model", "api_protocol", "raw_total_s", "request_id",
)
