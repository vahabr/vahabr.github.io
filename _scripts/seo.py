#!/usr/bin/env python3
"""Generate deterministic, page-specific SEO in the static Quarto output.

Only the HTML head, robots.txt and sitemap.xml are changed. The rendered
article body, navigation, layout, dates and source files remain untouched.
Run after a full Quarto render; CI checks the resulting output before deploy.
"""
import argparse
from datetime import date
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import quote, urljoin, urlsplit
from xml.etree import ElementTree as ET

import yaml

ROOT = Path(__file__).resolve().parents[1]
OWNER = "Vahab Rostampour"
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
SCHEMA_ID = "personal-site-seo"

# The retired Founder page, empty QSL placeholder and old announcement
# collection remain reachable via old links but are not search landing pages.
# Every dated article, including archived reflections, remains indexable.
NOINDEX = {"founder.qmd", "qsl.qmd", "posts/archive.qmd"}

PAGE_DESCRIPTIONS = {
    "index.qmd": "Vahab Rostampour, PhD, CQF. Quantitative research, financial risk, systems thinking and personal writing across mathematics, finance, engineering and technology.",
    "academic.qmd": "Academic journey, research in stochastic optimisation and control, scientific publications, teaching, academic awards and international research visits.",
    "professional.qmd": "Professional experience in quantitative finance, credit risk modelling, model validation, IFRS 9, analytical systems and quantitative leadership.",
    "posts/index.qmd": "Personal writing by Vahab Rostampour on uncertainty, quantitative finance, research, engineering, artificial intelligence, technology and books.",
    "book-club.qmd": "Personal reflections on books, including innovation, leadership, habits, happiness and technological progress.",
    "posts/archive.qmd": "Historical announcements from earlier versions of Vahab Rostampour's personal website.",
    "researchProjects.qmd": "Research projects in distributed stochastic control, energy systems, optimisation, scenario methods and lifetime credit risk.",
    "publications.qmd": "Scientific publications, journal and conference papers, working manuscripts, books and dissertations by Vahab Rostampour.",
    "teaching.qmd": "Graduate teaching in optimisation, control systems and applied mathematics, and quantitative finance education.",
    "founder.qmd": "Historical overview of earlier applied and entrepreneurial initiatives.",
    "qsl.qmd": "Earlier Quant Systems Lab placeholder.",
    "quant-systems-lab.qmd": "Earlier teaching roadmap connecting control engineering, quantitative finance and risk management.",
}

# Search descriptions can be more specific than the visible listing summaries.
# These overrides only enrich existing topics; they do not add new claims.
ARTICLE_DESCRIPTIONS = {
    "posts/2015-01-01-the-triple-package.qmd": "A personal reading note on The Triple Package by Amy Chua and Jed Rubenfeld: ambition, insecurity, discipline and the limitations of cultural generalisations.",
    "posts/2025-09-03-BE2.qmd": "Reflections on Beyond Entrepreneurship 2.0 by Jim Collins and Bill Lazier, leadership, clock building, strategy and organisations that endure.",
    "posts/2025-09-05-ZeroOne.qmd": "What Vahab Rostampour learned from Zero to One by Peter Thiel and Blake Masters about innovation, differentiation, competition and actual demand.",
    "posts/2025-10-01-Habit.qmd": "A control engineering perspective on Charles Duhigg's The Power of Habit: the habit loop, feedback, behavioural change and keystone habits.",
    "posts/2026-01-24-The-Happiness-Project.qmd": "Personal reflections on Gretchen Rubin's The Happiness Project, small experiments, personal development and appreciating ordinary life.",
    "posts/2026-01-25-Singularity-is-Nearer.qmd": "A critical reading of Ray Kurzweil's The Singularity Is Nearer, exponential technological change, AI, forecasting uncertainty and human judgement.",
    "posts/2025-09-07-Lifetime-PD-AKF.qmd": "Research on stabilising lifetime probability of default under macroeconomic forecast uncertainty with anchored Kalman filtering, relevant to IFRS 9 and CECL.",
    "posts/2026-09-18-technology-and-commitment.qmd": "A personal perspective on AI infrastructure, compute commitments, contractual duration, economic lock-in and financial risk under technological uncertainty.",
}


def frontmatter(path):
    match = re.match(r"\A(?:\ufeff)?---[ \t]*\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)",
                     path.read_text(encoding="utf-8"), re.S)
    if not match:
        raise ValueError(f"{path}: missing YAML front matter")
    value = yaml.safe_load(match.group(1))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: invalid YAML front matter")
    return value


def one_line(value):
    return " ".join(str(value or "").split())


