#!/usr/bin/env python
"""Isolate the main article element of an HTML page.

Reads a URL or a local file (or stdin with "-") and writes the cleaned article
HTML fragment to stdout, ready to pipe into `markitdown -x .html`.

The point is to strip nav/footer/link-farm boilerplate *on disk*, so a full page
never has to be pulled through a model's context just to locate the ~40 lines
that are actually the article.

Container choice uses a readability-style score (prose volume, penalised by
link density) rather than tag name or class vocabulary, so it isn't tied to any
one site's markup conventions — classic CMS themes and Tailwind/utility-class
sites alike.
"""

import re
import sys
import urllib.request

from bs4 import BeautifulSoup

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)

# Elements that are never article body, whatever the site. Stripped document-wide
# before scoring so their text can't inflate a candidate's score.
NOISE_TAGS = ("script", "style", "nav", "footer", "aside", "form", "noscript")

# Class/id substrings that mark in-article chrome on classic (non-utility-CSS)
# sites. No longer load-bearing for container choice — applied only as a
# secondary pass inside the already-chosen container.
NOISE_PATTERN = re.compile(
    r"share|social|related|comment|newsletter|breadcrumb|tags?|"
    r"sidebar|promo|advert|banner",
    re.I,
)

MIN_PARAGRAPH_CHARS = 25

# Headings that mark a promo/recommendation section (not the article body) even
# though the section sits *inside* the chosen container and reads structurally
# like prose (real sentences, low link density). Structural signals (link
# density, class vocabulary, "article tail") were all tested against a
# marketing page and found indistinguishable from body content there — this
# lexical list is the fallback. English/Spanish only; extend as new cases turn
# up.
PROMO_HEADING = re.compile(
    r"^(recommended for you|related( (articles|posts|reading))?|"
    r"you might also like|read more|more from|"
    r"lo m[aá]s le[ií]do|m[aá]s le[ií]das|te recomendamos|"
    r"relacionad[ao]s?|tambi[eé]n te puede interesar)\s*$",
    re.I,
)

# Anchors whose entire text is a bare call-to-action, not inline prose linking.
# Anchored with ^...$ so a link embedded in a sentence never matches.
CTA_LINK = re.compile(
    r"^(get it free|try it( free)?|learn more|sign up( free)?|start free|"
    r"go to .{0,30}|buy now|contact sales|book a demo|see plans)\s*$",
    re.I,
)

# If pruning would remove more than this fraction of the container's text, skip
# it and warn instead — a phrase list is blunter than the structural scoring,
# so bound the damage when a heading matches something load-bearing.
MAX_PRUNE_FRACTION = 0.4


