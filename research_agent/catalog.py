"""Crossref 在线检索和 PMLR 单卷公开书目检索，可在 OpenAlex 限流时独立使用。"""

from datetime import datetime, timezone
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import time
from urllib.parse import urlencode

from .planner import terms
from .search import Paper, SearchError, clean_doi, fetch, web_link


def plain(text):
    return " ".join(unescape(re.sub("<[^>]+>", " ", text or "")).split())


def crossref_record(item):
    authors = [" ".join(filter(None, (a.get("given"), a.get("family")))) or a.get("name")
               for a in item.get("author") or []]
    date = (item.get("published") or {}).get("date-parts") or [[]]
    url = web_link(item.get("URL"))
    return Paper(title=plain((item.get("title") or [""])[0]),
                 authors=[a for a in authors if a], year=date[0][0] if date[0] else None,
                 venue=plain((item.get("container-title") or [""])[0]),
                 abstract=plain(item.get("abstract")), doi=clean_doi(item.get("DOI")),
                 url=url, id=url, source="Crossref")


def volume_records(text, volume):
    # 只解析 PMLR 官方导出中每行一个字段的格式，遇到不同格式不猜测链接。
    for record in text.split("@InProceedings{")[1:]:
        data = dict(re.findall(r"^\s*(\w+)\s*=\s*[{](.*)[}],?\s*$", record, re.M))
        url = web_link(data.get("url"))
        if not url.startswith(f"https://proceedings.mlr.press/v{volume}/") or not data.get("title"):
            continue
        names = [" ".join(reversed(a.split(", ", 1))) for a in data.get("author", "").split(" and ")]
        year = data.get("year", "")
        yield Paper(title=data["title"].replace("{", "").replace("}", ""),
                    authors=[a for a in names if a], year=int(year) if year.isdigit() else None,
                    venue=f"{data.get('booktitle', '')}, PMLR {volume}",
                    doi=clean_doi(data.get("doi")), id=url, url=url,
                    pdf=web_link(data.get("pdf")), source="PMLR", proceedings=url,
                    abstract=data.get("abstract", ""))


class Catalog:
    def __init__(self, volumes=(), crossref=True, cache=None):
        self.crossref = crossref
        self.catalog = []
        self.sources = []
        self.last = 0.0
        self.errors = []
        if not volumes and not crossref:
            raise ValueError("PMLR 模式需要卷号")
        if cache and volumes:
            Path(cache).mkdir(parents=True, exist_ok=True)
        for volume in dict.fromkeys(volumes):
            if not 1 <= volume <= 9999:
                raise ValueError("无效的 PMLR 卷号")
            url = f"https://proceedings.mlr.press/v{volume}/assets/bib/bibliography.bib"
            path = Path(cache) / f"v{volume}.bib" if cache else None
            cached = bool(path and path.is_file())
            try:
                raw = path.read_bytes().decode() if cached else fetch(url, max_bytes=24_000_000)
                records = list(volume_records(raw, volume))
                if not records:
                    raise SearchError("书目格式异常")
                if path and not cached:
                    with path.open("xb") as out:
                        out.write(raw.encode())
                self.sources.append(dict(url=url, records=len(records), cached=cached,
                                         read_time=datetime.now(timezone.utc).isoformat(),
                                         sha256=sha256(raw.encode()).hexdigest()))
                self.catalog.extend((p, terms(p.title)) for p in records)
            except SearchError as exc:
                self.errors.append(f"PMLR {volume} {exc}")
                if "429" in str(exc):
                    break
        if not self.catalog and not crossref:
            raise SearchError(" / ".join(self.errors))

    def search(self, query, count=20):
        wanted = terms(query)
        # 题名至少命中一半关键词，优先完整覆盖；各来源分别保留前 count 篇。
        scored = [(len(wanted & title), p) for p, title in self.catalog]
        scored.sort(key=lambda pair: -pair[0])
        output = [p for n, p in scored if n and 2*n >= len(wanted)][:count]
        if self.crossref:
            args = urlencode({"query.title": query, "rows": count})
            time.sleep(max(0, self.last + 1 - time.monotonic()))
            self.last = time.monotonic()
            try:
                data = json.loads(fetch("https://api.crossref.org/works?" + args))
                rows = data["message"]["items"]
                for row in rows:
                    if row.get("type") in {"component", "peer-review", "dataset"}:
                        continue
                    p = crossref_record(row)
                    if p.title and p.url and not p.title.lower().endswith(".pdf"):
                        output.append(p)
            except (ValueError, TypeError, KeyError, AttributeError, SearchError) as exc:
                msg = str(exc) if isinstance(exc, SearchError) else "响应结构异常"
                if not self.catalog:
                    raise SearchError("Crossref " + msg) from exc
                self.errors.append("Crossref " + msg + "，后续仅检索已加载的 PMLR 目录")
                self.crossref = False
        return output
