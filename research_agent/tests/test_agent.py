"""离线回归测试。构造的数据仅用于测试，不写入演示成果。"""

import csv
from io import BytesIO
import json
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

from research_agent.agent import Library, investigate, rank
from research_agent.catalog import crossref_record, volume_records
from research_agent.planner import make_plan
from research_agent.report import analyze, cell, export, new_run
from research_agent.search import (OpenAlex, Paper, SearchError, clean_doi, decode_abstract,
                                   fetch, normalize, web_link)


class Metadata(unittest.TestCase):
    def test_identifiers(self):
        self.assertEqual(clean_doi(" HTTPS://doi.org/10.1234/ABC "), "10.1234/abc")
        self.assertEqual(clean_doi("missing"), "")
        self.assertEqual(normalize("Graph—Neural: METHODS!"), "graph neural methods")
        self.assertEqual(web_link("file:///unsafe"), "")

    def test_missing_and_inverted(self):
        self.assertEqual(decode_abstract({"B": [1], "A": [0, 2]}), "A B A")
        p = Paper.parse({"title": "only", "primary_location": None, "authorships": None})
        self.assertEqual((p.authors, p.abstract, p.doi, p.year), ([], "", "", None))
        self.assertFalse(analyze(p.__dict__ | {"matches": []}, ["graph"])["method"])

    def test_public_sources(self):
        p = crossref_record({"title": ["A title"], "abstract": "<jats:p>A &amp; B</jats:p>"})
        self.assertEqual(p.abstract, "A & B")
        self.assertFalse(p.doi)
        bib = "@InProceedings{x,\n title = {T},\n url = {https://proceedings.mlr.press/v3/t.html},\n year = {2020}\n}"
        self.assertEqual(next(volume_records(bib, 3)).year, 2020)
        self.assertFalse(list(volume_records(bib, 2)))

    def test_duplicate_and_target(self):
        library = Library("T-A", "10.1234/t")
        self.assertEqual(library.add(Paper("T A"), "q"), "target")
        self.assertEqual(library.add(Paper("else", doi="doi:10.1234/T"), "q"), "target")
        library.add(Paper("Other", doi="10.1234/p"), "a")
        self.assertEqual(library.add(Paper("OTHER!"), "b"), "duplicate")
        self.assertEqual(library.add(Paper("v2", doi="https://doi.org/10.1234/P"), "c"), "duplicate")
        self.assertEqual(library.papers[0].queries, ["a", "b", "c"])
        self.assertEqual(len(library.papers), 1)

    def test_method_not_background(self):
        p = Paper("Topic", abstract="This approach has limitations. We propose method A. We prove a bound.")
        a = analyze(p.__dict__ | {"matches": []}, ["topic"])
        self.assertEqual(a["method"], "We propose method A.")
        self.assertEqual(a["contribution"], "We prove a bound.")

    def test_relevance(self):
        order = rank([Paper("Coffee prices"), Paper("Graph neural networks"),
                      Paper("Neural networks for vision")], ["graph neural networks"])
        self.assertEqual(len(order), 2)
        self.assertEqual(order[0][1].title, "Graph neural networks")


