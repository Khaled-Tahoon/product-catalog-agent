# Catalog CLI transcripts

Three excerpts from one local `python main.py` session using `qwen3:4b` (359d7dd4bcda). The input lines are shown after `>`.

## Choose brass from two PG16 variants

```text
> Search for Cable Gland PG16
P-0018 | Cable Gland PG16 | CBL-GLD-PG16-BR | Brass cable gland, PG16 thread, nickel plated, IP68.
P-0017 | Cable Gland PG16 | CBL-GLD-PG16 | Nylon cable gland, PG16 thread, IP68 when correctly torqued.
Which product would you like? Choose by ID or description.
> I choose the brass one. Get details for P-0018.
P-0018 | Cable Gland PG16 | CBL-GLD-PG16-BR
MYR 1.55/PCS | stock 350
Brass cable gland, PG16 thread, nickel plated, IP68.
```

## Merge two additions

```text
> Add 2 of the selected item to my shortlist
Added 2 PCS of Cable Gland PG16 (P-0018).
> Add 3 more of the same item
Added 3 PCS of Cable Gland PG16 (P-0018).
> Show my shortlist
P-0018 | Cable Gland PG16 | 5 PCS | MYR 7.75
Total MYR 7.75
```

## Reject zero and preserve the total

```text
> Add 0 of P-0018 to my shortlist
Use a positive whole number of up to 100 digits.
> Show my shortlist
P-0018 | Cable Gland PG16 | 5 PCS | MYR 7.75
Total MYR 7.75
```
