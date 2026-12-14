"""Minimal structured-output LLM wrapper shared by the agents.

An "llm" here is any callable: llm(system: str, user: str, schema: type[BaseModel]) -> BaseModel.
Tests pass scripted callables; production uses OpenAIStructuredLLM.
"""

from __future__ import annotations

import json
from typing import Type, TypeVar

from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class OpenAIStructuredLLM:
    def __init__(self, model: str = "gpt-4o-mini", max_repairs: int = 1):
        from openai import OpenAI

        self.client, self.model, self.max_repairs = OpenAI(), model, max_repairs

    def __call__(self, system: str, user: str, schema: Type[T]) -> T:
        schema_json = json.dumps(schema.model_json_schema())
        messages = [
            {"role": "system", "content": f"{system}\nReply with ONLY a JSON object matching this schema:\n{schema_json}"},
            {"role": "user", "content": user},
        ]
        last_error = ""
        for _ in range(self.max_repairs + 1):
            resp = self.client.chat.completions.create(
                model=self.model, temperature=0, messages=messages, response_format={"type": "json_object"}
            )
            raw = resp.choices[0].message.content or "{}"
            try:
                return schema.model_validate_json(raw)
            except ValidationError as e:
                last_error = str(e)[:800]
                messages.append({"role": "assistant", "content": raw})
                messages.append({"role": "user", "content": f"That JSON was invalid: {last_error}. Return corrected JSON only."})
        raise ValueError(f"LLM did not return valid {schema.__name__}: {last_error}")
