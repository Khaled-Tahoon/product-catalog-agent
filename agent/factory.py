from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from agent.middleware import CatalogMiddleware
from agent.ollama import local_model
from agent.prompt import SYSTEM
from state.schema import State
from tools.products import get_product_details, search_products
from tools.shortlist import add_to_shortlist, get_shortlist


def build(model=None):
    tools = [search_products, get_product_details, add_to_shortlist, get_shortlist]
    if model is None:
        model = local_model(tools)
    return create_agent(
        model,
        tools=tools,
        system_prompt=SYSTEM,
        state_schema=State,
        middleware=[CatalogMiddleware()],
        checkpointer=InMemorySaver(),
    )
