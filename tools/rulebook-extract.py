#!/usr/bin/env python3
"""룰 책 — 룰 문서 절의 원칙 표를 뽑아 projects/data/rulebook-docs.js 로 (2026-12-04 · 개념정의).

재권님 「틀부터 만들어서 넣어」(14:48) · 「가랑 나랑을 왜 나한테 물어보지?」(15:0x) — 손으로 베끼지 않고 도구로 뽑는다
(「같은 값은 한 곳에만 둔다」). 서버가 .md 를 안 내서(403) 화면이 룰 문서를 직접 못 읽는다 — 그래서 뽑은 데이터 파일을 화면이 읽는다.

  꼴(시황분석 화면과 맞춤 · 12-04)  const RULEBOOK_DOCS = { source, docs: { "<doc 칸 글자>": { plain, head, rows } | null } }
               — config.js 처럼 script 로 건다 · 칸 글은 룰 문서 마크다운 그대로(굵게 · 백틱은 화면이 푼다)
               — 뽑은 시각은 안 넣는다(넣으면 --check 가 늘 「낡음」 이 된다 · 시각은 git 이 안다)
  어떤 절을    projects/data/config.js 의 RULEBOOK_PROJECTS 에서 doc 칸이 있는 갈래 — 절 이름을 여기 박지 않는다
  어디서       CLAUDE.md 의 「## <doc> (…)」 절 · 그 절 안 첫 표(| 로 시작하는 줄) · 「**쉬운 말로 — …**」 한 줄
  못 찾으면    그 열쇠 값을 null 로(화면이 「못 뽑음」) · 까닭은 도구 출력에 — 빈 표 · 0 줄로 내지 않는다
  doc 가 null  그 갈래는 안 든다(문안 없음 — 화면이 config.js 로 안다)
  칸 뜻(12-07)  docs[<doc>].cols = {name, source, decide, refs, block} → 몇째 칸(없으면 null) — 화면은 번호 대신 이것으로 찾는다
  절 본문(12-07 · 재권님 「4.3단계까지 타고들어가도록 정의한다」 — 토론 창 11:10)
               표의 「그 아래 우리 절」 칸이 「…」 로 가리키는 절을 룰 문서 넷에서 찾아 본문을 함께 넣는다
               — docs[<doc>].refs[행] = [{t: 가리킨 글, id: 절 열쇠 | null, why}] · sections[id] = {file, title, body}
               — 절 열쇠는 「파일#제목」 · 같은 절을 여러 칸이 가리켜도 본문은 한 번만
               — 「홀딩스 · 화면 룰 · 서버 룰」 이 앞에 붙은 것은 그 문서부터 찾는다 · 굵은 줄(제목이 아님)은 그 줄을 품은 절로 잇고 line 에 줄 글
               — body 는 그 절 자기 글만(첫 아래 절 제목 앞까지) · 아래 절은 children 에 제목만 — 아래 절을 통째로 겹쳐 넣지 않는다
               — 둘 다 못 찾으면 id null · why 에 까닭(0 으로 안 냄)
  근거 줄(12-07 · 「총칙 — 코딩 기본」 원칙 10 출처) — 룰 문서 전부에서 「근거로 쓴 원문 · 검색 요약만 · 확인 못 함 · 바깥 원문」 으로 시작하는
               줄(굵은 꼴 · 맨 꼴)을 sources = [{file, section, text}] 로 — 절을 박지 않아 절이 늘어도 안 낡는다

  덩어리(12-07 · 「룰 절은 정해진 덩어리로 쓴다」) — 머리 낱말 · 꼭 있나 · 펼침은 그 절의 덩어리 표에서 읽는다(낱말을 여기 박지 않는다)
               — sections[id].parts = [{n: 표 차례, kind: 머리 낱말(번호 줄 · 머리 앞 글은 null), open: 펼침인가, text}]
               — 꼭 있는 덩어리가 하나라도 없으면 parts 없이 partsWhy 「못 가름 — …」(화면은 통째로 · 0 으로 안 냄)
  순서 카드(12-07 · 「일 종류별 순서 카드」) — 그 절 첫 표의 백틱 스킬 이름 → .claude/skills/<이름>/SKILL.md
               — cards = {section, list: [{skill, description, when, body}]} · 못 읽은 카드는 why

    python3 tools/rulebook-extract.py            뽑아 쓴다(바뀐 것이 없으면 안 쓴다)
    python3 tools/rulebook-extract.py --check    쓰지 않고 견준다 — 0 같음 · 1 낡음(다시 뽑으십시오) · 2 못 셈
    python3 tools/rulebook-extract.py --index [--check]   룰 색인 한 장(.claude/룰색인.json · 이름표 → 파일 · 제목 · 기둥) — 같은 이름표 두 절이면 1
"""
import json
import subprocess
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, "projects", "data", "config.js")
DOC = os.path.join(ROOT, "CLAUDE.md")
OUT = os.path.join(ROOT, "projects", "data", "rulebook-docs.js")
# 절을 찾는 룰 문서 — 앞에 붙는 말(그 칸에서 「홀딩스 「…」」 처럼 쓴다) → 파일. 차례가 곧 찾는 차례다.
RULE_FILES = [("", "CLAUDE.md"), ("홀딩스", "holdings/CLAUDE.md"),
              ("화면 룰", ".claude/rules/screen.md"), ("서버 룰", ".claude/rules/server.md"),
              ("코딩 룰", ".claude/rules/code.md")]
