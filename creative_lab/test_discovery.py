"""Offline discovery-contract tests. No network calls, image generation or credentials."""
import unittest
from creative_lab.discovery import choose_theme, discover, select

class DiscoveryTests(unittest.TestCase):
    def test_source_rotation_is_deterministic(self):
        history=[]
        self.assertEqual(choose_theme(history,"2026-12-09"),choose_theme(history,"2026-12-09"))

    def test_metadata_and_rights_checks(self):
        def fetch(url,params=None):
            if url.endswith("/v1.1/search"):return {"objectIDs":[123]}
            if url.endswith("/objects/123"):return {"isPublicDomain":False,"title":"Restricted art","objectURL":"https://metmuseum.org/restricted"}
            if "api.openalex.org" in url:return {"results":[{"id":"https://openalex.org/W1","display_name":"A study","publication_year":2024}]}
            if "openlibrary.org" in url:return {"docs":[{"key":"/works/OL123W","title":"An old book","first_publish_year":1901}]}
            if "worldbank.org" in url:return [{"page":1},[{"indicator":{"value":"A measure"},"country":{"value":"Country"},"date":"2020","value":2}]]
            raise AssertionError(url)
        sources,audit=discover(fetch,[],day="2026-12-09")
        self.assertGreaterEqual(len({s["domain"] for s in sources}),2)
        self.assertNotIn("Met Museum",[s["source"] for s in sources])
        self.assertTrue(all(s["retrieval"]=="live" and s["rights_check"] for s in sources))
        self.assertEqual(len(audit["attempted"]),4)

    def test_history_prevents_repeat_when_alternative_exists(self):
        history=[{"sources":[{"url":"https://example.org/a"}]}]
        records=[{"url":"https://example.org/a","title":"First"},{"url":"https://example.org/b","title":"Second"}]
        self.assertEqual(select(records,history,"example","2026-12-09")["title"],"Second")

    def test_no_invented_sources_on_api_failure(self):
        sources,audit=discover(lambda u,p=None: None,[],day="2026-12-09")
        self.assertEqual(sources,[])
        self.assertTrue(all(v=="unavailable_or_invalid" for v in audit["results"].values()))

if __name__=="__main__":
    unittest.main()