def canonical_url(site, relative):
    output = Path(relative).with_suffix(".html").as_posix()
    if output == "index.html":
        output = ""
    elif output.endswith("/index.html"):
        output = output[:-len("index.html")]
    return urljoin(site, quote(output, safe="/"))


def tag(name, value, attribute="name"):
    return f'<meta {attribute}="{escape(name, quote=True)}" content="{escape(value, quote=True)}">'


class HeadTag(HTMLParser):
    def __init__(self, raw):
        super().__init__(convert_charrefs=True)
        self.attrs = {}
        self.feed(raw)

    def handle_starttag(self, name, attrs):
        self.attrs = {key.lower(): value or "" for key, value in attrs}


HEAD = re.compile(r"(<head\b[^>]*>)(.*?)(</head\s*>)", re.I | re.S)
# Match quoted attributes without confusing greater-than signs in a value.
HEAD_ELEMENT = re.compile(r"""<(?:meta|link)\b(?:[^"'<>]|"[^"]*"|'[^']*')*>""", re.I)
TITLE = re.compile(r"<title\b[^>]*>.*?</title\s*>", re.I | re.S)
OWN_SCHEMA = re.compile(r'<script\b(?=[^>]*\bid=["\']personal-site-seo["\'])[^>]*>.*?</script\s*>',
                        re.I | re.S)