# 그 밖 경로 룰 파일(.claude/rules/*.md) · 업무 룰 파일(.claude/work/*.md)도 읽는다 — 이름을 박지 않고 셈(12-08 rule-docs.md 가 빠져 「못 이음」 이 났다 · qa)
# 앞에 붙는 말이 없는 파일은 「#파일 이름」 표를 단다 — 칸 글자와 안 겹쳐 「앞에 붙는 말」 로 안 잡히고, 루트 CLAUDE.md 의 "" 를 안 덮는다
import glob as _glob
import importlib.util as _ilu
_rm_spec = _ilu.spec_from_file_location("rule_map", os.path.join(os.path.dirname(os.path.abspath(__file__)), "rule_map.py"))
rule_map = _ilu.module_from_spec(_rm_spec); _rm_spec.loader.exec_module(rule_map)   # 지도 덩어리는 본문이 아니다 — strip_map 으로 건너뜀(12-08 작업우선순위 의견 2)
RULE_FILES += [("#" + os.path.basename(f), os.path.relpath(f, ROOT))
               for f in sorted(_glob.glob(os.path.join(ROOT, ".claude", "rules", "*.md")) + _glob.glob(os.path.join(ROOT, ".claude", "work", "*.md")) + _glob.glob(os.path.join(ROOT, ".claude", "playbook", "*.md")))
               if os.path.relpath(f, ROOT) not in {r for _h, r in RULE_FILES}]
# 근거 줄 — 이 말로 시작하는 굵은 줄을 룰 문서 전부에서 세어 sources 로(절을 박지 않는다 · 12-07)
SOURCE_HEADS = ("근거로 쓴 원문", "검색 요약만", "확인 못 함", "바깥 원문")
REF_COL = "그 아래 우리 절"
# 덩어리 표 · 순서 카드 표가 든 절 — 낱말 · 카드 이름은 그 표에서 읽는다(절 이름만 여기)
PART_SECTION = "룰 절은 정해진 덩어리로 쓴다 — 머리 낱말로 가르고, 덩어리 갈래는 늘릴 수 있다"
CARD_SECTION = "일 종류별 순서 카드 — 일을 받으면 그 카드를 차례로 한다"
# 칸 뜻 — 머리 글이 이 말로 시작하는 칸(표마다 칸 차례 · 첫 칸 이름이 달라도 된다)
COL_KEYS = [("name", ("원칙", "묶음")), ("source", ("어디서 왔나",)), ("decide", ("결정 한 줄",)),
            ("refs", ("그 아래 우리 절",)), ("block", ("무엇이 막나",))]


def branches():
    """config.js 의 RULEBOOK_PROJECTS 에서 doc 칸이 있는 줄 — [(id, doc 또는 None)]."""
    src = open(CONFIG, encoding="utf-8").read()
    m = re.search(r"const RULEBOOK_PROJECTS\s*=\s*\[(.*?)\n\];", src, re.S)
    if not m:
        raise RuntimeError("config.js 에서 RULEBOOK_PROJECTS 를 못 찾음")
    out = []
    for line in m.group(1).splitlines():
        if "doc:" not in line:
            continue
        i = re.search(r'id:\s*"([^"]+)"', line)
        d = re.search(r'doc:\s*(null|"([^"]*)")', line)
        if i and d:
            out.append((i.group(1), d.group(2) if d.group(1) != "null" else None))
    return out


def section(lines, name):
    """「## <name>」 또는 「## <name> (…)」 절의 줄들. 없으면 None."""
    head = re.compile(r"^#{2,4}\s+" + re.escape(name) + r"(\s*\(.*\))?\s*$")
    for i, l in enumerate(lines):
        if head.match(l):
            lvl = len(l) - len(l.lstrip("#"))
            body = []
            for l2 in lines[i + 1:]:
                if re.match(r"^#{1,%d}\s" % lvl, l2):
                    break
                body.append(l2)
            return body
    return None


def pull(lines, name):
    body = section(lines, name)
    if body is None:
        return None, "룰 문서에 그 절이 없음"
    rows = []
    for l in body:
        if l.startswith("|"):
            rows.append(l)
        elif rows:
            break                                   # 첫 표만
    if len(rows) < 3:
        return None, "그 절에 표가 없음"
    cells = [split_row(r) for r in rows]
    plain = next((l.strip() for l in body if l.startswith("**쉬운 말로")), None)
    head = cells[0]
    # 칸 뜻 → 몇째 칸 — 화면이 번호를 박지 않고 이름으로 찾게(12-07 · 코딩 기본 표에 「어디서 왔나」 칸이 앞에 들어 번호가 밀림)
    cols = {}
    for key, words in COL_KEYS:
        cols[key] = next((i for i, h in enumerate(head) if any(h.startswith(w) for w in words)), None)
    return {"plain": plain, "head": head, "cols": cols, "rows": cells[2:]}, None


NOTE_SKIP = ("바라보는 기둥",)                     # 머리 칸 — 결정 줄이 아님


def root_notes(lines, name):
    """루트 그 절의 맨 앞 굵은 점 줄(「- **…**」) — 표 밖에 둔 결정 줄을 룰 책에도 보이게. 없으면 []."""
    body = section(lines, name) or []
    out = []
    for l in body:
        m = re.match(r"^- \*\*([^*]+)\*\*", l)
        if m and not m.group(1).strip().startswith(NOTE_SKIP):
            out.append(l[2:].strip())
    return [x for x in out if not x.startswith("**이름표**")]   # 이름표는 색인 몫


def quotes(cell):
    """칸 안 맨 바깥 「…」 를 차례로 — 앞 말(홀딩스 · 화면 룰 · 서버 룰)과 함께. 안쪽 「」 는 글의 일부다."""
    out, depth, start = [], 0, 0
    for i, ch in enumerate(cell):
        if ch == "「":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "」" and depth:
            depth -= 1
            if depth == 0:
                before = cell[max(0, start - 8):start]
                hint = next((h for h, _ in RULE_FILES if h and before.rstrip().endswith(h)), "")
                out.append((cell[start + 1:i], hint))
    return out


