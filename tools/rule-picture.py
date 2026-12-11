#!/usr/bin/env python3
# 우리말 이름: 그림 룰 대조 도구 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""룰을 그린 그림(절차 그림 데이터 .json)이 룰 문서대로 그려졌나 — 「그림에만 · 룰에만 · 원천 못 찾음」 세 수를 낸다.

재권님 「이거 수정하면서 룰문서와 그림은 룰문서 기반으로 그림이 제대로 그려진건지 대조되야해. 룰 문서를 수정하면 그림도 같이 수정한다.
라는 훅을 만들어서 지켜지도록 하고 제대로 됬는지 검증까지 되도록 만들어.」(2026-12-10 12:1x · 작업우선순위 창) · 문안 temp/개념정의-그림룰짝.md.

    python3 tools/rule-picture.py <그림.json> [--show]     세 수 · --show 면 줄마다
    python3 tools/rule-picture.py --build <이름>           장치 표에서 단계마다 요약 넷(훅 · 스킬 · 도구 · 룰)을 뽑아 .claude/그림/<이름>.글.json 에 씀
    python3 tools/rule-picture.py --stale                  .claude/그림/*.글.json 중 룰이 바뀌어 낡은 것 수 + docs/그림/<이름>/판.html 지문이 낡은 그린 그림 수(종료 1 · 없으면 0 · 못 읽거나 못 잰 그림만 있으면 2 — 판 지문 없음 · 데이터 지문 칸 없음)
    python3 tools/rule-picture.py --new <그림.json> [판]    그 판(기본 HEAD) 뒤 새로 더해진 펼친 줄 — 사람이 원천 절과 뜻을 대 볼 목록(종료 1 · 없으면 0)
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
FOUND_RATE = 0.9                                    # 펼친 줄 낱말이 룰 문서 전체에 이만큼 들어야 원천 찾음(qa 손셈 잣대 — 앞 판은 9할 「없어야」 못 찾음이라 거의 안 걸림)
SECTION_RATE = 0.8                                  # 그리고 한 절 안에 이만큼 — 흔한 낱말로 지어낸 줄은 전체에는 있어도 한 절에 안 모임(짐작 값 · qa 재생으로 잰다)
OLD_PIC_SRC = re.compile(r"원천\s*[:：][^)）]*(바퀴|앞 판|그림|판\))")   # 원천을 룰이 아니라 앞 그림으로 적은 줄 — 원천 못 찾음
TAIL = re.compile(r"\s*—\s*원천\s*[:：]\s*(\S+)\s*「([^」]+)」\s*$")   # 펼친 줄 꼬리 「— 원천: <파일 경로> 「<절 제목>」」 — 있으면 그 절 하나 안에서만 셈(개발3 청 12-10 (가))
TAIL_RATE = 0.5                                     # 꼬리가 가리킨 절 안에 낱말이 이만큼 들면 원천 찾음(짐작 값 · qa 재생으로 잰다)
REV = "HEAD"                                        # 룰 글을 읽는 판 — --index 면 담은 판(커밋 전 훅이 커밋 순간 낡음을 보게)
RULE_GLOBS = ["CLAUDE.md", "*/CLAUDE.md", ".claude/rules/*.md", ".claude/work/*.md", ".claude/playbook/*.md",
              ".claude/commands/*.md", ".claude/skills/*/SKILL.md", "docs/플레이북.md"]


SRC_CELL = re.compile(r"^\s*(\S+)\s*「([^」]+)」\s*$")   # 원천 칸 「<파일 경로> 「<절 제목>」」 — 데이터 srcOf.lanes[번호] · srcOf.arrows[열쇠]


def tail_miss(text, path, title):
    """글이 가리킨 절 하나에 모이나 — 돌려줌: None(모임) 또는 못 찾은 까닭 한 토막."""
    chunks = re.split(r"\n(?=#{1,4} )", rule_text(path))
    sec = chunks[:1] if title == "머리" else [c for c in chunks if title in c.split("\n", 1)[0]]   # 「머리」 = 첫 절 머리 줄 앞(스킬 머리 when_to_use 등)
    if not sec:
        return "꼬리 절 없음(%s 「%s」)" % (path, title[:30])
    body = words(text)
    if body and sum(1 for w in body if w in words(sec[0])) / len(body) < TAIL_RATE:
        return "꼬리 절에 안 모임"
    return None


