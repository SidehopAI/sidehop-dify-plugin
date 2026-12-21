from collections.abc import Mapping

from dify_plugin import ModelProvider
from dify_plugin.entities.model import ModelType
from dify_plugin.errors.model import CredentialsValidateFailedError

# Cheapest model with full tool support; validation sends one 5-token request.
VALIDATION_MODEL = "gpt-oss-20b"


class SidehopModelProvider(ModelProvider):
    def validate_provider_credentials(self, credentials: Mapping) -> None:
        if not (credentials.get("api_key") or "").strip():
            raise CredentialsValidateFailedError("A Sidehop API key is required.")
        model_instance = self.get_model_instance(ModelType.LLM)
        model_instance.validate_credentials(model=VALIDATION_MODEL, credentials=dict(credentials))