def clean(t):
    t = re.sub(r"\s+", " ", re.sub(r"[*`]", "", t)).strip()
    t = re.sub(r"\s*\((?:19|20)\d\d-[^)]*\)\s*$", "", t)      # 날짜 꼬리
    return re.sub(r"\s*…\s*$", "", t).strip()                  # 「기준이 있는 수치는 …」


def headings(files):
    """[(파일, 줄 번호, 단계, 맨 제목, 견줄 제목)] — 굵게 · 백틱 · 날짜 꼬리를 뺀다(check-refs 와 같은 셈)."""
    out = []
    for rel, lines in files.items():
        for i, l in enumerate(lines):
            m = re.match(r"^(#{2,4})\s+(.+)$", l)
            if m:
                out.append((rel, i, len(m.group(1)), m.group(2).strip(), clean(m.group(2))))
    return out


def resolve(text, hint, heads, files):
    """가리킨 글 → (절 · 굵은 줄이면 그 줄 글, 까닭). 본문은 그 절 자기 글만(다음 제목까지) · 아래 절은 제목 목록으로."""
    key = clean(text)
    want = dict((a, b) for a, b in RULE_FILES).get(hint)
    order = sorted(heads, key=lambda h: (0 if want and h[0] == want else (1 if h[0] == "CLAUDE.md" else 2)))
    hit = next((h for h in order if h[4].startswith(key)), None) or next((h for h in order if key in h[4]), None)
    line = None
    if not hit:
        # 굵은 줄 — 그 줄을 품은 절(부모)로 잇는다
        for rel in sorted(files, key=lambda r: 0 if r == (want or "CLAUDE.md") else 1):
            for i, l in enumerate(files[rel]):
                if re.sub(r"^\s*(?:(?:[-+]|\d+(?:-\d+)?\.)\s+)?", "", l).startswith("**") and key in clean(l):   # 번호 줄의 굵은 글도(꼴 고침 12-08)
                    hit = max((h for h in heads if h[0] == rel and h[1] < i), key=lambda h: h[1], default=None)
                    line = key
                    break
            if hit:
                break
    if not hit:
        return None, None, "절 제목에도 굵은 줄에도 없음"
    rel, i, lvl, raw, _ = hit
    body, kids = [], []
    for l in files[rel][i + 1:]:
        m = re.match(r"^(#{1,4})\s+(.+)$", l)
        if m:
            if len(m.group(1)) <= lvl:
                break
            kids.append(m.group(2).strip())
            continue
        if not kids and not TAG_RE.match(l):       # 이름표 줄은 색인 몫 — 룰 책 본문에 안 실음(qa 시뮬 c20e682 덧 2)
            body.append(l)
    text = "\n".join(body).strip("\n")
    text = follow_work(text, raw, files)
    text = "\n".join(x for x in text.split("\n") if not TAG_RE.match(x))   # 이어 붙인 업무 파일 · 룰북 쪽 이름표 줄도
    return {"file": rel, "title": raw, "body": text, "children": kids}, line, None


_WORK_PTR = re.compile(r"(?:본문은|상세\(사례 · 잰 것\)는) (?:업무 파일|플레이북|룰북) `\.claude/(work|playbook)/([^`]+)\.md`")   # 「상세(사례 · 잰 것)는」 — 12-10 두 벌 걷기 뒤 루트가 룰북을 상세로 가리킴   # 룰북(12-08 루트를 지도로)도 같은 꼴

_CORE_BLOCK = re.compile(r"<!-- 핵심 줄: .*?<!-- /핵심 줄 -->\n?", re.S)


def follow_work(text, title, files):
    """절 본문에 「본문은 업무 파일 …」 가리킴이 있으면 그 업무 파일의 같은 절(같은 제목) · 「「<절>」 에서」 덩어리를 이어 붙인다 —
    룰 책에서 옮긴 본문도 보이게(qa 12-08 17:2x 짚음 · 「고친 그 화면」 9,123 → 549자). 못 찾으면 그대로."""
    names = list(dict.fromkeys(_WORK_PTR.findall(text)))
    if not names:
        return text
    key = clean(title)
    add = []
    for d, w in names:
        rel = ".claude/%s/%s.md" % (d, w)
        ls = files.get(rel)
        if ls is None:
            continue
        cur, grab = [], False
        for l in ls:
            m = re.match(r"^(#{2,4})\s+(.+)$", l)
            if m:
                h = clean(m.group(2))
                if grab and cur:
                    add.append("\n".join(cur).strip("\n"))
                    cur = []
                grab = h.startswith(key) or ("「" in h and key[:20] in h)
                continue
            if grab:
                cur.append(l)
        if grab and cur:
            add.append("\n".join(cur).strip("\n"))
    if add:
        # 루트 핵심 줄 덩어리(<!-- 핵심 줄: … --> … <!-- /핵심 줄 -->)는 이어 붙일 본문에 글자 그대로 있으니 빼서 두 번 안 보이게(12-08 · 작업우선순위 검토)
        text = _CORE_BLOCK.sub("", text).strip("\n")
        text += "\n\n— 업무 파일 · 룰북에서 이어 붙임 —\n\n" + "\n\n".join(a for a in add if a)
    return text


