import asyncio
import json
from pathlib import Path
from catalog import CatalogService
from tools.products import search_products


async def evaluate():
    cases = json.loads(
        (Path(__file__).resolve().parents[1] / "eval/queries.json").read_text(
            encoding="utf8"
        )
    )
    backend = CatalogService()
    previous = None
    for name, weight in (("Reference", None), ("V1", 0.55), ("V2", 0.85)):
        correct = set()
        selected = wrong = clarifications = 0
        print(name)
        for case in cases:
            query, expected = case["query"], case["expected_id"]
            status = None
            if weight is None:
                rows = backend.search(query)
            else:
                cmd = await search_products.ainvoke(
                    dict(
                        name="search_products",
                        type="tool_call",
                        id="eval",
                        args=dict(query=query),
                    ),
                    config={"configurable": {"similarity_weight": weight}},
                )
                result = json.loads(cmd.update["messages"][0].content)
                status = result["status"]
                rows = result["results"]
            predicted = rows[0]["id"] if rows else None
            selected += status == "selected"
            wrong += status == "selected" and predicted != expected
            clarifications += status == "needs_clarification"
            if expected == predicted:
                correct.add(query)
            else:
                print(f"  {query} | expected {expected} | predicted {predicted}")
        print(f"{len(correct)}/{len(cases)} ({len(correct) / len(cases):.0%})")
        if previous is not None:
            print(
                "Gains",
                sorted(correct - previous),
                "Regressions",
                sorted(previous - correct),
            )
            print(
                "Selected",
                selected,
                "Incorrect",
                wrong,
                "Clarifications",
                clarifications,
                "Empty",
                len(cases) - selected - clarifications,
            )
        previous = correct


if __name__ == "__main__":
    asyncio.run(evaluate())
