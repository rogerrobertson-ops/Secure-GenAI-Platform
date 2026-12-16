"""Client for any OpenAI-compatible model API (Ollama, vLLM, LiteLLM, managed gateways)."""
from dataclasses import dataclass

import httpx


class ModelUnavailable(Exception):
    pass


@dataclass
class Completion:
    text: str
    input_tokens: int
    output_tokens: int


class ModelClient:
    def __init__(self, base_url: str, chat_model: str, embed_model: str, timeout_s: float):
        self.chat_model = chat_model
        self.embed_model = embed_model
        self._http = httpx.AsyncClient(base_url=base_url.rstrip("/") + "/", timeout=timeout_s)

    async def embed(self, texts: list[str]) -> list[list[float]]:
        data = await self._post("embeddings", {"model": self.embed_model, "input": texts})
        return [item["embedding"] for item in sorted(data["data"], key=lambda d: d["index"])]

    async def chat(self, messages: list[dict], max_tokens: int, temperature: float) -> Completion:
        data = await self._post(
            "chat/completions",
            {"model": self.chat_model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature},
        )
        usage = data.get("usage") or {}
        return Completion(
            text=data["choices"][0]["message"]["content"].strip(),
            input_tokens=int(usage.get("prompt_tokens", 0)),
            output_tokens=int(usage.get("completion_tokens", 0)),
        )

    async def available_models(self) -> set[str]:
        try:
            response = await self._http.get("models")
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ModelUnavailable(str(exc)) from exc
        return {m["id"] for m in response.json().get("data", [])}

    async def _post(self, path: str, payload: dict) -> dict:
        try:
            response = await self._http.post(path, json=payload)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise ModelUnavailable(f"model API call to {path} failed: {exc}") from exc
        return response.json()

    async def close(self) -> None:
        await self._http.aclose()
