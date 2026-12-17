"""python -m research_agent --help"""

import argparse
import os
from pathlib import Path
import subprocess
import sys

from .agent import investigate
from .catalog import Catalog
from .planner import local_model
from .report import export, new_run
from .search import OpenAlex, SearchError

TARGET = ("Robust Linear Dueling Bandits with Post-serving Context "
          "under Unknown Delays and Adversarial Corruptions")


def main():
    parser = argparse.ArgumentParser(description="研究主题 → 检索 → 反馈 → 相关工作证据")
    inputs = parser.add_mutually_exclusive_group()
    inputs.add_argument("--topic", "--title", help="题名、方向或问题")
    inputs.add_argument("--demo", action="store_true", help="RCDP-UCB 完整题名及四卷 PMLR 书目")
    parser.add_argument("--abstract", default="", help="可单独提供或补充题名")
    parser.add_argument("--doi", default="", help="额外排除的目标 DOI")
    parser.add_argument("--local", action="store_true", help="用本机 Qwen GGUF 规划")
    parser.add_argument("--source", choices=["crossref", "pmlr", "openalex", "mixed"])
    parser.add_argument("--volumes", type=int, nargs="+", help="PMLR 卷号，空格分隔")
    parser.add_argument("--verify-volume", type=int, help="用指定 PMLR 卷交叉核对最终结果")
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--goal", type=int, default=12)
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--per-query", type=int, default=20)
    parser.add_argument("--out", type=Path, help="全新输出目录，默认以 UTC 时间命名")
    args = parser.parse_args()
    topic = TARGET if args.demo else (args.topic or "").strip()
    if not topic and not args.abstract.strip():
        parser.error("请使用 --topic、--abstract 或 --demo")
    source = args.source or ("mixed" if args.demo or args.volumes else "crossref")
    volumes = args.volumes or ([132, 235, 267, 306] if args.demo else [])
    if args.volumes and source not in ("pmlr", "mixed"):
        parser.error("--volumes 仅用于 pmlr 或 mixed")
    if source == "mixed" and not volumes:
        parser.error("mixed 模式请指定 --volumes")
    location = args.out or new_run()
    if location.exists():
        parser.error("输出目录已存在，拒绝覆盖")
    here = Path(__file__).resolve().parent
    if args.local:
        folder = here.parent.parent / "local_models"
        os.environ.setdefault("RESEARCH_LLAMA_BIN", str(folder / "llama-b13413/llama-completion.exe"))
        os.environ.setdefault("RESEARCH_GGUF", str(folder / "qwen2.5-1.5b-instruct-q4_k_m.gguf"))
        os.environ.setdefault("LLAMA_CACHE", str(folder))
    try:
        engine = OpenAlex() if source == "openalex" else Catalog(
            volumes if source in ("mixed", "pmlr") else (), source != "pmlr", here / "runs/cache")
        data = investigate(topic, args.abstract, target_doi=args.doi, engine=engine,
                           model=local_model if args.local else None, rounds=args.rounds,
                           goal=args.goal, limit=args.limit, per_query=args.per_query,
                           volume=args.verify_volume)
        data["engine"] = source
        if args.local:
            data["model_file"] = Path(os.environ["RESEARCH_GGUF"]).name
        if data["pmlr"].get("error"):
            data["errors"].append(data["pmlr"]["error"])
        export(data, location)
    except (subprocess.SubprocessError, OSError) as exc:
        print(f"运行失败，检查模型文件或目录权限 ({type(exc).__name__})", file=sys.stderr)
        return 2
    except (SearchError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    for r in data["rounds"]:
        print(f"第 {r['round']} 轮", [a["query"] for a in r["actions"]],
              f"累计相关 {r['relevant']} 篇", r["decision"])
        for a in r["actions"]:
            if a.get("error"):
                print(a["error"])
    for warning in data["errors"]:
        print(warning)
    print(f"导出 {len(data['results'])} 篇", location.resolve())
    if any(a.get("error") for r in data["rounds"] for a in r["actions"]):
        return 2
    return 0 if data["results"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
