import httpx
import time


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "llama3:latest"


def generate_answer(
    system_prompt: str,
    user_prompt: str,
) -> str:
    """Generate a response using the local Ollama model."""

    payload = {
        "model": MODEL_NAME,
        "stream": False,
        "messages": [
            {
                "role": "system",
                "content": system_prompt,
            },
            {
                "role": "user",
                "content": user_prompt,
            },
        ],
        "options": {
            "temperature": 0.1,
            "num_predict": 256,
        },
    }

    print("\\n========== OLLAMA GENERATION DIAGNOSTICS ==========")
    print("Model:", MODEL_NAME)
    print("System prompt characters:", len(system_prompt))
    print("User prompt characters:", len(user_prompt))
    print("Total prompt characters:", len(system_prompt) + len(user_prompt))

    start = time.perf_counter()

    try:
        response = httpx.post(
            OLLAMA_URL,
            json=payload,
            timeout=600.0,
        )
        elapsed = time.perf_counter() - start

        print("HTTP status:", response.status_code)
        print("HTTP request duration:", round(elapsed, 2), "seconds")

        response.raise_for_status()
        result = response.json()

        load_duration = result.get("load_duration")
        prompt_eval = result.get("prompt_eval_duration")
        generation = result.get("eval_duration")
        total_duration = result.get("total_duration")
        prompt_tokens = result.get("prompt_eval_count")
        generated_tokens = result.get("eval_count")

        def seconds(value):
            return round(value / 1_000_000_000, 2) if value is not None else "Unavailable"

        print("Model loading:", seconds(load_duration), "seconds")
        print("Prompt evaluation:", seconds(prompt_eval), "seconds")
        print("Token generation:", seconds(generation), "seconds")
        print("Ollama internal total:", seconds(total_duration), "seconds")
        print("Prompt tokens:", prompt_tokens)
        print("Generated tokens:", generated_tokens)

        if generation and generated_tokens is not None:
            speed = generated_tokens / (generation / 1_000_000_000)
            print("Generation speed:", round(speed, 2), "tokens/sec")
        else:
            print("Generation speed: Unavailable")

        print("Total HTTP duration:", round(elapsed, 2), "seconds")
        print("===================================================\\n")

        return result["message"]["content"].strip()

    except Exception:
        print(
            "OLLAMA REQUEST FAILED AFTER:",
            round(time.perf_counter() - start, 2),
            "seconds",
        )
        raise
