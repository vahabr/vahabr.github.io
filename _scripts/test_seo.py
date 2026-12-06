"""Tests of the SEO build without needing Quarto or a network connection."""
import json
from pathlib import Path
import re
import tempfile
import unittest
from xml.etree import ElementTree as ET

from seo import build, SITEMAP_NS


class SeoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / "_site"
        self.output.mkdir()
        (self.root / "_quarto.yml").write_text(
            'website:\n  site-url: "https://vahabr.github.io/"\n', encoding="utf-8"
        )
        (self.output / "img").mkdir()
        (self.output / "img/profile.jpg").write_bytes(b"test-image")
        self.page("index.qmd", "Vahab Rostampour, PhD, CQF")
        self.page("posts/index.qmd", "Writing")
        self.page("founder.qmd", "Founder")
        self.page("posts/archive.qmd", "Writing Archive")
        self.article = "posts/2027-01-01-example.qmd"
        self.page(self.article, "A future article",
                  'date: 2027-01-01\ndescription: "An original description about risk & systems."\nimage: false\n')
        self.cover = "posts/2025-10-01-Habit.qmd"
        (self.output / "img/PowerHabit.jpg").write_bytes(b"test-image")
        self.page(self.cover, "What I learned from The Power of Habit",
                  'date: 2025-10-01\ndescription: "A reading reflection."\nimage: ../img/PowerHabit.jpg\n')

    def page(self, relative, title, extra=""):
        source = self.root / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text(f"---\ntitle: {json.dumps(title)}\n{extra}---\n\nOriginal content.\n", encoding="utf-8")
        html = self.output / Path(relative).with_suffix(".html")
        html.parent.mkdir(parents=True, exist_ok=True)
        html.write_text(
            '<!doctype html><html><head>\n<title>Old title</title>'
            '<meta name="description" content="Old description">'
            '<meta name="description" content="Duplicate description">'
            '<meta property="og:url" content="https://wrong.example/">'
            '<meta name="keywords" content="unrelated">'
            '<meta name="google-site-verification" content="existing-token">'
            '<link rel="canonical" href="https://wrong.example/">'
            '\n</head><body><main>Original content.</main></body></html>\n',
            encoding="utf-8",
        )

    def html(self, source):
        return (self.output / Path(source).with_suffix(".html")).read_text(encoding="utf-8")

    def graph(self, html):
        data = re.search(r'<script type="application/ld\+json" id="personal-site-seo">(.*?)</script>', html, re.S)
        self.assertIsNotNone(data)
        return json.loads(data.group(1))["@graph"]

    def test_build_preserves_content_and_discovers_future_articles(self):
        count, urls = build(self.root, self.output)
        self.assertEqual(count, 2)
        self.assertEqual(len(urls), 4)
        url = "https://vahabr.github.io/posts/2027-01-01-example.html"
        self.assertIn(url, urls)
        self.assertIn("https://vahabr.github.io/", urls)
        self.assertIn("https://vahabr.github.io/posts/", urls)
        self.assertNotIn("https://vahabr.github.io/founder.html", urls)
        self.assertNotIn("https://vahabr.github.io/posts/archive.html", urls)
        html = self.html(self.article)
        self.assertEqual(html.count('name="description"'), 1)
        self.assertEqual(html.count('rel="canonical"'), 1)
        self.assertIn("An original description about risk &amp; systems.", html)
        self.assertIn(f'href="{url}"', html)
        self.assertNotIn("wrong.example", html)
        self.assertNotIn('name="keywords"', html)
        self.assertIn('content="existing-token"', html)
        self.assertIn("<body><main>Original content.</main></body>", html)
        article = next(x for x in self.graph(html) if x["@type"] == "BlogPosting")
        self.assertEqual(article["datePublished"], "2027-01-01")
        self.assertEqual(article["author"]["name"], "Vahab Rostampour")
        self.assertEqual(article["url"], url)
        self.assertNotIn("dateModified", article)
        self.assertNotIn("image", article)
        cover = next(x for x in self.graph(self.html(self.cover)) if x["@type"] == "BlogPosting")
        self.assertEqual(cover["image"], ["https://vahabr.github.io/img/PowerHabit.jpg"])
        self.assertIn('content="noindex, follow"', self.html("founder.qmd"))
        profile = next(x for x in self.graph(self.html("index.qmd")) if x["@type"] == "ProfilePage")
        self.assertEqual(profile["mainEntity"]["@id"], "https://vahabr.github.io/#person")
        sitemap = ET.parse(self.output / "sitemap.xml")
        self.assertEqual({x.text for x in sitemap.findall(f".//{{{SITEMAP_NS}}}loc")}, set(urls))
        self.assertIn("Sitemap: https://vahabr.github.io/sitemap.xml",
                      (self.output / "robots.txt").read_text(encoding="utf-8"))

    def test_check_and_repeat_are_idempotent(self):
        build(self.root, self.output)
        first = self.html(self.article)
        build(self.root, self.output, check=True)
        build(self.root, self.output)
        self.assertEqual(first, self.html(self.article))

    def test_missing_description_fails(self):
        self.page("posts/2028-01-01-no-description.qmd", "Incomplete article",
                  "date: 2028-01-01\n")
        with self.assertRaisesRegex(ValueError, "missing description"):
            build(self.root, self.output)

    def test_missing_rendered_article_fails(self):
        (self.output / Path(self.article).with_suffix(".html")).unlink()
        with self.assertRaisesRegex(ValueError, "Missing rendered page"):
            build(self.root, self.output)


if __name__ == "__main__":
    unittest.main()
