from __future__ import annotations

import html
import re
import textwrap
import urllib.parse
import urllib.request
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable


USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) InfogenBot/1.0"
STOPWORDS = {
    "that", "with", "this", "from", "have", "were", "their", "about", "which", "there",
    "would", "could", "should", "into", "while", "where", "when", "what", "your", "than",
    "then", "them", "they", "will", "also", "some", "such", "much", "many", "more", "most",
    "each", "other", "only", "over", "under", "through", "because", "between", "being", "been",
}


@dataclass
class SearchResult:
    title: str
    url: str
    snippet: str


@dataclass
class InfographicData:
    query: str
    facts: list[str]
    keyword_counts: list[tuple[str, int]]
    sources: list[str]


class InfographicGenerator:
    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def generate(self, query: str) -> tuple[InfographicData, Path]:
        query = query.strip()
        if not query:
            raise ValueError("Query cannot be empty")

        results = self.search_web(query)
        docs = self.collect_documents(results)
        text = "\n".join(docs) or "\n".join(r.snippet for r in results)

        data = InfographicData(
            query=query,
            facts=self.extract_key_facts(text),
            keyword_counts=self.extract_keywords(text),
            sources=[r.url for r in results[:5]],
        )

        if not data.facts:
            data.facts = [
                "Not enough measurable statements were found in accessible pages.",
                "Try a narrower query like 'global solar capacity growth 2023'.",
            ]

        path = self.render_svg(data)
        return data, path

    def fetch(self, url: str, timeout: int = 20) -> str:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.read().decode("utf-8", errors="ignore")

    def search_web(self, query: str, max_results: int = 8) -> list[SearchResult]:
        url = f"https://duckduckgo.com/html/?q={urllib.parse.quote_plus(query)}"
        try:
            body = self.fetch(url)
        except Exception:
            return []

        results: list[SearchResult] = []
        pattern = re.compile(
            r'<a[^>]*class="result__a"[^>]*href="(?P<url>[^"]+)"[^>]*>(?P<title>.*?)</a>.*?'
            r'<a[^>]*class="result__snippet"[^>]*>(?P<snippet>.*?)</a>|'
            r'<a[^>]*class="result__a"[^>]*href="(?P<url2>[^"]+)"[^>]*>(?P<title2>.*?)</a>.*?'
            r'<a[^>]*class="result__snippet"[^>]*>(?P<snippet2>.*?)</a>',
            flags=re.S,
        )

        for match in pattern.finditer(body):
            url_val = match.group("url") or match.group("url2") or ""
            title_val = match.group("title") or match.group("title2") or ""
            snippet_val = match.group("snippet") or match.group("snippet2") or ""
            url_val = html.unescape(re.sub(r"<.*?>", "", url_val)).strip()
            title_val = html.unescape(re.sub(r"<.*?>", "", title_val)).strip()
            snippet_val = html.unescape(re.sub(r"<.*?>", "", snippet_val)).strip()
            if url_val and title_val:
                results.append(SearchResult(title_val, url_val, snippet_val))
            if len(results) >= max_results:
                break

        return results

    def collect_documents(self, results: Iterable[SearchResult], max_docs: int = 5) -> list[str]:
        docs: list[str] = []
        for result in results:
            if len(docs) >= max_docs:
                break
            try:
                raw = self.fetch(result.url, timeout=12)
            except Exception:
                continue
            text = self.extract_text(raw)
            if len(text) > 300:
                docs.append(text)
        return docs

    @staticmethod
    def extract_text(raw_html: str) -> str:
        clean = re.sub(r"<script.*?</script>", " ", raw_html, flags=re.S | re.I)
        clean = re.sub(r"<style.*?</style>", " ", clean, flags=re.S | re.I)
        clean = re.sub(r"<[^>]+>", " ", clean)
        clean = html.unescape(clean)
        clean = re.sub(r"\s+", " ", clean).strip()
        return clean

    @staticmethod
    def extract_key_facts(text: str, max_facts: int = 5) -> list[str]:
        candidates = re.split(r"(?<=[.!?])\s+", text)
        candidates = [c.strip() for c in candidates if 45 < len(c.strip()) < 220]

        def score(s: str) -> float:
            years = len(re.findall(r"\b(19|20)\d{2}\b", s))
            nums = len(re.findall(r"\b\d+[\d,.]*%?\b", s))
            trend = len(re.findall(r"\b(growth|decline|increase|decrease|rate|market|share)\b", s, flags=re.I))
            return years * 2 + nums * 1.5 + trend

        ranked = sorted(candidates, key=score, reverse=True)
        output: list[str] = []
        seen: set[str] = set()
        for sentence in ranked:
            key = re.sub(r"\W+", "", sentence.lower())[:70]
            if key in seen:
                continue
            seen.add(key)
            output.append(sentence)
            if len(output) >= max_facts:
                break
        return output

    @staticmethod
    def extract_keywords(text: str, max_items: int = 8) -> list[tuple[str, int]]:
        words = re.findall(r"\b[a-zA-Z]{4,}\b", text.lower())
        words = [w for w in words if w not in STOPWORDS]
        return Counter(words).most_common(max_items)

    def render_svg(self, data: InfographicData) -> Path:
        width, height = 1100, 1500
        bars_max = max((v for _, v in data.keyword_counts), default=1)

        svg = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
            '<rect width="100%" height="100%" fill="#f7f9fc"/>',
            '<text x="50" y="70" font-size="24" fill="#2563eb" font-family="Arial" font-weight="700">AUTO-GENERATED INFOGRAPHIC</text>',
            f'<text x="50" y="130" font-size="48" fill="#111827" font-family="Arial" font-weight="700">{html.escape(data.query.title())}</text>',
            f'<text x="50" y="165" font-size="18" fill="#6b7280" font-family="Arial">Generated {datetime.utcnow():%Y-%m-%d %H:%M} UTC</text>',
            '<text x="50" y="230" font-size="34" fill="#111827" font-family="Arial" font-weight="700">Key Insights</text>',
        ]

        y = 280
        for idx, fact in enumerate(data.facts, 1):
            lines = textwrap.wrap(f"{idx}. {fact}", width=90)
            for ln in lines:
                svg.append(f'<text x="60" y="{y}" font-size="24" fill="#1f2937" font-family="Arial">{html.escape(ln)}</text>')
                y += 34
            y += 16

        chart_top = 850
        svg.append('<text x="50" y="820" font-size="34" fill="#111827" font-family="Arial" font-weight="700">Top Topic Keywords</text>')
        for i, (label, val) in enumerate(data.keyword_counts[:8]):
            row_y = chart_top + i * 60
            bar_w = int((val / bars_max) * 520)
            svg.append(f'<text x="60" y="{row_y}" font-size="22" fill="#374151" font-family="Arial">{html.escape(label)}</text>')
            svg.append(f'<rect x="320" y="{row_y-20}" width="{bar_w}" height="26" rx="6" fill="#3b82f6"/>')
            svg.append(f'<text x="{330 + bar_w}" y="{row_y}" font-size="20" fill="#1f2937" font-family="Arial">{val}</text>')

        src_y = 1320
        svg.append('<text x="50" y="1280" font-size="30" fill="#111827" font-family="Arial" font-weight="700">Sources</text>')
        for src in data.sources[:5]:
            short = textwrap.shorten(src, width=100, placeholder="...")
            svg.append(f'<text x="60" y="{src_y}" font-size="17" fill="#4b5563" font-family="Arial">• {html.escape(short)}</text>')
            src_y += 32

        svg.append("</svg>")

        name = self.slugify(data.query) + ".svg"
        path = self.output_dir / name
        path.write_text("\n".join(svg), encoding="utf-8")
        return path

    @staticmethod
    def slugify(value: str) -> str:
        base = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")[:60]
        return f"{base}-{datetime.utcnow():%Y%m%d%H%M%S}"
