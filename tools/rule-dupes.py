#!/usr/bin/env python3
# 우리말 이름: 룰 두 벌 셈 도구 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""룰 파일 두 곳 넘게 같은 본문 줄 — 세고(기본) · 서열이 아래인 쪽에서 지운다(--strip).

재권님 「하나더 확인할게 룰을 중복으로 읽는건 없어야 하니 그부분도 같이 항목에 넣고 확인해야해」(2026-12-10 12:07) · 문안 temp/개념정의-두벌걷기.md.

    python3 tools/rule-dupes.py [--show]       두 벌 줄 수 · 짝(서열 위 ↔ 아래) · --show 면 줄마다
    python3 tools/rule-dupes.py --strip        서열이 아래인 파일에서 그 줄을 지움(작업 트리 · 커밋은 손으로)
    종료 0 두 벌 0 · 1 있음 · 2 못 잼

셈(qa 12-10 12:1x 와 같은 셈) — 서른 자 넘는 줄 · 머리 기호(목록 · 번호 · 굵게 · 인용)를 떼고 견줌 · 제목 · 표 칸 줄 ·
가리킴 꼴(「본문은 …」 · 「상세 — …」 · 「경위(그날 · 잰 것)는 …」) · 머리 칸(상태 · 만든 날 · 드는 길 · 요약 · 바라보는 기둥)은 뺌.
못 보는 것 — 서른 자 아래 짧은 결정 줄 · 낱말만 살짝 다른 줄(두 벌 0 은 이 문턱의 0 이다).
서열(앞이 이김 · 플레이북 3장 1번): 루트 설명서 > 경로 룰(holdings 설명서 · .claude/rules) > 업무 파일 > 스킬 · 절차서 > 룰북.
"""
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIN_LEN = 30                                        # 이보다 짧은 줄은 안 셈(qa 셈과 같음)
SKIP = re.compile(r"^(본문은|상세 —|경위\(그날|(머리|상태|만든 날|드는 길|요약|바라보는 기둥) —|<!--|쉬운 말로 —|무엇이 검사하나)")   # 덩어리 머리(쉬운 말로 · 무엇이 검사하나)는 룰 책이 절을 가르는 자리라 두 벌이어도 남김 · 파일 머리 칸 · 옮김 표지 주석은 그 파일 자기 글이라 안 셈 — norm 이 「- **」 를 뗀 뒤 견주므로 뗀 꼴로 적는다


def rank(path):
    if path == "CLAUDE.md":
        return 0
    if path.endswith("CLAUDE.md") or path.startswith(".claude/rules/"):
        return 1
    if path.startswith(".claude/work/"):
        return 2
    if path.startswith((".claude/skills/", ".claude/commands/")):
        return 3
    if path.startswith(".claude/playbook/"):
        return 4
    return 9


STRIP_DIRS = (".claude/playbook/",)              # --strip 이 지우는 자리 — 문안 범위는 룰북뿐(경로 룰 · 업무 파일은 세기만)


def files():
    pats = ["CLAUDE.md", "*/CLAUDE.md", ".claude/rules/*.md", ".claude/work/*.md", ".claude/playbook/*.md",
            ".claude/commands/*.md", ".claude/skills/*/SKILL.md"]
    out = subprocess.run(["git", "-C", ROOT, "ls-files", *pats], capture_output=True, text=True).stdout.split()
    return [f for f in out if rank(f) < 9]


def norm(line):
    t = line.strip()
    if not t or t.startswith(("#", "```")) or set(t) <= set("-─|: "):
        return None
    t = re.sub(r"^(\d+\.|[-*>]|\s)+\s*", "", t)
    t = t.replace("**", "")
    t = re.sub(r"\s+", " ", t).strip()          # 칸 띄움만 다른 줄도 같은 줄(qa 다시 셈 12-10)
    if len(t) < MIN_LEN or SKIP.match(t):         # 딱 서른 자도 셈 · 표 줄도 셈(qa 다시 셈 — 표 줄 11 · 서른 자 8)
        return None
    return t


def core_lines():
    """루트 「<!-- 핵심 줄: <파일> -->」 덩어리 줄 — 원본 파일에 글자 그대로 있어야 하는 자리(규칙 검사 c_core_copy)라 지우지 않는다."""
    out, src = set(), None
    for l in open(os.path.join(ROOT, "CLAUDE.md"), encoding="utf-8").read().splitlines():
        m = re.match(r"<!-- 핵심 줄: (\S+) ", l)   # 표지 꼴은 규칙 검사 _CORE 와 같게
        if m:
            src = m.group(1)
            continue
        if l.startswith("<!-- /핵심 줄"):
            src = None
            continue
        if src:
            out.add((src, l))
    return out


def scan():
    seen = {}
    for f in files():
        try:
            lines = open(os.path.join(ROOT, f), encoding="utf-8").read().split("\n")
        except OSError:
            continue
        fence = False
        for i, l in enumerate(lines):
            if l.strip().startswith("```"):
                fence = not fence
                continue
            if fence:
                continue
            k = norm(l)
            if k:
                seen.setdefault(k, []).append((f, i))
    return {k: v for k, v in seen.items() if len({f for f, _ in v}) > 1}


def main(argv):
    try:
        dup = scan()
    except Exception as e:
        print("못 잼 — %s" % type(e).__name__)
        return 2
    pairs = {}
    drop = {}
    keeper = {}
    core = core_lines()
    text = {}
    for k, locs in dup.items():
        top = min(rank(f) for f, _ in locs)
        keep = sorted({f for f, _ in locs if rank(f) == top})[0]
        for f, i in locs:
            if f == keep:
                continue
            pairs[(keep, f)] = pairs.get((keep, f), 0) + 1
            if f not in text:
                text[f] = open(os.path.join(ROOT, f), encoding="utf-8").read().split("\n")
            if (f, text[f][i]) in core:
                continue                         # 루트 핵심 줄 덩어리의 원본 — 지우면 규칙 검사 「루트 핵심 줄이 원본과 갈림」
            if rank(f) > top and f.startswith(STRIP_DIRS):   # 같은 칸끼리(룰북 ↔ 룰북)는 어느 쪽을 지울지 사람이 가름 — 세기만
                drop.setdefault(f, set()).add(i)
                keeper.setdefault(f, {})[i] = keep
    n = sum(len(v) for v in drop.values())
    same = sum(c for (a, b), c in pairs.items() if rank(a) == rank(b))
    print("룰 두 벌 — 같은 줄 %d 가지 · 지울 줄 %d(서열 아래 쪽) · 같은 칸끼리 %d(세기만) · 짝 %d" % (len(dup), n, same, len(pairs)))
    for (a, b), c in sorted(pairs.items(), key=lambda x: -x[1]):
        print("  %4d  %s ← %s" % (c, a, b))
    if "--show" in argv:
        for k, locs in list(dup.items())[:400]:
            print("  · %s — %s" % (k[:70], " · ".join(sorted({f for f, _ in locs}))))
    if "--strip" in argv:
        for f, idx in drop.items():
            p = os.path.join(ROOT, f)
            lines = open(p, encoding="utf-8").read().split("\n")
            # 줄을 지운 절마다 가리킴 한 줄 — 결정 줄은 서열 위 파일 그 절에 · 여기는 상세만(문안 temp/개념정의-두벌걷기.md 1절)
            head_at, cur = {}, None
            for i, l in enumerate(lines):
                if re.match(r"#{2,4} ", l):
                    cur = i
                head_at[i] = cur
            note = {}
            has = {head_at.get(i) for i, l in enumerate(lines) if l.startswith("- 결정 줄은 `")}   # 이미 가리킴이 있는 절엔 또 안 붙임(qa 다시 셈 — 아홉 절에 두 번)
            for i in idx:
                h = head_at.get(i)
                if h is not None and h not in note and h not in has:
                    note[h] = keeper[f][i]
            out = []
            for i, l in enumerate(lines):
                if i in idx:
                    continue
                out.append(l)
                if i in note:
                    out += ["", "- 결정 줄은 `%s` 같은 절에 — 여기는 사례 · 잰 것 · 상세만(2026-12-10 두 벌 걷기 · 재권님 「룰을 중복으로 읽는건 없어야」)" % note[i]]
            lines = out
            tmp = p + ".tmp"
            with open(tmp, "w", encoding="utf-8") as w:
                w.write("\n".join(lines))
            os.replace(tmp, p)
        print("지움 — 파일 %d · 줄 %d (작업 트리 · 커밋은 손으로)" % (len(drop), n))
    return 1 if dup else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
