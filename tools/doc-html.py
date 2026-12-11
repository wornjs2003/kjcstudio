#!/usr/bin/env python3
# 우리말 이름: 문서 화면 뽑기 도구
"""문서 md → 홈페이지 꼴 html — 「문서는 결론부터 짧게 쓴다」 7번(.claude/rules/doc-writing.md).

    python3 tools/doc-html.py <문서.md> [<내보낼.html>]     내보낼 곳을 안 주면 같은 이름 .html

색 · 글자 · 모서리는 theme.css · parts.css 값만 · 「## 」 절마다 접기 · 「근거」 절은 접힌 채.
간격은 단계 변수가 아직 없어 이 파일 안 숫자 — 정해지면 바꾼다.
"""
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import html, re

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return t

def table(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    head, body = cells[0], [c for c in cells[2:]]
    h = "<table class='ui-table doc-table'><thead><tr>" + "".join("<th>%s</th>" % inline(c) for c in head) + "</tr></thead><tbody>"
    h += "".join("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>" for r in body)
    return h + "</tbody></table>"

SUB = re.compile(r"^ {2,4}- ")   # 아래 단 목록 줄 — md 에서 두 칸(번호 목록 아래는 세 칸)까지


def block(lines):
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        if l.strip().startswith("```"):          # 코드 덩어리 — 고정 폭 · 들여쓰기 그대로 · 안의 「#」 · 「-」 를 꼴로 안 읽는다
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("```"): j += 1
            out.append("<pre class='doc-pre'>%s</pre>" % html.escape("\n".join(lines[i + 1:j]), quote=False)); i = j + 1; continue
        if not l.strip() or l.strip() == "---" or l.strip().startswith("<!--"):
            i += 1; continue
        if l.startswith("|"):
            j = i
            while j < len(lines) and lines[j].startswith("|"): j += 1
            out.append(table(lines[i:j])); i = j; continue
        for head, tag in ((r"- ", "ul"), (r"\d+\. ", "ol")):
            if not re.match(head, l):
                continue
            # 목록 한 단 + 그 아래 한 단(룰 8번) — 줄 앞 두 칸 이상 「- 」 는 바로 위 항목 안의 아래 단으로 그린다(전에는 한 단으로 눌렀다 · 12-09)
            j = i; items = []
            while j < len(lines) and (re.match(head, lines[j]) or (items and SUB.match(lines[j]))):
                if SUB.match(lines[j]):
                    items[-1][1].append("<li>%s</li>" % inline(SUB.sub("", lines[j])))
                else:
                    items.append([inline(re.sub("^" + head, "", lines[j])), []])
                j += 1
            out.append("<%s>%s</%s>" % (tag, "".join("<li>%s%s</li>" % (t, "<ul>%s</ul>" % "".join(sub) if sub else "") for t, sub in items), tag))
            i = j
            break
        else:
            out.append("<p>%s</p>" % inline(l)); i += 1
        continue
    return "".join(out)

if len(sys.argv) < 2:
    sys.exit(__doc__)
# 보여 드리기 전 문턱 — 문서 쓰기 룰 검사(tools/doc-check.py)를 지나야 뽑는다(2026-12-09 재권님 「룰문서를 참조해서 한게 아니면 … 근본적인 원인을 고쳐」)
# 걸리면 html 을 안 쓰고 멈춘다 — 낡은 html 이 남아 그것을 띄우지 않게 지운다
import importlib.util, os
_spec = importlib.util.spec_from_file_location("doc_check", os.path.join(os.path.dirname(os.path.abspath(__file__)), "doc-check.py"))
_dc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_dc)
_block, _warn = _dc.check(open(sys.argv[1], encoding="utf-8").read())
for _x in _block + _warn:
    print("·", _x)
if _block:
    _stale = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1].rsplit(".", 1)[0] + ".html"
    if os.path.exists(_stale):
        os.remove(_stale)
    print("안 뽑음 — 문서 쓰기 룰(`.claude/rules/doc-writing.md`)대로 고친 뒤 다시 뽑으십시오 · 예시 `.claude/참고/문서-예시.md`")
    sys.exit(1)
src = open(sys.argv[1], encoding="utf-8").read().splitlines()
out_path = sys.argv[2] if len(sys.argv) > 2 else sys.argv[1].rsplit(".", 1)[0] + ".html"
title = src[0].lstrip("# ").strip()
parts, cur, name = [], [], None
fence = False
for l in src[1:]:
    if l.strip().startswith("```"):
        fence = not fence
    if l.startswith("## ") and not fence:            # 코드 덩어리 안 「## 」 는 절이 아니다
        parts.append((name, cur)); name, cur = l[3:].strip(), []
    else:
        cur.append(l)
parts.append((name, cur))
body = ""
for name, lines in parts:
    if name is None:
        body += "<section class='ui-card doc-top'>%s</section>" % block(lines)
    else:
        closed = name.startswith("근거")
        body += "<details class='ui-card doc-fold'%s><summary>%s</summary><div class='doc-body'>%s</div></details>" % ("" if closed else " open", inline(name), block(lines))
page = """<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title>
<link rel="stylesheet" href="/assets/css/theme.css"><link rel="stylesheet" href="/assets/css/base.css"><link rel="stylesheet" href="/assets/css/parts.css">
<style>
body{background:var(--bg);color:var(--text-primary);margin:0}
.doc{max-width:860px;margin:0 auto;padding:32px 16px;display:flex;flex-direction:column;gap:12px}
.doc h1{font-size:var(--kh-fs-xl);margin:0 0 4px}
.doc-top,.doc-fold{padding:16px 20px}
.doc-fold summary{cursor:pointer;font-size:var(--kh-fs-lg);font-weight:600}
.doc-body{margin-top:10px}
.doc p,.doc li{font-size:var(--kh-fs-lg);line-height:1.7;color:var(--text-secondary)}
.doc p{margin:6px 0}
.doc ul,.doc ol{margin:4px 0;padding-left:24px}   /* 목록은 머리 글보다 한 단 들어가 보이고 기호가 카드 글 칸 밖으로 안 나간다(문서 룰 8번 · 12-09) */
.doc li ul{margin:2px 0;padding-left:20px}             /* 아래 단은 한 단 더 */
.doc strong{color:var(--text-primary)}
.doc-table td,.doc-table th{padding:6px 8px;border-bottom:1px solid var(--border)}
.doc-pre{font-family:ui-monospace,Menlo,monospace;font-size:var(--kh-fs-md);line-height:1.6;background:var(--bg-surface);border-radius:var(--kh-radius-md);padding:12px 14px;overflow-x:auto;white-space:pre;color:var(--text-primary)}
.doc code{font-size:var(--kh-fs-md);background:var(--bg-surface);border-radius:var(--kh-radius-sm);padding:1px 6px}
</style></head><body><main class="doc"><h1>%s</h1>%s</main></body></html>""" % (html.escape(title), inline(title), body)
open(out_path, "w", encoding="utf-8").write(page)
print("씀", out_path)
