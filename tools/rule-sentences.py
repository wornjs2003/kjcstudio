# -*- coding: utf-8 -*-
# 우리말 이름: 문장 대조 도구 — 룰 「룰 문서에 들어간 글은 「응」 하신 문안과 대 본다」 3번이 이 이름으로 부른다
"""룰 문서를 고친 커밋이 「꼴 고침」(뜻 그대로)인지 「뜻 고침 후보」 인지 가른다 (2026-12-08 · 도구 차례 셋째).

재권님 「룰 문서도 원하는 대로 됬는지 검수가 필요해. 함부로 바뀌면 안된까」(12-07 14:56) → 룰 「룰 문서에 들어간 글은 「응」 하신 문안과 대 본다 — 꼴 고침은 문장이 안 바뀌어야 한다」(12-08 「응」).

어떻게 견주나 — 고치기 전후 문서의 **낱말 모음**을 견준다. 줄 바꿈 · 줄 차례 · 번호 · 굵게 · 목록 표시 · 들여쓰기 ·
덩어리 머리 낱말(덩어리 표에서 읽음 — 박지 않음)은 뺀다. 그래서 줄을 옮기거나 문단을 번호 줄로 쪼개도 「같음」 이고,
낱말 하나라도 빠지거나 새로 생기면 「뜻 고침 후보」 다. 한 줄 안에서 낱말 차례만 바뀐 것은 못 본다(「못 본다」 · 드물다).

범위 — 룰 문서 셈은 `tools/hook-rule-sync.py` 의 NAMES · RULE_DIRS 한 곳(이름이 CLAUDE.md · SKILL.md 인 것 + .claude/rules/*.md).

쓰는 법
    python3 tools/rule-sentences.py              담은 것(장바구니)
    python3 tools/rule-sentences.py <커밋>        그 커밋
잰 것(12-08 09:4x) — 꾸민 꼴 고침(줄 마흔 섞고 번호 붙임 · 굵게 뺌) 「같음」 · 낱말 하나 더함 「다름」 · 지난 룰 커밋 넷 다 「뜻 고침 후보」(실제로 뜻을 고친 커밋)
종료  0 꼴 고침 · 또는 대상 없음(한 줄로 냄) · 1 뜻 고침 후보 있음 · 2 못 잼
"""
import collections
import importlib.util
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
SHOW = 8                       # 낼 낱말 수(문서마다) — 넘으면 「외 N」


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, encoding="utf-8", errors="replace")


def rule_files(rev):
    rs = load("rule_sync", "hook-rule-sync.py")
    spec = [":(glob)**/" + n for n in rs.NAMES] + list(rs.RULE_DIRS)
    args = ["diff", "--cached", "--name-only"] if rev is None else ["diff", "--name-only", rev + "~1", rev]
    r = git(*args, "--", *spec)
    if r.returncode != 0:
        return None
    return [f for f in r.stdout.splitlines() if f.strip()]


def text_at(rev, f, before):
    if rev is None:
        ref = ("HEAD:" if before else ":") + f
    else:
        ref = (rev + "~1:" if before else rev + ":") + f
    r = git("show", ref)
    return r.stdout if r.returncode == 0 else ""


def heads():
    """덩어리 머리 낱말 — 룰 책 뽑기 도구가 덩어리 표에서 읽는 그 셈."""
    try:
        rx = load("rulebook_extract", "rulebook-extract.py")
        with open(os.path.join(os.path.dirname(HERE), "CLAUDE.md"), encoding="utf-8") as fh:
            kinds = rx.part_kinds(fh.read().splitlines()) or []
        return [w for _, ws, _, _ in kinds for w in ws]
    except Exception:
        return []


def words(t, hw):
    t = re.sub(r"^\s*(?:[-*+]|\d+(?:-\d+)?\.)\s+", " ", t, flags=re.M)       # 목록 · 번호 표시
    for w in hw:
        t = t.replace(w, " ")
    t = re.sub(r"[*#>|`]", " ", t)                                            # 굵게 · 제목 · 인용 · 표 · 백틱
    ws = (w.strip(".:/-") for w in re.findall(r"[0-9A-Za-z가-힣ㄱ-ㅎ_./:-]+", t))   # 끝 마침표 · 쌍점은 낱말이 아니다
    return collections.Counter(w for w in ws if w)


def main(argv):
    rev = argv[1] if len(argv) > 1 else None
    files = rule_files(rev)
    if files is None:
        print("문장 대조 — 못 잼(git 못 읽음)")
        return 2
    if not files:
        print("문장 대조 — 대상 없음(룰 문서 안 바뀜)")
        return 0
    hw = heads()
    bad = 0
    for f in files:
        a, b = words(text_at(rev, f, True), hw), words(text_at(rev, f, False), hw)
        gone, new = a - b, b - a
        if not gone and not new:
            print("문장 대조 — %s 꼴 고침(낱말 그대로)" % f)
            continue
        bad += 1
        print("문장 대조 — %s 뜻 고침 후보 · 빠진 낱말 %d · 새 낱말 %d" % (f, sum(gone.values()), sum(new.values())))
        for lab, c in (("빠짐", gone), ("새로", new)):
            if c:
                ks = [k for k, _ in c.most_common()]
                print("    %s  %s%s" % (lab, " · ".join(ks[:SHOW]), " 외 %d" % (len(ks) - SHOW) if len(ks) > SHOW else ""))
    if not hw:
        print("문장 대조 — 덩어리 머리 낱말을 못 읽음(머리 낱말을 더한 꼴 고침도 뜻 고침 후보로 나옴)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