def rewrite_head(html, title, metadata, graph):
    """Remove previous instances before adding exactly one of each SEO field."""
    def replace(match):
        start, head, end = match.groups()

        def strip_tag(m):
            attrs = HeadTag(m.group(0)).attrs
            key = attrs.get("name", "").lower()
            prop = attrs.get("property", "").lower()
            rel = attrs.get("rel", "").lower().split()
            if ("canonical" in rel or key in {"description", "keywords", "author", "robots",
                                               "googlebot", "bingbot", "dcterms.date"}
                    or key.startswith(("twitter:", "og:", "article:"))
                    or prop.startswith(("og:", "article:", "twitter:"))):
                return ""
            return m.group(0)

        head = HEAD_ELEMENT.sub(strip_tag, head)
        head = TITLE.sub("", head)
        head = OWN_SCHEMA.sub("", head)
        # Trim trailing whitespace introduced by replacing our previous block.
        head = head.rstrip()
        serialized = json.dumps(graph, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        return (start + head + "\n  <title>" + escape(title) + "</title>\n  "
                + "\n  ".join(metadata)
                + '\n  <script type="application/ld+json" id="' + SCHEMA_ID + '">'
                + serialized + "</script>\n" + end)

    result, count = HEAD.subn(replace, html, count=1)
    if count != 1:
        raise ValueError("Rendered document does not have an HTML head")
    return result


def person(site):
    return {
        "@type": "Person", "@id": site + "#person", "name": OWNER, "url": site,
        "description": "Quantitative researcher and practitioner in applied mathematics, control engineering and finance.",
        "image": urljoin(site, "img/profile.jpg"),
        "sameAs": [
            "https://www.linkedin.com/in/vrostampour",
            "https://github.com/vahabr",
            "https://scholar.google.com/citations?user=7JPAXgIAAAAJ&hl=en",
        ],
    }


def metadata_for(root, output, source, site):
    relative = source.relative_to(root).as_posix()
    meta = frontmatter(source)
    title = one_line(meta.get("title"))
    if not title:
        raise ValueError(f"{relative}: missing title")
    is_article = source.parent == root / "posts" and re.match(r"^\d{4}-\d{2}-\d{2}-", source.name) is not None
    desc = one_line(meta.get("seo-description") or ARTICLE_DESCRIPTIONS.get(relative)
                    or PAGE_DESCRIPTIONS.get(relative) or meta.get("description"))
    if not desc:
        raise ValueError(f"{relative}: missing description (add description in YAML)")
    published = None
    if is_article:
        try:
            published = date.fromisoformat(str(meta.get("date"))).isoformat()
        except ValueError as exc:
            raise ValueError(f"{relative}: publication date must be YYYY-MM-DD") from exc
    url = canonical_url(site, relative)
    indexable = relative not in NOINDEX and not meta.get("draft", False)
    page_title = (f"{OWNER}, PhD, CQF | Quantitative Research & Risk"
                  if relative == "index.qmd" else f"{title} | {OWNER}")
    image_url = None
    image = meta.get("image")
    if isinstance(image, str) and image:
        # Check local assets in the actual output; no invented image URLs.
        if urlsplit(image).scheme in ("http", "https"):
            image_url = image
        else:
            image_url = urljoin(url, image)
            asset = output / urlsplit(image_url).path.lstrip("/")
            if not asset.is_file():
                raise ValueError(f"{relative}: preview image not rendered: {image}")
    if relative == "index.qmd" and (output / "img/profile.jpg").is_file():
        image_url = urljoin(site, "img/profile.jpg")
    tags = [
        tag("description", desc),
        tag("author", OWNER),
        tag("robots", "index, follow, max-image-preview:large" if indexable else "noindex, follow"),
        f'<link rel="canonical" href="{escape(url, quote=True)}">',
        tag("og:site_name", OWNER, "property"),
        tag("og:title", title, "property"),
        tag("og:description", desc, "property"),
        tag("og:url", url, "property"),
        tag("og:type", "article" if is_article else "website", "property"),
        tag("twitter:card", "summary_large_image" if image_url else "summary"),
        tag("twitter:title", title),
        tag("twitter:description", desc),
    ]
    if image_url:
        tags += [tag("og:image", image_url, "property"), tag("twitter:image", image_url)]
    if published:
        tags += [tag("dcterms.date", published), tag("article:published_time", published, "property"),
                 tag("article:author", site, "property")]

    website = {"@type": "WebSite", "@id": site + "#website", "url": site, "name": OWNER,
               "inLanguage": "en", "publisher": {"@id": site + "#person"}}
    page = {"@type": "ProfilePage" if relative == "index.qmd" else "WebPage",
            "@id": url + "#webpage", "url": url, "name": title, "description": desc,
            "isPartOf": {"@id": site + "#website"}, "inLanguage": "en"}
    graph = [person(site), website, page]
    if relative == "index.qmd":
        page["mainEntity"] = {"@id": site + "#person"}
    if published:
        article = {"@type": "BlogPosting", "@id": url + "#article", "url": url,
                   "mainEntityOfPage": {"@id": url + "#webpage"}, "headline": title,
                   "description": desc, "datePublished": published, "inLanguage": "en",
                   "author": {"@type": "Person", "@id": site + "#person", "name": OWNER, "url": site}}
        if image_url:
            article["image"] = [image_url]
        page["mainEntity"] = {"@id": article["@id"]}
        graph.append(article)
    return page_title, tags, {"@context": "https://schema.org", "@graph": graph}, url, indexable


def build(root, output, check=False):
    config = yaml.safe_load((root / "_quarto.yml").read_text(encoding="utf-8"))
    site = config["website"]["site-url"].rstrip("/") + "/"
    if urlsplit(site).scheme != "https" or urlsplit(site).path != "/":
        raise ValueError("Expected a root HTTPS website.site-url")
    sources = sorted(root.glob("*.qmd")) + sorted((root / "posts").glob("*.qmd"))
    if not sources:
        raise ValueError("No website source pages found")
    urls = []
    articles = 0

    def publish(path, content):
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                raise ValueError(f"SEO verification failed: {path}")
        else:
            path.write_text(content, encoding="utf-8")

    for source in sources:
        relative = source.relative_to(root)
        rendered = output / relative.with_suffix(".html")
        if not rendered.is_file():
            if frontmatter(source).get("draft", False):
                continue
            raise ValueError(f"Missing rendered page: {rendered}")
        title, tags, graph, url, indexable = metadata_for(root, output, source, site)
        html = rendered.read_text(encoding="utf-8")
        publish(rendered, rewrite_head(html, title, tags, graph))
        if indexable:
            urls.append(url)
        if any(node["@type"] == "BlogPosting" for node in graph["@graph"]):
            articles += 1

    if len(set(urls)) != len(urls):
        raise ValueError("Duplicate canonical URL in sitemap")
    ET.register_namespace("", SITEMAP_NS)
    sitemap = ET.Element("{" + SITEMAP_NS + "}urlset")
    for url in sorted(urls):
        entry = ET.SubElement(sitemap, "{" + SITEMAP_NS + "}url")
        ET.SubElement(entry, "{" + SITEMAP_NS + "}loc").text = url
    ET.indent(sitemap)
    sitemap_xml = ET.tostring(sitemap, encoding="unicode", xml_declaration=True) + "\n"
    publish(output / "sitemap.xml", sitemap_xml)
    robots = f"User-agent: *\nAllow: /\n\nSitemap: {site}sitemap.xml\n"
    publish(output / "robots.txt", robots)
    print(f"SEO {'verified' if check else 'generated'}: {articles} dated articles, {len(urls)} indexable canonical pages.")
    return articles, urls


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="_site", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    build(ROOT, args.output.resolve(), args.check)


if __name__ == "__main__":
    main()
