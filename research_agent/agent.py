"""通过观察结果调整检索，最多三轮、每轮最多两个不同的请求。"""

from collections import Counter
from dataclasses import asdict
from datetime import datetime, timezone

from .planner import make_plan, stem, terms, words
from .search import OpenAlex, SearchError, clean_doi, confirm_proceedings, normalize


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Library:
    def __init__(self, target, doi=""):
        self.title = normalize(target)
        self.doi = clean_doi(doi)
        self.papers = []
        self.index = {}

    def add(self, paper, query):
        title = normalize(paper.title)
        doi = clean_doi(paper.doi)
        if not title or title == self.title or (doi and doi == self.doi):
            return "target"
        keys = [("title", title)]
        if doi:
            keys.append(("doi", doi))
        if paper.id:
            keys.append(("id", paper.id))
        existing = next((self.index[k] for k in keys if k in self.index), None)
        if not existing:
            existing = paper
            existing.doi = doi
            self.papers.append(existing)
            status = "new"
        else:
            status = "duplicate"
            # 不把另一个版本的 DOI 或发表年份拼进当前记录。
            if not existing.abstract and existing.id and paper.id == existing.id:
                existing.abstract = paper.abstract
        if query not in existing.queries:
            existing.queries.append(query)
        for k in keys:
            self.index.setdefault(k, existing)
        return status


def rank(papers, facets):
    core, *other = [terms(f) for f in facets]
    key_phrase = " ".join(stem(w) for w in words(facets[0])[-2:])
    ranked = []
    for paper in papers:
        title = terms(paper.title)
        all_terms = title | terms(paper.abstract)
        matched = [f for f in facets if terms(f) <= all_terms]
        # 题名或摘要须给出核心证据。允许研究某一约束的相邻领域论文。
        overlap = core & title
        adjacent = any(f <= title and len(f) >= 2 for f in other)
        if not (len(overlap) >= min(2, len(core)) or
                (overlap and (core <= all_terms or adjacent))):
            continue
        if len(other) == 1 and len(other[0]) >= 3 and len(other[0] & all_terms) < 2:
            continue
        title_sequence = " ".join(stem(w) for w in words(paper.title))
        in_order = f" {key_phrase} " in f" {title_sequence} "
        score = (4 * len(overlap) + len(core & all_terms)
                 + 6 * int(in_order) + min(3, max(0, len(paper.queries) - 1))
                 + sum(3 * len(f & title) + len(f & all_terms) for f in other)
                 + 3 * len(matched) + int(bool(paper.abstract)))
        ranked.append((score, paper, matched))
    return sorted(ranked, key=lambda row: (-row[0], row[1].title))


def next_queries(plan, ranked, gaps, tried):
    """从返回题名挖掘经常修饰核心短语的词，同时对缺失维度扩展或放宽条件。"""
    core = words(plan.facets[0])
    tail = core[-2:]
    suffix = " ".join(tail)
    modifiers = Counter()
    for _, paper, _ in ranked:
        title = words(paper.title)
        for i in range(1, len(title) - len(tail) + 1):
            if title[i:i + len(tail)] == tail and stem(title[i - 1]) not in terms(suffix):
                modifiers[title[i - 1]] += 1
    options = []
    for modifier, freq in modifiers.most_common():
        query = modifier + " " + suffix
        if freq >= 2 and query not in tried:
            options.append((query, f"{freq} 次题名搭配"))
            break
    # 已经扩展过一次题名搭配时，优先把剩余的请求留给不同缺口。
    if len(tried) >= 3 and len(gaps) >= 2:
        options.clear()
    for gap in gaps:
        if gap == plan.facets[0]:
            continue
        candidates = [q for q in plan.queries if terms(gap) <= terms(q)]
        candidates.extend([gap + " " + suffix, gap + " " + tail[-1]])
        query = next((q for q in candidates if q not in tried), None)
        if query:
            options.append((query, f"补查 {gap}"))
    options.extend((q, "尝试计划中的其他检索式") for q in plan.queries)
    options.extend([(suffix, "缩短核心短语"), (core[-1], "放宽检索")])
    chosen = {}
    for q, why in options:
        if q and q not in tried and q not in chosen:
            chosen[q] = why
        if len(chosen) == 2:
            break
    return chosen


