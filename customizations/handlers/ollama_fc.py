import os

from bfcl_eval.model_handler.api_inference.openai_completion import (
    OpenAICompletionsHandler,
)
from openai import OpenAI


class OllamaHandler(OpenAICompletionsHandler):
    """OpenAI-compatible handler for the Mac mini Ollama server, as deployed
    (default thinking configuration).

    Ollama ignores unknown OpenAI params, but `store` in particular is kept
    out to stay minimal, matching the Novita pattern. No max_tokens is set so
    the model generates until done, bounded by the server's 32K context.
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
            base_url=os.getenv("OLLAMA_BASE_URL", "http://zoncamini:11434/v1"),
            api_key="EMPTY",
            timeout=1800,
        )

    def _extra_fc_kwargs(self) -> dict:
        """Hook for request-time additions (used by the no-think variant)."""
        return {}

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
        kwargs.update(self._extra_fc_kwargs())

        if len(tools) > 0:
            kwargs["tools"] = tools

        return self.generate_with_backoff(**kwargs)


class OllamaNoThinkHandler(OllamaHandler):
    """Same server and model, thinking disabled at request time."""

    def _extra_fc_kwargs(self) -> dict:
        return {"reasoning_effort": "none"}
