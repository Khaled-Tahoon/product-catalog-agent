import re
from collections import defaultdict
from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer

from services.catalog import Catalog


def normalize(text):
    return " ".join(re.sub(r"[-\u2010-\u2015\u2212]", " ", text.casefold()).split())


def tokens(text):
    return {re.sub(r"\.0$", "", t) for t in re.findall(r"\d+(?:\.\d+)?|[a-z]+", text)}


class Search:
    def __init__(self, catalog):
        self.catalog = catalog
        self.rows = catalog.rows
        self.codes = defaultdict(set)
        docs = []
        self.keywords = []
        for row in self.rows:
            name, code = map(normalize, (row["name"], row["code"]))
            self.codes[code].add(row["id"])
            self.keywords.append(tokens(name + " " + code))
            docs.append(f"{name} {code} {normalize(row['description'])}")
        self.vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
        self.matrix = self.vectorizer.fit_transform(docs)

    def rank(self, query, category=None, similarity_weight=0.55):
        q = normalize(query)
        words = tokens(q)
        if not words:
            return []
        exact = self.codes.get(q, set())
        indices = [
            i
            for i, row in enumerate(self.rows)
            if not category or row["category"] == category
        ]
        if not indices:
            return []
        similarities = (
            (self.matrix[indices] @ self.vectorizer.transform([q]).T).toarray().ravel()
        )
        hits = []
        for i, sim in zip(indices, similarities):
            row = self.rows[i]
            code = row["id"] in exact
            if exact and not code:
                continue
            match = len(words & self.keywords[i]) / len(words)
            if q == normalize(row["name"]) or code:
                match = 1
            agreement = sim >= 0.15 and match >= 0.5
            raw = float(
                similarity_weight * sim + 0.45 * match + 0.30 * code + 0.10 * agreement
            )
            if raw < 0.15:
                continue
            confidence = 1.0 if code and len(exact) == 1 else min(1.0, raw)
            if len(exact) > 1 or not words.issubset(self.keywords[i]) and not code:
                confidence = min(0.74, confidence)
            hits.append(
                dict(
                    id=row["id"],
                    name=row["name"],
                    code=row["code"],
                    hint=row["description"][:56],
                    score=round(raw, 5),
                    confidence=round(confidence, 4),
                )
            )
        return sorted(hits, key=lambda r: (-r["score"], r["id"]))[:5]


@lru_cache(maxsize=1)
def index():
    return Search(Catalog())
