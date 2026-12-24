import requests
from requests import RequestException

from app.core.config import Settings


class OllamaService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.generate_url = f"{settings.ollama_base_url}/api/generate"

    def generate(self, prompt: str, system_prompt: str) -> str:
        payload = {
            "model": self.settings.ollama_model,
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "options": {
                "num_ctx": self.settings.max_context_tokens,
                "temperature": self.settings.default_temperature,
            },
        }

        try:
            response = requests.post(
                self.generate_url,
                json=payload,
                timeout=self.settings.ollama_timeout_seconds,
            )
            response.raise_for_status()
            body = response.json()
        except RequestException as exc:
            raise RuntimeError(
                "Failed to reach Ollama. Ensure Ollama is running and model is pulled."
            ) from exc

        text = str(body.get("response", "")).strip()
        if not text:
            raise RuntimeError("Ollama returned an empty response.")
        return text
