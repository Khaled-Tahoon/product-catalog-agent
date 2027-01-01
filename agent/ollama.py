"""Constrain local generation to a single call using the bound tools' schemas."""

import json
from uuid import uuid4

from langchain_core.messages import AIMessage
from langchain_core.utils.function_calling import convert_to_openai_tool
from langchain_ollama import ChatOllama


def call_schema(tools):
    variants = []
    for tool in tools:
        spec = convert_to_openai_tool(tool)["function"]
        # Explicit batch lines are supplied only by the deterministic order parser.
        if spec["name"] == "add_to_shortlist":
            spec["parameters"]["properties"].pop("additional_items", None)
        variants.append(
            {
                "type": "object",
                "properties": {
                    "name": {"const": spec["name"]},
                    "arguments": spec["parameters"],
                },
                "required": ["name", "arguments"],
            }
        )
    return {"oneOf": variants}


def decode_call(message):
    if message.tool_calls:
        return message
    try:
        action = json.loads(message.content)
        if not isinstance(action["name"], str) or not isinstance(
            action["arguments"], dict
        ):
            return message
    except (KeyError, ValueError, TypeError):
        return message
    return AIMessage(
        content="",
        tool_calls=[
            dict(name=action["name"], args=action["arguments"], id=uuid4().hex)
        ],
    )


def local_model(tools):
    return ChatOllama(
        model="qwen3:4b",
        base_url="http://127.0.0.1:11434",
        temperature=0,
        reasoning=False,
        num_ctx=4096,
        num_predict=256,
        format=call_schema(tools),
        client_kwargs={"timeout": 120, "trust_env": False},
    )
