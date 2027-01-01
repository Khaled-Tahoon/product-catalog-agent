# Product catalog assistant

Search 63 catalog items by name, description or SKU. Choose a variant, inspect its price and stock, and build a shortlist with totals by currency. The terminal app uses one LangChain agent with four tools and a local Ollama model. No API key is needed.

[Search experiments and backend findings](docs/writeup.md) · [CLI transcripts](docs/demo.md)

## Run locally

Use Python 3.11 and install [Ollama](https://ollama.com/download). Allow about 2.5 GB for the model in addition to Ollama and Python dependencies. Run commands from this repository’s root.

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS or Linux**

```sh
python3.11 -m venv .venv
source .venv/bin/activate
```

Start the Ollama app or run `ollama serve` in another terminal if the service is stopped. Then run

```sh
pip install -r requirements.txt
ollama pull qwen3:4b
python main.py
```

Try `Find Cable Gland PG16`, choose the brass variant, ask to add two units, then ask to show the shortlist. Use one action per turn. Type `quit` to exit. Each launch starts a new in-memory session. The shortlist does not reserve inventory or place orders.

## Test a batch end to end

LangChain runs the agent and tools. LangGraph stores conversation state in memory. Ollama serves Qwen locally for natural-language requests. Explicit multi-item orders go through LangChain middleware directly to the same add tool, so the model never has to copy the quantities.

Start a fresh `python main.py` session. Enter one line at a time and wait for each response.

```text
Search for Cable Gland PG16
Add 5 of P-0018 and 3 of P-0017
Show my shortlist
Add 2 of P-0018 and 1 of P-0017
Show my shortlist
Add 1 of P-0018 and 0 of P-0017
Show my shortlist
quit
```

1. Check that both brass and nylon appear. The explicit IDs in the batch select both variants.
2. The first total should be MYR 11.65 for five brass and three nylon glands.
3. The next total should be MYR 16.05 for seven brass and four nylon glands, still on two lines.
4. A zero on the second line should reject the entire batch. The total should remain MYR 16.05.
5. Restart the CLI and ask `Show my shortlist`. It should be empty. Repeat the first add command before searching. Neither ID should be accepted.

Use `Add <quantity> of <ID> and <quantity> of <ID>` with 2–10 lines, separated by commas or “and”. Use positive whole numbers of up to 18 digits. IDs must appear in the latest choices or have been confirmed in this conversation. For products from separate searches, select each first. A direct detail lookup alone cannot authorize a new ID. A single addition still requires the current selection.

## Verify without Ollama

With the environment active and runtime dependencies installed, run

```sh
python -m evaluation.runner
pip install -r requirements-dev.txt
python -m pip check
ruff check .
python -m pytest
```

The runner prints failures, changes in first-ranked IDs and selection outcomes for the fixed queries. Tests include a scripted model to exercise the actual agent graph offline. The dependency pin for langgraph-prebuilt avoids an import incompatibility with LangGraph 1.0.3.

## Code guide

- `services/` reads independent copies from CatalogService and builds the TF-IDF index.
- `tools/` owns search, detail lookup, validation and decimal totals.
- `state/` tracks current choices and combines quantities by string ID.
- `agent/` configures the loopback model, validates tool calls and renders tool facts directly.
- `catalog/`, `data/` and `eval/` match starter commit `a9a321d4316b9fcbef8e023238067de81345c207`. CI checks those paths on every change.