def part_kinds(lines):
    """덩어리 표(「룰 절은 정해진 덩어리로 쓴다」 절의 첫 표)에서 [(차례, 머리 낱말들, 꼭 있나, 펼침)] — 낱말을 도구에 박지 않는다.
    머리 칸이 「(번호 줄 …)」 이면 낱말 대신 번호 줄로 가른다(낱말 목록이 빈 줄). 표를 못 읽으면 None."""
    body = section(lines, PART_SECTION)
    if body is None:
        # 덩어리 표 절은 2026-12-08 루트에서 .claude/rules/rule-docs.md 로 옮겼다 — 파일 이름을 박지 않고 룰 파일들에서 찾는다
        import glob
        for f in sorted(glob.glob(os.path.join(ROOT, ".claude", "rules", "*.md"))):
            try:
                with open(f, encoding="utf-8") as fh:
                    body = section(fh.read().splitlines(), PART_SECTION)
            except OSError:
                body = None
            if body is not None:
                break
    if body is None:
        return None
    rows = [l for l in body if l.startswith("|")]
    if len(rows) < 3:
        return None
    cells = [split_row(r) for r in rows]
    head = cells[0]
    try:
        ci = next(i for i, h in enumerate(head) if h.startswith("머리 낱말"))
        cn = next(i for i, h in enumerate(head) if h.startswith("꼭"))
        cv = next(i for i, h in enumerate(head) if h.startswith("룰 책"))
        co = next(i for i, h in enumerate(head) if h.startswith("차례"))
    except StopIteration:
        return None
    out = []
    for r in cells[2:]:
        w = r[ci]
        words = [] if w.startswith("(") else [x.strip(" —-").strip() for x in w.split("·") if x.strip(" —-").strip()]
        out.append((r[co], words, r[cn].startswith("꼭"), r[cv].startswith("펼")))
    return out


def split_row(r):
    """표 한 줄 → 칸들. 「\\|」 는 칸 가름이 아니라 글자 | 다(마크다운 표 꼴 · 12-08 작업우선순위 짚음 — 전각 ｜ 로 바꿔 넣었던 것을 되돌림)."""
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))]


NUM_LINE = re.compile(r"^\d+(?:-\d+)?\.\s")


def split_parts(body, kinds):
    """절 본문 → (parts, 까닭). 줄 맨 앞(굵게 · 맨 꼴 · 「- 」 뒤)이 머리 낱말이면 새 덩어리 · 번호 줄은 번호 덩어리.
    머리 앞에 놓인 「 」 인용 줄은 말씀 덩어리(정리 룰 3번). 꼭 있는 덩어리가 하나라도 없으면 parts 없이 까닭만 — 통째로 보인다."""
    num_kind = next((k for k in kinds if not k[1]), None)
    say_kind = next((k for k in kinds if any(w.startswith("재권님 말씀") for w in k[1])), None)
    parts, cur = [], None
    for l in body.split("\n"):
        s = l.lstrip(" -")
        bare = s[2:] if s.startswith("**") else s
        hit = next((k for k in kinds if any(bare.startswith(w) for w in k[1])), None)
        if hit is None and num_kind and NUM_LINE.match(l) and (cur is None or cur["n"] != num_kind[0]):
            hit = num_kind
        if hit is None and cur is None and say_kind and s.startswith("「"):
            hit = say_kind
        if hit is not None and (cur is None or cur["n"] != hit[0] or hit[1]):
            cur = {"n": hit[0], "kind": (hit[1][0] if hit[1] else "번호 줄"), "open": hit[3], "lines": []}
            parts.append(cur)
        elif cur is None:
            cur = {"n": None, "kind": None, "open": True, "lines": []}      # 머리 낱말 앞 글 — 덩어리 밖
            parts.append(cur)
        cur["lines"].append(l)
    out = [{"n": p["n"], "kind": p["kind"], "open": p["open"], "text": "\n".join(p["lines"]).strip("\n")}
           for p in parts if "\n".join(p["lines"]).strip()]
    have = {p["n"] for p in out}
    lack = [k[1][0] if k[1] else "번호 줄" for k in kinds if k[2] and k[0] not in have]
    if lack:
        return None, "못 가름 — 꼭 있는 덩어리 없음: " + " · ".join(lack)
    return out, None


def order_cards(lines):
    """「일 종류별 순서 카드」 절의 첫 표 「카드(스킬)」 칸에서 백틱 스킬 이름을 읽어 그 SKILL.md 를 [{n, skill, name, description, when, body}] 로.
    카드 이름을 도구에 박지 않는다 — 카드가 늘면 그 표에 한 줄. 못 읽은 카드는 body 없이 why."""
    body = section(lines, CARD_SECTION)
    if body is None:                                         # 루트에 없으면 룰북에서 — 몸이 룰북 같은 제목 절로 옮겨 감
        book = os.path.join(ROOT, ".claude", "playbook")
        for name in sorted(os.listdir(book)) if os.path.isdir(book) else []:
            if name.endswith(".md"):
                with open(os.path.join(book, name), encoding="utf-8") as f:
                    body = section(f.read().splitlines(), CARD_SECTION)
                if body is not None:
                    break
    if body is None:
        return None, "룰 문서에 순서 카드 절이 없음"
    out = []
    for l in body:
        if not l.lstrip().startswith("|"):
            if out:
                break
            continue
        for name in re.findall(r"`([a-z0-9-]+)`", l):
            p = os.path.join(ROOT, ".claude", "skills", name, "SKILL.md")
            try:
                src = open(p, encoding="utf-8").read()
            except OSError:
                out.append({"skill": name, "why": "스킬 파일 없음"})
                continue
            fm, text = {}, src
            m = re.match(r"^---\n(.*?)\n---\n", src, re.S)
            if m:
                text = src[m.end():]
                for fl in m.group(1).splitlines():
                    k, _, v = fl.partition(":")
                    fm[k.strip()] = v.strip()
            out.append({"skill": name, "description": fm.get("description"), "when": fm.get("when_to_use"),
                        "body": text.strip("\n")})
    if not out:
        return None, "순서 카드 표에 스킬 이름 없음"
    return out, None


SEAT_DOC = "총칙 — 조직도"
SEAT_FILE = os.path.join(ROOT, "docs", "자리.json")