def investigate(topic, abstract="", *, target_doi="", model=None, engine=None,
                rounds=3, goal=12, limit=12, per_query=20, volume=None):
    if not (1 <= rounds <= 3 and 1 <= goal <= 100 and 1 <= limit <= 100
            and 1 <= per_query <= 50):
        raise ValueError("轮数须为 1–3，目标数与导出数为 1–100，单次条数为 1–50")
    if target_doi and not clean_doi(target_doi):
        raise ValueError("目标 DOI 格式不正确")
    tool = engine or OpenAlex()
    abstract_source = "user" if abstract else ""
    if not abstract and topic and model:
        lookup = getattr(tool, "catalog", None)
        if isinstance(lookup, list):
            targets = [p for p, _ in lookup if normalize(p.title) == normalize(topic) and p.abstract]
            if len(targets) == 1:
                abstract, abstract_source = targets[0].abstract, targets[0].url
    plan = make_plan(topic, abstract, model)
    library = Library(topic, target_doi)
    tried, trace = set(), []
    pending = {plan.queries[0]: "首轮检索"}
    for turn in range(1, rounds + 1):
        actions = []
        failure = ""
        for query, reason in pending.items():
            tried.add(query)
            action = dict(time=now(), query=query, reason=reason, results=[])
            actions.append(action)
            try:
                for paper in tool.search(query, per_query):
                    state = library.add(paper, query)
                    action["results"].append(dict(title=paper.title, id=paper.id,
                                                  doi=paper.doi, source=paper.source, state=state))
            except SearchError as exc:
                failure = action["error"] = str(exc)
                break
        ranked = rank(library.papers, plan.facets)
        counts = {f: sum(f in hits for _, _, hits in ranked) for f in plan.facets}
        gaps = [f for f, count in counts.items() if count == 0]
        if failure:
            stop = "检索服务错误，保留已获取的结果"
        elif len(ranked) >= goal and not gaps:
            stop = "数量与关键词覆盖达标"
        elif turn == rounds:
            stop = "达到轮次上限"
        else:
            stop = ""
        pending = {} if stop else next_queries(plan, ranked, gaps, tried)
        if not stop and not pending:
            stop = "没有未尝试的检索式"
        trace.append(dict(round=turn, actions=actions, unique=len(library.papers),
                          relevant=len(ranked), coverage=counts, gaps=gaps,
                          next=pending, decision=stop or "继续检索"))
        if stop:
            break
    # 导出时先保留每个命中方向的最高分论文，再按分数补齐。
    keep = set()
    for facet in plan.facets:
        i = next((i for i, (_, _, tags) in enumerate(ranked) if facet in tags), None)
        if i is not None and len(keep) < limit:
            keep.add(i)
    for i in range(len(ranked)):
        if len(keep) >= limit:
            break
        keep.add(i)
    selected = [ranked[i] for i in sorted(keep)]
    check = {}
    if volume and selected:
        check = dict(volume=volume, time=now())
        try:
            check["matched"] = confirm_proceedings([p for _, p, _ in selected], volume)
        except SearchError as exc:
            check["error"] = str(exc)
    return dict(topic=topic, abstract=abstract, abstract_source=abstract_source,
                target_doi=target_doi, plan=asdict(plan),
                settings=dict(rounds=rounds, goal=goal, limit=limit, per_query=per_query),
                rounds=trace, pmlr=check, finished=now(), catalogs=getattr(tool, "sources", []),
                errors=getattr(tool, "errors", []),
                results=[dict(**asdict(p), score=s, matches=h) for s, p, h in selected])
