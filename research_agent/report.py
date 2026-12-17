"""可追溯的抽取式分析，原始元数据与自动推断分开保存。"""

import csv
from datetime import datetime, timezone
import html
import json
from pathlib import Path
import re

from .planner import terms


def md(text):
    escaped = html.escape(" ".join(str(text or "待核实").split()), quote=False)
    return re.sub(r"([\\|*_\[\]" + chr(96) + r"])", r"\\\1", escaped)


def cell(value):
    # CSV 在电子表格软件中打开时避免把外部题名等解析成公式。
    if isinstance(value, str) and value.lstrip().startswith(("=", "@", "-", "+")):
        return "'" + value
    return value


def analyze(paper, facets):
    sentences = re.split(r"(?<=[.?!])\s+(?=[A-Z])", paper["abstract"].strip())
    used = set()

    def excerpt(cue):
        for i, sentence in enumerate(sentences):
            if i not in used and re.search(cue, sentence, re.I):
                used.add(i)
                return sentence[:380] + ("…" if len(sentence) > 380 else "")
        return ""

    # 优先作者自己陈述的技术动作，避免把泛指前文的 approach/results 当作本文方法或贡献。
    limitation = excerpt(r"\b(future work|remains? open|open question|unresolved)\b")
    problem = excerpt(r"\bwe (?:study|consider|investigate|address|focus on)\b")
    method = excerpt(r"\b(?:we|this paper) (?:\w+ )?(?:propose|introduce|develop|present|design|use|apply)\w*\b")
    result = excerpt(r"\b(show|achieve\w*|prove|demonstrate|outperform\w*|establish|guarantee\w*|obtain|attain)\b")
    problem = problem or excerpt(r"\b(problem|challenge|consider|investigate|address|focus on)\b")
    method = method or excerpt(r"\b(propose|introduce|develop|based on|our algorithm|our method)\b")
    result = result or excerpt(r"\b(regret bound\w*|results (show|indicate)|experiments show)\b")
    topic_terms = terms(" ".join(facets))
    shared = sorted(topic_terms & terms(paper["title"]))
    distinct = sorted(terms(paper["title"]) - topic_terms)
    return dict(problem=problem, method=method, contribution=result, limitation=limitation,
                shared_title_terms=shared, other_title_terms=distinct,
                unconfirmed=[f for f in facets if f not in paper["matches"]])


def markdown(data):
    last, plan = data["rounds"][-1], data["plan"]
    papers = data["results"]
    summary = "、".join(last["gaps"]) or "无"
    lines = ["# 相关工作检索记录", "", f"## {md(data['topic'] or '按摘要检索')}", "",
             f"完成时间 {data['finished']} · {plan['mode']} · {data['engine']}",
             "", f"共 {len(data['rounds'])} 轮，去重并排除目标后有 {last['unique']} 篇候选，"
             f"其中 {last['relevant']} 篇通过筛选，导出 {len(papers)} 篇。{last['decision']}。",
             "", f"关键词仍未覆盖的方向为 {summary}。覆盖仅表示题名与摘要合计出现该组词，"
             "不代表单篇论文处理了全部问题，也不能用于证明创新性。", "",
             "## 检索计划与反馈", "",
             f"- 领域候选为 {md(plan['field'])}",
             f"- 问题候选为 {md(plan['problem'])}",
             f"- 方法候选为 {md(plan['method'])}（模型推断或待核实）",
             f"- 主题分解为 {md(' / '.join(plan['facets']))}", ""]
    if data.get("abstract_source", "").startswith("https://"):
        lines += [f"规划时使用[题名唯一匹配的目标摘要]({data['abstract_source']})。", ""]
    for row in data["rounds"]:
        lines += [f"### 第 {row['round']} 轮", ""]
        for action in row["actions"]:
            error = " · " + md(action["error"]) if action.get("error") else ""
            lines.append(f"- {action['time']} · **{md(action['query'])}** · {md(action['reason'])}"
                         f" · 返回 {len(action['results'])} 条{error}")
        lines += ["", "累计命中 " + "，".join(f"{md(k)} × {v}" for k, v in row["coverage"].items()),
                  "", row["decision"] + ("，下一轮检索 " + " / ".join(map(md, row["next"]))
                                        if row["next"] else ""), ""]
    for warning in data["errors"]:
        lines += [f"> 数据源提示　{md(warning)}", ""]
    if not papers:
        return "\n".join(lines + ["未得到可核实的匹配文献。请检查服务状态或放宽问题描述。", ""])
    lines += ["## 相关工作速览", "", "|序号|题名及来源|年|匹配分|摘要|",
              "|---:|---|---:|---:|---|"]
    for i, p in enumerate(papers, 1):
        url = p["proceedings"] or p["url"] or p["id"]
        lines.append(f"|{i}|[{md(p['title'])}](<{url}>) · {p['source']}|{p['year'] or '—'}|"
                     f"{p['score']}|{'有' if p['abstract'] else '无'}|")
    lines += ["", "## 逐篇对照", "",
              "问题、方法和贡献均为摘要中按线索词抽取的候选原句，可能分类不准。"
              "题名差异只作阅读线索。缺失字段、全文结论及未提及的问题均需回原文确认。", ""]
    for i, p in enumerate(papers, 1):
        a = p["analysis"]
        lines += [f"### {i}. {md(p['title'])}", "",
                  md(", ".join(p["authors"])) + " · " + md(p["conference"] or p["venue"]), "",
                  f"- 索引 DOI　{md(p['doi'])}"]
        if not p["abstract"]:
            lines.append("- 仅有题录，问题、方法、贡献和局限待核实。")
        else:
            for key, label in (("problem", "研究问题"), ("method", "方法"),
                               ("contribution", "贡献"), ("limitation", "作者明示的开放问题")):
                lines.append(f"- {label}　{md(a[key])}")
        for key, label in (("shared_title_terms", "与主题重合的题名词"),
                           ("other_title_terms", "题名中的其他侧重点"),
                           ("unconfirmed", "仍需核对是否涉及")):
            lines.append(f"- {label}　{md(' / '.join(a[key]) or '无')}")
        lines.append("")
    return "\n".join(lines)


def export(data, folder):
    root = Path(folder)
    root.mkdir(parents=True, exist_ok=False)
    for p in data["results"]:
        p["analysis"] = analyze(p, data["plan"]["facets"])
    (root / "trace.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")
    fields = ["title", "authors", "year", "venue", "doi", "url", "pdf", "source", "id",
              "conference", "proceedings", "score", "matches", "queries", "abstract"]
    with (root / "papers.csv").open("x", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(fields)
        for p in data["results"]:
            writer.writerow([cell(" / ".join(p[k]) if isinstance(p[k], list) else p[k])
                             for k in fields])
    (root / "survey.md").write_text(markdown(data), encoding="utf-8")
    return root


def new_run():
    return Path(__file__).parent / "runs" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
