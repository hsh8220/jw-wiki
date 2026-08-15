#!/usr/bin/env python3
"""source를 주제별로 분류하고 source↔concept 링크를 동기화한다.

분류는 제목/한 줄 요약/핵심 내용에 실제로 등장하는 명시적 주제어만 사용한다.
기존 수동 분류를 우선 보존하며, 자동 분류 결과가 없는 소스는 억지로 분류하지 않고
검토 대상으로 보고한다.

사용법:
    .venv/bin/python tools/wiki_organize.py          # 변경 없이 보고
    .venv/bin/python tools/wiki_organize.py --apply  # frontmatter·양방향 링크 갱신
"""
from __future__ import annotations

import argparse
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT / "wiki" / "sources"
CONCEPT_DIR = ROOT / "wiki" / "concepts"

# 실행 시점의 날짜. 이미 기록된 summary_updated는 덮어쓰지 않는다.
TODAY = __import__("datetime").date.today().isoformat()

# 짧고 일반적인 단어("말", "영", "도움" 등)는 의도적으로 제외한다.
TOPIC_RULES = {
    "가정과 결혼": ("가정", "결혼", "가족", "부부", "부모", "배우자", "남편", "아내"),
    "격려와 세워 주는 말": ("격려", "칭찬", "세워 주는 말", "혀를", "잘 들", "의사소통"),
    "겸손과 교만": ("겸손", "겸허", "온유", "교만", "자만", "자랑"),
    "경건한 두려움과 숭배": ("경건", "숭배", "외경", "거룩", "신성한 봉사", "찬양"),
    "공정성과 편파 없음": ("공정", "편파", "차별", "판단하지", "존중"),
    "관대함과 감사": ("관대", "감사", "후대", "나누어", "베풀", "주는 일"),
    "기도": ("기도", "간청", "청원"),
    "기쁨과 행복": ("기쁨", "기뻐", "행복", "즐거", "긍정적인 견해"),
    "대속과 용서": ("대속", "용서", "죄를 용서", "희생", "영원한 생명"),
    "물질주의": ("물질", "탐욕", "재물", "돈을 사랑", "부유", "소유물"),
    "미움과 박해 속의 행복": ("박해", "미움", "핍박", "박해받", "반대를 받"),
    "믿음과 희망": ("믿음", "희망", "부활", "약속", "보증된 기대", "확신", "미래의 축복", "끝이 가까"),
    "사랑": ("사랑", "동정심", "자비", "애정", "양을 소중히"),
    "사탄과 영적 전쟁": ("사탄", "마귀", "악귀", "유혹", "영적 전쟁", "올무"),
    "성경과 영적 양식": ("성경", "하느님의 말씀", "영적 양식", "성경 읽", "성경 연구", "출판물", "성경 원칙"),
    "성령과 하느님의 인도": ("성령", "영의 열매", "하느님의 인도", "성령의 인도"),
    "여호와에 대한 신뢰와 가까움": ("여호와를 신뢰", "여호와께 가까", "피난처", "보호자", "목자", "여호와의 돌봄", "여호와의 손", "안전하게 감싸", "생명 보자기"),
    "여호와의 이름과 목적": ("여호와의 이름", "하느님의 목적", "왕국", "주권", "이름을 거룩", "아버지의 이름"),
    "영적 장성과 훈련": ("장성", "훈련", "배우려는", "발전", "목표", "계획", "능력을", "시간을 지혜롭게", "준비하십시오"),
    "예수의 본과 제자도": ("예수", "그리스도", "제자", "예수를 본받", "예수의 본"),
    "인내와 위로": ("인내", "위로", "낙담", "시련", "어려움", "견디", "역경", "염려", "걱정"),
    "자녀와 청소년 교육": ("자녀", "청소년", "어린이", "양육", "젊은이", "젊은 형제", "소년", "소녀"),
    "전파와 봉사": ("전파", "야외 봉사", "증거", "좋은 소식", "제자로 삼", "전도", "봉사자", "빛을 비추"),
    "중립과 세상과 구별됨": ("중립", "세상에 속", "전쟁", "정치", "정부", "국가주의"),
    "조직의 발전과 역사": ("연례 총회", "길르앗", "졸업식", "최신 보고", "건축", "워릭", "라마포", "새 발표물", "조직의 발전", "신권 역사"),
    "지혜와 분별력": ("지혜", "분별", "사고력", "판단력", "지각력", "결정", "조언", "과거를 돌아보", "미래를 바라보", "넓은 관점"),
    "진리와 거짓": ("진리", "거짓", "정확성", "속임수", "거짓 정보"),
    "충성·순종·충절": ("충성", "순종", "충절", "충실", "약속을 지키", "지시를 따"),
    "평화": ("평화", "평안", "화평", "불화", "갈등"),
    "회개와 양심과 변화": ("회개", "양심", "변화되", "죄와 싸", "동기", "잘못을 바로잡", "나쁜 습관"),
    "회중 연합과 형제 관계": ("연합", "형제 관계", "회중", "서로", "친구", "오해", "협력"),
}


