"""Verify first-introduction claims against a frozen Python documentation index."""
import argparse
import csv
import json
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
MODES = ("primary_top1", "full_top1", "full_gated", "corrective")
STOP = set("a an the in by of to with from for on at that is its and or own using when can support use this are was it all some".split())
QUALIFIERS = set("mandatory stable always automatic automatically default implicit padding writing editing runtime".split())
FEATURE_NAMES = ("word_coverage", "word_specificity", "char_similarity", "sequence_similarity", "exact_alias", "qualifier_conflict")


def rows(file):
    with (DATA / file).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src, delimiter="|"))


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def stem(word):
    if len(word) > 5 and word.endswith("ies"):
        return word[:-3] + "y"
    for suffix in ("ing", "ed", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) > 3:
            return word[:-len(suffix)]
    return word


def terms(text):
    return [stem(w) for w in words(text) if w not in STOP]


def trigrams(s):
    s = " " + " ".join(words(s)) + " "
    return {s[i:i+3] for i in range(len(s)-2)}


@dataclass(frozen=True)
class Record:
    id: str
    version: str
    kind: str
    title: str
    aliases: str
    passage: str

    @property
    def search_terms(self):
        return [self.title, *self.aliases.split(";")]

    @property
    def url(self):
        return f"https://docs.python.org/{self.version}/whatsnew/{self.version}.html"

    @property
    def detail_url(self):
        return f"https://peps.python.org/pep-{int(self.id[3:]):04d}/" if self.kind == "intro" else self.url


@dataclass(frozen=True)
class Verdict:
    decision: str
    evidence_id: str | None
    introduction_version: str | None
    source_url: str | None
    detail_url: str | None
    explanation: str
    route: str
    trace: list


def features(query, record):
    q = set(terms(query))
    variants = record.search_terms
    names = [set(terms(variant)) for variant in variants]
    a = set(terms(" ".join([*variants, record.passage])))
    qgrams = trigrams(query)
    return [
        len(q & a) / max(len(q), 1),
        max((len(q & part) / max(len(part), 1) for part in names), default=0),
        max((len(qgrams & (v := trigrams(n))) / max(len(qgrams | v), 1) for n in variants), default=0),
        max(SequenceMatcher(None, " ".join(words(query)), " ".join(words(n))).ratio() for n in variants),
        float(any(words(query) == words(n) for n in variants)),
        float(bool((set(words(query)) & QUALIFIERS) - set(words(" ".join(variants))))),
    ]


class Index:
    def __init__(self, records):
        self.docs = [(r, Counter(terms(" ".join([*r.search_terms, r.title, r.passage])))) for r in records]
        counts = Counter(term for _, freq in self.docs for term in freq)
        size = len(self.docs)
        self.idf = {word: math.log(1 + (size - count + .5)/(count + .5)) for word, count in counts.items()}
        self.avg = sum(sum(freq.values()) for _, freq in self.docs) / size

    def rank(self, query, limit=5):
        q = set(terms(query))
        scores = []
        for record, freq in self.docs:
            norm = 1.2 * (.25 + .75 * sum(freq.values()) / self.avg)
            score = sum(self.idf[t] * 2.2 * freq[t] / (freq[t] + norm) for t in sorted(q & freq.keys()))
            if score:
                scores.append((record, score))
        return sorted(scores, key=lambda item: (-item[1], item[0].id))[:limit]


def probability(vector, params):
    z = params["intercept"] + sum(a*b for a, b in zip(vector, params["weights"]))
    return 1 / (1 + math.exp(-z))


def load_records():
    return [Record(**item) for item in rows("corpus.psv")]


def gold_label(case, records):
    return ("supported" if case["version"] == records[case["gold"]].version else "refuted") if case["gold"] else "insufficient_evidence"


class Verifier:
    def __init__(self, params=None, records=None):
        self.records = {r.id: r for r in (load_records() if records is None else records)}
        corpus = list(self.records.values())
        self.primary = Index([r for r in corpus if int(r.version.split(".")[1]) <= 11])
        self.secondary = Index([r for r in corpus if int(r.version.split(".")[1]) >= 12])
        self.full = Index(corpus)
        self.params = json.loads((DATA / "model.json").read_text()) if params is None else params

    def assess(self, query, indexed):
        candidates = []
        for record, _ in indexed:
            vector = features(query, record)
            if record.kind == "intro" and not vector[-1]:
                candidates.append((record, probability(vector, self.params)))
        candidates.sort(key=lambda row: (-row[1], row[0].id))
        return candidates

    def verify(self, feature, version, mode="corrective"):
        if not isinstance(feature, str) or not 1 <= len(feature) <= 160 or not words(feature):
            raise ValueError("Enter an English feature name or phrase up to 160 characters.")
        if not isinstance(version, str) or not re.fullmatch(r"3\.(?:0|[1-9][0-9]?)", version):
            raise ValueError("Enter a Python 3 minor version such as 3.12.")
        if mode not in MODES:
            raise ValueError("Unknown verification mode.")
        trace = []

        def log(stage, ranked, assessed):
            trace.append({"stage":stage, "retrieved":[r.id for r, _ in ranked],
                          "best":assessed[0][0].id if assessed else None,
                          "relevance":round(assessed[0][1], 4) if assessed else None})

        def verdict(record, route):
            if record:
                label = "supported" if record.version == version else "refuted"
                return Verdict(label, record.id, record.version, record.url, record.detail_url, record.passage, route, trace)
            detail = "The indexed release notes did not establish an introduction version for this exact feature."
            return Verdict("insufficient_evidence", None, None, None, None, detail, route, trace)

        def select(assessed, threshold):
            if not assessed or assessed[0][1] < threshold:
                return None
            if len(assessed) > 1 and assessed[0][1] - assessed[1][1] < self.params["margin"]:
                return None
            return assessed[0][0]

        initial = self.full if mode.startswith("full") else self.primary
        ranked = initial.rank(feature)
        if mode.endswith("top1"):
            log("fixed", ranked, [])
            candidate = ranked[0][0] if ranked and ranked[0][0].kind == "intro" else None
            return verdict(candidate, "fixed")

        # Exact names for documented context-only changes are outside the
        # first-introduction question, even when a related introduction ranks well.
        if any(record.kind == "context" and any(words(feature) == words(name)
                   for name in record.search_terms) for record in self.records.values()):
            log("context_only", ranked, [])
            return verdict(None, "scope_check")

        assessed = self.assess(feature, ranked)
        log("full" if mode == "full_gated" else "primary", ranked, assessed)
        if mode == "full_gated":
            return verdict(select(assessed, self.params["threshold"]), "full")
        if resolved := select(assessed, self.params["high"]):
            return verdict(resolved, "primary")

        best = assessed[0][1] if assessed else 0.0
        if best < self.params["low"]:
            # Keep content words from the claim and use up to eight in a second search.
            query = " ".join(t for t in words(feature) if t not in STOP)[:160]
            rewritten = self.primary.rank(" ".join(query.split()[:8])) if query else []
            log("rewrite", rewritten, self.assess(feature, rewritten))
            ranked += rewritten
        extra = self.secondary.rank(feature)
        log("secondary", extra, self.assess(feature, extra))
        merged = list({r.id: (r, score) for r, score in [*ranked, *extra]}.values())
        final = self.assess(feature, merged)
        log("verification", merged, final)
        return verdict(select(final, self.params["threshold"]), "corrective")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--feature", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--mode", choices=MODES, default="corrective")
    args = parser.parse_args()
    try:
        print(json.dumps(asdict(Verifier().verify(args.feature, args.version, args.mode)), indent=2, ensure_ascii=False))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
