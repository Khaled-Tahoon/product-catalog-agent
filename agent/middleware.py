import json
import logging
from time import perf_counter

import httpx
from langchain.agents.middleware import AgentMiddleware, ModelResponse
from langchain_core.messages import AIMessage, ToolMessage
from ollama import ResponseError
from pydantic import ValidationError

from agent.ollama import decode_call
from agent.render import render


def answer(text):
    return ModelResponse(result=[AIMessage(content=text)])


class CatalogMiddleware(AgentMiddleware):
    async def awrap_model_call(self, request, handler):
        last = request.messages[-1]
        if isinstance(last, ToolMessage):
            # Present exactly one tool result and wait. No second model rewrite.
            return answer(render(json.loads(last.content)))
        selected = (request.state.get("selected_product") or {}).get("id")
        prompt = (
            f"{request.system_prompt}\nCurrent selected ID is {selected or 'none'}."
        )
        start = perf_counter()
        try:
            response = await handler(request.override(system_prompt=prompt))
        except (ConnectionError, httpx.HTTPError, ResponseError, TimeoutError):
            return answer(
                "Local model unavailable. Check Ollama and qwen3:4b, then retry."
            )
        finally:
            logging.getLogger(__name__).debug(
                "Model call %.3fs", perf_counter() - start
            )
        response.result[-1] = decode_call(response.result[-1])
        calls = response.result[-1].tool_calls
        if len(calls) != 1 or calls[0]["name"] not in {t.name for t in request.tools}:
            return answer(
                "Please request one search, detail lookup or shortlist action at a time."
            )
        call = calls[0]
        tool = next(t for t in request.tools if t.name == call["name"])
        schema = tool.tool_call_schema
        if set(call["args"]) - schema.model_fields.keys():
            return answer("Check the product ID and arguments.")
        try:
            schema.model_validate(call["args"])
        except ValidationError:
            return answer("Check the product ID and arguments.")
        return response
