# Choosing the right line item

## How does search decide?

In warehouse order entry, a nylon gland and a brass gland can have the same display name. A wrong automatic choice carries through to the pick list. I rank the options first and handle selection separately.

The index folds case, whitespace and dash variants. It maps a normalized SKU to **all** its IDs. An exact code restricts the pool, so TORQMAX identifies the wrench even though a different listing has that name. Category filtering happens before scoring. Ties break on the string ID.

V1 scores each row with 0.55 × cosine similarity plus 0.45 × keyword coverage, plus 0.30 for an exact SKU and 0.10 when similarity reaches 0.15 and coverage reaches 0.50. Cosine uses character TF-IDF within word boundaries (3–5 characters) over name, SKU and description. Coverage is the fraction of unique query words and numbers in the name or code. Splitting units from numbers and equating 6.0 with 6 helps match ratings. Both signals range from zero to one. The raw score can exceed one.

Scores below 0.15 drop out. Confidence is a heuristic capped at one. A unique exact code gets one and collisions or unmatched query tokens cap confidence at 0.74. Automatic selection requires 0.75 and a lead of 0.15 over the next hit when present. Otherwise the tool asks about up to five results, even if there is only one weak match. High lexical overlap can still mask a wrong variant.

## What did backend checks reveal?

The tests exercise the supplied API directly. Both search methods returned five Fasteners for `bolt` restricted to Plumbing, where I expected none. With limit 2 and offset 100, strict mode returned nothing and legacy repeated the last row. The async wrapper yields once then runs synchronous search. I index copies of all 63 products across 10 categories once and run retrieval in a worker thread. Detail reads use fresh copies from `get_product` and translate ProductNotFound into a recoverable result.

The ID `0090012` retains its zeros. The PVC code has trailing whitespace. Breaker dashes and socket case collapse two pairs of codes, so both require a choice. Missing stock (P-0008) stays distinct from zero (P-0028). Missing prices are excluded from sums and mark that currency as partial.

## Did tuning help?

The runner compares the first ID even for clarifications. Empty results count as misses. Each tool call starts fresh without a model. V2 changes only the similarity weight to 0.85 to give description fragments more influence.

| Run | Correct | Auto-selected | Clarified | Empty |
| --- | ---: | ---: | ---: | ---: |
| CatalogService | 10/20 (50%) | — | — | — |
| V1 | 13/20 (65%) | 4 | 11 | 5 |
| V2 | 14/20 (70%) | 4 | 15 | 1 |

All three missed **elcb**, **rust loosener can**, **disposable hand protection**, **fluorescent worker jacket**, **spike arrestor for switchboard** and **dynabolt**. V1 and the reference also missed **hard hat with vents**. The reference alone missed **armoured cable 6mm**, **TORQMAX** and **wd40**. Neither change lost a correct answer. No automatic selection was wrong on these 20 examples. V2 also surfaced noise such as a PVC elbow for elcb. A clarification can still waste an operator’s time.

## What prevents invented IDs?

The latest search supplies current candidates. A new search clears the previous selection or replaces it with a confident hit. Details can confirm a candidate. Looking up an unrelated ID grants no permission to add it. For a single item the add tool requires the selected ID, verifies it against the backend and checks the raw positive integer quantity before sending a snapshot to the reducer. Qwen initially exhausted its token budget before producing a call. I constrained generation to one JSON action using the four tool schemas, then converted the result into a LangChain tool call. The middleware validates arguments and renders tool results directly. The model could still misinterpret an option or a quantity. For explicit batch requests, middleware parses 2–10 ID and quantity pairs into one tool call. Each ID must be a current choice or previously confirmed in the same thread. Validation finishes before a single reducer update, so one bad line rejects everything.

Search omits commercial fields and gives an 80-character description hint. Details shorten descriptions to 900 characters. Shortlist pages show three snapshots with whole-list totals. These projections keep tool messages within 2,000 characters without splitting JSON.

## What would I improve?

I would collect alternate trade names from real order-entry searches, validate them against the catalog and test a synonym index on held-out queries. The current 20 examples informed tuning and cannot measure generalization independently.