class Feedback(unittest.TestCase):
    def test_input(self):
        self.assertTrue(make_plan("", "We study graph learning in games.").facets)
        with self.assertRaises(ValueError):
            make_plan("   ")
        with self.assertRaises(ValueError):
            investigate("x", rounds=5)
        with self.assertRaises(ValueError):
            investigate("Graph learning", target_doi="bad")

    def test_pluggable_planner(self):
        provider = Mock(return_value=(["field", "question", "method"], ["solar power", "storage"]))
        plan = make_plan("Solar Power with Storage", model=provider)
        self.assertIn("storage solar power", plan.queries)
        provider.assert_called_once()

    def test_planning_uses_unique_matching_abstract(self):
        target = Paper("Graph learning", abstract="Graph learning.", url="https://example.org")
        engine = Mock(catalog=[(target, set())], errors=[], sources=[])
        engine.search.return_value = [target]
        provider = Mock(return_value=(["f", "q", "m"], ["graph learning"]))
        d = investigate(target.title, model=provider, engine=engine, rounds=1)
        provider.assert_called_once_with(target.title, target.abstract)
        self.assertEqual(d["abstract_source"], target.url)
        self.assertFalse(d["results"])

    def test_feedback_uses_observed_titles(self):
        for token in ("sparse", "noisy"):
            engine = Mock()
            engine.search.side_effect = [
                [Paper(f"{token} quantum circuits in vision"), Paper(f"{token} quantum circuits in games")],
                [Paper("Adaptive quantum circuits with delays and noise")], []]
            d = investigate("Adaptive Quantum Circuits with Delays", engine=engine, goal=2)
            self.assertIn(token + " quantum circuits", d["rounds"][0]["next"])
            self.assertEqual(len(d["rounds"]), 2)
            self.assertFalse(d["rounds"][-1]["gaps"])

    def test_early_success(self):
        engine = Mock()
        engine.search.return_value = [Paper("Neural networks for vision")]
        d = investigate("Neural networks", engine=engine, goal=1)
        self.assertEqual(len(d["rounds"]), 1)

    def test_empty_stop(self):
        engine = Mock()
        engine.search.return_value = []
        d = investigate("Adaptive sensor networks with delays", engine=engine)
        queries = [a["query"] for r in d["rounds"] for a in r["actions"]]
        self.assertEqual(len(set(queries)), len(queries))
        self.assertLessEqual(len(d["rounds"]), 3)
        self.assertFalse(d["results"])

    def test_error_preserves_first_round(self):
        engine = Mock(errors=[], sources=[])
        engine.search.side_effect = [[Paper("Graph neural networks")], SearchError("HTTP 429")]
        d = investigate("Graph neural networks with drift", engine=engine)
        self.assertEqual(len(d["results"]), 1)
        self.assertEqual(engine.search.call_count, 2)
        self.assertIn("429", d["rounds"][-1]["actions"][0]["error"])


class TransportAndExport(unittest.TestCase):
    def test_backoff(self):
        err = HTTPError("https://example.org", 429, "", {"Retry-After": "2"}, None)
        opener = Mock(side_effect=[err, BytesIO(b"ok")])
        sleep = Mock()
        self.assertEqual(fetch("https://example.org", opener=opener, sleep=sleep), "ok")
        sleep.assert_called_once_with(2)

    def test_no_retry_for_long_limit(self):
        opener = Mock(side_effect=HTTPError("x", 429, "", {"Retry-After": "5201"}, None))
        with self.assertRaisesRegex(SearchError, "429"):
            fetch("https://example.org", opener=opener)
        self.assertEqual(opener.call_count, 1)

    def test_network_error(self):
        opener = Mock(side_effect=URLError("offline"))
        with self.assertRaises(SearchError):
            fetch("https://example.org", opener=opener, sleep=Mock())
        self.assertEqual(opener.call_count, 2)

    def test_invalid_response(self):
        with patch("research_agent.search.fetch", return_value="not-json"):
            with self.assertRaises(SearchError):
                OpenAlex().search("graph learning")

    def test_export_and_safety(self):
        self.assertTrue(cell(" =1+1").startswith("'"))
        engine = Mock(errors=[], sources=[])
        engine.search.return_value = [Paper("Neural networks for vision", url="https://example.org")]
        d = investigate("Neural networks", goal=1, engine=engine)
        d["engine"] = "synthetic unit test"
        out = export(d, new_run().parent / "test_only" / new_run().name)
        self.assertTrue((out / "survey.md").is_file())
        with (out / "papers.csv").open(encoding="utf-8-sig") as f:
            self.assertEqual(len(list(csv.DictReader(f))), 1)
        self.assertEqual(json.loads((out / "trace.json").read_text(encoding="utf-8")), d)
        with self.assertRaises(FileExistsError):
            export(d, out)


if __name__ == "__main__":
    unittest.main()
