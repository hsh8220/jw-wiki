#!/usr/bin/env python3
"""JW Wiki 구조 인식 전문 검색(의존성 없음).

기본 검색은 모든 검색어가 있는 문서만 반환한다. 제목·한 줄 요약·topics·aliases에
가중치를 주며 source 유형/주제/연사/성구/요약 상태로 좁힐 수 있다.

예:
    .venv/bin/python tools/wikisearch.py "평화 갈등"
    .venv/bin/python tools/wikisearch.py --topic "평화" --type source
    .venv/bin/python tools/wikisearch.py --speaker "제프리 W. 잭슨"
    .venv/bin/python tools/wikisearch.py "용서" --scripture "골로새서 3:13"
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent


def parse_frontmatter(text: str):
    match = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
    if not match:
        return {}, text
    fm = {}
    for line in match.group(1).splitlines():
        item = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if item:
            fm[item.group(1)] = item.group(2).strip().strip('"')
    return fm, text[match.end():]


def section(body: str, heading: str) -> str:
    match = re.search(rf"^## {re.escape(heading)}\s*$\n+(.*?)(?=^##\s|\Z)", body, re.M | re.S)
    if not match:
        return ""
    return " ".join(line.strip() for line in match.group(1).splitlines() if line.strip())


def matches_filter(value: str, expected: Optional[str]) -> bool:
    return not expected or expected.casefold() in value.casefold()


def search(
    query: str,
    include_raw: bool = False,
    *,
    page_type: Optional[str] = None,
    topic: Optional[str] = None,
    speaker: Optional[str] = None,
    scripture: Optional[str] = None,
    status: Optional[str] = None,
    match_any: bool = False,
):
    terms = [term.casefold() for term in re.split(r"\s+", query.strip()) if term]
    roots = [ROOT / "wiki"] + ([ROOT / "raw"] if include_raw else [])
    results = []
    for base in roots:
        for path in base.rglob("*.md"):
            text = path.read_text(encoding="utf-8", errors="replace")
            fm, body = parse_frontmatter(text)
            if page_type and fm.get("type") != page_type:
                continue
            if not matches_filter(fm.get("topics", "") + text, topic):
                continue
            if not matches_filter(fm.get("speaker", ""), speaker):
                continue
            if not matches_filter(fm.get("scriptures", "") + fm.get("key_scripture", ""), scripture):
                continue
            if status and fm.get("summary_status") != status:
                continue

            title = fm.get("title") or next(
                (line[2:].strip() for line in body.splitlines() if line.startswith("# ")),
                path.stem,
            )
            summary = section(body, "한 줄 요약")
            haystack = text.casefold()
            present = [term in haystack for term in terms]
            if terms and not (any(present) if match_any else all(present)):
                continue

            score = 1 if not terms else 0
            metadata = " ".join(fm.get(key, "") for key in ("aliases", "tags", "topics"))
            headings = " ".join(re.findall(r"^#{1,3}\s+(.+)$", body, re.M))
            for term in terms:
                if term in title.casefold():
                    score += 40
                if term in metadata.casefold():
                    score += 20
                if term in summary.casefold():
                    score += 12
                if term in headings.casefold():
                    score += 6
                score += min(haystack.count(term), 8)

            hits = []
            for index, line in enumerate(body.splitlines(), start=1):
                if terms and any(term in line.casefold() for term in terms):
                    stripped = line.strip()
                    if stripped and not stripped.startswith("#"):
                        hits.append(f"    {index}: {stripped[:140]}")
                if len(hits) == 3:
                    break
            results.append((score, path.relative_to(ROOT), title, summary, hits, fm))
    results.sort(key=lambda result: (-result[0], str(result[1])))
    return results


def main():
    parser = argparse.ArgumentParser(description="JW Wiki 구조 인식 전문 검색")
    parser.add_argument("query", nargs="?", default="", help="공백 구분 검색어(기본 AND)")
    parser.add_argument("--raw", action="store_true", help="raw/ 원본도 검색")
    parser.add_argument("--any", action="store_true", help="검색어 중 하나만 있어도 반환(OR)")
    parser.add_argument("--type", choices=("source", "concept", "entity", "scripture", "overview"))
    parser.add_argument("--topic", help="source topics 또는 concept 링크로 제한")
    parser.add_argument("--speaker", help="연사명으로 제한")
    parser.add_argument("--scripture", help="frontmatter 성구로 제한")
    parser.add_argument("--status", choices=("draft", "complete", "unavailable"))
    parser.add_argument("-n", type=int, default=15, help="표시 개수")
    args = parser.parse_args()

    results = search(
        args.query,
        args.raw,
        page_type=args.type,
        topic=args.topic,
        speaker=args.speaker,
        scripture=args.scripture,
        status=args.status,
        match_any=args.any,
    )
    if not results:
        print("결과 없음")
        return
    for score, path, title, summary, hits, fm in results[: args.n]:
        topics_label = fm.get("topics", "").strip("[]").replace('"', "")
        facets = [value for value in (fm.get("speaker"), topics_label) if value]
        print(f"[{score:3d}] {title}  —  {path}" + (f"  ({' · '.join(facets)})" if facets else ""))
        if summary:
            print(f"    요약: {summary[:220]}")
        for hit in hits:
            print(hit)


if __name__ == "__main__":
    main()