def load(source):
    if source == "-":
        return sys.stdin.read()
    if source.startswith(("http://", "https://")):
        req = urllib.request.Request(source, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            charset = resp.headers.get_content_charset() or "utf-8"
            return resp.read().decode(charset, errors="replace")
    with open(source, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def link_density(node):
    """Fraction of a node's text that sits inside <a> tags.

    Nav rails, tag clouds, and "most read" lists are almost entirely anchors;
    prose is almost entirely not. This is CSS-vocabulary-agnostic.
    """
    total = len(node.get_text(strip=True))
    if not total:
        return 1.0
    linked = sum(len(a.get_text(strip=True)) for a in node.find_all("a"))
    return linked / total


def score(node):
    """Prose volume (long-paragraph text), penalised by link density."""
    prose_chars = sum(
        len(p.get_text(strip=True))
        for p in node.find_all("p")
        if len(p.get_text(strip=True)) > MIN_PARAGRAPH_CHARS
    )
    return prose_chars * (1 - link_density(node))


def pick_container(soup):
    """Pick the element that scores highest as article body.

    Falls back to the tag/role heuristic when nothing scores (photo galleries,
    video pages — no qualifying paragraphs to measure).
    """
    candidates = soup.find_all(("article", "main", "div", "section"))
    if candidates:
        best = max(candidates, key=score)
        if score(best) > 0:
            return best

    for finder in (
        lambda: soup.find("article"),
        lambda: soup.find("main"),
        lambda: soup.find(attrs={"role": "main"}),
    ):
        node = finder()
        if node is not None:
            return node

    divs = soup.find_all("div")
    if not divs:
        return soup.body or soup
    return max(divs, key=lambda d: len(d.get_text(strip=True)))


# Class names that mark the real post/article title on platforms where <h1> is
# reserved for the site header rather than the article — Blogger's default
# themes ('post-title entry-title') are the confirmed case.
TITLE_CLASS = re.compile(r"post-title|entry-title|article-title|headline", re.I)


def find_headline(soup, container):
    """Pick the element that is the article's actual title.

    Prefers a heading carrying a title-marker class (Blogger and similar
    platforms use <h1> for the site header, not the post) over the document's
    first plain <h1>. Pages with post-list/recent-posts widgets can carry
    several title-classed headings — e.g. Blogger repeats "post-title
    entry-title" for other posts in a sidebar or footer widget — so among
    matches, take the one immediately *preceding* the chosen body container in
    document order: that's each post's own heading, not an unrelated one.
    """
    titled = soup.find_all(("h1", "h2", "h3", "h4"), attrs={"class": TITLE_CLASS})
    if titled:
        preceding = [h for h in titled if h.find_parent(lambda n: n is container) is None
                     and _is_before(h, container)]
        if preceding:
            return preceding[-1]
        return titled[0]
    return soup.find("h1")


def _is_before(a, b):
    """True if element `a` starts before element `b` in document order."""
    for el in b.find_all_previous():
        if el is a:
            return True
    return False


def prepend_headline(soup, container):
    """The article's title heading commonly lives outside the scored body
    container — verified on multiple sites. Reattach it so it isn't silently
    lost or, worse, replaced by an unrelated <h1> (a site header, on Blogger).
    """
    headline = find_headline(soup, container)
    if headline is not None and not headline.find_parent(lambda n: n is container):
        container.insert(0, headline.extract())
    return container


def strip_noise(node):
    for tag in node.find_all(NOISE_TAGS):
        tag.decompose()

    for tag in node.find_all(attrs={"class": NOISE_PATTERN}):
        tag.decompose()
    for tag in node.find_all(attrs={"id": NOISE_PATTERN}):
        tag.decompose()

    return node


def _promo_section_owner(heading, container):
    """Climb from a matched heading to the smallest wrapper that isn't the
    container itself — the block holding the heading plus whatever cards or
    links belong to it — stopping as soon as an ancestor contains a second,
    unrelated heading.
    """
    node = heading
    while node.parent is not None and node.parent is not container:
        parent = node.parent
        if parent.find(("h1", "h2", "h3", "h4")) is not heading:
            break
        node = parent
    return node


def strip_promo_sections(container):
    """Remove promo/recommendation blocks that live inside the article body.

    Candidates are gathered and measured before anything is deleted — bs4
    offers no undo, so the over-deletion guard (MAX_PRUNE_FRACTION) has to be
    checked up front rather than rolled back after the fact.
    """
    before = len(container.get_text(strip=True))

    section_nodes = [
        _promo_section_owner(h, container)
        for h in container.find_all(("h1", "h2", "h3", "h4"))
        if PROMO_HEADING.match(h.get_text(strip=True))
    ]
    cta_anchors = [
        a for a in container.find_all("a") if CTA_LINK.match(a.get_text(strip=True))
    ]

    removed = sum(len(n.get_text(strip=True)) for n in section_nodes)
    removed += sum(len(a.get_text(strip=True)) for a in cta_anchors)

    if before and removed / before > MAX_PRUNE_FRACTION:
        print(
            "warning: promo-section pruning would remove %.0f%% of the article; "
            "skipping it to avoid over-deletion." % (100 * removed / before),
            file=sys.stderr,
        )
        return container

    # Two matched headings can share an owner (one nested inside the other's
    # block); decomposing the outer one first would leave the inner one
    # already detached, so skip anything no longer attached to the container.
    for node in section_nodes:
        if node.find_parent(lambda n: n is container) or node is container:
            node.decompose()
    for anchor in cta_anchors:
        if anchor.find_parent(lambda n: n is container):
            anchor.decompose()

    return container


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: extract_article.py <url|file|->")

    soup = BeautifulSoup(load(sys.argv[1]), "lxml")

    for tag in soup.find_all(NOISE_TAGS):
        tag.decompose()

    container = pick_container(soup)
    container = prepend_headline(soup, container)
    article = strip_noise(container)
    article = strip_promo_sections(article)

    text = article.get_text(strip=True)
    if len(text) < 200:
        print(
            "warning: extracted article is only %d chars; the page may not be "
            "article-shaped. Consider converting the full page instead."
            % len(text),
            file=sys.stderr,
        )

    sys.stdout.write(str(article))


if __name__ == "__main__":
    main()