def rule_text(path):
    """룰 문서 글(이름 열쇠를 지금 이름으로 끼운 것) · 못 읽으면 빈 글."""
    try:
        t = subprocess.run(["git", "-C", ROOT, "show", ("%s:" % REV if REV else ":") + path], capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return ""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import seat_names
        return seat_names.fill(t)
    except Exception:
        return t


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
    """낱말 모음 — 숫자 · 붙임표만인 토막(바퀴 번호 10-89 · 날짜)은 뺌: 뜻이 없어 맞음 비율을 잰 자리마다 흔든다."""
    return {w for w in re.findall(r"[가-힣A-Za-z0-9_\-]{2,}", t) if not re.fullmatch(r"[0-9\-]+", w)}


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
    drawn_old, unknown = drawn_stale(now)
    print("그림 글 낡음 %d%s · 그린 그림 낡음 %d%s%s" % (
        len(old), (" — " + " · ".join(old) + " · `python3 tools/rule-picture.py --build <이름>` 로 다시 뽑아 같은 커밋에") if old else "",
        len(drawn_old), (" — " + " · ".join(drawn_old) + " · 그리는 쪽(디자인팀)이 다시 그림") if drawn_old else "",
        (" · 못 잼 " + " · ".join(unknown)) if unknown else ""))
    return 1 if old or drawn_old else (2 if unknown else 0)   # 못 잰 것만 있으면 2 — 「같음」(0)과 가름


DRAWN_DIR = "docs/그림"                               # 그린 그림 데이터 · 판 자리 — 그리는 쪽 몫(룰 글 자리 PIC_DIR 과 가름)


def drawn_stale(now):
    """그린 판(docs/그림/<이름>/판.html)에 박힌 지문 · 데이터 지문이 지금 장치 표 지문과 다른 그림 — (낡은 이름 목록, 못 잰 이름 목록).
    판이 없거나 지문 칸이 없으면 못 잼 — 「같음」 으로 세지 않는다."""
    import glob
    old, unknown = [], []
    for p in sorted(glob.glob(os.path.join(ROOT, DRAWN_DIR, "*.json"))):
        name = os.path.splitext(os.path.basename(p))[0]
        try:
            data_fp = json.load(open(p, encoding="utf-8")).get("ruleFingerprint")
        except Exception:
            unknown.append(name + "(데이터 못 읽음)")
            continue
        if not data_fp:
            unknown.append(name + "(데이터 지문 칸 없음)")
        try:
            m = re.search(r'name="kjc-rule-fingerprint"\s+content="([^"]+)"',
                          open(os.path.join(os.path.dirname(p), name, "판.html"), encoding="utf-8").read())
        except OSError:
            m = None
        if not m:
            unknown.append(name + "(판 지문 없음)")
        if (m and m.group(1) != now) or (data_fp and data_fp != now):
            old.append(name)
    return old, unknown


def pair_candidates(data_path):
    """그린 판 html 을 찾는 차례 — 저장소 자리 docs/그림/<이름>/판.html(룰 책이 거는 판 · 맨 앞) · 데이터 곁 같은 이름 · 그리기 도구가 내는 temp/그림-<이름>.html."""
    name = os.path.splitext(os.path.basename(data_path))[0]
    beside = re.sub(r"\.json$", ".html", data_path)
    out = [os.path.join(os.path.dirname(os.path.abspath(data_path)), name, "판.html")]
    out += [beside] if beside != data_path else []
    out.append(os.path.join(ROOT, "temp", "그림-%s.html" % name))
    # 그리는 세션은 자기 폴더 temp 에 그린다 — 같은 저장소의 다른 작업 폴더 temp 도 보고 가장 새 판을 앞에
    try:
        wt = subprocess.run(["git", "-C", ROOT, "worktree", "list", "--porcelain"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        wt = ""
    more = [os.path.join(l[9:], "temp", "그림-%s.html" % name) for l in wt.splitlines() if l.startswith("worktree ")]
    more = sorted({m for m in more if m not in out and os.path.exists(m)}, key=os.path.getmtime, reverse=True)
    return out + more


def rest_lines(pic):
    """그림 단계 칸의 펼친 줄(겉 요약 넷 밖) 글 모음."""
    out = set()
    for st in pic.get("steps") or []:
        for it in st.get("items") or []:
            t = (it[2] if len(it) > 2 else "") or ""
            if not re.match(r"^(훅|스킬|도구|룰) — ", t):
                out.add(t)
    return out


def new_lines(path, rev):
    """그 판 뒤 새로 더해진 펼친 줄 — 그 절 낱말만 섞어 지어낸 줄은 낱말 셈으로 못 가려(진짜 요약 줄도 낱말 짝이 0 인 것이 많음 · 12-10 잼) 사람이 뜻을 대 본다."""
    try:
        now = json.load(open(path, encoding="utf-8"))
    except Exception as e:
        print("못 잼 — 그림 데이터를 못 읽음(%s)" % type(e).__name__)
        return 2
    rel = os.path.relpath(os.path.abspath(path), ROOT)
    r = subprocess.run(["git", "-C", ROOT, "show", "%s:%s" % (rev, rel)], capture_output=True, text=True)
    if r.returncode:
        print("못 잼 — %s 판에 그 그림이 없음(처음 그림이면 줄 전부가 대 볼 목록)" % rev)
        return 2
    added = sorted(rest_lines(now) - rest_lines(json.loads(r.stdout)))
    print("새 펼친 줄 %d — %s 뒤 · 꼬리가 가리킨 절과 뜻이 같은지 사람이 대 봄" % (len(added), rev))
    for t in added:
        print("  · " + t[:120])
    return 1 if added else 0


def main(argv):
    global REV
    if "--index" in argv:                           # 담은 판에서 읽음 — 커밋 전 훅이 부름
        REV = ""
        argv = [a for a in argv if a != "--index"]
    if argv[:1] == ["--build"] and len(argv) > 1:
        return build(argv[1])
    if argv[:1] == ["--stale"]:
        return stale()
    if argv[:1] == ["--new"] and len(argv) > 1:
        return new_lines(argv[1], argv[2] if len(argv) > 2 else "HEAD")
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
    sections, corpus, unread = [], set(), []        # 룰 문서 전체 · 절마다 낱말 모음 · 못 읽은 파일
    for g in RULE_GLOBS:
        # quotepath 를 끔 — 켜진 사본은 한글 경로를 따옴표 꼴로 내 그 파일을 못 읽는다
        for f in [x for x in subprocess.run(["git", "-c", "core.quotepath=off", "-C", ROOT, "ls-files", "-z", g], capture_output=True, text=True).stdout.split("\0") if x]:
            text = rule_text(f)
            if not text:
                unread.append(f)
                continue
            for chunk in re.split(r"\n(?=#{1,4} )", text):
                ws = words(chunk)
                if ws:
                    sections.append(ws)
                    corpus |= ws
    if unread:                                      # 셈 원천이 줄면 못 찾음 · 안 모임이 헛으로 나온다 — 셈을 잇지 않고 못 잼
        print("못 잼 — 룰 파일 %d 을 못 읽음(%s)" % (len(unread), " · ".join(unread[:3])))
        return 2
    def in_all(ws):
        return sum(1 for w in ws if w in corpus) / len(ws) >= FOUND_RATE
    def in_one(ws):
        return any(sum(1 for w in ws if w in sec) / len(ws) >= SECTION_RATE for sec in sections)
    loose = []                                      # 전체에는 있는데 한 절에 안 모인 줄(지어낸 줄 후보) — 따로 셈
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
        have = {KINDS[it[0]] - 1 for it in summary}
        for k in range(4):                          # 요약 줄이 통째로 빠진 칸도 룰에만으로 셈
            if k not in have:
                for y in split_top(cells[k]):
                    rule_only.append("%d %s · 요약 줄 없음 — %s" % (n, st.get("title"), y[:50]))
        for it in rest:
            t = it[2] or ""
            m = TAIL.search(t)
            if m:                                   # 꼬리가 있으면 그 절 하나만 본다 — 절이 없거나 낱말이 안 모이면 못 찾음
                why = tail_miss(t[:m.start()], m.group(1), m.group(2))
                if why:
                    nosrc.append("%d %s — %s — %s" % (n, st.get("title"), why, t[:50]))
                continue
            ws = words(t)
            if OLD_PIC_SRC.search(t) or (ws and not in_all(ws)):
                nosrc.append("%d %s — %s" % (n, st.get("title"), t[:60]))
            elif ws and not in_one(ws):
                loose.append("%d %s — %s" % (n, st.get("title"), t[:60]))
    src_of = pic.get("srcOf") or {}                 # 그림에 짧게 그려지는 글의 원천 칸 — 꼬리를 글에 붙이면 그림에 보여서 따로 둠
    extra = [("갈래 띠", (it[2] if len(it) > 2 else "") or "", (src_of.get("lanes") or {}).get(str(i)))
             for i, it in enumerate((pic.get("lanes") or {}).get("items") or [])]
    extra += [("되돌아가는 길", v, (src_of.get("arrows") or {}).get(k)) for k, v in (pic.get("arrows") or {}).items() if isinstance(v, str)]
    for where, t, src in extra:                     # 단계 칸 밖 글도 같은 잣대(qa 12:30 — 셈 밖이던 둘)
        sm = SRC_CELL.match(src or "")
        if src and not sm:
            nosrc.append("%s — 원천 칸 꼴 틀림(<파일> 「<절>」) — %s" % (where, t[:50]))
            continue
        if sm:                                      # 원천 칸이 있으면 꼬리와 같게 그 절 하나만 본다
            why = tail_miss(t, sm.group(1), sm.group(2))
            if why:
                nosrc.append("%s — %s — %s" % (where, why, t[:50]))
            continue
        ws = words(TAIL.sub("", t))
        if OLD_PIC_SRC.search(t) or (ws and not in_all(ws)):
            nosrc.append("%s — %s" % (where, t[:60]))
        elif ws and not in_one(ws):
            loose.append("%s — %s" % (where, t[:60]))
    drawn = set()
    for st in pic.get("steps") or []:
        try:
            drawn.add(int(st.get("num")))
        except (TypeError, ValueError):
            pass
    for n in sorted(set(by) - drawn):               # 장치 표에 있는데 그림에 없는 단계
        rule_only.append("%d — 그림에 그 단계 없음" % n)
    fp_note = ""
    now = fingerprint(summary_of(table_by()))
    data_fp = pic.get("ruleFingerprint")
    if data_fp and data_fp != now:                  # 데이터 칸 지문도 센다 — 그린 판 html 만 보면 데이터만 낡은 것을 놓친다
        fp_note += " · 데이터 지문 낡음(데이터 %s · 표 %s)" % (data_fp, now)
    pair = next((p for p in pair_candidates(argv[0]) if os.path.exists(p)), None)
    if pair:                                        # 그림에 박힌 지문 ↔ 지금 장치 표 지문
        m = re.search(r'name="kjc-rule-fingerprint"\s+content="([^"]+)"', open(pair, encoding="utf-8").read())
        if not m:
            fp_note += " · 그림 지문 없음"
        elif m.group(1) != now:
            fp_note += " · 그림 지문 낡음(그림 %s · 표 %s)" % (m.group(1), now)
    else:
        fp_note += " · 그림 지문 못 잼(짝 그림 파일 없음 — 찾은 자리 %s)" % " · ".join(os.path.relpath(p, ROOT) for p in pair_candidates(argv[0]))
    print("그림 룰 대조 — 그림에만 %d · 룰에만 %d · 원천 못 찾음 %d · 한 절에 안 모임 %d · 가리킴 못 따라감 %d(못 잼)%s"
          % (len(pic_only), len(rule_only), len(nosrc), len(loose), ptr, fp_note))
    if show:
        for h, xs in (("그림에만", pic_only), ("룰에만", rule_only), ("원천 못 찾음", nosrc), ("한 절에 안 모임", loose)):
            for x in xs:
                print("  %s · %s" % (h, x))
    return 0 if not (pic_only or rule_only or nosrc or loose or "낡음" in fp_note or "없음" in fp_note) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
