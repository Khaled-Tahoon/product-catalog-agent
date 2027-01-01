from importlib.metadata import version


def test_runtime():
    from langchain.agents import create_agent
    from langchain_ollama import ChatOllama

    assert callable(create_agent) and callable(ChatOllama)
    assert version("langchain") == "1.0.4"
    assert version("langgraph") == "1.0.3"
