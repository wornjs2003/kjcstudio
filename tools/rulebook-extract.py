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
    return {"plain": plain, "head": cells[0], "rows": cells[2:]}, None


def build():
    lines = open(DOC, encoding="utf-8").read().splitlines()
    docs, why = {}, {}
    for _bid, name in branches():
        if name is None:
            continue
        docs[name], w = pull(lines, name)
        if w:
            why[name] = w
    body = json.dumps({"source": "CLAUDE.md", "docs": docs}, ensure_ascii=False, indent=1)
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
    summary = "절 %d · 표 뽑음 %d · 못 뽑음 %d%s" % (
        len(docs), sum(1 for v in docs.values() if v), len(why),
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
