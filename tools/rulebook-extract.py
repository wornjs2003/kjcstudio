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

    python3 tools/rulebook-extract.py            뽑아 쓴다(바뀐 것이 없으면 안 쓴다)
    python3 tools/rulebook-extract.py --check    쓰지 않고 견준다 — 0 같음 · 1 낡음(다시 뽑으십시오) · 2 못 셈
"""
import json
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
# 근거 줄 — 이 말로 시작하는 굵은 줄을 룰 문서 전부에서 세어 sources 로(절을 박지 않는다 · 12-07)
SOURCE_HEADS = ("근거로 쓴 원문", "검색 요약만", "확인 못 함", "바깥 원문")
REF_COL = "그 아래 우리 절"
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
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    plain = next((l.strip() for l in body if l.startswith("**쉬운 말로")), None)
    head = cells[0]
    # 칸 뜻 → 몇째 칸 — 화면이 번호를 박지 않고 이름으로 찾게(12-07 · 코딩 기본 표에 「어디서 왔나」 칸이 앞에 들어 번호가 밀림)
    cols = {}
    for key, words in COL_KEYS:
        cols[key] = next((i for i, h in enumerate(head) if any(h.startswith(w) for w in words)), None)
    return {"plain": plain, "head": head, "cols": cols, "rows": cells[2:]}, None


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
                if l.lstrip(" -").startswith("**") and key in clean(l):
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
        if not kids:
            body.append(l)
    return {"file": rel, "title": raw, "body": "\n".join(body).strip("\n"), "children": kids}, line, None


def build():
    lines = open(DOC, encoding="utf-8").read().splitlines()
    files = {}
    for _h, rel in RULE_FILES:
        try:
            files[rel] = open(os.path.join(ROOT, rel), encoding="utf-8").read().splitlines()
        except OSError:
            pass
    heads = headings(files)
    docs, why, sections, miss = {}, {}, {}, 0
    for _bid, name in branches():
        if name is None:
            continue
        docs[name], w = pull(lines, name)
        if w:
            why[name] = w
            continue
        d = docs[name]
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
    sources = []
    for rel, ls in files.items():
        for i, l in enumerate(ls):
            t = l.lstrip(" -")
            bare = t[2:] if t.startswith("**") else t          # 굵은 꼴 · 맨 꼴 둘 다(「일은 셋으로 가른다」 은 맨 꼴)
            if any(bare.startswith(h) for h in SOURCE_HEADS):
                own = max((h for h in heads if h[0] == rel and h[1] < i), key=lambda h: h[1], default=None)
                sources.append({"file": rel, "section": own[3] if own else None, "text": t.strip()})
    body = json.dumps({"source": "CLAUDE.md", "docs": docs, "sections": sections, "sources": sources}, ensure_ascii=False, indent=1)
    text = ("/* tools/rulebook-extract.py 가 룰 문서(CLAUDE.md)에서 뽑는다 — 손으로 고치지 않는다 · 룰 문서를 고쳤으면 다시 뽑는다 */\n"
            "const RULEBOOK_DOCS = " + body + ";\n")
    return text, docs, why


def main():
    try:
        text, docs, why = build()
    except Exception as e:
        print("못 셈 — %s" % e)
        return 2
    old = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else None
    summary = "절 %d · 표 뽑음 %d · 못 뽑음 %d · 본문 이은 가리킴 %d · 못 이음 %d%s" % (
        len(docs), sum(1 for v in docs.values() if v), len(why),
        sum(1 for v in docs.values() if v for r in v.get("refs", []) for x in r if x["id"]), getattr(build, "miss", 0),
        (" (" + ", ".join("%s: %s" % kv for kv in why.items()) + ")") if why else "")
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
