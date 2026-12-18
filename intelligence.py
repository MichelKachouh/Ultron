
import time
import uuid

import httpx
from google import genai
from google.genai import errors, types

from config import (
    GEMINI_RETRY_ATTEMPTS,
    GEMINI_RETRY_INITIAL_DELAY,
    GEMINI_RETRY_JITTER,
    GEMINI_RETRY_MAX_DELAY,
    GEMINI_TIMEOUT_SECONDS,
    API_KEY,
    MODEL_NAME,
    MAX_HISTORY_MESSAGES,
    SYSTEM_INSTRUCTION,
)
from audit import NULL_AUDIT_LOGGER
from network import NetworkRetryPolicy
from tools.dispatcher import execute_tool
from tools.gemini_tools import GEMINI_TOOL_CONFIG, make_function_response


class UltronIntelligence:
    def __init__(self, client=None, retry_policy=None, audit_logger=None):
        self.audit_logger = audit_logger or NULL_AUDIT_LOGGER
        self.retry_policy = retry_policy or NetworkRetryPolicy(
            attempts=GEMINI_RETRY_ATTEMPTS,
            initial_delay=GEMINI_RETRY_INITIAL_DELAY,
            max_delay=GEMINI_RETRY_MAX_DELAY,
            jitter=GEMINI_RETRY_JITTER,
        )
        if client is not None:
            self.client = client
            return
        if not API_KEY:
            raise ValueError("GEMINI_API_KEY is missing from .env")

        self.client = genai.Client(
            api_key=API_KEY,
            http_options={
                "timeout": int(GEMINI_TIMEOUT_SECONDS * 1000),
                "retry_options": {"attempts": 1},
            },
        )

    def respond(
        self,
        user_input,
        history,
        approval_callback=None,
        approval_adapter=None,
        cancellation_token=None,
        stream_callback=None,
    ):
        correlation_id = str(uuid.uuid4())
        messages = history[-MAX_HISTORY_MESSAGES:] + [
            {
                "role": "user",
                "parts": [{"text": user_input}],
            }
        ]

        if cancellation_token and cancellation_token.cancelled:
            return None
        stream = final_stream = None
        response_text = ""
        tool_requests = []
        model_parts = []

        start_time = time.perf_counter()

        try:
            # Initial Gemini request.
            stream = self.retry_policy.stream(
                lambda: self.client.models.generate_content_stream(
                    model=MODEL_NAME,
                    contents=messages,
                    config=GEMINI_TOOL_CONFIG.model_copy(
                        update={"system_instruction": SYSTEM_INSTRUCTION}
                    ),
                ),
                self.audit_logger,
                correlation_id,
                cancellation_token=cancellation_token,
            )

            print("\nULTRON: ", end="", flush=True)

            for chunk in stream:
                if cancellation_token and cancellation_token.cancelled:
                    print("\nULTRON: Response cancelled.")
                    return None
                for candidate in chunk.candidates or []:
                    if not candidate.content:
                        continue

                    for part in candidate.content.parts or []:
                        model_parts.append(part)

                        if part.text:
                            response_text += part.text
                            print(part.text, end="", flush=True)
                            if stream_callback:
                                stream_callback(part.text)

                        if part.function_call:
                            tool_requests.append(part.function_call)

            print()

            if cancellation_token and cancellation_token.cancelled:
                return None

            # Process Gemini tool requests.
            if tool_requests:
                function_responses = []

                for request in tool_requests:
                    tool_name = request.name
                    arguments = dict(request.args or {})

                    # Dispatcher validates, requests approval,
                    # and executes the tool if authorized.
                    result = execute_tool(
                        tool_name,
                        arguments,
                        approval_callback=approval_callback,
                        approval_adapter=approval_adapter,
                        audit_logger=self.audit_logger,
                        cancellation_token=cancellation_token,
                        correlation_id=correlation_id,
                    )

                    function_responses.append(make_function_response(tool_name, result))

                # Preserve Gemini's original function-call message.
                messages.append(
                    types.Content(
                        role="model",
                        parts=model_parts,
                    )
                )

                # Return tool results to Gemini.
                messages.append(
                    types.Content(
                        role="user",
                        parts=function_responses,
                    )
                )

                final_text = ""

                print("\nULTRON: ", end="", flush=True)

                if cancellation_token and cancellation_token.cancelled:
                    return None

                # Second request: no additional tools exposed.
                final_stream = self.retry_policy.stream(
                    lambda: self.client.models.generate_content_stream(
                        model=MODEL_NAME,
                        contents=messages,
                        config={"system_instruction": SYSTEM_INSTRUCTION},
                    ),
                    self.audit_logger,
                    correlation_id,
                    cancellation_token=cancellation_token,
                )

                for chunk in final_stream:
                    if cancellation_token and cancellation_token.cancelled:
                        print("\nULTRON: Response cancelled.")
                        return None
                    if chunk.text:
                        final_text += chunk.text
                        print(chunk.text, end="", flush=True)
                        if stream_callback:
                            stream_callback(chunk.text)

                print()

                elapsed = time.perf_counter() - start_time
                print(f"[Total response time: {elapsed:.2f}s]")

                if cancellation_token and cancellation_token.cancelled:
                    return None
                if not final_text.strip():
                    print("ULTRON: No final response was generated.")
                    return None

                return final_text

            # Normal response without tool execution.
            elapsed = time.perf_counter() - start_time
            print(f"[Response time: {elapsed:.2f}s]")

            if not response_text.strip():
                print("ULTRON: No text response was generated.")
                return None

            return response_text

        except errors.APIError as error:
            self.audit_logger.emit("network.request_failed", correlation_id=correlation_id, error_code="api_error")
            print(f"\nULTRON: Gemini API error ({error.code}).")
            return None

        except httpx.RequestError:
            self.audit_logger.emit("network.request_failed", correlation_id=correlation_id, error_code="connection_error")
            print("\nULTRON: Unable to connect to Gemini.")
            return None

        finally:
            for active in (stream, final_stream):
                close = getattr(active, "close", None)
                if close:
                    close()

    def close(self):
        self.client.close()
