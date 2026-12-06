# Personal website — repository instructions

Read these instructions before changing the site. This is a Quarto website deployed through GitHub Pages from `main`.

## Writing

- Keep the Writing page a simple chronological list, newest first, with dates, titles and descriptions. Do not introduce filters, category labels or search controls unless requested.
- Display only the publication date in writing articles. Do not add `date-modified` metadata or a separate modification-date note. Preserve the original date when revising existing articles.
- Use the author's existing image assets in `img/`. Keep original publication dates and article URLs when revising posts.
- Reading articles are personal perspectives, not lengthy chapter summaries. Preserve technical research material and avoid inventing personal experiences.
- Historical announcements remain in `posts/archive.qmd` and must not be featured in the main Writing listing or the homepage's recent writing. Do not add a prominent archive or book collection invitation to the Writing introduction.
- The lifetime PD article (`posts/2025-09-07-Lifetime-PD-AKF.qmd`) is text-only in the Writing listing; retain the research links and badges in the article.

## Book-cover layout — verified working solution

The owner visually confirmed on 6 December 2026 that both the Writing listing and the individual book-cover layouts work. Preserve these implementations rather than repeating earlier unsuccessful CSS-only fixes.

### Individual reading articles

Use the existing fixed-size inline SVG frame from `posts/2025-09-05-ZeroOne.qmd` as the canonical template. Place it in a raw HTML block inside the opening `book-reading-intro` div (with `display: flow-root`).

- The frame and SVG viewport are exactly **140 × 210 CSS pixels**, floated right with the existing margins.
- Reference the original image with an SVG `image` element, `width="140"`, `height="210"` and `preserveAspectRatio="xMidYMid meet"`. This preserves the complete cover without stretching or cropping.
- Keep the accessible title and aria-label specific to the book.
- Keep the image metadata pointing to the original asset so Quarto can display the listing thumbnail.
- Do not substitute a normal responsive HTML image or percentage-based width. Shared CSS and responsive img sizing repeatedly failed to produce consistent rendered covers.

Canonical example (copy the structure and replace only the asset path and book title):

```html
<div class="reading-cover-frame" style="float:right;display:block;width:140px!important;height:210px!important;min-width:140px!important;max-width:140px!important;min-height:210px!important;max-height:210px!important;margin:0 0 1rem 1.25rem;padding:0;box-sizing:content-box;">
  <svg xmlns="http://www.w3.org/2000/svg" width="140" height="210" viewBox="0 0 140 210" role="img" aria-label="Book cover: Zero to One" style="display:block;width:140px!important;height:210px!important;max-width:none!important;max-height:none!important;overflow:hidden;">
    <title>Book cover: Zero to One</title>
    <image href="../img/ZeroOne.jpg" x="0" y="0" width="140" height="210" preserveAspectRatio="xMidYMid meet"/>
  </svg>
</div>
```

### Writing overview

The working rules are in the raw HTML style block in `posts/index.qmd`, scoped to the actual Quarto listing:

- `#quarto-document-content .quarto-listing .quarto-post .thumbnail`
- `#quarto-document-content .quarto-listing .quarto-post .thumbnail img`

Keep the desktop thumbnail frame at **95 × 140 px**, and the mobile frame at **78 × 116 px**. Use `object-fit: contain !important`, not Quarto's default `cover`, and preserve the full image. Do not rely solely on the shared stylesheet: earlier attempts did not affect the live rendering.

## Search visibility and SEO

- Preserve the natural first-person writing style; SEO must not change the visible layout, add keyword lists, categories or promotional language.
- Every dated writing article in `posts/` must have a meaningful, unique title, original ISO publication date (`date: YYYY-MM-DD`) and a concise, accurate `description` in YAML. Use the relevant subject terminology naturally. Optional `seo-description` can provide a more precise search snippet without changing the visible listing.
- Use permanent URLs. Link relevant QWV technical articles or other genuinely related writing when appropriate; personal companion writing should add perspective, not duplicate the technical text.
- Use original, relevant cover images only when appropriate. For text-only posts use `image: false`; do not add invented graphics for SEO.
- Do not reintroduce global SEO descriptions, generic OG URLs or meta-keywords in `_includes/head.html`. Preserve the existing Google verification tag.
- The publication workflow automatically runs `_scripts/seo.py` after Quarto render to generate page-specific descriptions, canonical URLs, social metadata, Person/ProfilePage and BlogPosting JSON-LD, robots.txt and a sitemap. All dated articles are included automatically, including historical reflections. The retired Founder page, empty QSL placeholder and announcement collection remain accessible but noindex; other existing public pages are retained.
- For a local SEO build: install `python -m pip install -r _scripts/requirements.txt`, run `quarto render`, then `python _scripts/seo.py --output _site` and `python _scripts/seo.py --output _site --check`. The CI workflow runs unit tests and checks the actual rendered output before deployment.
- Search Console sitemap: `https://vahabr.github.io/sitemap.xml`. Verify ownership and submit there if not already done. Indexing and rankings are controlled by the search engine, not the site. Do not claim that a page is indexed unless confirmed.
- Publication dates shown to readers and search metadata must agree. Do not add visible modified dates or refresh dates merely for SEO.

## Publishing and verification

- Keep changes focused. Do not alter unrelated pages or the navigation unless requested.
- Publish approved updates to `main`; GitHub Actions renders and deploys the site.
- Check the actual deployment result and, where possible, inspect the rendered pages at the same viewport size. A successful build alone does not prove the visual appearance.
- Do not claim browser verification unless it was actually performed. For this cover layout, the owner's confirmation is the evidence of the working visual result.
