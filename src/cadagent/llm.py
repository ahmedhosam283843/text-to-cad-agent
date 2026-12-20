"""Local Ollama models behind one small wrapper. Every call returns usage so cost can be reported."""
from __future__ import annotations

import base64
import time
from pathlib import Path
from typing import Any, Callable, Optional, Type

from pydantic import BaseModel

from .config import Settings
from .schemas import LLMUsage


class LLMClient:
    """Thin wrapper: chat(...) -> (text, usage), structured(...) -> (model_obj, usage)."""

    def __init__(self, settings: Settings, role: str = "code"):
        """role "code" uses settings.model, "spec" settings.spec_model (if set), "vision" settings.vision_model."""
        self.s = settings
        self.role = role
        self.spec = role == "spec" and bool(settings.spec_model)
        self.model = {"spec": settings.spec_model, "vision": settings.vision_model}.get(role) or settings.model

    def preflight(self) -> None:
        """Fail early with an actionable message if the local model server/model is missing."""
        import json
        import urllib.request
        try:
            with urllib.request.urlopen(f"{self.s.base_url}/api/tags", timeout=5) as r:
                names = [m["name"] for m in json.load(r).get("models", [])]
        except OSError as e:
            raise SystemExit(f"Ollama is not reachable at {self.s.base_url} ({e}).\n"
                             "Install it from https://ollama.com/download and start it (`ollama serve`).")
        if not any(n == self.model or n.split(":")[0] == self.model for n in names):
            raise SystemExit(f"Model '{self.model}' is not pulled. Run: ollama pull {self.model}\n"
                             f"Available: {', '.join(names) or 'none'}")

    def _chat_model(self, temperature: float, seed: Optional[int]):
        from langchain_ollama import ChatOllama
        return ChatOllama(model=self.model, base_url=self.s.base_url, temperature=temperature,
                          seed=seed if seed is not None else self.s.seed, num_ctx=self.s.num_ctx,
                          keep_alive=self.s.keep_alive, **self._reasoning())

    def _reasoning(self) -> dict:
        if self.role == "vision":                       # describe, do not think; and never run on forever
            return {"reasoning": False, "num_predict": 400}
        if self.spec:
            return {"reasoning": self.s.spec_think}
        if self.s.think:
            return {"reasoning": {"true": True, "false": False}.get(self.s.think.lower(), self.s.think)}
        return {}

    @staticmethod
    def _messages(system: str, user: str, image: Optional[Path] = None) -> list:
        if image is None:
            return [("system", system), ("human", user)]
        b64 = base64.b64encode(Path(image).read_bytes()).decode()
        return [("system", system), ("human", [{"type": "text", "text": user},
                                               {"type": "image_url", "image_url": f"data:image/png;base64,{b64}"}])]

    @staticmethod
    def _usage(node: str, model: str, msg: Any, dt: float) -> LLMUsage:
        um = getattr(msg, "usage_metadata", None) or {}
        return LLMUsage(node=node, model=model, input_tokens=int(um.get("input_tokens", 0)),
                        output_tokens=int(um.get("output_tokens", 0)), duration_s=round(dt, 3))

    def chat(self, node: str, system: str, user: str, temperature: float, seed: Optional[int] = None):
        llm = self._chat_model(temperature, seed)
        t0 = time.time()
        msg = llm.invoke([("system", system), ("human", user)])
        return msg.content, self._usage(node, self.model, msg, time.time() - t0)

    def structured(self, node: str, system: str, user: str, schema: Type[BaseModel], temperature: float = 0.0,
                   image: Optional[Path] = None):
        """JSON answer validated against `schema`; `image` (a PNG) is shown to the model with the user text."""
        llm = self._chat_model(temperature, None)
        runnable = llm.with_structured_output(schema, include_raw=True, method="json_schema")
        t0 = time.time()
        out = runnable.invoke(self._messages(system, user, image))
        usage = self._usage(node, self.model, out["raw"], time.time() - t0)
        if out.get("parsed") is None:
            meta = getattr(out["raw"], "response_metadata", None) or {}
            raise ValueError(f"structured output failed ({self.model}, stop reason {meta.get('done_reason')}, "
                             f"{usage.output_tokens} tokens out): {out.get('parsing_error')}")
        return out["parsed"], usage


class ScriptedLLM(LLMClient):
    """Offline stand-in for tests / dry runs. `responder(node, system, user)` returns text or a model."""

    def __init__(self, settings: Settings, responder: Callable[[str, str, str], Any]):
        super().__init__(settings)
        self.model = "scripted"
        self.responder = responder

    def chat(self, node, system, user, temperature, seed=None):
        return self.responder(node, system, user), LLMUsage(node=node, model="scripted")

    def structured(self, node, system, user, schema, temperature=0.0, image=None):
        out = self.responder(node, system, user)
        if isinstance(out, dict):
            out = schema.model_validate(out)
        return out, LLMUsage(node=node, model="scripted")
