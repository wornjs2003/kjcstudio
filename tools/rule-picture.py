#!/usr/bin/env python3
# 우리말 이름: 그림 룰 대조 도구 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""룰을 그린 그림(절차 그림 데이터 .json)이 룰 문서대로 그려졌나 — 「그림에만 · 룰에만 · 원천 못 찾음」 세 수를 낸다.

재권님 「이거 수정하면서 룰문서와 그림은 룰문서 기반으로 그림이 제대로 그려진건지 대조되야해. 룰 문서를 수정하면 그림도 같이 수정한다.
라는 훅을 만들어서 지켜지도록 하고 제대로 됬는지 검증까지 되도록 만들어.」(2026-12-10 12:1x · 작업우선순위 창) · 문안 temp/개념정의-그림룰짝.md.

    python3 tools/rule-picture.py <그림.json> [--show]     세 수 · --show 면 줄마다
    python3 tools/rule-picture.py --build <이름>           장치 표에서 단계마다 요약 넷(훅 · 스킬 · 도구 · 룰)을 뽑아 .claude/그림/<이름>.글.json 에 씀
    python3 tools/rule-picture.py --stale                  .claude/그림/*.글.json 중 룰이 바뀌어 낡은 것 수(종료 1 · 없으면 0 · 못 읽으면 2)
    종료 0 다른 줄 0 · 1 다른 줄 있음 · 2 못 잼(그림 · 룰을 못 읽음)

셈(qa 손셈 12-10 12:2x 와 같은 셈)
    단계 짝   그림 steps[].num ↔ 룰북 일하는방식 「일하는 절차 — 단계마다 도는 장치」 장치 표 줄 — 줄 이름의 동그라미 숫자, 없으면 앞 줄 다음 수
    이름     단계마다 훅 · 스킬 · 도구 · 룰 칸의 이름을 견줌 — 한쪽이 다른 쪽 이름을 품으면 같음 · 괄호 안은 뗌
    원천     그림의 펼친 줄(칸 요약 넷 밖) — 낱말 아홉 할 넘게 룰 문서 어디에도 없으면 「원천 못 찾음」
    가리킴   룰 칸이 「업무 X 「절」」 · 「룰북 X」 를 가리키면 그 자리 글을 읽어 낱말 여섯 할 넘게 들면 원천으로 셈 · 못 읽으면 「가리킴 못 따라감」(0 으로 안 냄)
"""
import json
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULE_FILE = ".claude/playbook/일하는방식.md"
TABLE_HEAD = "| 단계 | 훅 | 스킬 | 도구 | 룰(업무 파일 · 경로 룰) |"
KINDS = {"H": 1, "S": 2, "T": 3, "R": 4}            # 그림 칸 머리 → 장치 표 칸 번호
CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮"
COVER = 0.6                                         # 가리킨 자리 글에 낱말이 이만큼 들면 그 자리가 원천(짐작 값 · qa 재생으로 잰다)
MISS_RATE = 0.9                                     # 낱말이 이만큼 넘게 룰 글에 없으면 원천 못 찾음(qa 셈과 같음)
RULE_GLOBS = ["CLAUDE.md", "*/CLAUDE.md", ".claude/rules/*.md", ".claude/work/*.md", ".claude/playbook/*.md",
              ".claude/commands/*.md", ".claude/skills/*/SKILL.md", "docs/플레이북.md"]


