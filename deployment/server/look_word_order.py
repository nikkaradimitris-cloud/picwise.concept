"""Whether a search's answer changes with the order of its words: a read-only look (owner, 2026-12-26, 14:45
Athens: «φτιάξε ό,τι θεωρείς μετά από δική σου έρευνα ότι στέκει και είναι σωστό»; "king size firm mattress"
answered with 3 products and "firm king size mattress" with 16).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_word_order.py [words|searches|sizes ...]

`words`: per describing word the search reads only beside a kind's name, how many products of each kind say it
there and how many anywhere in their title, type or brand, with titles of the rest. `searches`: every page
candidate asked as now and with the word read anywhere. `sizes`: what titles say before a bed's size and around
"firm". Titles only; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]


def _spread(rows: list[str], many: int) -> list[str]:
    rows = sorted(set(rows))
    if len(rows) <= many:
        return rows
    return [rows[round(index * (len(rows) - 1) / (many - 1))] for index in range(many)]


def main(parts: list[str]) -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers import search_selection as S

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    here = Path(__file__).resolve().parent
    candidates = [row["query"] for row in json.loads((here / "page_candidates.json").read_text(encoding="utf-8"))]
    if "words" in parts or "sizes" in parts:
        prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
        rows = []
        for product, fields, kinds in zip(prepared.products, prepared.search_fields, prepared.kinds):
            named = [kind for kind in kinds if not kind.startswith("__")]
            if named:
                rows.append((product, fields, named))
        print(f"{len(rows)} products with a kind")
    if "words" in parts:
        words = sorted(S._DESCRIBING_WORDS - S._qualifier_feed_words())
        from picwise_nlu.concept_understanding import understand_product_query

        asked = Counter()
        for query in candidates:
            reading = understand_product_query(query)
            word = S._kind_modifier(reading, frozenset()) if reading.concept_id else ""
            if word:
                asked[word] += 1
        print("words the candidates read beside the name:", " ".join(f"{word}:{many}" for word, many in asked.most_common()))
        forms = {word: re.compile(rf"(?<!\w)(?:{'|'.join(re.escape(form) for form in S._word_forms(word))})(?!\w)", re.I) for word in words}
        beside_of: dict[tuple[str, str], re.Pattern] = {}
        first = {form: word for word in words for form in S._word_forms(word)}
        near, all_, rest = Counter(), Counter(), defaultdict(list)
        for product, fields, kinds in rows:
            text = " ".join(fields[name] for name in S._KIND_PHRASE_FIELDS if fields.get(name))
            whole = " ".join(fields[name] for name in S._FILTER_FIELDS if fields.get(name))
            said = {first[token] for token in S._WORD_RE.findall(whole.casefold()) if token in first}
            for word in said:
                if not forms[word].search(whole):
                    continue
                for kind in kinds:
                    pattern = beside_of.get((word, kind))
                    if pattern is None:
                        names = S._kind_name_pattern(kind)
                        alternation = "|".join(re.escape(form) for form in S._word_forms(word))
                        pattern = beside_of[(word, kind)] = re.compile(rf"(?<!\w)(?:{alternation})(?:[\s-]+\w+)?[\s-]+(?:{names})(?!\w)" if names else r"(?!)")
                    all_[(word, kind)] += 1
                    if pattern.search(text):
                        near[(word, kind)] += 1
                    else:
                        rest[(word, kind)].append(str(product.title or ""))
        for word in words:
            pairs = sorted(((all_[key] - near[key], key[1]) for key in all_ if key[0] == word), reverse=True)
            print(f"W|{word}|beside {sum(near[key] for key in near if key[0] == word)}|anywhere {sum(all_[key] for key in all_ if key[0] == word)}")
            for more, kind in pairs[:7]:
                if more >= 8:
                    print(f"  {kind} {near[(word, kind)]}->{all_[(word, kind)]}: " + " ¦ ".join(title[:88] for title in _spread(rest[(word, kind)], 5)))
    if "sizes" in parts:
        before, firm = defaultdict(Counter), Counter()
        sample = {}
        for product, fields, kinds in rows:
            title = str(product.title or "")
            if set(kinds) & {"mattress", "bed", "bedding", "mattress_topper", "duvet", "headboard", "duvet_cover", "bed_sheet"}:
                for found in re.finditer(r"((?:[\w&]+[\s/-]+){0,2})(king|single|double|queen)(?!\w)", title, re.I):
                    before[found.group(2).lower()][found.group(1).strip().lower()] += 1
                    sample.setdefault((found.group(2).lower(), found.group(1).strip().lower()), title)
            if "mattress" in kinds:
                for found in re.finditer(r"((?:[\w&]+[\s/-]+){0,3})(firm|soft|plush|medium)(?!\w)((?:[\s/-]+[\w&]+){0,2})", title, re.I):
                    firm[re.sub(r"\s+", " ", found.group(0).lower())] += 1
        for size, said in before.items():
            print(f"Z|{size}: " + ", ".join(f"{words or '-'} {many}" for words, many in said.most_common(70)))
        for size in before:
            for words in before[size]:
                if re.search(r"euro|(?<!\w)eu(?!\w)|(?<!\w)us(?!\w)|california|emperor|caesar|ikea", words):
                    print(f"   {size}|{words}|{before[size][words]}|{sample[(size, words)][:120]}")
        print("F|" + ", ".join(f"{words} {many}" for words, many in firm.most_common(150)))
    if "searches" in parts:
        from picwise_search import resolve_live_search
        from picwise_surface.reference import provider_feed_cards_will_render

        def ask(query: str) -> dict[str, str]:
            answer = resolve_live_search(query, shown=100_000)
            if not provider_feed_cards_will_render(answer) or answer.provider_feed_unmatched_query_terms:
                return {}
            products = tuple(answer.provider_feed_selected_products) + tuple(answer.provider_feed_more_products or ())
            return {str(row.get("provider_product_id") or ""): f"{str(row.get('title') or '')[:90]} [{row.get('price_text')}]" for row in products}

        resolve_live_search("kettle")
        real = S._kind_modifier
        read: dict[str, str] = {}

        def noted(reading, brand_words):
            read["word"] = real(reading, brand_words)
            return read["word"]

        same = 0
        for query in candidates:
            read.clear()
            S._kind_modifier = noted
            now = ask(query)
            word = read.get("word", "")
            if not word:
                same += 1
                continue
            S._kind_modifier = lambda _reading, _brands: ""
            then = ask(query)
            more = [title for key, title in then.items() if key not in now]
            fewer = [title for key, title in now.items() if key not in then]
            if len(more) + len(fewer) < 3 or len(more) + len(fewer) < 0.08 * max(1, len(now)):
                same += 1
                continue
            print(f"S|{query}|{word}|{len(now)}->{len(then)}: " + " ¦ ".join(_spread(more, 6)) + (("  LESS " + " ¦ ".join(_spread(fewer, 3))) if fewer else ""))
        S._kind_modifier = real
        print(f"{len(candidates)} candidates, {same} the same or nearly")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
