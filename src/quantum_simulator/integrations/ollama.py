"""Talk to an Ollama server, which runs language models on this computer, through its HTTP API."""

import json
import logging
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)

DEFAULT_URL = "http://localhost:11434"
# Loading a model and answering on a laptop CPU can take minutes.
_TIMEOUT_SECONDS = 600


class OllamaClient:
    """Send requests to one Ollama server. Every call waits for the server, so keep them off the GUI thread."""

    def __init__(self, url: str = DEFAULT_URL):
        self.url = url.rstrip("/")

    def models(self) -> list[str]:
        """The names of the models installed on the server."""
        reply = self._request("/api/tags")
        return [model["name"] for model in reply["models"]]

    def chat(
        self, model: str, messages: list[dict[str, str]], response_format: dict | None = None, max_tokens: int | None = None
    ) -> str:
        """Return the model's next message, cut off after max_tokens if given.

        With a JSON schema as response_format, the reply is JSON that follows it.
        """
        options = {"temperature": 0}
        if max_tokens is not None:
            options["num_predict"] = max_tokens
        body = {"model": model, "messages": messages, "stream": False, "options": options}
        if response_format is not None:
            body["format"] = response_format
        reply = self._request("/api/chat", body)
        logger.debug("%s replied in %.1f s", model, reply.get("total_duration", 0) / 1e9)
        return reply["message"]["content"]

    def _request(self, path: str, body: dict | None = None) -> dict:
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = Request(self.url + path, data=data, headers={"Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=_TIMEOUT_SECONDS) as response:
                return json.load(response)
        except HTTPError as error:
            # Ollama explains a refused request, such as an unknown model, in the "error" field of the body.
            try:
                detail = json.load(error)["error"]
            except (ValueError, KeyError, TypeError):
                detail = error.reason
            raise ConnectionError(f"Ollama: {detail}") from error
        except URLError as error:
            raise ConnectionError(f"Could not reach Ollama at {self.url}. Is it running?") from error
