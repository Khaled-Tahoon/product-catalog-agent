import asyncio
from uuid import uuid4

from agent.factory import build


async def main():
    catalog = build()
    config = {"configurable": {"thread_id": str(uuid4())}}
    print("Catalog | Type quit to exit.")
    while True:
        try:
            question = input("> ").strip()
        except EOFError:
            break
        if question.lower() in ("quit", "exit"):
            break
        if not question:
            continue
        result = await catalog.ainvoke({"messages": [("user", question)]}, config)
        print(result["messages"][-1].content, flush=True)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print()
