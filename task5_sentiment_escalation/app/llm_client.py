
import requests

OLLAMA_API = "http://127.0.0.1:11434/api/generate"
OLLAMA_MODEL = "llama3:latest"


def call_ollama(prompt, timeout=300, json_mode=True):
    """
    Send a prompt to Ollama.
    Returns the model's response as text.
    """

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "keep_alive": "10m",
        "options": {
            "temperature": 0.1,
            "num_predict": 256,
        },
    }

    if json_mode:
        payload["format"] = "json"

    try:
        response = requests.post(
            OLLAMA_API,
            json=payload,
            timeout=timeout,
        )

        response.raise_for_status()

        result = response.json().get("response", "").strip()

        if not result:
            raise ValueError("Ollama returned an empty response.")

        return result

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Could not communicate with Ollama: {exc}"
        ) from exc
