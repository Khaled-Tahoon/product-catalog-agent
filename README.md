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