def seat_table(old=None):
    """조직도 칸 표 — 담당 파일(docs/자리.json)에서 짓는다: 자리 · 하는 일 · 세션 · 늘 하는 업무. 못 읽으면 None(옛 셈 그대로)."""
    try:
        d = json.load(open(SEAT_FILE, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    rows = [[r.get("자리", ""), r.get("하는 일", ""), " · ".join(r.get("세션") or []) or r.get("조건", ""), r.get("늘 하는 업무", "")]
            for r in d.get("자리", [])]
    plain = (old or {}).get("plain") or "**쉬운 말로 — 자리와 담당 세션은 담당 파일 `docs/자리.json` 한 곳이 원천이고, 이 표는 그 파일에서 뽑은 글이다.**"
    return {"plain": plain, "head": ["자리", "하는 일", "세션", "늘 하는 업무"],
            "cols": {"name": None, "source": None, "decide": None, "refs": None, "block": None}, "rows": rows}


def build():
    lines = open(DOC, encoding="utf-8").read().splitlines()
    files = {}
    for _h, rel in RULE_FILES:
        try:
            files[rel] = rule_map.strip_map(open(os.path.join(ROOT, rel), encoding="utf-8").read().splitlines())[0]
        except OSError:
            pass
    heads = headings(files)
    docs, why, sections, miss = {}, {}, {}, 0
    for _bid, name in branches():
        if name is None:
            continue
        docs[name], w = pull(lines, name)
        if name == SEAT_DOC:                        # 조직도는 담당 파일 한 곳이 원천 — 루트 표는 12-10 걷었다(재권님 「여기에 있는 이름을 가져와야해」 16:57)
            st = seat_table(docs[name] if not w else None)
            if st:
                docs[name], w = st, None
        if w:                                       # 루트에 제목 · 요지만 남고 표는 경로 룰로 간 총칙(12-08 재권님 「나」 18:15) — 다른 룰 파일에서 찾는다
            for _h, rel in RULE_FILES:
                if rel != "CLAUDE.md" and rel in files:
                    d2, w2 = pull(files[rel], name)
                    if not w2:
                        docs[name], w = d2, None
                        break
        if w:
            why[name] = w
            continue
        d = docs[name]
        notes = root_notes(lines, name)
        if notes:
            d["notes"] = notes
        col = d["head"].index(REF_COL) if REF_COL in d["head"] else None
        if col is None:
            continue
        d["refs"] = []
        for row in d["rows"]:
            refs = []
            for text, hint in quotes(row[col] if col < len(row) else ""):
                sec, line, w2 = resolve(text, hint, heads, files)
                if sec:
                    sid = sec["file"] + "#" + sec["title"]
                    sections.setdefault(sid, sec)
                    refs.append(dict({"t": text, "id": sid}, **({"line": line} if line else {})))
                else:
                    miss += 1
                    refs.append({"t": text, "id": None, "why": w2})
            d["refs"].append(refs)
    build.miss = miss
    # 덩어리(12-07 「룰 절은 정해진 덩어리로 쓴다」) — 가른 절은 parts · 못 가른 절은 partsWhy(통째로 보인다 · 0 으로 안 냄)
    kinds = part_kinds(lines)
    build.parts = [0, 0]
    if kinds is None:
        why["덩어리 표"] = "못 읽음 — 덩어리로 안 가름"
    else:
        for sec in sections.values():
            parts, w3 = split_parts(sec["body"], kinds)
            if parts:
                sec["parts"] = parts
                build.parts[0] += 1
            else:
                sec["partsWhy"] = w3
                build.parts[1] += 1
    # 기록으로 옮긴 경위(하네스 ② 차례 1 · 12-08) — .claude/rule-history.md 의 「### 경위 — <절 제목>」 을 그 절의 「그날」 덩어리로 잇는다.
    # 세션 문맥에서만 빠지고 룰 책 접힘에는 그대로 보이게(작업우선순위 검토 11:3x). 못 읽으면 잇지 않고 그 까닭을 why 에.
    build.history = 0
    if kinds:
        day = next((k for k in kinds if "그날" in k[1]), None)
        try:
            hist = open(os.path.join(ROOT, ".claude", "rule-history.md"), encoding="utf-8").read().splitlines()
        except OSError:
            hist = None
            why["기록 이음"] = "rule-history.md 못 읽음"
        if hist and day:
            moved, cur = {}, None
            for l in hist:
                m = re.match(r"^#{1,4}\s+경위 — (.+?)\s*$", l)
                if m:
                    cur = m.group(1)
                    moved[cur] = []
                    continue
                if re.match(r"^#{1,4}\s", l):
                    cur = None
                elif cur is not None:
                    moved[cur].append(l)
            for sec in sections.values():
                body = "\n".join(moved.get(sec["title"], [])).strip("\n")
                if body and sec.get("parts") is not None:
                    sec["parts"].append({"n": day[0], "kind": "그날", "open": day[3],
                                         "text": body + "\n(기록 .claude/rule-history.md 「경위 — " + sec["title"] + "」 에서)"})
                    build.history += 1
    build.pic_why = attach_pictures(sections, docs)         # 표 못 뽑음 셈과 섞지 않게 따로 둔다
    # 순서 카드(12-07 「일 종류별 순서 카드」) — 룰 책 「일 종류」 갈래가 읽는다
    cards, w4 = order_cards(lines)
    if w4:
        why["순서 카드"] = w4
    sources = []
    for rel, ls in files.items():
        for i, l in enumerate(ls):
            t = l.lstrip(" -")
            bare = t[2:] if t.startswith("**") else t          # 굵은 꼴 · 맨 꼴 둘 다(「일은 셋으로 가른다」 은 맨 꼴)
            if any(bare.startswith(h) for h in SOURCE_HEADS):
                own = max((h for h in heads if h[0] == rel and h[1] < i), key=lambda h: h[1], default=None)
                sources.append({"file": rel, "section": own[3] if own else None, "text": t.strip()})
    refs, w5 = ref_docs()
    if w5:
        why["참고"] = w5
    work, w6 = work_cards()
    if w6:
        why["업무 카드"] = w6
    pmd = project_md(set(sections))
    try:                                                  # 플레이북 한 장 — 글 그대로(화면이 「## N.」 머리로 장을 가름 · 개발3 12-09 꼴)
        playbook = {"path": PLAYBOOK, "md": open(os.path.join(ROOT, PLAYBOOK), encoding="utf-8").read()}
    except OSError as e:
        playbook = None
        why["플레이북"] = "못 읽음 — %s" % type(e).__name__
    body = json.dumps({"source": "CLAUDE.md", "docs": docs, "sections": sections, "sources": sources,
                       "cards": {"section": CARD_SECTION, "list": cards} if cards else None,
                       "referenceDocs": refs, "work": work, "workWhy": w6, "projectMd": pmd, "playbook": playbook}, ensure_ascii=False, indent=1)   # 이름 — docs[].refs(칸 가리킴)와 갈라 둠(qa 12-08)
    text = ("/* tools/rulebook-extract.py 가 룰 문서(CLAUDE.md)에서 뽑는다 — 손으로 고치지 않는다 · 룰 문서를 고쳤으면 다시 뽑는다 */\n"
            "const RULEBOOK_DOCS = " + body + ";\n")
    return text, docs, why



PICTURE_DIR = os.path.join(ROOT, "docs", "그림")
PICTURE_PAGES = (("모바일", "모바일-보기.html"), ("데스크탑", "보기.html"))   # 그리기 도구가 docs/그림/<이름>/ 에 내는 고정 이름 — 모바일 먼저


def picture_stale(data_path):
    """그 그림이 지금 룰보다 낡았나 — 그림 룰 대조 도구(tools/rule-picture.py)에 묻는다 · 낡음 True · 같음 False · 못 잼 None."""
    import subprocess
    try:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "rule-picture.py"), data_path],
                           capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode not in (0, 1) or "그림 지문 못 잼" in r.stdout or "그림 지문 없음" in r.stdout:
        return None                                  # 못 잰 것을 「같음」 으로 보내지 않는다
    return r.returncode == 1                          # 1 은 그림 · 데이터 지문 낡음이나 글 어긋남 — 다 다시 그릴 일


