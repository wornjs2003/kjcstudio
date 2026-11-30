# -*- coding: utf-8 -*-
"""섹터수급 — 프리장 08:00 부터 정규장 14:00 까지 업종 · 테마별 5분 거래대금 · 정규장 칸은 매수 · 매도 체결 금액 (2026-11-18 · 11-19).

11-19 재권님 「현시간까지 매수 매도 총합도 필요해」(시황분석1 창) → 「섹터 수급은 프리장부터 5분봉으로 묶어서 보는건 무리가 있나? 5분에 한번씩
받는걸로 하면?」 → 안 「프리장부터 5분 칸 · 매수 · 매도는 정규장 칸만 거래대금 상위 300 종목 체결강도로」 에 「응 그렇게 해」(개발1 창 · 08:3x).
10분 칸이던 지난 판은 5분봉으로 다시 채운다(되채움 · 봉이 모자란 날은 10분 판 그대로).

처음은 09:30 까지 · 같은 날 저녁 재권님 「2시까지 보여지게 해줘」(18:1x) → 부담 물음 뒤 「없으면 올려」 로 14:00 까지 넓혔다.

재권님 13:03 「섹터수급 이라고 단타창에 칸 추가해줘. 이건 동일업종에 돈이 들어오는거 체크하는거야. 프리장부터 정규장 9시 30분까지
재야해」 → 시황분석1 그림 → 「응 만들어줘」 · 「그럼 테마도 만들어줘」 · 「다로 해줘」(시황분석1 창 · 13:2x) →
서버 안 「커밋해」(16:50 · 개발1 창). 화면은 시황분석1 이 만든다.

    언제      평일 SNAPS 시각마다 한 번(STEP 분마다) — 종목마다 그날 **누적 거래대금** 사진(멀티 시세 30종목씩)
                08:05 ~ 08:50   넥스트(NX) 만 — 프리장(08:00~08:50) · KRX 는 아직 안 열렸다
                09:05 ~ 15:30   KRX(J) + 넥스트(NX) 둘 다 — 09:00 동시호가 체결은 09:00 칸에 든다 · 사진마다 156번쯤(J+NX)
    매수·매도  J_FROM 사진부터 그 사진의 KRX 누적 거래대금 상위 BS_TOP 종목만 체결(inquire-ccnl)의 당일 체결강도 P 를 받아
              누적 매수 ≈ KRX 누적 거래대금 × P/(100+P) · 누적 매도 ≈ × 100/(100+P) 로 나눈다(산 값 · 판 값의 평균가가 같다는 어림).
              칸 값 = 끝 사진 − 시작 사진(시작이 J_FROM 앞이면 0 에서) — 양 끝에 P 가 있는 종목만 · 그 수가 bsN.
              **KRX 만이다** — 넥스트 체결은 안 나눈다(amt 에는 든다). 프리장 칸은 null — 프리장에 체결강도가 안 온다(11-19 08:31 통합 체결 0줄 · 잼).
              사진마다 BS_TOP 번 더 — 5분마다 300 이면 초당 1번쯤(11-19 08:31 KIS 9.4/20 초당 쓰는 중)
              08:50 사진은 08:51 에 찍는다 — 프리장 마지막 몇 초 체결까지 담으려고
    칸        SLOTS(STEP 분) — 칸 이름은 시작 시각 · 칸 값 = 끝 사진 누적 − 시작 사진 누적(08:00 칸은 0 에서). 08:50~09:00 칸은 없다
              (넥스트는 쉬고 KRX 는 동시호가 접수만 — 09:00 칸이 08:50 사진부터 잰다)
    범위      코스피 · 코스닥 주권(nxt_pre 마스터) 중 업종(WICS · company_profile.sectors) 이나 테마(theme_flow 의 theme_member)가 있는 종목
              2026-11-18 잼: 2,4xx 종목 · 사진 한 장에 NX 80번쯤(09:10 부터는 J 까지 두 배) — 하루 900번쯤
    묶음      by=sector — WICS 업종 · by=theme — 네이버 작은 테마(묶음 테마 theme_flow.LUMP 는 뺀다 · 수급 「테마」 와 같게)
              한 종목이 여러 테마면 각 테마에 다 센다
    pct       칸 끝 사진의 값으로 그 묶음 평균 등락률(%) — 전날 KRX 정규장 종가(nxt_board 15:41 저장) 대비
              08:50 까지는 넥스트 현재가(그날 넥스트 체결이 있는 종목만) · 09:10 부터는 KRX 현재가(체결이 있는 종목만)
    굳힘      끝 사진(15:31) 다음 분 한 번 — 그날 판(업종 · 테마)을 sector_flow_day 에 처음 한 번만 남긴다(고치지도 지우지도 않는다). 사진(sector_snap)도 안 지운다 · 같은 칸은 처음 받은 것(11-30)
    되채움    사진이 없는 날(이 서버 전 · 내려가 있던 날)은 개발 DB 5분봉으로 셈해 남긴다(src 5m · 봉 있는 종목만) — 서버가 뜰 때
              5분봉이 있는 지난 평일 전부 · 그날 사진이 없으면 굳힘 때 · 칸이 모자란 굳힌 판은 모자란 칸을 sector_flow_fill 에 더해 읽을 때 빈 칸에만 채운다(fill_short · 11-30 — 그 전 tail_fill 은 판을 고쳐 다시 적었다). 재권님 「지난날들도 다 되채워야돼」(11-18 17:0x)
              메인(8764)은 개발 DB 를 읽기 전용으로 읽어(launchd 의 KJC_DB_PATH) 따로 옮기지 않아도 같은 판을 본다
    없음      사진이 빠진 칸(서버가 내려가 있었음 · 받기 실패) · 앞날이 없으면 null — 0 으로 꾸미지 않는다.
              첫날(2026-11-19)은 prev 가 다 null 이다
    주소      GET /api/kis/sector-flow?by=sector|theme[&day=YYYYMMDD] — 모양은 board() 주석

8765 만 받는다(kis_proxy 가 is_sender 로 부른다) · 읽기는 어느 서버든 자기 DB 로. 알림은 없다(화면만).
"""

