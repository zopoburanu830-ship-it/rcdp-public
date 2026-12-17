"""只读学术检索。保留原始出版信息，不为缺失字段构造推测值。"""

from dataclasses import dataclass, field
from html import unescape
import json
import re
import time
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


class SearchError(Exception):
    """可记录的外部服务异常。"""


def normalize(text):
    text = unicodedata.normalize("NFKC", text or "").casefold()
    return " ".join(re.findall(r"[^\W_]+", text))


def clean_doi(value):
    value = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "",
                   (value or "").strip().lower())
    return value if re.fullmatch(r"10\.\d{4,9}/[^\s]+", value) else ""


def web_link(value):
    try:
        parts = urlsplit(value or "")
        if parts.scheme in {"http", "https"} and parts.hostname and not parts.username:
            return value
    except ValueError:
        pass
    return ""


def decode_abstract(index):
    if not isinstance(index, dict):
        return ""
    # OpenAlex 返回“单词 -> 位置列表”，按位置恢复，避免按最大位置分配内存。
    tokens = [(n, word) for word, positions in index.items() if isinstance(positions, list)
              for n in positions if type(n) is int and n >= 0]
    return " ".join(w for _, w in sorted(tokens))


@dataclass
class Paper:
    title: str
    id: str = ""
    authors: list[str] = field(default_factory=list)
    year: int | None = None
    venue: str = ""
    abstract: str = ""
    doi: str = ""
    url: str = ""
    pdf: str = ""
    source: str = "OpenAlex"
    proceedings: str = ""
    conference: str = ""
    conference_authors: str = ""
    queries: list[str] = field(default_factory=list)

    @classmethod
    def parse(cls, row):
        loc = row.get("primary_location") or {}
        doi = clean_doi(row.get("doi"))
        names = [(a.get("author") or {}).get("display_name")
                 for a in row.get("authorships") or [] if isinstance(a, dict)]
        return cls(title=" ".join((row.get("title") or "").split()),
                   id=web_link(row.get("id")), authors=[n for n in names if n],
                   year=row.get("publication_year"),
                   venue=(loc.get("source") or {}).get("display_name") or "",
                   abstract=decode_abstract(row.get("abstract_inverted_index")), doi=doi,
                   url=web_link(loc.get("landing_page_url")) or
                       (f"https://doi.org/{doi}" if doi else ""),
                   pdf=web_link(loc.get("pdf_url")))


def fetch(url, *, opener=urlopen, sleep=time.sleep, max_bytes=12_000_000):
    req = Request(url, headers={"User-Agent": "ResearchAgent/1.0 (academic metadata lookup)"})
    for attempt in range(2):
        try:
            with opener(req, timeout=20) as resp:
                raw = resp.read(max_bytes + 1)
                if len(raw) > max_bytes:
                    raise SearchError(f"响应超过 {max_bytes} 字节")
                return raw.decode("utf-8")
        except HTTPError as exc:
            delay = (exc.headers or {}).get("Retry-After", "2")
            # 长时间限流交回控制器停止，避免在限制期间继续换词请求。
            retry = exc.code in {429, 500, 502, 503, 504}
            if attempt or not retry or not delay.isdecimal() or int(delay) > 8:
                raise SearchError(f"HTTP {exc.code}") from exc
            sleep(max(1, int(delay)))
        except (URLError, OSError, UnicodeError) as exc:
            if attempt:
                raise SearchError(f"连接或解码失败 ({type(exc).__name__})") from exc
            sleep(1)


class OpenAlex:
    endpoint = "https://api.openalex.org/works"
    fields = "id,doi,title,authorships,publication_year,primary_location,abstract_inverted_index"
    last = 0.0

    def search(self, query, count=20):
        args = urlencode({"search": query, "per_page": count, "select": self.fields})
        time.sleep(max(0, self.last + 1 - time.monotonic()))
        self.last = time.monotonic()
        try:
            data = json.loads(fetch(self.endpoint + "?" + args))
            if not isinstance(data["results"], list):
                raise TypeError
            papers = [Paper.parse(row) for row in data["results"]]
            return [p for p in papers if p.title and (p.id or p.url)]
        except (KeyError, ValueError, TypeError, AttributeError) as exc:
            raise SearchError("OpenAlex 响应结构异常") from exc


def confirm_proceedings(papers, volume):
    """只核对已检索的文献。题名与作者都要匹配，保留索引中的年份和 DOI。"""
    if not 1 <= volume <= 9999:
        raise ValueError("卷号无效")
    base = f"https://proceedings.mlr.press/v{volume}/"
    blocks = fetch(base).split('<div class="paper">')[1:]
    if not blocks:
        raise SearchError("无法解析 PMLR 目录")
    lookup = {normalize(p.title): p for p in papers if p.authors}
    hits = 0
    for block in blocks:
        def extract(pattern):
            match = re.search(pattern, block, re.S)
            if not match:
                return ""
            return " ".join(unescape(re.sub("<[^>]+>", "", match[1])).split())

        paper = lookup.get(normalize(extract(r'class="title">(.*?)</p>')))
        if not paper:
            continue
        authors = extract(r'class="authors">(.*?)</span>')
        url = extract(r'href="([^"]+)">abs</a>')
        if not url.startswith(base) or normalize(paper.authors[0]) not in normalize(authors):
            continue
        paper.proceedings = url
        paper.conference = extract(r'class="info">(.*?)</span>')
        paper.conference_authors = authors
        hits += 1
    return hits