def attach_pictures(sections, docs=None):
    """룰을 그린 그림 — docs/그림/<이름>.json 의 「절」 칸이 가리키는 절에 두 폭 보기 주소를 단다(기둥 절이면 docs[이름].pictures · 아니면 sections[id].pictures).
    두 보기 파일이 다 있고 제목 앞머리로 맞는 절이 하나일 때만 단다 · 「절」 칸이 없는 그림은 절에 딸리지 않은 그림이라 건너뛴다 ·
    못 단 까닭은 글로 돌려준다(없으면 None) · 그림 파일 하나가 뽑기 전체를 멈추지 않는다."""
    try:
        names = sorted(f for f in os.listdir(PICTURE_DIR) if f.endswith(".json"))
    except OSError as e:
        return "그림 폴더 못 읽음 — %s" % type(e).__name__
    miss = []
    for f in names:
        try:
            data = json.load(open(os.path.join(PICTURE_DIR, f), encoding="utf-8"))
        except (OSError, ValueError) as e:
            miss.append("%s 못 읽음(%s)" % (f, type(e).__name__))
            continue
        if not isinstance(data, dict):
            miss.append("%s — 꼴이 사전이 아님" % f)
            continue
        want = str(data.get("절") or "").strip()
        if not want:
            continue
        stem = f[:-5]
        pages = [(w, p) for w, p in PICTURE_PAGES if os.path.exists(os.path.join(PICTURE_DIR, stem, p))]
        if len(pages) < len(PICTURE_PAGES):
            miss.append("%s — 두 폭 보기 파일 없음" % stem)
            continue
        if docs and isinstance(docs.get(want), dict):        # 기둥 절(표 갈래)은 sections 가 아니라 docs[이름] 에 있다
            hit = [docs[want]]
        else:
            hit = [s for s in sections.values() if (s.get("title") or "").startswith(want)]
        if len(hit) != 1:
            miss.append("%s — 절 「%s」 %s" % (stem, want, "못 찾음" if not hit else "에 맞는 절 %d — 더 길게 적어 하나로" % len(hit)))
            continue
        stale = picture_stale(os.path.join(PICTURE_DIR, f))
        if stale is None:
            miss.append("%s — 낡음 못 잼" % stem)
        for s in hit:
            s["pictures"] = [dict({"폭": w, "주소": "/docs/그림/%s/%s" % (stem, p)}, **({"낡음": "다시 그리는 중"} if stale else {}))
                             for w, p in pages]
    return " · ".join(miss) or None


REFS = os.path.join(ROOT, "data", "rulebook-refs.json")
WORK_DIR = os.path.join(ROOT, ".claude", "work")
CONFIG_JS = os.path.join(ROOT, "projects", "data", "config.js")


PLAYBOOK = "docs/플레이북.md"   # 회사 맨 위 한 장(플레이북 3장 · 2026-12-09) — 룰 책 화면 맨 위 띠가 읽는다


