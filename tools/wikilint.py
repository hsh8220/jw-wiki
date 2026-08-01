#!/usr/bin/env python3
"""JW Wiki 구조·요약·분류·링크 무결성 검사."""
from __future__ import annotations

import argparse
import ast
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WIKI = ROOT / "wiki"


def parse_frontmatter(text: str):
    match = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
    if not match:
        return {}, text
    values = {}
    for line in match.group(1).splitlines():
        item = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if item:
            values[item.group(1)] = item.group(2).strip().strip('"')
    return values, text[match.end():]


def list_value(value: str):
    if not value:
        return []
    try:
        parsed = ast.literal_eval(value)
        return [str(item) for item in parsed] if isinstance(parsed, list) else []
    except (SyntaxError, ValueError):
        return [part.strip().strip('"\'') for part in value.strip("[]").split(",") if part.strip()]


def link_exists(source: Path, target: str, known: set) -> bool:
    target = target.split("#", 1)[0].strip()
    if not target:
        return True
    candidates = [target]
    if target.startswith(("sources/", "concepts/", "entities/", "scriptures/")):
        candidates.append("wiki/" + target)
    elif target == "overview":
        candidates.append("wiki/overview")
    else:
        try:
            candidates.append(str((source.parent / target).resolve().relative_to(ROOT.resolve())))
        except ValueError:
            pass
        candidates.append("wiki/" + target)
    return any(candidate.removesuffix(".md") in known for candidate in candidates)


def lint(strict: bool = False):
    errors = []
    warnings = []
    stats = Counter()
    files = list(WIKI.rglob("*.md"))
    known = {str(path.relative_to(ROOT)).removesuffix(".md") for path in ROOT.rglob("*.md")}
    concept_text = {
        path.stem: path.read_text(encoding="utf-8") for path in (WIKI / "concepts").glob("*.md")
    }

    for path in files:
        rel = path.relative_to(ROOT)
        text = path.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
        if not fm:
            errors.append(f"{rel}: YAML frontmatter 없음")
        for target in re.findall(r"\[\[([^\]|]+)", text):
            if not link_exists(path, target, known):
                errors.append(f"{rel}: 깨진 링크 [[{target}]]")

        if fm.get("type") != "source":
            continue
        stats["sources"] += 1
        status = fm.get("summary_status", "")
        stats[f"status:{status or 'missing'}"] += 1
        raw_value = fm.get("raw", "")
        if not raw_value:
            errors.append(f"{rel}: raw 경로 없음")
        elif not (path.parent / raw_value).resolve().exists():
            errors.append(f"{rel}: raw 대상 없음 ({raw_value})")

        topics = list_value(fm.get("topics", ""))
        if fm.get("topic_status") not in ("curated", "auto"):
            errors.append(f"{rel}: topic_status 누락/오류")
        concept_links = list(dict.fromkeys(re.findall(r"\[\[concepts/([^\]|]+)", text)))
        if not topics:
            (errors if strict else warnings).append(f"{rel}: topics 미분류")
        missing_topic_links = sorted(set(topics) - set(concept_links))
        if missing_topic_links:
            errors.append(f"{rel}: topics의 관련 concept 링크 누락 ({', '.join(missing_topic_links)})")
        for topic in topics:
            page = concept_text.get(topic)
            if page is None:
                errors.append(f"{rel}: concept 페이지 없음 ({topic})")
            elif f"[[sources/{path.stem}" not in page:
                errors.append(f"{rel}: concept 역링크 없음 ({topic})")

        has_summary = bool(re.search(r"^## 한 줄 요약\s*$", body, re.M))
        one_line = re.search(r"^## 한 줄 요약\s*$\n+(.*?)(?=^##\s|\Z)", body, re.M | re.S)
        core = re.search(r"^## 핵심 내용\s*$\n+(.*?)(?=^##\s|\Z)", body, re.M | re.S)
        bullets = len(re.findall(r"^\s*- ", core.group(1), re.M)) if core else 0
        if status == "complete":
            if not has_summary or not core:
                errors.append(f"{rel}: complete인데 필수 요약 섹션 없음")
            elif bullets < 4:
                errors.append(f"{rel}: 핵심 내용 불릿 부족 ({bullets})")
            if one_line and re.search(
                r"전사본은 .*라는 주제를 성경 근거, 사례, 적용점으로 설명한다",
                one_line.group(1),
            ):
                errors.append(f"{rel}: 상투적 한 줄 요약(전사본 전체 요약 필요)")
            if fm.get("transcript_lang") == "E" and one_line and "영어 자막 기반" not in one_line.group(1):
                errors.append(f"{rel}: 영어 자막 기반 표시 누락")
        elif status == "unavailable":
            if "전사본" not in body:
                errors.append(f"{rel}: unavailable인데 전사본 한계 설명 없음")
        else:
            (errors if strict else warnings).append(f"{rel}: summary_status={status or 'missing'}")

    index = (ROOT / "index.md").read_text(encoding="utf-8")
    source_count = len(list((WIKI / "sources").glob("*.md")))
    if f"## 소스 (sources)  ({source_count})" not in index:
        errors.append("index.md: source 개수가 실제 파일 수와 다름")
    return errors, warnings, stats


def main():
    parser = argparse.ArgumentParser(description="JW Wiki 구조·요약·링크 검사")
    parser.add_argument("--strict", action="store_true", help="미분류·draft도 오류 처리")
    args = parser.parse_args()
    errors, warnings, stats = lint(args.strict)
    print(
        f"source {stats['sources']} · complete {stats['status:complete']} · "
        f"unavailable {stats['status:unavailable']} · draft/missing "
        f"{stats['sources'] - stats['status:complete'] - stats['status:unavailable']}"
    )
    print(f"오류 {len(errors)} · 경고 {len(warnings)}")
    for message in errors:
        print(f"ERROR {message}")
    for message in warnings:
        print(f"WARN  {message}")
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