def parse_frontmatter(text: str):
    match = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
    if not match:
        return "", {}, text
    block = match.group(1)
    values = {}
    for line in block.splitlines():
        item = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if item:
            values[item.group(1)] = item.group(2).strip().strip('"')
    return block, values, text[match.end():]


def section(body: str, heading: str) -> str:
    match = re.search(rf"^## {re.escape(heading)}\s*$\n+(.*?)(?=^##\s|\Z)", body, re.M | re.S)
    return match.group(1).strip() if match else ""


def classify_topics(title: str, summary: str, core: str = "", limit: int = 4):
    title_low = title.casefold()
    summary_low = summary.casefold()
    core_low = core.casefold()
    scores = {}
    for topic, keywords in TOPIC_RULES.items():
        score = 0
        for keyword in keywords:
            key = keyword.casefold()
            if key in title_low:
                score += 5
            elif key in summary_low:
                score += 3
            elif key in core_low:
                score += 1
        if score:
            scores[topic] = score
    if not scores:
        return []
    ranked = sorted(scores, key=lambda topic: (-scores[topic], topic))
    return [topic for topic in ranked if scores[topic] >= 3][:limit]


def upsert_frontmatter(text: str, updates: dict) -> str:
    block, _, body = parse_frontmatter(text)
    if not block:
        return text
    lines = block.splitlines()
    for key, value in updates.items():
        replacement = f"{key}: {value}"
        for index, line in enumerate(lines):
            if re.match(rf"^{re.escape(key)}:", line):
                lines[index] = replacement
                break
        else:
            lines.append(replacement)
    return "---\n" + "\n".join(lines) + "\n---\n\n" + body.lstrip("\n")


