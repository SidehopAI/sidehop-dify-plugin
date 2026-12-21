import re
from collections.abc import Generator

from dify_plugin import OAICompatLargeLanguageModel
from dify_plugin.entities.model import AIModelEntity
from dify_plugin.entities.model.llm import LLMResult
from dify_plugin.entities.model.message import PromptMessage, PromptMessageTool
from dify_plugin.errors.model import (
    CredentialsValidateFailedError,
    InvokeAuthorizationError,
    InvokeBadRequestError,
    InvokeError,
    InvokeRateLimitError,
    InvokeServerUnavailableError,
)

BASE_URL = "https://api.sidehop.com/v1"

# Predefined models whose GET /v1/models entry reports tool_calls false.
NO_TOOL_MODELS = frozenset(
    {
        "gemma-4-26b-a4b-uncensored",
        "venice-uncensored-1.2",
        "venice-uncensored-role-play",
    }
)


def _http_error(status: int) -> InvokeError:
    if status == 401:
        return InvokeAuthorizationError("Invalid Sidehop API key.")
    if status == 402:
        return InvokeBadRequestError("Insufficient Sidehop credit balance.")
    if status == 403:
        return InvokeAuthorizationError("This Sidehop key is not permitted to access the requested model.")
    if status == 429:
        return InvokeRateLimitError("Sidehop rate limit exceeded.")
    if status >= 500:
        return InvokeServerUnavailableError(f"Sidehop is temporarily unavailable (HTTP {status}).")
    return InvokeBadRequestError(f"Invalid Sidehop model ID or request parameters (HTTP {status}).")


class SidehopLargeLanguageModel(OAICompatLargeLanguageModel):
    def _config(self, model: str, credentials: dict) -> dict:
        api_key = (credentials.get("api_key") or "").strip()
        if not api_key:
            raise InvokeAuthorizationError("A Sidehop API key is required.")
        default_calling = "no_call" if model in NO_TOOL_MODELS else "tool_call"
        return {
            "api_key": api_key,
            "mode": "chat",
            "endpoint_url": BASE_URL,
            "function_calling_type": credentials.get("function_calling_type", default_calling),
        }

    def validate_credentials(self, model: str, credentials: dict) -> None:
        if not model.strip():
            raise CredentialsValidateFailedError("A Sidehop model ID is required.")
        for field in ("context_size", "max_tokens_to_sample"):
            val = credentials.get(field)
            if val not in (None, "") and not re.fullmatch(r"[1-9][0-9]{0,8}", str(val)):
                raise CredentialsValidateFailedError(f"{field} must be a positive integer.")
        try:
            config = self._config(model, credentials)
        except InvokeAuthorizationError as exc:
            raise CredentialsValidateFailedError(str(exc)) from None
        super().validate_credentials(model, config)

    def get_customizable_model_schema(self, model: str, credentials: dict) -> AIModelEntity:
        fields = ("context_size", "max_tokens_to_sample", "vision_support", "function_calling_type")
        options = {key: credentials[key] for key in fields if credentials.get(key) not in (None, "")}
        options["mode"] = "chat"
        options["stream_function_calling"] = (
            "supported" if options.get("function_calling_type", "tool_call") == "tool_call" else "not_supported"
        )
        return super().get_customizable_model_schema(model, options)

    def _invoke(
        self,
        model: str,
        credentials: dict,
        prompt_messages: list[PromptMessage],
        model_parameters: dict,
        tools: list[PromptMessageTool] | None = None,
        stop: list[str] | None = None,
        stream: bool = True,
        user: str | None = None,
    ) -> LLMResult | Generator:
        config = self._config(model, credentials)
        try:
            return super()._invoke(model, config, prompt_messages, model_parameters, tools, stop, stream, user)
        except InvokeError as exc:
            match = re.match(r"API request failed with status code (\d+):", str(exc))
            if match:
                raise _http_error(int(match[1])) from None
            raise