def rule_text(path):
    try:
        return subprocess.run(["git", "-C", ROOT, "show", "HEAD:" + path], capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return ""


def table_rows(text):
    """장치 표 줄 → [(단계 수, [칸 글 넷])]."""
    lines = text.split("\n")
    try:
        i = next(k for k, l in enumerate(lines) if l.startswith(TABLE_HEAD))
    except StopIteration:
        return []
    rows, last = [], 0
    for l in lines[i + 2:]:
        if not l.startswith("|"):
            break
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        name = cells[0]
        m = [CIRCLED.index(ch) + 1 for ch in name if ch in CIRCLED]
        n = m[-1] if m else last + 1
        last = n
        rows.append((n, cells[1:5]))
    return rows


def split_top(text):
    """괄호 밖의 「, · / ·」 로 나눈 이름들."""
    out, buf, depth = [], "", 0
    i = 0
    while i < len(text):
        ch = text[i]
        if ch in "(「":
            depth += 1
        elif ch in ")」":
            depth = max(0, depth - 1)
        if depth == 0 and (text.startswith(", ", i) or text.startswith(" / ", i) or text.startswith(" · ", i)):
            out.append(buf)
            buf = ""
            i += 3 if text[i] == " " else 2
            continue
        buf += ch
        i += 1
    out.append(buf)
    names = []
    for x in out:
        x = re.sub(r"\([^)]*\)", "", x)
        x = re.sub(r"^[^:：]{0,30}[:：]\s*", "", x) if ":" in x else x
        x = x.strip(" —-")
        if len(x) >= 3 and x not in ("없음", "—"):       # 두 글자 조각은 이름 안 「 · 」 에서 갈라진 것(「개발 · 메인 자리 지킴 훅」)
            names.append(x)
    return names


PTR = re.compile(r"(?<!「)(업무|룰북)\s*([가-힣A-Za-z]+(?:\s[가-힣]+)?)\s*(?:「([^」]+)」)?")


def resolve(cell):
    """룰 칸이 가리키는 자리의 글 — 「업무 X」 → .claude/work/X.md · 「룰북 X」 → .claude/playbook/X.md(띄어쓰기 뗌) · 「…」 가 있으면 그 절만.
    못 찾으면 빈 글(그 칸은 이름 견주기만)."""
    out = []
    for kind, name, sec in PTR.findall(cell):
        d = ".claude/work" if kind == "업무" else ".claude/playbook"
        for cand in (name, name.split()[0], name.replace(" ", "")):
            t = rule_text("%s/%s.md" % (d, cand))
            if t:
                break
        if not t:
            continue
        if sec:
            m = re.search(r"(?m)^#{2,4} [^\n]*" + re.escape(sec[:20]) + r"[^\n]*\n(.*?)(?=^#{2,3} |\Z)", t, re.S)
            if not m:                            # 절 제목이 아니면 그 글이 든 문단부터 다음 절까지
                k = t.find(sec[:20])
                m = re.match(r"(.*?)(?=^#{2,3} |\Z)", t[k:], re.S | re.M) if k >= 0 else None
                out.append(m.group(1) if m else "")
                continue
            out.append(m.group(1))
        else:
            out.append(t)
    return "\n".join(out)


def same(a, b):
    return a in b or b in a


def words(t):
    return set(re.findall(r"[가-힣A-Za-z0-9_\-]{2,}", t))


PIC_DIR = ".claude/그림"                             # 뽑은 룰 글 자리 — 룰팀 · 서비스 밖(창구 검토 — 배치 파일 docs/그림/ 과 가름)


def summary_of(by):
    """단계 수 → {H,S,T,R: 「훅 — …」 글} — 그림 칸 겉 요약 넷의 원천."""
    heads = (("H", "훅"), ("S", "스킬"), ("T", "도구"), ("R", "룰"))
    return {str(n): {k: "%s — %s" % (h, cells[i] or "없음") for i, (k, h) in enumerate(heads)} for n, cells in sorted(by.items())}


def table_by():
    rows = table_rows(rule_text(RULE_FILE))
    by = {}
    for n, cells in rows:
        cur = by.setdefault(n, ["", "", "", ""])
        for k in range(4):
            cur[k] = (cur[k] + " / " + cells[k]).strip(" /") if cells[k] not in ("—", "") else cur[k]
    return by


def fingerprint(obj):
    import hashlib
    return hashlib.sha1(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


def build(name):
    by = table_by()
    if not by:
        print("못 잼 — 장치 표를 못 읽음(%s)" % RULE_FILE)
        return 2
    steps = summary_of(by)
    doc = {"source_sections": ["%s 「일하는 절차 — 단계마다 도는 장치」" % RULE_FILE], "fingerprint": fingerprint(steps), "steps": steps,
           "읽는법": "steps[단계 수][H|S|T|R] = 그림 칸 겉 요약 넷 글 · 이 파일은 tools/rule-picture.py --build 가 씀(손으로 안 고침) · 그림 파일에 fingerprint 를 박아 낡음을 가름"}
    os.makedirs(os.path.join(ROOT, PIC_DIR), exist_ok=True)
    p = os.path.join(ROOT, PIC_DIR, name + ".글.json")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, p)
    print("씀 — %s · 단계 %d · 지문 %s" % (os.path.relpath(p, ROOT), len(steps), doc["fingerprint"]))
    return 0


def stale():
    import glob
    by = table_by()
    if not by:
        print("못 잼 — 장치 표를 못 읽음")
        return 2
    now = fingerprint(summary_of(by))
    old = []
    for p in sorted(glob.glob(os.path.join(ROOT, PIC_DIR, "*.글.json"))):
        try:
            fp = json.load(open(p, encoding="utf-8")).get("fingerprint")
        except Exception:
            fp = None
        if fp != now:
            old.append(os.path.basename(p)[:-len(".글.json")])
    print("그림 글 낡음 %d%s" % (len(old), (" — " + " · ".join(old) + " · `python3 tools/rule-picture.py --build <이름>` 로 다시 뽑아 같은 커밋에") if old else ""))
    return 1 if old else 0


def main(argv):
    if argv[:1] == ["--build"] and len(argv) > 1:
        return build(argv[1])
    if argv[:1] == ["--stale"]:
        return stale()
    if not argv or argv[0].startswith("--"):
        print(__doc__.split("\n\n")[2])
        return 2
    show = "--show" in argv
    try:
        pic = json.load(open(argv[0], encoding="utf-8"))
    except Exception as e:
        print("못 잼 — 그림 데이터를 못 읽음(%s)" % type(e).__name__)
        return 2
    rows = table_rows(rule_text(RULE_FILE))
    if not rows:
        print("못 잼 — 장치 표를 못 읽음(%s)" % RULE_FILE)
        return 2
    by = {}
    for n, cells in rows:
        cur = by.setdefault(n, ["", "", "", ""])
        for k in range(4):
            cur[k] = (cur[k] + " / " + cells[k]).strip(" /") if cells[k] not in ("—", "") else cur[k]
    corpus = set()
    for g in RULE_GLOBS:
        for f in subprocess.run(["git", "-C", ROOT, "ls-files", g], capture_output=True, text=True).stdout.split():
            corpus |= words(rule_text(f))
    pic_only, rule_only, nosrc, ptr = [], [], [], 0
    for st in pic.get("steps") or []:
        try:
            n = int(st.get("num"))
        except (TypeError, ValueError):
            continue
        cells = by.get(n)
        items = st.get("items") or []
        summary = [it for it in items if it[0] in KINDS and re.match(r"^(훅|스킬|도구|룰) — ", it[2] or "")]
        rest = [it for it in items if it not in summary]
        if cells is None:
            rule_only.append("%d %s — 장치 표에 그 단계 줄 없음" % (n, st.get("title")))
            continue
        for it in summary:
            k = KINDS[it[0]] - 1
            p = split_top(re.sub(r"^(훅|스킬|도구|룰) — ", "", it[2]))
            r = split_top(cells[k])
            ref = words(resolve(cells[k])) if it[0] == "R" else set()
            if it[0] == "R" and PTR.search(cells[k]) and not ref:
                ptr += 1                         # 가리킨 자리를 못 읽음
            def covered(x):
                ws = words(x)
                return bool(ref) and bool(ws) and sum(1 for w in ws if w in ref) / len(ws) >= COVER
            for x in p:
                if not any(same(x, y) for y in r) and not covered(x):
                    pic_only.append("%d %s · %s — %s" % (n, st.get("title"), it[1], x[:50]))
            for y in r:
                if not any(same(x, y) for x in p):
                    rule_only.append("%d %s · %s — %s" % (n, st.get("title"), it[1], y[:50]))
        for it in rest:
            ws = words(it[2] or "")
            if ws and sum(1 for w in ws if w not in corpus) / len(ws) > MISS_RATE:
                nosrc.append("%d %s — %s" % (n, st.get("title"), (it[2] or "")[:60]))
    print("그림 룰 대조 — 그림에만 %d · 룰에만 %d · 원천 못 찾음 %d · 가리킴 못 따라감 %d(못 잼)"
          % (len(pic_only), len(rule_only), len(nosrc), ptr))
    if show:
        for h, xs in (("그림에만", pic_only), ("룰에만", rule_only), ("원천 못 찾음", nosrc)):
            for x in xs:
                print("  %s · %s" % (h, x))
    return 0 if not (pic_only or rule_only or nosrc) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
