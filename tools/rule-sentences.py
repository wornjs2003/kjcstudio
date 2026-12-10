# -*- coding: utf-8 -*-
# 우리말 이름: 문장 대조 도구 — 룰 「룰 문서에 들어간 글은 「응」 하신 문안과 대 본다」 3번이 이 이름으로 부른다
"""룰 문서를 고친 커밋이 「꼴 고침」(뜻 그대로)인지 「뜻 고침 후보」 인지 가른다 (2026-12-08 · 도구 차례 셋째).

재권님 「룰 문서도 원하는 대로 됬는지 검수가 필요해. 함부로 바뀌면 안된까」(12-07 14:56) → 룰 「룰 문서에 들어간 글은 「응」 하신 문안과 대 본다 — 꼴 고침은 문장이 안 바뀌어야 한다」(12-08 「응」).

어떻게 견주나 — 고치기 전후 문서의 **낱말 모음**을 견준다. 줄 바꿈 · 줄 차례 · 번호 · 굵게 · 목록 표시 · 들여쓰기 ·
덩어리 머리 낱말(덩어리 표에서 읽음 — 박지 않음)은 뺀다. 그래서 줄을 옮기거나 문단을 번호 줄로 쪼개도 「같음」 이고,
낱말 하나라도 빠지거나 새로 생기면 「뜻 고침 후보」 다. 절마다 따로 세고, 커밋 안 룰 문서끼리 절을 옮긴 것은 꼴 고침이다. 한 절 안에서 낱말을 옮겨 뜻이 뒤집힌 것(「안」 을 한 문장에서 빼 같은 절 다른 문장에)은 못 본다.
qa 시뮬(12-08 09:39) — 꼴 고침 여섯 · 후보 둘 맞음 · 11-24 뒤 룰 커밋 39 재생에서 띄어쓰기 · 기호만 바뀐 헛걸림 0 · 짚은 넷(머리 낱말 본문 지움 · 문서 사이 옮김 · 문서 통째 셈 둘)은 고침.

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
    # 기록 문서도 대조에만 넣는다 — 「경위 — <절>」 로 옮긴 문단이 원 절에서 빠진 것으로 안 보이게(하네스 ② 차례 1 · 12-08).
    # 룰 문서 훅(rule-sync)의 셈에는 넣지 않는다 — 기록은 세션 문맥에 안 들게 둔 자리다
    spec = [":(glob)**/" + n for n in rs.NAMES] + list(rs.RULE_DIRS) + [HISTORY]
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


WORD = re.compile(r"[0-9A-Za-z가-힣ㄱ-ㅎ_./:-]+")


def head_re(hw):
    """머리 낱말 꼴 — 줄 맨 앞(굵게 표시 뒤)에 있고 바로 뒤가 굵게 닫힘 · 「—」 · 「(」 · 쌍점 · 두 칸 넘는 띄움 · 줄 끝일 때만.
    「그날 세 세션이 …」 같은 이야기 문장의 「그날」 은 낱말이다(qa 시뮬 12-08 09:42)."""
    if not hw:
        return None
    alt = "|".join(r"[\s,]*".join(re.escape(x) for x in WORD.findall(w)) for w in sorted(hw, key=len, reverse=True))
    return re.compile(r"^(\s*(?:\*\*)?)(?:%s)(?=\*\*|\s*—|\s*\(|\s*:|\s{2,}|\s*$)" % alt)


TAG_LINE = re.compile(r"^\s*-\s*\*\*이름표\*\*\s*—")


def words(t, hw):
    """낱말 모음. 머리 낱말(덩어리 표에서 읽음)은 머리 꼴(head_re)일 때만 뺀다."""
    hr = head_re(hw)
    c = collections.Counter()
    for line in t.split("\n"):
        if TAG_LINE.match(line):
            continue                                                            # 이름표 줄은 룰 몸이 아니다 — rule-docs 덩어리 절 7번(qa 시뮬 c20e682)
        line = re.sub(r"^\s*(?:[-*+]|\d+(?:-\d+)?\.)\s+", " ", line)        # 목록 · 번호 표시
        if hr:
            line = hr.sub(r"\1 ", line, count=1)
        line = re.sub(r"[*#>|`]", " ", line)                                  # 굵게 · 제목 · 인용 · 표 · 백틱
        ws = [w.strip(".:/-") for w in WORD.findall(line)]                    # 끝 마침표 · 쌍점은 낱말이 아니다
        c.update(w for w in ws if w)
    return c


HEAD_LINE = re.compile(r"^#{1,6}\s+(.+?)\s*$")


HISTORY = ".claude/rule-history.md"
MOVED = "경위 — "                      # 기록 문서의 「### 경위 — <원 절 제목>」 은 원 절과 한 모음으로 센다


def sections(t, hw):
    """{절 제목: 낱말 모음} — 절마다 따로 센다. 문서 통째로 세면 「안」 을 한 문장에서 빼 다른 절에 넣어도 같음이 된다(qa 시뮬 12-08).
    한 절 안에서 줄 · 덩어리 차례를 바꾸는 것은 그대로 꼴 고침이다."""
    out, key, buf = {}, "(문서 머리)", []
    for l in t.split("\n"):
        m = HEAD_LINE.match(l)
        if m:
            out[key] = out.get(key, collections.Counter()) + words("\n".join(buf), hw)
            key, buf = m.group(1), []
            if key.startswith(MOVED):
                key = key[len(MOVED):]
        else:
            buf.append(l)
    out[key] = out.get(key, collections.Counter()) + words("\n".join(buf), hw)
    return out


def main(argv):
    rev = argv[1] if len(argv) > 1 else None
    if rev and (".." in rev or rev.startswith("-")):
        print("문장 대조 — 못 잼(커밋 하나만 받는다 · 범위 「%s」 는 커밋마다 따로 돌리십시오)" % rev)
        return 2
    files = rule_files(rev)
    if files is None:
        print("문장 대조 — 못 잼(git 못 읽음)")
        return 2
    if not files:
        print("문장 대조 — 대상 없음(룰 문서 안 바뀜)")
        return 0
    hw = heads()
    # 커밋 안 룰 문서를 한 모음으로 합쳐 절 제목으로 견준다 — 절을 문서끼리 옮긴 것(11-24 나눔 꼴)은 꼴 고침이다(qa 시뮬 12-08)
    before, after = {}, {}
    for f in files:
        for d, b in ((before, True), (after, False)):
            for k, c in sections(text_at(rev, f, b), hw).items():
                d[k] = d.get(k, collections.Counter()) + c
    bad = []
    for k in list(before) + [k for k in after if k not in before]:
        a, b = before.get(k, collections.Counter()), after.get(k, collections.Counter())
        gone, new = a - b, b - a
        if gone or new:
            bad.append((k, gone, new))
    # 절 제목만 바뀐 것 — 옛 절의 낱말과 새 절의 낱말이 같으면 「제목 바뀜」 한 줄로(qa 시뮬 12-08 — 빠짐 325 · 새로 325 로 크게 남던 것)
    renamed = []
    olds = [x for x in bad if x[0] in before and x[0] not in after]
    news = [x for x in bad if x[0] in after and x[0] not in before]
    for o in olds:
        m = next((n for n in news if after[n[0]] == before[o[0]]), None)
        if m:
            renamed.append((o[0], m[0]))
            news.remove(m)
            bad = [x for x in bad if x[0] not in (o[0], m[0])]
    for o, n in renamed:
        print("문장 대조 — 절 제목 바뀜(본문 낱말 그대로) 「%s」 → 「%s」" % (o[:50], n[:50]))
    if not bad:
        print("문장 대조 — 꼴 고침(절마다 낱말 그대로 · 문서 %d)%s" % (len(files), " · 제목 바뀜 %d 은 뜻 고침 후보" % len(renamed) if renamed else ""))
        return 1 if renamed else 0
    print("문장 대조 — 뜻 고침 후보 · 절 %d · 문서 %s" % (len(bad), " · ".join(files)))
    for k, gone, new in bad[:SHOW]:
        print("  「%s」 빠진 낱말 %d · 새 낱말 %d" % (k[:50], sum(gone.values()), sum(new.values())))
        for lab, c in (("빠짐", gone), ("새로", new)):
            if c:
                ks = [x for x, _ in c.most_common()]
                print("    %s  %s%s" % (lab, " · ".join(ks[:SHOW]), " 외 %d" % (len(ks) - SHOW) if len(ks) > SHOW else ""))
    if len(bad) > SHOW:
        print("  … 그 밖 절 %d" % (len(bad) - SHOW))
    if not hw:
        print("문장 대조 — 덩어리 머리 낱말을 못 읽음(머리 낱말을 더한 꼴 고침도 뜻 고침 후보로 나옴)")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
