
import httpx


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
                },
                timeout=300.0,
            )

            response.raise_for_status()
            data = response.json()
            generated_text = data["response"].strip()

            if not generated_text:
                raise OllamaError(
                    "Ollama returned an empty response."
                )

            return generated_text

        except OllamaError:
            raise

        except (
            httpx.HTTPError,
            KeyError,
            ValueError,
        ) as exc:
            raise OllamaError(
                "Failed to generate a response from Ollama."
            ) from exc