import json
import threading
import time
from datetime import datetime, timedelta, timezone

import company_profile
import list_batch
import market_hours
import naver
import nxt_board
import nxt_pre
import theme_flow
from secrets_guard import safe_message

KST = timezone(timedelta(hours=9))

END = market_hours.REG_CLOSE           # 마지막 칸이 끝나는 때 — 정규장 마감(장 시각 표 한 곳 · 재권님 「만들어」 11-26 15:3x · 그 전 「2시까지」 1400)
TAIL_RETRY_DAYS = 7                    # 뒤 칸을 못 채운 날을 다시 보는 끝(날) — 봉이 늦게 들어오는 가까운 날만
STEP = 5                               # 칸 길이(분) — 11-19 재권님 「5분에 한번씩」(그 전 10)
BS_TOP = 300                           # 매수 · 매도로 나눌 종목 — 사진마다 KRX 누적 거래대금 상위 이만큼(체결 한 번씩)


def _hhmm(m):
    return "%02d%02d" % (m // 60, m % 60)


_PRE = [_hhmm(m) for m in range(8 * 60, 8 * 60 + 50, STEP)]                               # 0800 … 0845
_REG = [_hhmm(m) for m in range(9 * 60, int(END[:2]) * 60 + int(END[2:]), STEP)]         # 0900 … 1355
SLOTS = tuple(_PRE) + tuple(_REG)
SNAPS = tuple(_PRE[1:]) + ("0850",) + tuple(_REG[1:]) + (END,)                             # 사진 이름(찍는 경계)
SNAP_FIRE = {"0850": "0851", END: _hhmm(int(END[:2]) * 60 + int(END[2:]) + 1)}   # 이름과 찍는 때가 다른 사진 — 끝 사진도 1분 뒤(종가 동시호가 체결까지 · 08:50 과 같은 까닭)
SLOT_FROM = {s: (None if s == "0800" else "0850" if s == "0900" else s) for s in SLOTS}
SLOT_TO = {s: _hhmm(int(s[:2]) * 60 + int(s[2:]) + STEP) for s in SLOTS}
J_FROM = _REG[1]                       # 이 사진부터 KRX 를 함께 받는다(0905)
SNAP_LATE_MIN = 5                      # 경계에서 몇 분 안이면 늦게라도 찍는다(서버가 막 떴을 때) — 그 뒤는 빈 사진
FREEZE_AT = divmod(int(SNAP_FIRE[END][:2]) * 60 + int(SNAP_FIRE[END][2:]) + 1, 60)   # 끝 사진을 찍은 다음 분
REFRESH_MS = 60000                     # 화면이 다시 받을 주기 — 사진은 STEP 분마다라 1분이면 넉넉하다
EOK = 100000000
FILL_MIN_CODES = 300                   # 5분봉 되채움 — 그날 08:00~09:25 봉이 있는 종목이 이보다 적으면 안 채운다(봉을 덜 받은 날)
LIVE_TTL = 30
TICK = 15
BYS = ("sector", "theme")

_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS sector_snap (
        day TEXT NOT NULL, at TEXT NOT NULL, code TEXT NOT NULL,
        nx_val INTEGER, nx_vol INTEGER, nx_price INTEGER, j_val INTEGER, j_vol INTEGER, j_price INTEGER, j_pct REAL,
        PRIMARY KEY (day, at, code))""",
    """CREATE TABLE IF NOT EXISTS sector_flow_day (
        day TEXT NOT NULL, by TEXT NOT NULL, body TEXT, saved_at TEXT, src TEXT, codes INTEGER, PRIMARY KEY (day, by))""",
    # 그날 판(sector_flow_day)은 한 번만 적고 안 고친다 — 나중에 5분봉으로 채운 칸은 여기 더하기만 하고 읽을 때 빈 칸에만 채운다(11-30 「서버는 받은 정보를 더하기만 한다」)
    #   body 가 null 이면 「해 봄 · 봉이 모자라 못 채움」 기록(src 에 miss)
    """CREATE TABLE IF NOT EXISTS sector_flow_fill (
        day TEXT NOT NULL, by TEXT NOT NULL, at TEXT NOT NULL, body TEXT, src TEXT, codes INTEGER, PRIMARY KEY (day, by, at))""",
)

_status = {"lastSnap": None, "lastSnapAt": None, "lastSnapSec": None, "lastCodes": None, "frozenDay": None,
           "frozenAt": None, "error": None}
_cache = {}


def _now():
    return datetime.now(KST)


def _init(proxy):
    with proxy._db_lock, proxy.db_conn() as conn:
        for q in _SCHEMA:
            conn.execute(q)
        if "j_power" not in {r[1] for r in conn.execute("PRAGMA table_info(sector_snap)")}:
            conn.execute("ALTER TABLE sector_snap ADD COLUMN j_power REAL")      # 당일 체결강도(KRX) — 매수 · 매도 나누기(11-19)
        cols = {r[1] for r in conn.execute("PRAGMA table_info(sector_flow_day)")}
        for c, t in (("src", "TEXT"), ("codes", "INTEGER")):
            if c not in cols:
                conn.execute("ALTER TABLE sector_flow_day ADD COLUMN %s %s" % (c, t))


def _hm(s):
    return int(s[:2]) * 60 + int(s[2:])


def _members(proxy):
    """{code: [테마 no]} · {no: 이름} — 묶음 테마는 뺀다."""
    try:
        info = {int(t["no"]): t["name"] for t in naver.groups_all("theme")["rows"]
                if not any(k in t["name"] for k in theme_flow.LUMP)}
    except Exception:
        info = {}
    mem = {}
    try:
        with proxy._db_lock, proxy.db_conn() as conn:
            for no, c in conn.execute("SELECT no, code FROM %s" % list_batch.src(conn, "theme_member")):
                if int(no) in info:
                    mem.setdefault(c, []).append(int(no))
    except Exception:
        pass
    return mem, info


def universe(proxy):
    """사진 찍을 종목 — 마스터 주권 중 업종이나 테마가 있는 것."""
    master = nxt_pre.master_codes()
    wics = company_profile.sectors()
    mem, _info = _members(proxy)
    return sorted(c for c in master if c in wics or c in mem)


def snap(proxy, day, at):
    """사진 한 장 — 누적 거래대금 · 거래량 · 현재가. 적은 종목 수(NX 거래대금 합이 0 이고 J 도 없으면 휴장으로 보고 안 적는다)."""
    _init(proxy)
    t0 = time.time()
    if market_hours.today(proxy, day).get("open") is False:   # 휴장일 — KIS 가 앞날 값을 줘도 사진을 안 찍는다(단타 리뷰 ⑥ · 「거래대금 합 0」 하나로는 못 가름)
        _status.update(lastSnap=at, lastSnapAt=_now().isoformat(timespec="seconds"), lastCodes=0, error="휴장일(장 시각 표) — 사진 안 찍음")
        return 0
    cfg = proxy.load_secrets()
    codes = universe(proxy)
    nx = nxt_board._multi(proxy, cfg, codes, "NX")
    jx = nxt_board._multi(proxy, cfg, codes, "J") if at >= J_FROM else {}
    if not any((r.get("value") or 0) > 0 for r in nx.values()) and not any((r.get("value") or 0) > 0 for r in jx.values()):
        _status.update(lastSnap=at, lastSnapAt=_now().isoformat(timespec="seconds"), lastCodes=0,
                       error="거래대금 합이 0 — 휴장이거나 아직 거래 전")
        return 0
    power = _powers(proxy, cfg, jx) if jx else {}
    rows = []
    for c in codes:
        n, j = nx.get(c), jx.get(c)
        if not n and not j:
            continue
        rows.append((day, at, c,
                     (n or {}).get("value"), (n or {}).get("vol"), (n or {}).get("price"),
                     (j or {}).get("value"), (j or {}).get("vol"), (j or {}).get("price"), (j or {}).get("pct"), power.get(c)))
    with proxy._db_lock, proxy.db_conn() as conn:
        conn.executemany("INSERT OR IGNORE INTO sector_snap (day, at, code, nx_val, nx_vol, nx_price, j_val, j_vol, j_price, j_pct, j_power) "
                         "VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows)   # 같은 칸은 처음 받은 것 그대로 · 지난 날은 안 지움(11-30 「서버는 받은 정보를 더하기만 한다」)
    _status.update(lastSnap=at, lastSnapAt=_now().isoformat(timespec="seconds"), lastSnapSec=round(time.time() - t0, 1),
                   lastCodes=len(rows), lastPowers=len(power), error=None)
    _cache.clear()
    return len(rows)


def _powers(proxy, cfg, jx):
    """KRX 누적 거래대금 상위 BS_TOP 종목의 당일 체결강도 — {code: P}. 체결이 아직 없거나 못 받은 종목은 빠진다."""
    top = sorted((c for c, r in jx.items() if (r.get("value") or 0) > 0), key=lambda c: -(jx[c].get("value") or 0))[:BS_TOP]
    out = {}
    for c in top:
        try:
            r = proxy.kis_get(cfg, "/uapi/domestic-stock/v1/quotations/inquire-ccnl",
                              {"FID_COND_MRKT_DIV_CODE": "J", "FID_INPUT_ISCD": c}, "FHKST01010300")
            p = proxy._num(((r or {}).get("output") or [{}])[0].get("tday_rltv"))
        except Exception:
            continue
        if p is not None and p >= 0:
            out[c] = p
    return out


def _snaps(conn, day):
    out = {}
    for r in conn.execute("SELECT at, code, nx_val, nx_vol, nx_price, j_val, j_vol, j_price, j_pct, j_power FROM sector_snap WHERE day = ?", (day,)):
        out.setdefault(r[0], {})[r[1]] = {"nxVal": r[2], "nxVol": r[3], "nxPrice": r[4], "jVal": r[5], "jVol": r[6],
                                          "jPrice": r[7], "jPct": r[8], "jPower": r[9]}
    return out


def _bs(at, r):
    """그 사진의 그 종목 KRX 누적 (매수, 매도) 어림(원) — J_FROM 앞 사진은 (0, 0) · 체결강도가 없으면 None."""
    if at < J_FROM:
        return 0, 0
    if r is None or r.get("jPower") is None or r.get("jVal") is None:
        return None
    p, v = r["jPower"], r["jVal"]
    return v * p / (100 + p), v * 100 / (100 + p)


def _total(at, r):
    """그 사진의 그 종목 누적 거래대금(원) — J 는 J_FROM 사진부터 더한다. 못 받은 칸이 있으면 None."""
    if r is None:
        return None
    nx = r.get("nxVal") or 0                      # 넥스트 거래가 없는 종목은 0 이 맞다(멀티 시세가 줄은 줬다)
    if at < J_FROM:
        return nx
    if r.get("jVal") is None:
        return None
    return nx + r["jVal"]


def _pct(at, r, close):
    if r is None:
        return None
    if at < J_FROM:
        if not (r.get("nxVol") or 0) or not r.get("nxPrice") or not close:
            return None
        return (r["nxPrice"] / close - 1) * 100
    if not (r.get("jVol") or 0) or not r.get("jPrice"):
        return None
    if close:
        return (r["jPrice"] / close - 1) * 100
    return r.get("jPct")


def _prev_close(conn, day):
    try:
        r = conn.execute("SELECT MAX(day) FROM nxt_board WHERE day < ? AND close IS NOT NULL", (day,)).fetchone()
        if not r or not r[0]:
            return {}
        return {c: v for c, v in conn.execute("SELECT code, close FROM nxt_board WHERE day = ? AND close IS NOT NULL", (r[0],))}
    except Exception:
        return {}


def _groups(proxy, by, codes):
    """{묶음 이름: [code]}"""
    out = {}
    if by == "sector":
        wics = company_profile.sectors()
        for c in codes:
            if wics.get(c):
                out.setdefault(wics[c], []).append(c)
    else:
        mem, info = _members(proxy)
        for c in codes:
            for no in mem.get(c, []):
                out.setdefault(info[no], []).append(c)
    return out


def build(proxy, day, by):
    """그날 사진으로 묶음별 칸 값을 셈 — {name: {n, amt{slot}, got, pct{slot}, buy{slot}, sell{slot}, bsN{slot}}} · 사진이 하나도 없으면 None."""
    with proxy._db_lock, proxy.db_conn() as conn:
        try:
            sn = _snaps(conn, day)
        except Exception:
            return None
        close = _prev_close(conn, day)
    if not sn:
        return None
    codes = sorted({c for s in sn.values() for c in s})
    out = {}
    for name, cs in _groups(proxy, by, codes).items():
        amt, pct, gotm, buy, sell, bsn = {}, {}, {}, {}, {}, {}
        for slot in SLOTS:
            fa, ta = SLOT_FROM[slot], SLOT_TO[slot]
            buy[slot] = sell[slot] = bsn[slot] = None
            if ta not in sn or (fa is not None and fa not in sn):
                amt[slot] = None                  # 사진이 빠졌다 — 못 잼
                gotm[slot] = None
            else:
                tot, got = 0, 0
                for c in cs:
                    b = _total(ta, sn[ta].get(c))
                    a = 0 if fa is None else _total(fa, sn[fa].get(c))
                    if b is None or a is None or b < a:
                        continue                  # 그 종목만 못 가름 — 묶음 합에서 뺀다
                    tot += b - a
                    got += 1
                amt[slot] = round(tot / EOK, 2) if got else None
                gotm[slot] = got                  # 그 칸을 셈한 종목 수 — n 보다 작으면 못 받은 종목이 있다(qa)
                if ta >= J_FROM:                  # 매수 · 매도 — 정규장 칸만 · 양 끝에 체결강도가 있는 종목만
                    tb = ts = 0.0
                    k = 0
                    for c in cs:
                        b = _bs(ta, sn[ta].get(c))
                        a = (0, 0) if fa is None else _bs(fa, sn[fa].get(c))
                        if b is None or a is None or b[0] < a[0] or b[1] < a[1]:
                            continue
                        tb += b[0] - a[0]
                        ts += b[1] - a[1]
                        k += 1
                    buy[slot] = round(tb / EOK, 2) if k else None
                    sell[slot] = round(ts / EOK, 2) if k else None
                    bsn[slot] = k
            if ta in sn:
                ps = [p for p in (_pct(ta, sn[ta].get(c), close.get(c)) for c in cs) if p is not None]
                pct[slot] = round(sum(ps) / len(ps), 2) if ps else None
            else:
                pct[slot] = None
        out[name] = {"n": len(cs), "amt": amt, "got": gotm, "pct": pct, "buy": buy, "sell": sell, "bsN": bsn}
    return out


def _frozen(conn, day, by):
    """굳힌 판 + 나중에 5분봉으로 채운 칸(sector_flow_fill · 빈 칸에만 · 먼저 채운 것이 이김) — 굳힌 판이 없으면 None."""
    try:
        r = conn.execute("SELECT body FROM sector_flow_day WHERE day = ? AND by = ?", (day, by)).fetchone()
    except Exception:
        return None
    v = json.loads(r[0]) if r and r[0] else None
    if v is None:
        return None
    try:
        fills = conn.execute("SELECT body FROM sector_flow_fill WHERE day = ? AND by = ? AND body IS NOT NULL ORDER BY at",
                             (day, by)).fetchall()
    except Exception:
        fills = []
    for (b,) in fills:
        _merge(v, json.loads(b) or {})
    return v


def _merge(dst, add):
    """add 의 칸을 dst 의 빈 칸에만 넣는다 — 있던 칸 · 매수 · 매도는 안 건드림. 묶음이 dst 에 없으면 통째로 더한다."""
    for name, nv in add.items():
        row = dst.get(name)
        if not isinstance(nv, dict):
            continue
        if not isinstance(row, dict):
            dst[name] = nv
            continue
        for k in ("amt", "got", "pct"):
            d, sv = row.setdefault(k, {}), nv.get(k) or {}
            for sl in SLOTS:
                if sl not in d and sv.get(sl) is not None:    # 채울 값이 못 잼(null)이면 안 넣는다 — 다음 채움이 들어갈 자리로 남김
                    d[sl] = sv[sl]


def _rows_of(proxy, day, by):
    """굳힌 판이 있으면 그것 · 없으면 사진으로 셈(LIVE_TTL 캐시)."""
    with proxy._db_lock, proxy.db_conn() as conn:
        f = _frozen(conn, day, by)
    if f is not None:
        return f
    key = (day, by)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < LIVE_TTL:
        return hit[1]
    v = build(proxy, day, by)
    _cache[key] = (time.time(), v)
    return v


def _store(proxy, day, by, v, src, codes):
    """그날 판을 처음 한 번만 적는다 — 이미 있으면 안 고친다(11-30 「서버는 받은 정보를 더하기만 한다」). 적었으면 True."""
    with proxy._db_lock, proxy.db_conn() as conn:
        cur = conn.execute("INSERT OR IGNORE INTO sector_flow_day (day, by, body, saved_at, src, codes) VALUES (?,?,?,?,?,?)",
                           (day, by, json.dumps(v, ensure_ascii=False), _now().isoformat(timespec="seconds"), src, codes))
        return cur.rowcount > 0


def _add_fill(proxy, day, by, v, src, codes):
    """굳힌 판 뒤에 5분봉으로 채운 칸을 더한다(v None 이면 「해 봄 · 못 채움」 기록)."""
    with proxy._db_lock, proxy.db_conn() as conn:
        conn.execute("INSERT OR IGNORE INTO sector_flow_fill (day, by, at, body, src, codes) VALUES (?,?,?,?,?,?)",
                     (day, by, _now().isoformat(timespec="seconds"), json.dumps(v, ensure_ascii=False) if v is not None else None, src, codes))


def freeze(proxy, day):
    """그날 판(업종 · 테마)을 남긴다 — 사진이 있으면 사진으로(src snap) · 없으면 5분봉으로(src 5m). 남긴 묶음 수 합.
    굳힌 판은 지우지 않는다(재권님 「서버 내리거나 올린다고 날라가면 안되고 저장되야하는 정보」 11-18)."""
    _init(proxy)
    n = 0
    with proxy._db_lock, proxy.db_conn() as conn:
        try:
            codes = conn.execute("SELECT COUNT(DISTINCT code) FROM sector_snap WHERE day = ?", (day,)).fetchone()[0]
        except Exception:
            codes = 0
    for by in BYS:
        v = build(proxy, day, by)
        if not v:                                      # 사진 없음(None) · 묶음 0(테마 목록 · 업종 표를 못 받음) — 빈 판을 굳히지 않는다(단타 리뷰 ⑤)
            if v is not None:
                print("  [섹터 수급] %s %s 묶음 0 — 목록을 못 받아 굳히지 않음(다음에 다시)" % (day, by), flush=True)
            continue
        _store(proxy, day, by, v, "snap", codes)
        n += len(v)
    if not n:
        n = backfill(proxy, day)
    _cache.clear()
    return n


# ── 5분봉 되채움 — 사진이 없는 날(이 서버가 생기기 전 · 내려가 있던 날) ─────────────

def build_5m(proxy, day, by):
    """개발 DB 5분봉(candles 5m · 통합)으로 그날 판을 셈 — (판, 봉이 있는 종목 수) · 종목이 FILL_MIN_CODES 보다 적으면 (None, 수).
    칸 값 = 그 칸(STEP 분) 안에 시작한 5분봉 종가 × 거래량 합(어림 · 시황분석1 시안 셈) · 08:50~09:00 봉은 안 씀 · 매수 · 매도는 null(봉에 없다).
    pct = 칸 끝 전 마지막 봉 종가 ÷ 전날 정규장 종가 − 1 — 08:50 전 칸은 프리장 봉이 있는 종목 · 09:00 뒤 칸은 09:00 뒤 봉이 있는 종목만."""
    lo, hi = day + "0800", day + _hhmm(int(END[:2]) * 60 + int(END[2:]) - 5)
    with proxy._db_lock, proxy.db_conn() as conn:
        bars = {}
        for c, ts, cl, vol in conn.execute("SELECT code, ts, close, volume FROM candles WHERE period = '5m' AND ts >= ? AND ts <= ?",
                                           (lo, hi)):
            bars.setdefault(c, []).append((ts[8:12], cl, vol))
        close = _prev_close(conn, day)
        if len(bars) >= FILL_MIN_CODES:
            for c in bars:
                if c in close:
                    continue
                r = conn.execute("SELECT close FROM candles WHERE code = ? AND period = 'D' AND ts < ? ORDER BY ts DESC LIMIT 1",
                                 (c, day)).fetchone()
                if r and r[0]:
                    close[c] = r[0]
    if len(bars) < FILL_MIN_CODES:
        return None, len(bars)
    out = {}
    for name, cs in _groups(proxy, by, sorted(bars)).items():
        amt, gotm, pct = {}, {}, {}
        for slot in SLOTS:
            s0, s1 = _hm(slot), _hm(SLOT_TO[slot])
            tot, hit = 0, False
            for c in cs:
                for t, cl, vol in bars[c]:
                    if s0 <= _hm(t) < s1:
                        hit = True
                        if cl and vol:
                            tot += cl * vol
            amt[slot] = round(tot / EOK, 2) if hit else None   # 그 칸에 묶음 종목 봉이 하나도 없으면 못 잼(빈칸) — 0 으로 꾸미지 않는다(단타 리뷰 ① · 봉을 안 받아 둔 날)
            gotm[slot] = None                     # 5분봉은 거래가 없으면 봉이 없어 「못 받음」 과 「거래 없음」 을 못 가른다 — 셈한 수를 안 낸다(개념정의 덧)
            start = 9 * 60 if s1 > 9 * 60 else 8 * 60
            ps = []
            for c in cs:
                last = [cl for t, cl, vol in sorted(bars[c]) if start <= _hm(t) < s1 and cl]
                if last and close.get(c):
                    ps.append((last[-1] / close[c] - 1) * 100)
            pct[slot] = round(sum(ps) / len(ps), 2) if ps else None
        out[name] = {"n": len(cs), "amt": amt, "got": gotm, "pct": pct}
    return out, len(bars)


def backfill(proxy, day):
    """사진도 굳힌 판도 없는 날을 5분봉으로 채워 남긴다(src 5m). 남긴 묶음 수 합 — 봉이 모자라면 0."""
    _init(proxy)
    n = 0
    for by in BYS:
        v, codes = build_5m(proxy, day, by)
        if not v:                                      # 봉이 모자람 · 묶음 0 — 「해 봄 · 못 채움」 만 남겨 서버가 뜰 때마다 다시 안 셈(단타 리뷰 · 판 없는 날 105초)
            _add_fill(proxy, day, by, None, "5m-miss", codes)
            continue
        _store(proxy, day, by, v, "5m", codes)
        n += len(v)
    _cache.clear()
    return n


def backfill_missing(proxy):
    """5분봉이 있는 지난 평일 중 굳힌 판이 없는 날은 5분봉 판을 처음 한 번 적고, 칸이 모자란 굳힌 판(옛 끝 시각 · 10분 칸)은
    모자란 칸을 sector_flow_fill 에 더한다(굳힌 판은 안 고친다 — 11-30 「서버는 받은 정보를 더하기만 한다」) — [(day, 묶음 수)].
    오늘은 사진 쪽이 굳힌다(FREEZE_AT). 봉이 모자라 못 채운 날은 「해 봄」 을 남기고, 그날이 TAIL_RETRY_DAYS 안이면 다른 날 한 번 더 본다."""
    _init(proxy)
    today = _now().strftime("%Y%m%d")
    with proxy._db_lock, proxy.db_conn() as conn:
        boards = [(d, by, src or "") for d, by, src in conn.execute("SELECT day, by, src FROM sector_flow_day")]
        tried = {}
        for d, by, at in conn.execute("SELECT day, by, MAX(at) FROM sector_flow_fill GROUP BY day, by"):
            tried[(d, by)] = at[:10].replace("-", "")
        short = {}
        for d, by, src in boards:
            v = _frozen(conn, d, by)
            first = next(iter((v or {}).values()), None)
            amt0 = (first or {}).get("amt") or {}
            if not first or (SLOTS[-1] in amt0 and SLOTS[1] in amt0):
                continue
            t = tried.get((d, by))
            if t is None and "+tail5m" in src:          # 11-30 전 옛 길(tail_fill)이 판에 적어 둔 「해 봄」 — 못 채운 날은 그 날짜 · 채운 날은 끝난 것으로
                t = src.split("+tail5m-miss@")[1][:8] if "+tail5m-miss@" in src else "00000000"
            if t and (t == today or (datetime.strptime(today, "%Y%m%d") - datetime.strptime(d, "%Y%m%d")).days > TAIL_RETRY_DAYS):
                continue                               # 오늘 이미 해 봄 · 너무 지난 날은 한 번 해 본 뒤로 안 봄(서버가 뜰 때마다 다시 안 돌게 · qa 11-26)
            short.setdefault(d, []).append(by)
        have = {d for d, _by, _s in boards}
        ds = [r[0] for r in conn.execute("SELECT DISTINCT substr(ts, 1, 8) FROM candles WHERE period = '5m' AND substr(ts, 9, 4) = '0800'")]
    done = []
    for d in sorted(set(ds) | set(short)):
        if d >= today or datetime.strptime(d, "%Y%m%d").weekday() >= 5:
            continue
        if d in short:
            done.append((d, fill_short(proxy, d, short[d])))
        elif d not in have and d in ds:
            ts = [tried.get((d, by)) for by in BYS]
            if all(t and (t == today or (datetime.strptime(today, "%Y%m%d") - datetime.strptime(d, "%Y%m%d")).days > TAIL_RETRY_DAYS) for t in ts):
                continue                               # 판 없는 날 — 해 봄 기록이 있으면(오늘 · 너무 지난 날) 다시 안 셈
            done.append((d, backfill(proxy, d)))
    return done


def fill_short(proxy, day, bys):
    """칸이 모자란 굳힌 판의 모자란 칸을 5분봉으로 셈해 sector_flow_fill 에 더한다 — 읽을 때 빈 칸에만 들어감(있던 칸 · 매수 · 매도는 그대로).
    봉이 모자라면 「해 봄 · 못 채움」 만 남긴다 — 더한 묶음 수 합. (전에는 tail_fill 이 굳힌 판을 고쳐 다시 적었다 · 11-26 재권님 「만들어」)"""
    n = 0
    for by in bys:
        v, codes = build_5m(proxy, day, by)
        _add_fill(proxy, day, by, v or None, "5m" if v else "5m-miss", codes)   # 묶음 0 도 못 채움으로
        n += len(v or {})
    _cache.clear()
    return n


def _days(conn):
    ds = set()
    for q in ("SELECT DISTINCT day FROM sector_flow_day", "SELECT DISTINCT day FROM sector_snap"):
        try:
            ds.update(r[0] for r in conn.execute(q))
        except Exception:
            pass
    return sorted(ds, reverse=True)


def _phase(now):
    hm = now.hour * 60 + now.minute
    if now.weekday() >= 5 or hm >= FREEZE_AT[0] * 60 + FREEZE_AT[1] - 1:
        return "closed"
    return "pre" if hm < 9 * 60 else "open"


def board(proxy, by="sector", day=None):
    """data {day, prev(앞 거래일 · 없으면 null), by, slots,
             rows: [{name, n, amt{slot: 억원}, got{slot: 그 칸을 셈한 종목 수 · n 보다 작으면 못 받은 종목 있음}, prev{slot: 억원 · 앞날 같은 칸}, pct{slot: % · 칸 끝 묶음 평균 · 전날 정규장 종가 대비},
                     buy{slot} · sell{slot}: 억원 · KRX 체결 매수 · 매도 어림(정규장 칸 · 체결강도를 받은 종목만 · 프리장 · 5분봉 판은 null),
                     bsN{slot}: 나눈 종목 수, prevBuy · prevSell: 앞날 같은 칸}]}
       meta {asof, phase(pre · open · closed), refreshMs(닫혔으면 null), by, days, status}

    줄은 그날이나 앞날에 거래대금이 있는 묶음 전부(자르지 않는다) · 차례는 그날 합 큰 순(화면이 다시 세운다) · 없는 값은 null."""
    now = _now()
    today = now.strftime("%Y%m%d")
    with proxy._db_lock, proxy.db_conn() as conn:
        days = _days(conn)
    if not day:
        day = today if (now.weekday() < 5 and now.hour >= 8) else (days[0] if days else today)
    prev = next((d for d in days if d < day), None)
    cur = _rows_of(proxy, day, by) or {}
    old = (_rows_of(proxy, prev, by) or {}) if prev else {}
    rows = []
    for name in set(cur) | set(old):
        c, o = cur.get(name) or {}, old.get(name) or {}
        amt = {s: (c.get("amt") or {}).get(s) for s in SLOTS}
        pv = {s: (o.get("amt") or {}).get(s) for s in SLOTS}
        if not any(v for v in amt.values()) and not any(v for v in pv.values()):
            continue
        rows.append({"name": name, "n": c.get("n") if c else o.get("n"), "amt": amt, "prev": pv,
                     "got": {s: (c.get("got") or {}).get(s) for s in SLOTS},
                     "pct": {s: (c.get("pct") or {}).get(s) for s in SLOTS},
                     "buy": {s: (c.get("buy") or {}).get(s) for s in SLOTS},
                     "sell": {s: (c.get("sell") or {}).get(s) for s in SLOTS},
                     "bsN": {s: (c.get("bsN") or {}).get(s) for s in SLOTS},
                     "prevBuy": {s: (o.get("buy") or {}).get(s) for s in SLOTS},
                     "prevSell": {s: (o.get("sell") or {}).get(s) for s in SLOTS}})
    rows.sort(key=lambda r: (-sum(v for v in r["amt"].values() if v), -sum(v for v in r["prev"].values() if v)))
    ph = _phase(now) if day == today else "closed"
    data = {"day": day, "prev": prev, "by": by, "slots": list(SLOTS), "rows": rows}
    src = {}
    with proxy._db_lock, proxy.db_conn() as conn:
        for d in (day, prev):
            try:
                r = conn.execute("SELECT src, codes FROM sector_flow_day WHERE day = ? AND by = ?", (d, by)).fetchone() if d else None
            except Exception:
                r = None
            src[d] = {"src": r[0], "codes": r[1]} if r else ({"src": "snap", "codes": None} if d == day and cur else None)
    meta = {"asof": _status.get("lastSnapAt") if day == today else None, "phase": ph,
            "refreshMs": REFRESH_MS if ph != "closed" else None, "by": by, "days": days,
            "src": src.get(day), "prevSrc": src.get(prev) if prev else None,
            "srcNote": "snap = %d분마다 누적 거래대금 사진(넥스트+KRX · 종목 2천여) · 5m = 개발 DB 5분봉 종가×거래량 되채움(봉이 있는 종목만 · codes) — 두 셈은 값이 다를 수 있다" % STEP,
            "bsNote": "buy · sell = KRX 누적 거래대금 × 체결강도 P/(100+P) · 100/(100+P) 의 칸 차(어림) — 정규장 칸만 · 사진마다 KRX 거래대금 상위 %d 종목만(bsN) · 넥스트 체결은 안 나눔" % BS_TOP,
            "amtUnit": "억원", "status": dict(_status)}
    return data, meta


def status():
    return dict(_status)


def start(proxy):
    """보내는 서버가 뜰 때 한 번 — 평일 SNAPS 사진 · FREEZE_AT 굳힘."""
    def loop():
        time.sleep(40)
        try:
            got = backfill_missing(proxy)
            if got:
                print("  [섹터수급] 5분봉 되채움 %s" % " · ".join("%s(%s)" % g for g in got), flush=True)
        except Exception as e:
            _status["error"] = "되채움: " + safe_message(e, 120)
            print("  [섹터수급] 5분봉 되채움 실패: %s" % type(e).__name__, flush=True)
        done = set()
        while True:
            try:
                now = _now()
                day = now.strftime("%Y%m%d")
                hm = now.hour * 60 + now.minute
                if now.weekday() < 5:
                    for at in SNAPS:
                        fire = _hm(SNAP_FIRE.get(at, at))
                        if (day, at) not in done and fire <= hm < fire + SNAP_LATE_MIN:
                            done.add((day, at))           # 실패해도 그 사진은 한 번
                            try:
                                n = snap(proxy, day, at)
                                print("  [섹터수급] %s %s 사진 %s종목" % (day, at, n), flush=True)
                            except Exception as e:
                                _status["error"] = safe_message(e, 160)
                                print("  [섹터수급] %s %s 사진 실패: %s" % (day, at, type(e).__name__), flush=True)
                    if hm >= FREEZE_AT[0] * 60 + FREEZE_AT[1] and _status.get("frozenDay") != day:
                        _status["frozenDay"] = day
                        try:
                            n = freeze(proxy, day)
                            _status["frozenAt"] = _now().isoformat(timespec="seconds")
                            if n:
                                print("  [섹터수급] %s 판 굳힘 · 묶음 %s" % (day, n), flush=True)
                        except Exception as e:
                            _status["error"] = safe_message(e, 160)
                            print("  [섹터수급] %s 굳힘 실패: %s" % (day, type(e).__name__), flush=True)
                done = {k for k in done if k[0] == day}
            except Exception as e:
                print("  [섹터수급] 예기치 못한 오류: %s" % type(e).__name__, flush=True)
            time.sleep(TICK)

    threading.Thread(target=loop, daemon=True, name="sector-flow").start()
    return True
