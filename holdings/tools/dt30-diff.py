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
  ⑤ 서버를 끄고 임시 폴더를 지운다(--db 로 준 사본은 안 지움 · --keep-db 면 새로 뜬 사본도 남김)

개발 DB · 개발 서버 문서는 읽기만 한다(스킬 main-guard). 「같다」 = 차례는 종목 코드 순서 그대로 · 값은 글자 그대로.
종료 0 바뀐 줄 0 · 1 바뀐 줄 있음 · 2 못 잼(서버가 안 뜸 · 판을 못 받음) — 「0」 과 「못 잼」 을 가른다.
"""
import argparse
import concurrent.futures as cf
import json
import os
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
    return json.loads(urllib.request.urlopen("http://127.0.0.1:%d/api/kis/%s" % (port, path), timeout=timeout).read())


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


def facts(b):
    """판 → (차례 종목 목록, full 종목 목록, {종목: {산 값 · 산 시각 · 차례 · 칩 시각}})."""
    br = (b.get("meta") or {}).get("buyRule") or {}
    codes = lambda x: [r.get("code") if isinstance(r, dict) else r for r in (x or [])]
    rows = {}
    for r in (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or []):
        bo = r.get("buy930") or {}
        rows[r.get("code")] = {"이름": r.get("name"), "산 값": bo.get("px"), "산 시각": bo.get("at"),
                               "산 차례": bo.get("rank"), "칩 시각": r.get("chipAt") or {}}
    return codes(br.get("order")), codes(br.get("full")), rows


def show(v):
    if isinstance(v, dict):
        return "{%s}" % ", ".join("%s %s" % kv for kv in sorted(v.items())) if v else "없음"
    if isinstance(v, list):
        return " → ".join(map(str, v)) if v else "없음"
    return "없음" if v is None else str(v)


def compare(day, a, b):
    """→ 바뀐 줄 글 목록."""
    oa, fa, ra = facts(a)
    ob, fb, rb = facts(b)
    out = []
    nm = lambda cs: ["%s %s" % (c, ((ra.get(c) or rb.get(c) or {}).get("이름") or "")) for c in cs]
    if oa != ob:
        out.append("  사는 차례   %s\n           → %s" % (show(nm(oa)), show(nm(ob))))
    if fa != fb:
        k = next((i for i, (x, y) in enumerate(zip(fa, fb)) if x != y), min(len(fa), len(fb)))
        out.append("  조합 종목(full)   %d개 → %d개 · %d번째부터 다름 · 앞 %d   %s\n                                        → %s"
                   % (len(fa), len(fb), k + 1, FULL_SHOW, show(nm(fa[:FULL_SHOW])), show(nm(fb[:FULL_SHOW]))))
    for c in sorted(set(ra) | set(rb), key=str):
        x, y = ra.get(c), rb.get(c)
        nm = (x or y or {}).get("이름") or ""
        if x is None or y is None:
            out.append("  %s %s   판 줄 %s → %s" % (c, nm, "있음" if x else "없음", "있음" if y else "없음"))
            continue
        for k in ("산 값", "산 시각", "산 차례", "칩 시각"):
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
        total, bad = 0, []
        with cf.ThreadPoolExecutor(2) as ex:
            for d in days:
                t = time.time()
                fa, fb = ex.submit(board, pa, d), ex.submit(board, pb, d)   # 오늘 판은 같은 때 받아야 분이 안 갈림
                try:
                    A, B = fa.result(), fb.result()
                except Exception as e:
                    bad.append("%s(%s)" % (d, type(e).__name__))
                    continue
                if A is None or B is None:
                    bad.append("%s(판 없음 %s)" % (d, "전" if A is None else "후"))
                    continue
                lines = compare(d, A, B)
                total += len(lines)
                print("\n%s — 바뀐 줄 %d · %.1f초" % (d, len(lines), time.time() - t))
                for ln in lines:
                    print(ln)
        print("\n합 — 바뀐 줄 %d · 대 본 판 %s%s" % (total, ",".join(d for d in days if not any(x.startswith(d) for x in bad)),
                                                 " · 못 잼 " + ", ".join(bad) if bad else ""))
        rc = 2 if bad and not total else (1 if total else 0)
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
            print("DB 사본 남김 — %s(다음엔 --db 로)" % keep)
            shutil.rmtree(tmp, ignore_errors=True)
        elif rc != 2:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
