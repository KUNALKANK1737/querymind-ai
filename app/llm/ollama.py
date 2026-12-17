import logging

import httpx


logger = logging.getLogger(__name__)


class OllamaError(RuntimeError):
    """Raised when the Ollama service fails."""


class OllamaClient:
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        model: str = "qwen2.5:3b",
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate(self, prompt: str) -> str:
        try:
            response = httpx.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "keep_alive": "30m",
                    "options": {
                        "temperature": 0,
                        "num_predict": 256,
                    },
                },
                timeout=300.0,
            )

            response.raise_for_status()
            data = response.json()

            load_duration = data.get("load_duration", 0) / 1_000_000_000
            prompt_duration = data.get("prompt_eval_duration", 0) / 1_000_000_000
            generation_duration = data.get("eval_duration", 0) / 1_000_000_000

            logger.info("Ollama model loading: %.3f seconds", load_duration)
            logger.info("Ollama prompt evaluation: %.3f seconds", prompt_duration)
            logger.info("Ollama token generation: %.3f seconds", generation_duration)

            logger.info(
                "Ollama prompt tokens: %s | Generated tokens: %s",
                data.get("prompt_eval_count", 0),
                data.get("eval_count", 0),
            )

            generated_text = data["response"].strip()

            if not generated_text:
                raise OllamaError("Ollama returned an empty response.")

            return generated_text

        except OllamaError:
            raise

        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise OllamaError(
                "Failed to generate a response from Ollama."
            ) from exc