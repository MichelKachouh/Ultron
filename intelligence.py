
import time

import httpx
from google import genai
from google.genai import errors

from config import (
    API_KEY,
    MODEL_NAME,
    MAX_HISTORY_MESSAGES,
    SYSTEM_INSTRUCTION,
)


class UltronIntelligence:
    def __init__(self):
        if not API_KEY:
            raise ValueError("GEMINI_API_KEY is missing from .env")

        self.client = genai.Client(
            api_key=API_KEY,
            http_options={"retry_options": {"attempts": 1}}
        )

    def respond(self, user_input, history):
        messages = history[-MAX_HISTORY_MESSAGES:] + [
            {
                "role": "user",
                "parts": [{"text": user_input}]
            }
        ]

        response_text = ""
        start_time = time.perf_counter()

        try:
            stream = self.client.models.generate_content_stream(
                model=MODEL_NAME,
                contents=messages,
                config={
                    "system_instruction": SYSTEM_INSTRUCTION
                }
            )

            print("\nULTRON: ", end="", flush=True)

            for chunk in stream:
                if chunk.text:
                    response_text += chunk.text
                    print(chunk.text, end="", flush=True)

            print()
            elapsed = time.perf_counter() - start_time
            print(f"[Response time: {elapsed:.2f}s]")

            if not response_text.strip():
                print("ULTRON: No text response was generated.")
                return None

            return response_text

        except errors.APIError as error:
            print(f"\nULTRON: Gemini API error ({error.code}).")
            return None

        except httpx.RequestError:
            print("\nULTRON: Unable to connect to Gemini.")
            return None

    def close(self):
        self.client.close()
