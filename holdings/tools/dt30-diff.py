#!/usr/bin/env python3
"""단타 판 전후 견줌 — 고치기 전 코드와 고친 코드로 같은 DB 사본의 판을 셈해 차례 · 산 종목 · 산 값 · 칩 시각을 줄마다 대 본다.

재권님 「가」(12-01 12:3x · 작업우선순위 창) → 「만들어」(개발3 창). 룰 「단타 판 차례 · 산 종목을 바꿀 수 있는 고침은 올리기 전에
전후 판을 대 보고, 무엇이 어떻게 바뀌는지 재권님께 보인 뒤 올린다」(CLAUDE.md · 11-30)의 「만들 것 — 전후 판 견줌 도구」.
절차는 qa · 개발2 가 12-01 손으로 한 사본 견줌 그대로(git archive 두 폴더 · 사본 DB 읽기 전용 · 룰 문서는 개발 서버 파일 복사).

    python3 holdings/tools/dt30-diff.py                         전 main · 후 이 폴더 작업 트리(커밋 전 고침 포함) · 오늘 + 지난 판 셋
    python3 holdings/tools/dt30-diff.py --before main --after w-dev2 --days 20261127,20261119
    python3 holdings/tools/dt30-diff.py --db <사본.db>           떠 둔 사본을 다시 씀(안 주면 개발 DB 를 읽기 전용으로 VACUUM INTO · 몇 분)

하는 일
  ① 전 · 후 코드를 임시 폴더 둘에 따로 푼다(git archive <ref> holdings) — 후가 「.」 이면 HEAD 위에 이 폴더의 고친 · 새 파일을 얹는다
  ② 두 폴더 holdings/data/docs 에 개발 서버 문서(룰 문서 · 감시 목록 · 장 시각 …)를 복사 — 둘이 같은 룰로 셈한다 · 개발 문서에는 안 쓴다
  ③ 두 서버를 빈 포트에 띄운다 — KJC_DB_READONLY=1(사본을 읽기만) · KIS 는 8765 로 넘김(직접 안 부름) · 포트가 8765 가 아니라 알림 안 나감 ·
     KJC_BOARD_UPSTREAM 안 줌(룰 문서는 그 폴더 파일) · KJC_DOCS_GIT=0
  ④ 날마다 /api/kis/dt30?day= 를 두 서버에서 같은 때 받아 견준다 — 차례(buyRule.order · full 종목 순서) · 줄마다 산 값(buy930 px · at · rank) · 칩 시각(chipAt)
     두 셈을 따로 잰다 — 「판 값」(서버 파이썬이 낸 판) 과, 어느 폴더에 단타 셈 한 벌(holdings/js/dt30-calc.js)이 있으면 「셈 파일」(node 로 돌린 결과)
     결과도 둘로 따로 낸다 · 한 셈만 바뀌고 다른 셈은 0 인 날은 「두 셈이 갈림」 으로 알린다 — 서버 파이썬만 고친 커밋이 셈 파일 0 으로 숨던 구멍(개발1 12-02 · 재권님 「응」 12-03)

단타 셈 한 벌 — 재권님 「다」(12-01 15:0x 토론 창 · 셈 코드는 자바스크립트 한 벌을 화면과 서버가 함께) · 자리 홀딩스 폴더(15:4x 「응 맞아」) ·
견줌 도구도 그 셈을 재게 「맞아」(12-01 개발3 창). 셈 파일은 개발2 · 입력 · 결과 꼴은 개발2 가 정함(12-02 칸 이름 알림 → 재권님 「응」).
  그 폴더 서버의 셈 재료(/api/kis/dt30-calc-input?day=)를 그대로 calc(input) 에 넣는다(node)
  → 결과 { order, full, rest, rows:{종목:{buyPx, buyAt, buyRank, chipAt, comboAt, comboKey, upAvg, comboN}}, unsupported } — unsupported 면 그날 못 잼
  파이썬 쪽은 조합으로 사는 날 meta.buyRule.full[] · rest[] 의 px · at · combo 가 산 값(buy930 은 칩 개수 셈) · 파는 값 · 손익은 셈 파일에 아직 없음
  전 폴더에 셈 파일이 없으면(셈을 처음 옮기는 고침) 전은 파이썬 판 값 · 후는 JS 셈 → 「옮겨도 판이 같은가」 가 줄마다 나온다
  파는 값 · 판 시각 · 손익은 두 쪽 다 JS 셈일 때만 견준다(파이썬 판에는 그 칸이 없다) · node 가 없거나 셈이 죽으면 그날 그 셈은 「못 잼」(판 값 셈은 그대로 잼)
  ⑤ 서버를 끄고 임시 폴더를 지운다(--db 로 준 사본은 안 지움 · --keep-db 면 새로 뜬 사본도 남김)

개발 DB · 개발 서버 문서는 읽기만 한다(스킬 main-guard). 「같다」 = 차례는 종목 코드 순서 그대로 · 값은 글자 그대로.
종료 0 바뀐 줄 0 · 1 바뀐 줄 있음 · 2 못 잼(서버가 안 뜸 · 판을 못 받음) — 「0」 과 「못 잼」 을 가른다.
"""
import argparse
import ast
import concurrent.futures as cf
import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True).stdout.strip()
DEV = "/Users/kjc/work/KJCStudio"                  # 개발 폴더 — DB · 문서 · 비밀 파일을 읽기만
DEV_DB = os.path.join(DEV, "holdings", "market.db")
DEV_DOCS = os.path.join(DEV, "holdings", "data", "docs")
DEV_SECRETS = os.path.join(DEV, "holdings", "secrets.json")
PORTS = range(8790, 8800)                          # 견줌 서버 자리 — 이 안의 빈 포트 둘(세션 · 개발 · 메인 포트 밖)
UP_WAIT = 120                                      # 서버가 뜨기를 기다리는 초
READ_WAIT = 900                                    # 판 한 날 받기를 기다리는 초 — 뜬 직후 첫 셈은 수십 초(qa 잼)
DAYS_DEFAULT = 3                                   # --days 를 안 주면 오늘 + 지난 판 몇 날
FULL_SHOW = 10                                     # 조합 종목(full)이 갈릴 때 앞 몇 종목만 보이나
SKIP = (".db", ".db-wal", ".db-shm", ".log")       # 후 작업 트리에서 얹지 않는 파일
CALC = os.path.join("holdings", "js", "dt30-calc.js")   # 단타 셈 한 벌(개발2) — 그 폴더에 있으면 node 로 돌려 견줌 · 없으면 파이썬 판 값
NODE = shutil.which("node") or "/opt/homebrew/bin/node"
NODE_WAIT = 300                                    # 셈 한 날을 기다리는 초
RUNNER = r"""
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";
const a = JSON.parse(readFileSync(0, "utf8"));
const m = await import(pathToFileURL(a.file).href);
if (typeof m.calc !== "function") throw new Error("calc 함수 없음");
process.stdout.write(JSON.stringify(await m.calc(a.input)));
"""


