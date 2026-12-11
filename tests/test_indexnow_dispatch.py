import unittest

from scripts.indexnow_dispatch import extract_same_host_urls, normalise_url, parse_sitemap, robots_disallows


class IndexNowDiscoveryTests(unittest.TestCase):
    def test_normalise_url_rejects_external_hosts_and_query_strings(self):
        self.assertEqual(normalise_url("https://example.test/a/?x=1#top", "example.test"), "https://example.test/a/")
        self.assertIsNone(normalise_url("https://other.test/a", "example.test"))
        self.assertIsNone(normalise_url("http://example.test/a", "example.test"))

    def test_extract_markdown_and_absolute_links(self):
        text = """
        - Home: https://example.test/
        - [Metric](/metrics/one/)
        [External](https://elsewhere.test/no)
        """
        self.assertEqual(
            extract_same_host_urls(text, "example.test", "https://example.test/llms.txt"),
            {"https://example.test/", "https://example.test/metrics/one/"},
        )

    def test_parse_sitemap_urlset(self):
        xml = """<?xml version="1.0"?>
        <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <url><loc>https://example.test/</loc></url>
          <url><loc>https://other.test/external</loc></url>
        </urlset>"""
        pages, nested = parse_sitemap(xml, "example.test", "https://example.test/sitemap.xml")
        self.assertEqual(pages, {"https://example.test/"})
        self.assertEqual(nested, set())

    def test_parse_sitemap_index(self):
        xml = """<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
          <sitemap><loc>https://example.test/pages.xml</loc></sitemap>
        </sitemapindex>"""
        pages, nested = parse_sitemap(xml, "example.test", "https://example.test/sitemap.xml")
        self.assertEqual(pages, set())
        self.assertEqual(nested, {"https://example.test/pages.xml"})

    def test_robots_allow_rule_overrides_disallow(self):
        robots = """User-agent: *
Allow: /
Disallow: /mcp
Allow: /mcp/server-card
Disallow: /healthz
"""
        self.assertTrue(robots_disallows("https://example.test/mcp", "example.test", robots))
        self.assertFalse(robots_disallows("https://example.test/mcp/server-card", "example.test", robots))
        self.assertTrue(robots_disallows("https://example.test/healthz", "example.test", robots))
        self.assertFalse(robots_disallows("https://example.test/llms.txt", "example.test", robots))


if __name__ == "__main__":
    unittest.main()
