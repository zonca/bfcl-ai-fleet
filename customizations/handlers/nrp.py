import os

from bfcl_eval.model_handler.api_inference.openai_completion import (
    OpenAICompletionsHandler,
)
from openai import OpenAI


class NRPHandler(OpenAICompletionsHandler):
    """OpenAI-compatible handler for the NRP (Nautilus) LLM gateway.

    Same pattern as NovitaHandler: native tools through the OpenAI completions
    API, no `store` parameter (the Envoy AI gateway does not need to receive
    it). No max_tokens is sent: the gateway's default output cap is generous
    (verified: multi-thousand-token thinking completions finish with
    finish_reason=stop), and omitting it keeps requests clear of the gateway's
    "requests >= 35% of context" single-concurrency rule. The client timeout
    matches the gateway's 1200s request timeout.
    """

    def __init__(
        self,
        model_name,
        temperature,
        registry_name,
        is_fc_model,
        **kwargs,
    ) -> None:
        super().__init__(model_name, temperature, registry_name, is_fc_model, **kwargs)
        self.client = OpenAI(
            base_url=os.getenv("NRP_BASE_URL", "https://ellm.nrp-nautilus.io/v1"),
            api_key=os.getenv("NRP_API_KEY"),
            timeout=1200,
        )

    #### FC methods ####

    def _query_FC(self, inference_data: dict):
        message: list[dict] = inference_data["message"]
        tools = inference_data["tools"]
        inference_data["inference_input_log"] = {
            "message": repr(message),
            "tools": tools,
        }

        kwargs = {
            "messages": message,
            "model": self.model_name,
            "temperature": self.temperature,
        }

        if len(tools) > 0:
            kwargs["tools"] = tools

        return self.generate_with_backoff(**kwargs)
