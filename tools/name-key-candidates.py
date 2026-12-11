#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 우리말 이름: 이름 열쇠 후보 — 룰 글 속 세션 이름 줄을 「지금 줄 · 그날 줄」 후보로 가름
"""룰 문서 글 속 세션 이름이 든 줄을 셈 — 이름 열쇠 계획 차례 3(지금 줄은 「{세션:<열쇠>}」 로 · 그날 줄은 그대로)의 후보.

    python3 tools/name-key-candidates.py              파일마다 지금 줄 후보 · 그날 줄 후보 수
    python3 tools/name-key-candidates.py <파일>        그 파일 줄마다 가름(지금 / 그날)

가름은 후보일 뿐 — 사람이 본다(계획 약점 표 「지금 줄 · 그날 줄 가름이 손일」).
  그날 줄 후보 — 날짜(MM-DD) · 시각(HH:MM · HH:Mx) · 「창」 · 「검토」 · 「경위」 · 「봤다」 · 말씀 인용(재권님 「…」) 이 든 줄
  세션 이름은 담당 파일의 세션 열쇠에서 읽는다(박지 않음) · 백틱으로 감싼 이름도 센다 · 이미 열쇠 꼴인 것은 뺀다
범위는 룰 문서(이름이 CLAUDE.md · SKILL.md · .claude/rules · .claude/work · .claude/playbook) · 기록 파일은 뺀다(다 그날 줄).
"""
import glob
import json
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DAY = re.compile(r"\d{1,2}-\d{2}\b|\d{1,2}:\d[\dx]|창\b|창 |검토|경위|봤다|재권님 「")


def names():
    """세션 열쇠의 지금 이름 — 긴 이름부터(「시황분석1」 이 「시황분석」 보다 먼저) · 못 읽으면 빈 목록."""
    try:
        d = json.load(open(os.path.join(ROOT, "docs", "자리.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return sorted(set((d.get("세션 열쇠") or {}).values()), key=len, reverse=True)


def files():
    out = []
    for pat in ("CLAUDE.md", "**/CLAUDE.md", "**/SKILL.md", ".claude/rules/*.md", ".claude/work/*.md", ".claude/playbook/*.md"):
        out += glob.glob(os.path.join(ROOT, pat), recursive=True)
    skip = ("worktrees", "node_modules", "rule-history")
    return sorted({p for p in out if not any(s in p for s in skip)})


def scan(path, ns):
    pat = re.compile(r"(?<![0-9A-Za-z_가-힣{:/.\-])(" + "|".join(re.escape(n) for n in ns) + r")(?![0-9A-Za-z_])")   # 뒤는 영문 · 숫자만 — 한글 조사가 바로 붙어도(「작업우선순위가」) 센다
    now, day = [], []
    for i, l in enumerate(open(path, encoding="utf-8"), 1):
        if not pat.search(re.sub(r"\{세션:[^{}]+\}", "", l)):
            continue
        (day if DAY.search(l) else now).append((i, l.rstrip()))
    return now, day


def main(argv):
    ns = names()
    if not ns:
        print("못 잼 — 담당 파일의 세션 열쇠를 못 읽음")
        return 2
    if argv:
        now, day = scan(argv[0], ns)
        for tag, rows in (("지금", now), ("그날", day)):
            for i, l in rows:
                print("%s %d: %s" % (tag, i, l[:110]))
        return 0
    tn = td = 0
    for p in files():
        now, day = scan(p, ns)
        if now or day:
            print("%4d 지금 · %4d 그날   %s" % (len(now), len(day), os.path.relpath(p, ROOT)))
            tn += len(now); td += len(day)
    print("모두 — 지금 줄 후보 %d · 그날 줄 후보 %d(이름 %d · 가름은 후보 — 사람이 봄)" % (tn, td, len(ns)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
