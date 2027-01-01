from typing import Annotated, NotRequired

from langchain.agents import AgentState

from state.reducers import add_shortlist_items, remember_ids


class State(AgentState):
    # AgentState supplies messages with add_messages.
    selected_product: NotRequired[dict | None]
    candidates: NotRequired[list[dict]]
    shortlist: NotRequired[Annotated[list[dict], add_shortlist_items]]
    confirmed_ids: NotRequired[Annotated[list[str], remember_ids]]
