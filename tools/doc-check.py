#!/usr/bin/env python3
# 우리말 이름: 문서 쓰기 검사
"""temp 문안 · docs 문서가 문서 쓰기 룰(`.claude/rules/doc-writing.md` 「문서는 결론부터 짧게 쓴다」)대로인지 잰다.

    python3 tools/doc-check.py <문서.md>

막는 것(종료 1) — 재권님께 보이기 전에 고친다
  ① 결론 — 제목 아래 첫 글 줄이 굵은 결론 줄이 아니다(룰 1번 · 「무엇이 됐나 · 무엇을 정하시나」 — 예시처럼 두 토막까지)
  ② 한눈에 — 「한눈에」 머리가 없다(룰 2번)
  ③ 셋 넘으면 목록 — 한 줄에 가운뎃점(·)이 셋 넘게 이어진다(룰 4번 · 셈은 답 끝 읽기 쉬움 훅 hook-readable 의 ③ 과 같은 문턱)
  ④ 들여쓰기 — 목록 아래 두 단 넘게 들어간 줄(룰 8번)
봐야 할 자리(종료 0 · 알리기만)
  ⑤ 40자 넘는 문장 수(룰 3번 — 40자는 짐작 값이라 qa 재생 뒤 막을지 정한다)

종료 0 통과 · 1 걸림 · 2 못 잼(파일을 못 읽음).
「근거」 절 아래와 코드 덩어리(``` · 줄 앞 네 칸 덩어리)는 ③ ⑤ 를 안 센다 — 근거는 출처 · 검토 목록이라 줄로 잇는 것이 꼴이다.
"""
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DOTS_MAX = 3          # 한 줄 가운뎃점 문턱 — hook-readable 의 ③ 과 같은 값(4개부터 걸림)
SENT_MAX = 40         # 한 문장 글자 문턱 — 룰 3번 · 짐작 값
INDENT_MAX = 4        # 목록 아래 한 단까지 — 아래 단은 두~네 칸(번호 목록 아래는 세 칸) · 다섯 칸부터 두 단으로 셈 · 뽑기 도구 SUB 와 같은 값
QUOTE = re.compile(r"「[^」]*」")


def plain(line):
    """셀 글 — 따옴표 안 · 백틱 · 굵게 표시를 빼고 센다(인용한 말씀 · 절 이름은 글자 수에 안 넣음)."""
    s = QUOTE.sub("「」", line)
    return re.sub(r"[`*]", "", s).strip()


def check(text):
    lines = text.splitlines()
    block, warn = [], []
    body = [l for l in lines if l.strip() and not l.startswith("# ") and not l.strip().startswith("<!--")]
    head = re.sub(r"\s*〔[^〕]*〕\s*$", "", body[0].strip()) if body else ""   # 예시 파일의 꺾쇠 표시는 뺀다
    if not re.match(r"^\*\*[^*].*\*\*$", head):
        block.append("① 결론 — 제목 아래 첫 줄을 굵게 · 무엇이 됐나 · 무엇을 정하시나")
    if not any(re.match(r"^\*\*한눈에\*\*|^#+\s*한눈에", l.strip()) for l in lines):
        block.append("② 한눈에 — 「**한눈에**」 머리 아래 세 줄(무엇 · 왜 · 무엇이 막나)")
    fence = False
    in_ref = False
    long_n = 0
    for i, l in enumerate(lines, 1):
        if l.strip().startswith("```"):
            fence = not fence
            continue
        if fence or re.match(r"^ {4}\S", l) and not re.match(r"^ {4}[-*\d]", l):
            continue
        if re.match(r"^#+\s*근거", l):
            in_ref = True
        if re.match(r"^#+\s", l) and not re.match(r"^#+\s*근거", l):
            in_ref = False
        ind = len(l) - len(l.lstrip(" "))
        if re.match(r"^\s*([-*]|\d+\.)\s", l) and ind > INDENT_MAX:
            block.append("④ 들여쓰기 %d줄 — 목록 아래 한 단까지(절을 나누거나 표로)" % i)
        if in_ref:
            continue
        p = plain(l)
        if re.match(r"^#+\s", l):
            continue                              # 제목 줄은 룰 4번 대상이 아니다(qa 시뮬 12-09)
        cells = [c for c in p.strip("|").split("|")] if p.startswith("|") else [p]   # 표 줄은 칸마다 센다 — 표가 룰 4번이 시킨 꼴(qa 시뮬 · 헛걸림 42%)
        n = max(c.count("·") for c in cells)
        if n > DOTS_MAX:
            block.append("③ %d줄 가운뎃점 %d개 — 셋 넘으면 줄로 나눈다 「%s…」" % (i, n, p[:24]))
        for s in re.split(r"(?<=[다요])\.\s*|(?<=니다)\s+", re.sub(r"^\s*([-*]|\d+\.)\s*", "", p)):
            if len(s.strip()) > SENT_MAX:
                long_n += 1
    if long_n:
        warn.append("⑤ 40자 넘는 문장 %d개 — 한 문장에 한 가지(룰 3번 · 알리기만)" % long_n)
    return block, warn


def main():
    if len(sys.argv) < 2:
        print("쓰는 꼴: python3 tools/doc-check.py <문서.md>")
        return 2
    try:
        text = open(sys.argv[1], encoding="utf-8").read()
    except OSError as e:
        print("못 잼 — %s" % e)
        return 2
    block, warn = check(text)
    for x in block + warn:
        print("·", x)
    if block:
        print("문서 쓰기 룰(`.claude/rules/doc-writing.md`)대로 고친 뒤 다시 재십시오 — 예시 `.claude/참고/문서-예시.md`")
        return 1
    print("통과 — 결론 · 한눈에 · 목록 · 들여쓰기%s" % (" (알림 %d)" % len(warn) if warn else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