def project_md(section_ids):
    """룰 책 갈래마다 걸린 설명서(md) → {경로: {title, sections:[{title, plain, rules, id, pointer, dupOf}], why}} — dupOf 는 같은 제목 절이 앞 경로에 있으면 그 경로 · pointer 는 가리킴 줄 · 표만 있는 지도 꼴 절 · 데이터에서는 RULEBOOK_DOCS.projectMd(개발3 12-09 꼴).
    경로 목록은 config.js RULEBOOK_PROJECTS 의 md 칸 한 곳(여기 박지 않는다) · 절은 ## · ### 제목(머리 덩어리 밖) · plain 은 「쉬운 말로」 줄 · rules 는 번호 줄 수 · id 는 룰 책 sections 열쇠(파일#제목)가 있으면."""
    try:
        cfg = open(CONFIG_JS, encoding="utf-8").read()
    except OSError:
        return {}
    blk = cfg[cfg.find("RULEBOOK_PROJECTS"):]
    blk = blk[:blk.find("];") + 1] if "];" in blk else blk
    paths = []
    for m in re.finditer(r"md\s*:\s*\[([^\]]*)\]", blk):
        paths += re.findall(r"[\"']([^\"']+)[\"']", m.group(1))
    out = {}
    for rel in dict.fromkeys(paths):
        try:
            ls = open(os.path.join(ROOT, rel), encoding="utf-8").read().splitlines()
        except OSError as e:
            out[rel] = {"title": None, "sections": None, "why": "못 읽음 — " + type(e).__name__}
            continue
        title = next((l[2:].strip() for l in ls if l.startswith("# ")), None)
        secs, cur = [], None
        for l in ls:
            m = re.match(r"^(#{2,3}) (.+)$", l)
            if m:
                cur = {"title": m.group(2).strip(), "plain": None, "rules": 0, "pointer": True}
                cur["id"] = (rel + "#" + cur["title"]) if (rel + "#" + cur["title"]) in section_ids else None
                secs.append(cur)
                continue
            if cur is None:
                continue
            if l.strip() and not (l.startswith("|") or "본문은" in l or "상세(사례 · 잰 것)는" in l or l.startswith("상세 —") or l.startswith("경위(그날")):
                cur["pointer"] = False                # 가리킴 줄 · 표만 있는 절(지도 꼴)은 pointer True — 같은 제목이 룰북에 있어 카드가 두 번 나옴(개발3 12-09)
            if cur["plain"] is None and l.startswith("**쉬운 말로 — "):
                cur["plain"] = l.strip("* ").replace("쉬운 말로 — ", "", 1).rstrip("*").strip()
            if re.match(r"^\d+\. ", l):
                cur["rules"] += 1
        out[rel] = {"title": title, "sections": secs, "why": None}
    seen = {}                                     # 같은 제목 절이 앞 경로에 이미 있으면 dupOf — 설명서와 룰북 두 벌(개발3 12-09 · 카드가 두 번 나옴) · 화면은 하나만 보임
    for rel, v in out.items():
        for x in v["sections"] or []:
            x["dupOf"] = seen.get(x["title"])
            seen.setdefault(x["title"], rel)
    return out


def work_cards():
    """업무 룰 파일 → 룰 책 룰 카드 목록 [{name, line, state, who}] · 못 읽은 칸은 None · 목록을 못 뽑으면 (None, 까닭) — 데이터에서는 RULEBOOK_DOCS.work · workWhy."""
    try:
        names = sorted(f[:-3] for f in os.listdir(WORK_DIR) if f.endswith(".md"))
    except OSError as e:
        return None, "업무 폴더 못 읽음 — " + type(e).__name__
    out = []
    for n in names:
        try:
            t = open(os.path.join(WORK_DIR, n + ".md"), encoding="utf-8").read(6000)
        except OSError:
            out.append({"name": n, "line": None, "state": None, "who": None})
            continue

        def cell(k):
            m = re.search(r"^- \*\*%s\*\* — (.+)$" % k, t, re.M)
            return m.group(1).strip() if m else None
        out.append({"name": n, "line": cell("한 줄"), "state": cell("상태"), "who": cell("누가")})
    return (out, None) if out else (None, "업무 파일 0 — 폴더가 비었다")


def ref_docs():
    """룰 책 맨 아래 「참고」 갈래 — data/rulebook-refs.json 한 곳(2026-12-08 재권님 「룰책 맨 하위에 참고 라고 만들고」).
    → ({"title": 갈래 이름, "list": [{title, path, what, added, said, exists}]}, 못 읽은 까닭 | None) — 데이터에서는 RULEBOOK_DOCS.referenceDocs.
    파일이 저장소에 커밋돼 있지 않으면 빼지 않고 exists=false · 목록을 못 읽으면 list=null · why."""
    try:
        with open(REFS, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError) as e:
        why = "참고 목록 못 읽음 — %s" % type(e).__name__
        return {"title": "참고", "list": None, "why": why}, why      # 「참고 없음」 과 「못 읽음」 을 화면이 가르게(qa 12-08)
    tracked = set(subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True).stdout.splitlines())
    out = []
    for x in d.get("참고") or []:
        path = (x.get("주소") or "").lstrip("/")
        out.append({"title": x.get("제목", ""), "path": path, "what": x.get("무엇", ""), "added": x.get("넣은 날", ""),
                    "said": x.get("말씀", ""), "exists": bool(path) and path in tracked})   # 커밋된 파일만 — 메인에 갈 것(qa 12-08)
    return {"title": "참고", "list": out}, None


INDEX_OUT = os.path.join(ROOT, ".claude", "룰색인.json")   # 룰 색인 한 장 — 서비스 밖(룰 책 데이터에 안 실어 옮기기를 안 밂 · rule-docs 「룰 절은 정해진 덩어리로 쓴다」 7번)
TAG_RE = re.compile(r"^\s*-\s*\*\*이름표\*\*\s*—\s*(.+?)\s*$")
PILLAR_RE = re.compile(r"^\s*-\s*\*\*바라보는 기둥\*\*\s*—\s*(.+?)\s*$")
TAG_LOOK = 4                       # 머리줄 아래 몇 줄 안에서 이름표를 찾나 — 「바라보는 기둥」 줄과 빈 줄을 넘게


