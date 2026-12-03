#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""룰 책(.claude/rulebook)을 카드 하나로 타고 내려가 걸린 룰과 「끝 확인」 물음을 낸다 — 시범판(2026-12-03).

재권님 「목차를 더 세분화 해서 만들어서 업무를 받으면 타고타고 내려가서 관련된 룰을 다 체크하도록」 → 안에 「응 만들어」(12-03 · 개념정의 창).

    python3 tools/rule-walk.py "<카드 제목 일부>"            보드(8765)에서 카드를 읽어 갈래 · 고친 파일 · 낱말로 내려감
    python3 tools/rule-walk.py --tag 화면 --files a.js b.css --words 단타 칩     카드 없이 시험

고친 파일 — 카드 「files」 칸 + 메모의 「커밋 <해시>」 줄마다 `git show --name-only`.
낱말 — 카드 제목만(메모는 세션 이름 · 인용이 섞여 너무 넓다).
가지 조건 — 각 목차 파일의 ```가지 블록 한 줄 「파일 | 조건 | 설명」. 조건은 「 · 」 로 이은 칸 중 하나라도 맞으면 내려감:
  늘 · 갈래=a|b · 경로=글로브|글로브 · 낱말=a|b
안 내려간 가지도 제목과 까닭을 함께 낸다 — 「없다」 와 「안 봤다」 를 가르려고.
종료 0 · 카드를 못 찾거나 보드를 못 읽으면 2(「못 셈」).
"""
import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOK = os.path.join(ROOT, ".claude", "rulebook")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def card_inputs(q):
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("board_card", os.path.join(ROOT, "tools", "board-card.py"))
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    doc, _ = b.read()
    hits = [t for t in b.tasks(doc) if q in (t.get("text") or "")]
    if len(hits) != 1:
        return None, ("카드 못 찾음 — 제목 일부를 다시 보십시오" if not hits else "카드 %d개 걸림 — 제목을 더 좁히십시오" % len(hits))
    t = hits[0]
    memo = t.get("memo") or ""
    memo = "\n".join(memo) if isinstance(memo, list) else str(memo)
    files = list(t.get("files") or [])
    for h in re.findall(r"커밋 ([0-9a-f]{7,12})", memo):
        try:
            out = subprocess.run(["git", "-C", ROOT, "show", "--name-only", "--format=", h],
                                 capture_output=True, text=True, timeout=5).stdout
            files += [x for x in out.splitlines() if x.strip()]
        except Exception:
            pass
    return {"title": t.get("text") or "", "tag": t.get("tag") or "", "files": sorted(set(files)),
            "words": t.get("text") or ""}, None   # 낱말은 제목만 — 메모 전부를 보면 세션 이름 · 인용에 걸려 다 내려감(12-03 시범)


def branches(path):
    try:
        txt = open(path, encoding="utf-8").read()
    except OSError:
        return []
    m = re.search(r"```가지\n(.*?)```", txt, re.S)
    out = []
    for line in (m.group(1).splitlines() if m else []):
        parts = [p.strip() for p in line.split(" | ")]   # 칸 사이는 앞뒤 띄운 「 | 」 · 조건 안 「또는」 은 붙인 「|」
        if len(parts) >= 3:
            out.append([parts[0], " | ".join(parts[1:-1]), parts[-1]])
    return out


def match(cond, inp):
    """조건 칸 중 맞은 것의 설명 | None."""
    for c in [x.strip() for x in cond.split(" · ")]:
        if c == "늘":
            return "늘"
        k, _, v = c.partition("=")
        alts = [a.strip() for a in v.split("|") if a.strip()]
        if k == "갈래" and inp["tag"] in alts:
            return "갈래 " + inp["tag"]
        if k == "경로":
            for f in inp["files"]:
                for g in alts:
                    if fnmatch.fnmatch(f, g):
                        return "경로 " + f
        if k == "낱말":
            for a in alts:
                if a in inp["words"]:
                    return "낱말 " + a
    return None


def rules(path):
    txt = open(path, encoding="utf-8").read()
    st = re.search(r"상태: (.*)", txt)
    rs = []
    for m in re.finditer(r"^### (\S+) (.*?)\n(.*?)(?=^### |\Z)", txt, re.S | re.M):
        q = re.search(r"- 끝 확인: (.*)", m.group(3))
        c = re.search(r"- 검사: (.*)", m.group(3))
        rs.append((m.group(1), m.group(2).strip(), (c.group(1) if c else "").strip(), (q.group(1) if q else "").strip()))
    olds = len(re.findall(r"^- .*「", txt.split("## 옛 자리")[1], re.M)) if "## 옛 자리" in txt else 0
    return (st.group(1).strip() if st else ""), rs, olds


def walk(inp):
    lines, got = [], []

    def go(idx, depth):
        base = os.path.dirname(idx)
        for f, cond, desc in branches(idx):
            p = os.path.join(base, f)
            why = match(cond, inp)
            pad = "  " * depth
            if not why:
                lines.append("%s·  %s — 안 내려감(조건 %s)" % (pad, f, cond))
                continue
            lines.append("%s✓ %s — %s · 까닭: %s" % (pad, f, desc, why))
            if f.endswith("00-목차.md"):
                go(p, depth + 1)
            else:
                got.append(p)
    go(os.path.join(BOOK, "00-목차.md"), 0)
    return lines, got


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("card", nargs="?")
    ap.add_argument("--tag", default="")
    ap.add_argument("--files", nargs="*", default=[])
    ap.add_argument("--words", nargs="*", default=[])
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.card:
        try:
            inp, err = card_inputs(a.card)
        except Exception as e:
            print("못 셈 — 보드를 못 읽음(%s)" % type(e).__name__)
            return 2
        if err:
            print("못 셈 — " + err)
            return 2
    else:
        inp = {"title": "(시험)", "tag": a.tag, "files": a.files, "words": " ".join(a.words)}
    lines, got = walk(inp)
    out = []
    for p in got:
        st, rs, olds = rules(p)
        out.append({"file": os.path.relpath(p, BOOK), "state": st, "rules": rs, "olds": olds})
    if a.json:
        print(json.dumps({"input": {k: inp[k] for k in ("title", "tag", "files")}, "walk": lines, "leaves": out}, ensure_ascii=False))
        return 0
    print("카드: %s\n갈래: %s · 고친 파일 %d개\n" % (inp["title"][:70], inp["tag"] or "(없음)", len(inp["files"])))
    print("── 타고 내려감 ──")
    print("\n".join(lines))
    print("\n── 걸린 룰 · 끝 확인 ──")
    for o in out:
        if o["rules"]:
            print("■ %s" % o["file"])
            for rid, name, chk, q in o["rules"]:
                print("  [%s] %s  (검사: %s)\n      끝 확인: %s" % (rid, name, chk.split(" — ")[0], q))
        else:
            print("■ %s — 아직 안 채움 · 옛 절 %d개(옮기면 여기 룰이 뜸)" % (o["file"], o["olds"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