def sh(*a, **k):
    return subprocess.run(list(a), check=True, capture_output=True, text=True, cwd=REPO, **k).stdout


def unpack(ref, dest):
    """ref 의 holdings 를 dest 에 푼다 · ref 가 「.」 이면 HEAD 위에 작업 트리의 고친 · 새 · 지운 파일을 얹는다 → 쓴 커밋 이름."""
    os.makedirs(dest)
    base = "HEAD" if ref == "." else ref
    ar = subprocess.run(["git", "archive", base, "holdings"], cwd=REPO, capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", dest], input=ar, check=True)
    name = sh("git", "rev-parse", "--short", base).strip()
    if ref != ".":
        return "%s(%s)" % (ref, name)
    n = 0
    for line in sh("git", "status", "--porcelain", "--untracked-files=all", "--", "holdings/").splitlines():
        st, p = line[:2], line[3:].split(" -> ")[-1].strip('"')
        if p.endswith(SKIP) or "/logs/" in p:
            continue
        dst = os.path.join(dest, p)
        if "D" in st:
            if os.path.exists(dst):
                os.remove(dst)
        elif os.path.isfile(os.path.join(REPO, p)):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(os.path.join(REPO, p), dst)
        else:
            continue
        n += 1
    return "작업 트리(%s + 고친 파일 %d)" % (name, n)


def put_docs(dest):
    """개발 서버 문서(맨 위 json · history 빼고)를 그 폴더 holdings/data/docs 에 복사 — 두 서버가 같은 룰 문서로 셈."""
    d = os.path.join(dest, "holdings", "data", "docs")
    os.makedirs(d, exist_ok=True)
    n = 0
    for f in os.listdir(DEV_DOCS):
        if f.endswith(".json") and os.path.isfile(os.path.join(DEV_DOCS, f)):
            shutil.copy2(os.path.join(DEV_DOCS, f), os.path.join(d, f))
            n += 1
    return n


def make_db(path):
    """개발 DB 를 읽기 전용으로 열어 VACUUM INTO — 쓰는 서버(8765)와 겹쳐도 한 때의 모습 하나."""
    src = sqlite3.connect("file:%s?mode=ro" % DEV_DB, uri=True, timeout=60)
    try:
        src.execute("VACUUM INTO ?", (path,))
    finally:
        src.close()


def free_ports(n):
    got = []
    for p in PORTS:
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                got.append(p)
        if len(got) == n:
            return got
    raise SystemExit("못 잼 — %d~%d 에 빈 포트가 %d 개 없음" % (PORTS[0], PORTS[-1], n))


def start(dest, port, db, log):
    env = dict(os.environ, KJC_DB_PATH=db, KJC_DB_READONLY="1", KJC_KIS_UPSTREAM="http://127.0.0.1:8765",
               KJC_DOCS_GIT="0", KJC_SECRETS=DEV_SECRETS)
    for k in ("KJC_BOARD_UPSTREAM", "KJC_ROLE"):
        env.pop(k, None)
    return subprocess.Popen([sys.executable, "-u", "server/kis_proxy.py", "--port", str(port), "--slow"],
                            cwd=os.path.join(dest, "holdings"), env=env, stdout=log, stderr=subprocess.STDOUT)


def get(port, path, timeout):
    path = path if path.startswith("/") else "/api/kis/" + path      # 「/」 로 시작하면 그대로(룰 문서 /api/board/doc/…)
    return json.loads(urllib.request.urlopen("http://127.0.0.1:%d%s" % (port, path), timeout=timeout).read())


def wait_up(port, proc):
    t = time.time()
    while time.time() - t < UP_WAIT:
        if proc.poll() is not None:
            return False
        try:
            if get(port, "health", 3).get("ok"):
                return True
        except Exception:
            pass
        time.sleep(1)
    return False


def board(port, day):
    j = get(port, "dt30?day=%s" % day, READ_WAIT)
    return j.get("data") if j.get("ok") else None


KEYS = ("산 값", "산 시각", "산 차례", "칩 시각", "조합", "조합 된 때", "승률 평균", "묶음 수")   # 종목마다 견주는 칸 — 파이썬 판 · JS 셈 둘 다 이 이름으로 맞춤
hm5 = lambda v: str(v)[:5] if v else None                                          # 「HH:MM」 까지만 — 조합 된 때는 쪽마다 초가 붙기도 함


def facts(b):
    """판 → (차례 종목 목록, full 종목 목록, rest 종목 목록, {종목: KEYS 칸}).
    조합으로 사는 날(meta.buyRule.combo)은 full[] · rest[] 의 px · at · combo 가 산 값이다 — 줄의 buy930 은 칩 개수 셈(개발2 12-02)."""
    br = (b.get("meta") or {}).get("buyRule") or {}
    codes = lambda x: [r.get("code") if isinstance(r, dict) else r for r in (x or [])]
    rows = {}
    for r in (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or []):
        bo = r.get("buy930") or {}
        rows[r.get("code")] = {"이름": r.get("name"), "산 값": bo.get("px"), "산 시각": bo.get("at"), "산 차례": bo.get("rank"),
                               "칩 시각": r.get("chipAt") or {}, "조합": None, "조합 된 때": None, "승률 평균": None, "묶음 수": None}
    if br.get("combo") and (br.get("full") or br.get("rest")):
        rows = {}                            # 조합으로 사는 날 — 산 줄(full) · 아래 칸(rest)만 견줌(JS 셈 rows 와 같은 범위)
        for i, x in enumerate(br.get("full") or [], 1):
            rows.setdefault(x.get("code"), {"이름": x.get("name"), "칩 시각": {}}).update(
                {"산 값": x.get("px"), "산 시각": x.get("at"), "산 차례": i, "조합": x.get("combo"),
                 "조합 된 때": hm5(x.get("chipAt")), "승률 평균": x.get("upAvg"), "묶음 수": x.get("comboN")})
        for x in br.get("rest") or []:       # 아래 칸 — 보기만 · 산 값 없음(JS 셈과 같은 꼴)
            rows.setdefault(x.get("code"), {"이름": x.get("name"), "칩 시각": {}}).update(
                {"산 값": None, "산 시각": None, "산 차례": None, "조합": x.get("combo"),
                 "조합 된 때": hm5(x.get("chipAt")), "승률 평균": None, "묶음 수": None})
    return codes(br.get("order")), codes(br.get("full")), codes(br.get("rest")), rows


def calc_input(port, day):
    """그 폴더 서버의 셈 재료(/api/kis/dt30-calc-input · 개발2 12-02)를 그대로 — 서버는 읽기만(판을 다시 짓지 않음)."""
    j = get(port, "dt30-calc-input?day=%s" % day, READ_WAIT)
    if not j.get("ok") or not j.get("data"):
        raise RuntimeError("셈 재료 못 받음 — %s" % (j.get("error") or "그날 판 없음"))
    return j["data"]


def run_calc(tmp, side_dir, inp):
    """그 폴더 셈 파일을 node 로 돌림 → 결과 dict · 죽으면 RuntimeError(못 잼)."""
    runner = os.path.join(tmp, "runner.mjs")
    if not os.path.exists(runner):
        open(runner, "w", encoding="utf-8").write(RUNNER)
    r = subprocess.run([NODE, runner], input=json.dumps({"file": os.path.join(side_dir, CALC), "input": inp}),
                       capture_output=True, text=True, timeout=NODE_WAIT, cwd=tmp)
    if r.returncode:
        ls = r.stderr.strip().splitlines() or ["?"]
        raise RuntimeError("셈 파일이 죽음 — " + next((x for x in ls if re.match(r"\s*\w*Error\b", x)), ls[-1]).strip()[:200])   # 마지막 줄은 node 판 이름이라 오류 줄을 고름
    return json.loads(r.stdout)


def js_facts(out, b):
    """셈 파일 결과 → facts 꼴(이름은 판 줄에서) · unsupported 면 그날 못 잼(빈 차례로 안 냄 · 개발2 12-02).
    파는 값 · 손익은 셈 파일에 아직 없음 — 생기면 KEYS 에 더함."""
    if out.get("unsupported"):
        raise RuntimeError("셈 파일이 아직 안 옮긴 날 — %s" % out["unsupported"])
    names = {r.get("code"): r.get("name") for r in (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or [])}
    rows = {}
    for c, v in (out.get("rows") or {}).items():
        rows[c] = {"이름": names.get(c), "산 값": v.get("buyPx"), "산 시각": v.get("buyAt"), "산 차례": v.get("buyRank"),
                   "칩 시각": v.get("chipAt") or {}, "조합": v.get("comboKey"), "조합 된 때": hm5(v.get("comboAt")),
                   "승률 평균": v.get("upAvg"), "묶음 수": v.get("comboN")}
    return list(out.get("order") or []), list(out.get("full") or []), list(out.get("rest") or []), rows


def _fns(path):
    """dt30.py → ({함수 이름: 소스}, {함수 이름: 부르는 함수 이름들}, 맨 위 상수 소스)."""
    try:
        src = open(path, encoding="utf-8").read()
    except OSError:
        return {}, {}, ""
    t = ast.parse(src)
    fn = {n.name: n for n in t.body if isinstance(n, ast.FunctionDef)}
    body = {k: ast.get_source_segment(src, v) for k, v in fn.items()}
    calls = {k: {c.func.id for c in ast.walk(v) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in fn}
             for k, v in fn.items()}
    top = "\n".join(ast.get_source_segment(src, n) or "" for n in t.body if isinstance(n, (ast.Assign, ast.AnnAssign)))
    return body, calls, top


def _reach(calls, roots):
    seen, st = set(roots), list(roots)
    while st:
        for y in calls.get(st.pop(), ()):
            if y not in seen:
                seen.add(y)
                st.append(y)
    return seen


def paths(ea, eb):
    """바뀐 dt30.py 함수를 읽는 길 · 판 짓는 길로 가른다 — 이름을 박지 않고 셈한다:
    읽는 길 = 주소가 부르는 board 가 닿는 함수 · 짓는 길 = 판을 저장하는 _store 를 부르는 함수가 닿는 함수.
    → (짓는 길에만 있는 바뀐 함수, 두 길 다, 읽는 길에만, 어느 길에도 안 닿음, 맨 위 상수 바뀜, dt30.py 밖 서버 파일 바뀜)."""
    pa = os.path.join(ea, "holdings", "server", "dt30.py")
    pb = os.path.join(eb, "holdings", "server", "dt30.py")
    ba, ca, ta = _fns(pa)
    bb, cb, tb = _fns(pb)
    calls = {k: ca.get(k, set()) | cb.get(k, set()) for k in set(ca) | set(cb)}
    changed = {k for k in set(ba) | set(bb) if ba.get(k) != bb.get(k)}
    read = _reach(calls, ["board"])
    build = _reach(calls, [k for k, v in calls.items() if "_store" in v])
    only_b = sorted(k for k in changed if k in build and k not in read)
    both = sorted(k for k in changed if k in build and k in read)
    only_r = sorted(k for k in changed if k in read and k not in build)
    none = sorted(k for k in changed if k not in read and k not in build)
    other = []
    sa, sb = os.path.join(ea, "holdings", "server"), os.path.join(eb, "holdings", "server")
    for f in sorted(set(os.listdir(sa)) | set(os.listdir(sb))):
        if f.endswith(".py") and f != "dt30.py":
            x, y = os.path.join(sa, f), os.path.join(sb, f)
            if not (os.path.exists(x) and os.path.exists(y) and open(x, "rb").read() == open(y, "rb").read()):
                other.append(f)
    return only_b, both, only_r, none, ta != tb, other


def show(v):
    if isinstance(v, dict):
        return "{%s}" % ", ".join("%s %s" % kv for kv in sorted(v.items())) if v else "없음"
    if isinstance(v, list):
        return " → ".join(map(str, v)) if v else "없음"
    return "없음" if v is None else str(v)


def compare(day, a, b, ja=None, jb=None):
    """→ 바뀐 줄 글 목록 · ja · jb 는 그쪽 셈 파일 결과(없으면 판 값)."""
    oa, fa, sa, ra = js_facts(ja, a) if ja is not None else facts(a)
    ob, fb, sb, rb = js_facts(jb, b) if jb is not None else facts(b)
    keys = KEYS if (ja is None) == (jb is None) else tuple(k for k in KEYS if k != "칩 시각")
    # 칩 시각은 쪽마다 뜻이 다름 — 파이썬 판은 줄의 칩 처음 붙은 분 · JS 셈은 그 조합 칩의 시각(초까지) · 한쪽만 JS 면 안 견줌
    out = []
    nm = lambda cs: ["%s %s" % (c, ((ra.get(c) or rb.get(c) or {}).get("이름") or "")) for c in cs]
    if oa != ob:
        out.append("  사는 차례   %s\n           → %s" % (show(nm(oa)), show(nm(ob))))
    if fa != fb:
        k = next((i for i, (x, y) in enumerate(zip(fa, fb)) if x != y), min(len(fa), len(fb)))
        out.append("  조합 종목(full)   %d개 → %d개 · %d번째부터 다름 · 앞 %d   %s\n                                        → %s"
                   % (len(fa), len(fb), k + 1, FULL_SHOW, show(nm(fa[:FULL_SHOW])), show(nm(fb[:FULL_SHOW]))))
    if sa != sb:
        out.append("  아래 칸(rest)   %d개 → %d개   %s\n                    → %s" % (len(sa), len(sb), show(nm(sa[:FULL_SHOW])), show(nm(sb[:FULL_SHOW]))))
    for c in sorted(set(ra) | set(rb), key=str):
        x, y = ra.get(c), rb.get(c)
        nm = (x or y or {}).get("이름") or ""
        if x is None or y is None:
            out.append("  %s %s   판 줄 %s → %s" % (c, nm, "있음" if x else "없음", "있음" if y else "없음"))
            continue
        for k in keys:
            if x[k] != y[k]:
                out.append("  %s %s   %s %s → %s" % (c, nm, k, show(x[k]), show(y[k])))
    return out


def main():
    ap = argparse.ArgumentParser(description="단타 판 전후 견줌")
    ap.add_argument("--before", default="main", help="고치기 전 코드(가지 · 해시) — 기본 main")
    ap.add_argument("--after", default=".", help="고친 코드 — 기본 「.」(이 폴더 작업 트리 · 커밋 전 고침 포함)")
    ap.add_argument("--days", default="", help="YYYYMMDD 쉼표 목록 — 안 주면 오늘(최근) 판 + 지난 판 %d 날" % DAYS_DEFAULT)
    ap.add_argument("--db", default="", help="떠 둔 DB 사본 — 안 주면 개발 DB 를 읽기 전용으로 새로 뜸")
    ap.add_argument("--keep-db", action="store_true", help="새로 뜬 사본을 지우지 않고 경로를 알림")
    a = ap.parse_args()

    tmp = tempfile.mkdtemp(prefix="dt30-diff-")
    procs, logs, rc = [], [], 2
    try:
        t0 = time.time()
        ea, eb = os.path.join(tmp, "before"), os.path.join(tmp, "after")
        na, nb = unpack(a.before, ea), unpack(a.after, eb)
        nd = put_docs(ea), put_docs(eb)
        db = a.db
        if not db:
            db = os.path.join(tmp, "market.db")
            print("DB 사본 뜨는 중(개발 DB 읽기 전용 · 몇 분) …", flush=True)
            make_db(db)
        print("전  %s\n후  %s\n문서 %d개 복사 · DB %s(%.1fGB) · 준비 %.0f초" % (na, nb, nd[0], db, os.path.getsize(db) / 1e9, time.time() - t0), flush=True)
        only_b, both, only_r, none, top, other = paths(ea, eb)
        js = [os.path.exists(os.path.join(d, CALC)) for d in (ea, eb)]
        if any(js):
            print("셈 파일 셈 — 전 %s · 후 %s%s · 판 값 셈은 늘 함께" % tuple(["JS 셈(%s · node)" % CALC if x else "파이썬 판 값" for x in js] +
                                                 [" · 셈 파일 바뀜" if all(js) and open(os.path.join(ea, CALC), "rb").read() != open(os.path.join(eb, CALC), "rb").read() else ""]))
        else:
            print("셈 파일 셈 — 두 폴더에 %s 없음 · 판 값 셈만 잼" % CALC)
        if any(js) and not os.path.exists(NODE):
            print("셈 파일 셈 못 잼 — node 가 없음(%s) · 판 값 셈만 잼" % NODE)
        print("\n견주는 것 — 저장된 판을 읽을 때의 셈(사는 차례 · 산 값 · 칩 시각)뿐 · 판 짓는 셈(저장하기 전 셈 · 다시 짓기 · 장중 고리)은 못 봄"
              "(견줌 서버는 사본을 읽기만 · 개념정의 덧 12-01)")
        print("바뀐 줄 = 칸 하나 — 사는 차례 한 줄 · 조합 종목 한 줄 · 아래 칸 한 줄 · 종목마다 산 값 · 산 시각 · 산 차례 · 칩 시각 · 조합 · 조합 된 때 · 승률 평균 · 묶음 수 칸 하나씩(종목 수가 아님 · qa 덧 12-01)")
        print("dt30.py 바뀐 함수 — 짓는 길만 %s · 두 길 다 %s · 읽는 길만 %s · 어느 길에도 안 닿음 %s%s%s" % (
            ", ".join(only_b) or "없음", ", ".join(both) or "없음", ", ".join(only_r) or "없음", ", ".join(none) or "없음",
            " · 맨 위 상수 바뀜" if top else "", " · dt30.py 밖 서버 파일 바뀜 " + ", ".join(other) if other else ""), flush=True)
        if only_b:
            print("⚠ 판 짓는 길에만 쓰는 함수가 바뀜 — 이 견줌의 0 은 「안 바뀜」 이 아니라 「못 잼」(그 셈은 저장된 판을 다시 지어야 보임)")
        if both:
            print("⚠ 두 길에 다 쓰는 함수가 바뀜 — 읽는 셈 몫만 아래에 드러남 · 저장된 판은 옛 셈으로 지은 그대로")
        pa, pb = free_ports(2)
        for d, p in ((ea, pa), (eb, pb)):
            lg = open(os.path.join(tmp, "%d.log" % p), "w")
            logs.append(lg)
            procs.append(start(d, p, db, lg))
        if not all(wait_up(p, pr) for p, pr in ((pa, procs[0]), (pb, procs[1]))):
            print("못 잼 — 견줌 서버가 안 떴음")
            return 2
        days = [d.strip() for d in a.days.split(",") if d.strip()]
        if not days:
            ds = get(pa, "dt30", READ_WAIT).get("meta", {}).get("days") or []
            days = ds[:DAYS_DEFAULT + 1]
        if not days:
            print("못 잼 — 판 날짜 목록이 비었음")
            return 2
        tracks = [("판 값", False)] + ([("셈 파일", True)] if any(js) else [])   # 두 셈을 따로 잼 — 서버 파이썬만 고친 커밋이 JS 셈에서 0 으로 숨지 않게(개발1 12-02)
        tot = {n: 0 for n, _ in tracks}
        bad = {n: [] for n, _ in tracks}
        split = []                                                     # 한 셈은 바뀜 · 다른 셈은 0 인 날
        with cf.ThreadPoolExecutor(2) as ex:
            for d in days:
                t = time.time()
                fa, fb = ex.submit(board, pa, d), ex.submit(board, pb, d)   # 오늘 판은 같은 때 받아야 분이 안 갈림
                try:
                    A, B = fa.result(), fb.result()
                    if A is None or B is None:
                        raise RuntimeError("판 없음 %s" % ("전" if A is None else "후"))
                except Exception as e:
                    for n in bad:
                        bad[n].append("%s(%s)" % (d, str(e)[:120] or type(e).__name__))
                    continue
                got = {}
                for n, usejs in tracks:
                    try:
                        if usejs:
                            J = [run_calc(tmp, dd, calc_input(p, d)) if x else None for x, dd, p in zip(js, (ea, eb), (pa, pb))]
                            lines = compare(d, A, B, J[0], J[1])      # 셈 파일이 안 옮긴 날(unsupported)도 여기서 못 잼으로
                        else:
                            lines = compare(d, A, B)
                    except Exception as e:
                        bad[n].append("%s(%s)" % (d, str(e)[:120]))
                        print("\n%s · %s — 못 잼 — %s" % (d, n, str(e)[:120]))
                        continue
                    got[n] = len(lines)
                    tot[n] += len(lines)
                    print("\n%s · %s — 바뀐 줄 %d · %.1f초" % (d, n, len(lines), time.time() - t))
                    for ln in lines:
                        print(ln)
                if len(got) == 2 and (got["판 값"] == 0) != (got["셈 파일"] == 0):
                    split.append(d)
                    print("⚠ %s — 두 셈이 갈림(판 값 %d · 셈 파일 %d) — 한쪽 셈만 바뀐 고침 · 0 인 쪽을 「안 바뀜」 으로 읽지 않음" % (d, got["판 값"], got["셈 파일"]))
        print()
        for n, _ in tracks:
            ok = [d for d in days if not any(x.startswith(d) for x in bad[n])]
            print("합 · %s — 바뀐 줄 %d · 대 본 판 %s%s" % (n, tot[n], ",".join(ok) or "없음", " · 못 잼 " + ", ".join(bad[n]) if bad[n] else ""))
        if not any(js):
            print("합 · 셈 파일 — 못 잼(두 폴더에 %s 없음)" % CALC)
        if split:
            print("두 셈이 갈린 날 %s" % ",".join(split))
        total = sum(tot.values())
        anybad = any(bad.values())
        rc = 1 if total else (2 if anybad or only_b or both else 0)
        if rc == 2 and (only_b or both) and not anybad:
            print("종료 2(못 잼) — 바뀐 줄은 0 이지만 판 짓는 길에 쓰는 함수가 바뀜(저장된 판은 옛 셈 그대로 · 창구 덧 12-01)")
        return rc
    finally:
        for pr in procs:
            pr.terminate()
        for pr in procs:
            try:
                pr.wait(10)
            except Exception:
                pr.kill()
        for lg in logs:
            lg.close()
        if rc == 2:
            if not a.db and not a.keep_db and os.path.exists(os.path.join(tmp, "market.db")):
                os.remove(os.path.join(tmp, "market.db"))
            print("견줌 서버 기록은 %s 에 남김" % tmp)
        if rc != 2 and a.keep_db and not a.db:
            keep = os.path.join(tempfile.gettempdir(), "dt30-diff-%s.db" % time.strftime("%m%d-%H%M"))
            shutil.move(os.path.join(tmp, "market.db"), keep)
            print("DB 사본 남김 — %s(%.1fGB · 다음엔 --db 로 · 다 쓰면 지우십시오)" % (keep, os.path.getsize(keep) / 1e9))
            shutil.rmtree(tmp, ignore_errors=True)
        elif rc != 2:
            shutil.rmtree(tmp, ignore_errors=True)
        if a.db:
            print("준 사본 %s 은 그대로 둠(%.1fGB) — 다 쓰면 지우십시오(qa 덧 12-01 · 디스크)" % (a.db, os.path.getsize(a.db) / 1e9 if os.path.exists(a.db) else 0))


if __name__ == "__main__":
    sys.exit(main())