def seat_names():
    """담당 파일(docs/자리.json)에 적힌 세션 이름 — 이름표에 들면 안 되는 값 · 이름을 박지 않고 그 파일에서 읽음. 못 읽으면 빈 목록."""
    try:
        d = json.load(open(os.path.join(ROOT, "docs", "자리.json"), encoding="utf-8"))
        return sorted({n for r in d.get("자리", []) for n in (r.get("세션") or [])}, key=len, reverse=True)
    except (OSError, ValueError):
        return []


def build_index():
    """룰 파일 절 머리 바로 아래 「- **이름표** — …」 를 모아 색인 — 돌려줌: (색인 dict, 같은 이름표 두 절 목록)."""
    idx, dup = {}, []
    files = [r for _h, r in RULE_FILES] + ["docs/플레이북.md"]
    for rel in files:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        lines, _gap = rule_map.strip_map(open(path, encoding="utf-8").read().split("\n"))
        for i, ln in enumerate(lines):
            m = re.match(r"^#{2,4} (.+?)\s*$", ln)
            if not m:
                continue
            tag = pillar = None
            for nxt in lines[i + 1:i + 1 + TAG_LOOK]:
                if re.match(r"^#{1,4} ", nxt):
                    break
                tag = tag or (TAG_RE.match(nxt).group(1) if TAG_RE.match(nxt) else None)
                pillar = pillar or (PILLAR_RE.match(nxt).group(1) if PILLAR_RE.match(nxt) else None)
            if not tag:
                continue
            if tag in idx:
                dup.append("%s — %s · %s" % (tag, idx[tag]["file"], rel))
                continue
            named = [n for n in seat_names() if n in tag]
            if named:
                dup.append("%s — %s · 세션 이름이 들었음(%s) — 이름표엔 자리 이름으로" % (tag, rel, " · ".join(named)))
                continue
            idx[tag] = {"file": rel, "title": m.group(1), "pillar": pillar or ""}
    return idx, dup


def main_index():
    """--index: 색인을 뽑아 .claude/룰색인.json · --index --check: 견주기만 — 0 같음 · 1 낡음 또는 같은 이름표 두 절 · 2 못 셈."""
    try:
        idx, dup = build_index()
    except Exception as e:
        print("못 셈 — %s" % e)
        return 2
    text = json.dumps(idx, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    if dup:
        print("이름표 걸림 — 한 이름표는 한 절에만 · 세션 이름은 안 넣음:\n  · " + "\n  · ".join(dup))
        return 1
    old = open(INDEX_OUT, encoding="utf-8").read() if os.path.exists(INDEX_OUT) else None
    if "--check" in sys.argv:
        print(("같음" if old == text else "낡음 — python3 tools/rulebook-extract.py --index 로 다시 뽑으십시오") + " — 이름표 %d" % len(idx))
        return 0 if old == text else 1
    if old != text:
        tmp = INDEX_OUT + ".tmp"
        open(tmp, "w", encoding="utf-8", newline="\n").write(text)
        os.replace(tmp, INDEX_OUT)
        print("씀 — 이름표 %d · %s" % (len(idx), os.path.relpath(INDEX_OUT, ROOT)))
    else:
        print("바뀐 것 없음 — 이름표 %d" % len(idx))
    return 0


def _fill(t):
    """룰 글 속 「{세션:<열쇠>}」 「{팀:<열쇠>}」 를 지금 이름으로(담당 이름 읽기 fill) — 못 부르면 글 그대로."""
    try:
        import seat_names
        return seat_names.fill(t)
    except Exception:          # 안내 글 재료라 막지 않음
        return t


KNOWN_ARGS = {"--index", "--check"}


def main():
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print("python3 tools/rulebook-extract.py            룰 책 데이터(projects/data/rulebook-docs.js)를 다시 뽑아 씀\n"
              "python3 tools/rulebook-extract.py --check    쓰지 않고 낡음만 잼(같음 0 · 낡음 1)\n"
              "python3 tools/rulebook-extract.py --index    색인 .claude/룰색인.json (--check 와 함께면 낡음만)")
        return 0
    odd = [a for a in sys.argv[1:] if a not in KNOWN_ARGS]
    if odd:
        print("모르는 인자 %s — 아무것도 안 씀 · --help 로 쓰는 법" % " ".join(odd))   # 모르는 인자로 불려 데이터를 다시 쓰던 일(qa 12-11 13:5x)
        return 2
    if "--index" in sys.argv:
        return main_index()
    try:
        text, docs, why = build()
        text = _fill(text)
    except Exception as e:
        print("못 셈 — %s" % e)
        return 2
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    summary = "절 %d · 표 뽑음 %d · 못 뽑음 %d · 본문 이은 가리킴 %d · 못 이음 %d · 덩어리 가름 %d · 못 가름 %d%s" % (
        len(docs), sum(1 for v in docs.values() if v), len(why),
        sum(1 for v in docs.values() if v for r in v.get("refs", []) for x in r if x["id"]), getattr(build, "miss", 0),
        getattr(build, "parts", [0, 0])[0], getattr(build, "parts", [0, 0])[1],
        (" (" + ", ".join("%s: %s" % kv for kv in why.items()) + ")") if why else "")
    if getattr(build, "pic_why", None):
        summary += " · 룰 그림 알림: " + build.pic_why
    if "--check" in sys.argv:
        if old == text:
            print("같음 — " + summary)
            return 0
        print("낡음 — python3 tools/rulebook-extract.py 로 다시 뽑으십시오 · " + summary)
        return 1
    if old != text:
        tmp = OUT + ".tmp"
        open(tmp, "w", encoding="utf-8", newline="\n").write(text)
        os.replace(tmp, OUT)
        print("씀 — " + summary)
    else:
        print("바뀐 것 없음 — " + summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
