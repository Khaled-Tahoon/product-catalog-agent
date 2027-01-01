from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from agent.factory import build


class Script(BaseChatModel):
    steps: list

    @property
    def _llm_type(self):
        return "script"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        step = self.steps.pop(0)
        if step is None:
            raise ConnectionError("offline")
        name, args = step
        message = AIMessage(
            content="", tool_calls=[dict(name=name, args=args, id=str(len(self.steps)))]
        )
        return ChatResult(generations=[ChatGeneration(message=message)])


async def test_conversation():
    brass = dict(product_id="P-0018")
    view = ("get_shortlist", {})
    model = Script(
        steps=[
            ("search_products", dict(query="Cable Gland PG16")),
            ("get_product_details", brass),
            ("add_to_shortlist", dict(**brass, quantity=2)),
            ("add_to_shortlist", dict(**brass, quantity=3)),
            ("add_to_shortlist", dict(**brass, quantity=-1)),
            ("get_product_details", dict(product_id="missing")),
            None,
            view,
            view,
        ]
    )
    app = build(model)

    async def ask(text, thread="a"):
        state = await app.ainvoke(
            {"messages": [("user", text)]}, {"configurable": {"thread_id": thread}}
        )
        return state["messages"][-1].content

    assert "Which product" in await ask("PG16")
    assert "1.55" in await ask("brass")
    assert "Added 2" in await ask("add two")
    assert "Added 3" in await ask("three more")
    assert "positive" in await ask("add -1")
    assert "not found" in await ask("missing")
    assert "unavailable" in await ask("try")
    assert "empty" in await ask("show", "b")
    lines = await ask("show")
    assert "5 PCS" in lines and "Total MYR 7.75" in lines


async def test_bad_call():
    model = Script(steps=[("add_to_shortlist", {"product_id": "P-0018"})])
    result = await build(model).ainvoke(
        {"messages": [("user", "add")]}, {"configurable": {"thread_id": "bad"}}
    )
    assert "arguments" in result["messages"][-1].content
    assert not result.get("shortlist")


def test_structured_calls():
    from agent.ollama import call_schema, decode_call
    from tools.shortlist import add_to_shortlist

    variant = call_schema([add_to_shortlist])["oneOf"][0]
    fields = variant["properties"]["arguments"]["properties"]
    assert set(fields) == {"quantity", "product_id"}
    assert fields["quantity"]["type"] == "integer"
    msg = AIMessage(
        content='{"name":"add_to_shortlist","arguments":{"product_id":"P-0018","quantity":3}}'
    )
    call = decode_call(msg).tool_calls[0]
    assert call["name"] == "add_to_shortlist"
    assert call["args"]["quantity"] == 3 and call["id"]
    assert not decode_call(AIMessage(content="incomplete")).tool_calls