def sync_related_pages(text: str, topics, replace_topics: bool = False) -> str:
    match = re.search(r"^## 관련 페이지\s*$\n+(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    if not match:
        return text
    current = match.group(1).rstrip()
    if replace_topics:
        kept_lines = []
        for line in current.splitlines():
            if re.match(r"^\s*-?\s*(?:\*\*)?\[\[concepts/", line):
                continue
            line = re.sub(r"\s*·\s*\[\[concepts/[^\]]+\]\]", "", line)
            line = re.sub(r"\[\[concepts/[^\]]+\]\]\s*·\s*", "", line)
            line = re.sub(r"\[\[concepts/[^\]]+\]\]", "", line).strip()
            if line and line != "-":
                kept_lines.append(line)
        current = "\n".join(kept_lines)
    existing_topics = re.findall(r"\[\[concepts/([^\]|]+)", current)
    missing = [topic for topic in topics if topic not in existing_topics]
    if not missing and current == match.group(1).rstrip():
        return text
    separator = "\n- " if current.lstrip().startswith("-") else " · "
    added = " · ".join(f"[[concepts/{topic}]]" for topic in missing)
    replacement = current + (separator + added if added else "") + "\n\n"
    return text[: match.start(1)] + replacement + text[match.end(1):].lstrip("\n")


def replace_source_list(text: str, links, updated: str) -> str:
    heading = f"## 전체 연결 소스 ({len(links)}편)"
    block = heading + "\n\n" + ("\n".join(links) if links else "_연결된 소스 없음._") + "\n\n"
    pattern = re.compile(
        r"^## (?:전체 연결 소스|등장 소스)(?: \(\d+편\))?\s*$\n+.*?(?=^##\s|\Z)",
        re.M | re.S,
    )
    if pattern.search(text):
        text = pattern.sub(block, text, count=1)
    else:
        marker = re.search(r"^## 관련 페이지\s*$", text, re.M)
        text = text[: marker.start()] + block + text[marker.start():] if marker else text.rstrip() + "\n\n" + block
    return upsert_frontmatter(text, {"source_count": str(len(links)), "updated": updated})


def organize(apply: bool = False):
    concept_sources = defaultdict(list)
    unclassified = []
    statuses = defaultdict(int)
    changed = 0

    for path in sorted(SOURCE_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        _, fm, body = parse_frontmatter(text)
        existing = re.findall(r"\[\[concepts/([^\]|]+)", text)
        existing = [topic for topic in dict.fromkeys(existing) if topic in TOPIC_RULES]
        summary = section(body, "한 줄 요약")
        core = section(body, "핵심 내용")
        title = " ".join(filter(None, (fm.get("title"), fm.get("theme"))))
        topic_status = fm.get("topic_status")
        if topic_status == "auto":
            topics = classify_topics(title, summary, core)
        else:
            topics = existing or classify_topics(title, summary, core)
            topic_status = "curated" if existing else "auto"
        if not topics:
            unclassified.append(path.name)

        if summary and core:
            status = "complete"
        elif "전사본이 없습니다" in body or "자막을 찾지 못했습니다" in body:
            status = "unavailable"
        else:
            status = "draft"
        statuses[status] += 1

        for topic in topics:
            concept_sources[topic].append((path, fm))

        topic_value = "[" + ", ".join(f'"{topic}"' for topic in topics) + "]"
        if status == "complete":
            updated = fm.get("summary_updated") or TODAY
        else:
            updated = '""'
        new_text = upsert_frontmatter(text, {
            "summary_status": status,
            "summary_updated": updated,
            "topics": topic_value,
            "topic_status": topic_status,
        })
        new_text = sync_related_pages(new_text, topics, replace_topics=topic_status == "auto")
        if apply and new_text != text:
            path.write_text(new_text, encoding="utf-8")
            changed += 1

    if apply:
        for topic in TOPIC_RULES:
            path = CONCEPT_DIR / f"{topic}.md"
            if not path.exists():
                continue
            links = []
            for source, fm in sorted(concept_sources[topic], key=lambda item: item[1].get("title", item[0].stem)):
                title = fm.get("title", source.stem)
                line = f"- [[sources/{source.stem}|{title}]]"
                key = fm.get("key_scripture")
                if key:
                    line += f" — **{key}**"
                links.append(line)
            text = path.read_text(encoding="utf-8")
            path.write_text(replace_source_list(text, links, TODAY), encoding="utf-8")

    return {
        "sources": sum(statuses.values()),
        "statuses": dict(statuses),
        "classified": sum(statuses.values()) - len(unclassified),
        "unclassified": unclassified,
        "changed": changed,
    }


def main():
    parser = argparse.ArgumentParser(description="JW Wiki source 주제 분류·양방향 링크 동기화")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    result = organize(args.apply)
    print(f"source {result['sources']} · 분류 {result['classified']} · 미분류 {len(result['unclassified'])}")
    print("요약 상태: " + ", ".join(f"{key}={value}" for key, value in sorted(result["statuses"].items())))
    if args.apply:
        print(f"source 갱신 {result['changed']}건 · concept 역링크 동기화 완료")
    if result["unclassified"]:
        print("미분류 검토 대상:")
        for name in result["unclassified"]:
            print(f"- {name}")


if __name__ == "__main__":
    main()
