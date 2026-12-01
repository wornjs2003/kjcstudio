# -*- coding: utf-8 -*-
"""초반상승 — 아침 첫 봉(11-18 부터 09:00~09:01 1분봉 · 그 전 09:00~09:05 5분봉)이 시가보다 RISE_PCT % 이상 올라 끝난 종목 · 실시간 순위 「초반상승」 칩 (2026-11-11).

재권님 — 「아침 9시5분 기준으로 양봉이 2% 이상이 되고 시가총액이 5천억 이상인 종목들 소팅해서 실시간 순위에 초반상승 이라고 만들어서
넣어줘」(작업우선순위 창 11:25) → 「양봉 2%」 를 (가) 첫 5분봉 시가 대비 종가 · (나) 09:05 가격의 전일 종가 대비 로 여쭈어 「가」(개발1 창 11:41).

    대상        순위 목록(dart.universe_rows · 시가총액 dart.UNIVERSE_MIN_CAP_EOK 이상) 중 시가총액 MIN_CAP_EOK 억원 이상 · **ETF 는 뺀다**(재권님 「가」 11-11)
                ETF = 순위 목록에 있는데 OpenDART 기업 대응표(dart_corps)에 없고 코드 끝자리가 0 — 대응표에 없는 것은 ETF 와 우선주뿐이고
                우선주는 끝자리가 0 이 아니다(11-11 개발 DB: 대응표 밖 42 = ETF 39 + 우선주 3 · 대응표 안에 끝자리 0 아닌 코드 0)
    셈          그날 첫 봉 — BAR_PERIOD 의 여는 시각 봉(11-18 부터 09:00~09:01 1분봉 · 보통 날 여는 시각 — market_hours.today 의 usual reg[0] · 재권님 「아침 9시부터 9시 5분」) — (종가 − 시가) ÷ 시가 ≥ RISE_PCT %
                늦게 여는 날(수능 등)은 그날 여는 시각의 첫 봉(market_hours.today 의 reg[0] · 11-19 수능 10:00~10:01) — 재권님 「응 해줘」(11-19 · 개발2 창)
                그 전에는 늘 보통 날 09:00 봉을 읽어 늦게 연 날 하나도 안 잡혔다(11-19 오전 · 초반상승 값 든 줄 0)
                장 시각 숫자를 이 파일에 두지 않는다(market_hours 머리 · 개념정의 검수 11-11)
                **또는** 첫 봉 종가가 프리장 마지막 값(nxt_pre 08:51 저장 표 · 체결 있던 종목만)보다 PRE_RISE_PCT % 이상 높음 — 둘 중 하나면 든다 ·
                줄의 by 에 걸린 셈(open · pre) · 프리장 체결 없던 종목은 시가 대비만 · 표를 못 읽으면 preMissing — 재권님 「초반상승은 경우의 수를 둬야 할거같은데
                지금룰에 걸리거나/ 프리장보다 2%이상 오를때 로 해줘」(11-23 · 작업우선순위 창) → 안(견주는 값은 첫 1분봉 끝 값)에 「응 커밋해」(개발1 창)
                지난 날 다시 셈(day_top_fill · dt30 rebuild — 첫 5분봉 PAST_RISE_PCT)에는 안 넣었다
                **또는** 시가부터 2분(여는 시각 +1분 봉 종가) · 3분(+2분 봉 종가)이 그날 시가(첫 봉 시가)보다 칩 룰 rise2Pct · rise3Pct % 이상 — by 의 m2 · m3 ·
                재권님 「1분봉은 1.5% 이고 분별로 룰이 추가되야 할거같아」 → 시황분석1 잰 값(11-23 598종목 · 2분 2% 55 · 3분 3% 30) → 「가 해줘 3분까지만 하자」(11-23) ·
                그 봉이 끝나야 세므로 판이 09:01 · 09:02 · 09:03 에 늘어난다 · 끝난 뒤 아직 안 받은 종목은 pendingLater · 지난 날 다시 셈에는 안 넣었다
    차례        그 상승률 큰 순
    다 찬 봉만   그 봉을 **끝난 뒤에 받았는지**는 kis_proxy `_minutes_fresh_upto`(「지금 칸」 을 받은 분)로 가른다 — 그 봉이 끝나기 전에 받은 덜 찬 봉으로
                고르지 않는다(거래량 전날 대비 % 와 같은 기록 · 11-11 qa 돌려보냄). 아직이면 그 종목은 `pending` 으로 센다
    언제        새로 받지 않는다 — DB 에 쌓인 봉만 읽는다(미리받기가 순위 목록 5분봉을 받을 때 1분봉도 함께 저장된다). 그 봉이 다 차면 값이 그대로라 그날 판이 굳는다
    phase       closed(그날 휴장) · before(첫 봉이 아직 안 끝남) · pending(다 받기 기다림) · done(그날 판 고정) ·
                nodata(대상이 있는데 첫 봉이 하나도 없음 — 「오른 종목 없음」 이 아니라 「못 쟀다」)
    없음        그날 봉이 없는 종목은 `noBar` 로 센다(0 아님)

판은 KIS 를 부르지 않는다. 값(2% · 시가총액 문턱)은 이 파일 상수 한 곳 · 장 시각은 market_hours 한 곳 — 화면은 meta 로 받아 글에 쓴다.

    첫 봉 먼저   미리받기만 기다리면 화면이 열려 있는 동안 종목 사이를 쉬어 09:10 에 70~80종목뿐이었다(11-12 · 09:06 단타 판에 거의 빠짐).
                그래서 쓰는 서버는 첫 봉이 끝나는 순간(+FIRST_GRACE_SEC) 대상 중 아직 끝난 뒤 안 받은 종목의 분봉을 차례로 받는다(5분봉 길 · 1분봉 함께 저장) —
                미리받기와 같은 get_chart(「지금 칸」 · 받은 분 표시) · 대상 수만큼 KIS(약 300종목) · FIRST_UNTIL_MIN 지나면 그만
                (재권님 「9시부터 9시5분까지 미리 받게 하면 되지않아?」 → 덜 찬 봉이라 09:05 뒤에 받아야 함 → 「응 그렇게 해」 11-12)
    봉 끝 시세   그 받기가 종목마다 하나씩이라 600종목 남짓에 6분쯤 걸려 칩이 09:01:30 ~ 09:05 에 붙고 2 · 3분 셈은 09:06 넘어 붙었다(11-30 로그).
                그래서 쓰는 서버는 봉이 끝나는 순간(+SNAP_GRACE_SEC) 대상 전부를 묶음 시세(30종목씩 · 20번 남짓)로 한 번 받아 그 값을 그 봉의 끝 값으로 쓴다 —
                시가는 묶음 시세의 시가(= 첫 봉 시가). 1분봉이 끝난 뒤 받아지면 1분봉이 이긴다(기록 · 다시 셈은 1분봉) · 줄의 src 「봉 끝 시세」 ·
                묶음 값과 1분봉 종가가 한두 호가 다를 수 있다(문턱 바로 위 · 아래 종목은 갈릴 수 있음 — 아직 못 잼) — 재권님 「응」(11-30 13:4x)
"""

from datetime import datetime, timedelta, timezone

import chip_rules      # 칩 룰 값 한 곳(2026-11-20) — 상승 문턱
import dart            # 시가총액 문턱(UNIVERSE_MIN_CAP_EOK) 한 곳 — 모듈을 읽을 때 쓴다

import market_hours

KST = timezone(timedelta(hours=9))

BAR_MIN = 1              # 첫 봉의 길이(분) — 첫 1분봉(09:00~09:01) · 재권님 「초반상승을 첫 1분봉으로」 → 문턱 「나」 1.5%(11-18 20:0x · 그날 1분봉으로 센 하루 평균 40종목 — 5분봉 2% 셈과 비슷)
BAR_PERIOD = "1m"        # 그 봉을 읽는 기간 — 5분봉을 받을 때 1분봉도 함께 저장된다(kis_proxy get_chart · 2026-11-11)
RISE_BANDS = tuple(b for b, _n in chip_rules.RISE_BANDS)   # 초반상승 문턱 시가총액 구간 아래 끝(억원) — 칩 룰 표 한 곳(chip_rules.RISE_BANDS) · 아래 끝 넣음 · 위 끝 뺌 · 맨 아래보다 작으면 첫 구간
RISE_PCT = chip_rules.RULES["초반상승"]["risePct3000"][0]   # 기본값(1.5%) — 구간마다 chip_rules.get(「초반상승」, risePct<아래 끝>) · 재권님 구간별(11-30)


def rise_pct_of(cap):
    """그 시가총액(억원) 구간의 초반상승 문턱 % — 시가총액 모르면 첫 구간."""
    lo = RISE_BANDS[0]
    for b in RISE_BANDS:
        if cap is not None and cap >= b:
            lo = b
    return chip_rules.get("초반상승", "risePct%d" % lo)


def rise_bands():
    """응답용 [{fromEok, toEok, pct}] — 구간마다 지금 문턱."""
    return [{"fromEok": b, "toEok": (RISE_BANDS[i + 1] if i + 1 < len(RISE_BANDS) else None), "pct": chip_rules.get("초반상승", "risePct%d" % b)} for i, b in enumerate(RISE_BANDS)]
LAST_MIN = 10            # 굳히는 시간(win_min)이 될 수 있는 가장 큰 분 — 값은 last_min() 이 dt30.SEND_MIN_HI 한 곳에서 읽음 · 이 수는 못 읽을 때만(12-01 7~10분 · 개념정의 검수 — 두 곳이라 6 이 남았던 것)


def last_min():
    """굳히는 시간 범위 끝 — dt30.SEND_MIN_HI 한 곳 · 못 읽으면 LAST_MIN. 응답 meta.lastMin · 봉 끝 묶음 시세 찍는 창."""
    try:
        import dt30
        return int(dt30.SEND_MIN_HI)
    except Exception:
        return LAST_MIN
PAST_BAR_MIN = 5         # 지난 날 다시 셈(day_top_fill · dt30 rebuild)은 첫 5분봉 그대로 — 1분봉은 11-12 부터만 쌓여 있어 그 전 날은 셀 수 없다
PAST_RISE_PCT = 2.0      # 〃 문턱(11-18 전 셈 그대로)
MIN_CAP_EOK = dart.RANK_MIN_CAP_EOK   # 시가총액 문턱(억원) — 단타 · 순위 문턱 한 곳(dart.RANK_MIN_CAP_EOK · 3천억 · 재권님 「3000으로 통일」 → 「나」 11-20 · 그 전 5천억 11-12) · 단위 억원
CACHE_TTL = 60           # 같은 판을 다시 세지 않는 시간(초) — 화면이 다시 묻는 주기도 이 값(서버 값)
FIRST_GRACE_SEC = 3      # 첫 봉이 끝난 뒤 이만큼 기다렸다 받는다 — KIS 가 그 분을 닫을 틈
FIRST_RETRY_SEC = 10     # 먼저 받기에서 못 받은 종목이 있으면 이만큼 뒤 다시 받는다(받기 창 FIRST_UNTIL_MIN 안에서만)
FIRST_UNTIL_MIN = 10     # 첫 봉 끝에서 이 분이 지나면 먼저 받기를 그만둔다(남은 것은 미리받기 몫)
T_RECHECK_SEC = 60       # 먼저 받기 고리가 그날 장 시각(market_hours.today)을 다시 읽는 간격(초) — 늦게 여는 날을 알아보려고
SNAP_GRACE_SEC = 1       # 봉이 끝난 뒤 이만큼 뒤 묶음 시세를 받는다 — 늦을수록 그 뒤 체결이 섞인다
SNAP_LATE_SEC = 30       # 봉 끝에서 이만큼 넘게 지났으면 그 봉 시세는 안 받는다(서버가 늦게 떴을 때 — 그 뒤 값은 봉 끝 값이 아니다)

_st = {"at": 0.0, "data": None}
_snap = {"day": None, "k": {}}   # 봉 끝 묶음 시세 — k(시가부터 k+1분 봉) → {"at": 「HH:MM:SS」 받기 끝, "px": {code: (현재가, 시가)}}


def win_min():
    """초반상승 셈 끝(여는 시각부터 분) — 단타 판 셈 칸 sendMin(「종목 굳히는 시간」 · 1~6) 한 곳 · """ + "재권님 「그 옆에 ()% 를 내가 지정하도록 / 이게 초반상승 룰을 대처하는걸로」 → 안에 「응 맞아」(11-30 14:4x)" + """ · 못 읽으면 1."""
    try:
        import dt30
        return dt30.send_min()
    except Exception:
        return 1


def window_rise(proxy, day, codes, open_min, n, fresh_check=False):
    """{code: 첫 1분봉(open_min) 시가 → open_min+n−1 1분봉 종가 상승률 %} — 1분봉이 없는 종목 · 날은 안 냄(빈 사전 = 그날 1분봉 없음).
    fresh_check 면 그 봉을 끝난 뒤 받은 종목만(오늘)."""
    codes = [c for c in codes if c]
    if not codes:
        return {}
    t0, t1 = day + "%02d%02d" % divmod(open_min, 60), day + "%02d%02d" % divmod(open_min + n - 1, 60)
    op, cl = {}, {}
    with proxy._db_lock, proxy.db_conn() as conn:
        for i in range(0, len(codes), 500):
            part = codes[i:i + 500]
            for r in conn.execute("SELECT code, ts, open, close FROM candles WHERE period = ? AND ts IN (?, ?) AND code IN (%s)" % ",".join("?" * len(part)),
                                  [BAR_PERIOD, t0, t1] + part):
                if r["ts"] == t0 and r["open"]:
                    op[r["code"]] = r["open"]
                if r["ts"] == t1 and r["close"] is not None:
                    cl[r["code"]] = r["close"]
    out = {}
    for c, v in cl.items():
        if not op.get(c):
            continue
        if fresh_check:
            f = proxy._minutes_fresh_upto(c)
            if f is None or f < open_min + n:
                continue
        out[c] = (v - op[c]) / op[c] * 100
    return out


OLD_LAST_MIN = 3         # 지난 룰(how old)은 시가부터 3분까지(첫 1분봉 · 2분 · 3분) — 11-23 「가 해줘 3분까지만 하자」


def how():
    """초반상승 셈 — 「new」 오늘 룰(9시~굳히는 시간 · 시가총액 구간 문턱) · 「old」 지난 룰(첫 1분봉 · 프리장 대비 · 2분 · 3분 중 하나) · 칩 룰 표 한 곳(재권님 「초반상승을 지난룰과 오늘 추가한거로 고르도록 해줘」(11-30 17:44))."""
    return "old" if chip_rules.get("초반상승", "how") == "old" else "new"


def old_eval(proxy, day, codes, open_min, live_today=False, now=None):
    """지난 룰 셈 → ({code: {pct, pre, prePct, m2Pct, m3Pct, by, k, open, close, high, volume}}, pending, no_bar, pending_later, pre_missing, pre_count).
    k = 처음 걸린 봉(시가부터 1 · 2 · 3분 — 칩을 정한 때 = 여는 시각 + k 분). 11-29 까지의 build 셈 그대로."""
    hms = ["%02d%02d" % divmod(open_min + k, 60) for k in range(OLD_LAST_MIN)]
    bar_end = open_min + BAR_MIN
    bars, later = {}, {}
    if codes:
        with proxy._db_lock, proxy.db_conn() as conn:
            for i in range(0, len(codes), 500):
                part = codes[i:i + 500]
                for r in conn.execute(
                        "SELECT code, ts, open, high, low, close, volume FROM candles WHERE period = ? AND ts IN (%s) AND code IN (%s)" % (",".join("?" * len(hms)), ",".join("?" * len(part))),
                        [BAR_PERIOD] + [day + h for h in hms] + part):
                    k = hms.index(r["ts"][8:12])
                    if k == 0:
                        bars[r["code"]] = dict(r)
                    else:
                        later.setdefault(r["code"], {})[k] = r["close"]
    rise_pct, pre_rise_pct = chip_rules.get("초반상승", "risePct"), chip_rules.get("초반상승", "preRisePct")
    m_pcts = {1: chip_rules.get("초반상승", "rise2Pct"), 2: chip_rules.get("초반상승", "rise3Pct")}
    now_min = (now.hour * 60 + now.minute) if now else 24 * 60
    import nxt_pre
    try:
        pre, _d, _src = nxt_pre.last_prices(proxy, day)
    except Exception:
        pre = None
    out, pending, no_bar, pending_later = {}, 0, 0, 0
    for c in codes:
        b = bars.get(c)
        if not b or not b["open"] or b["close"] is None:
            no_bar += 1
            continue
        fresh = proxy._minutes_fresh_upto(c) if live_today else None
        if live_today and (fresh is None or fresh < bar_end):
            pending += 1
            continue
        pct = (b["close"] - b["open"]) / b["open"] * 100
        pp = (pre or {}).get(c)
        pre_pct = (b["close"] - pp) / pp * 100 if pp else None
        mp, late = {}, False
        for k in (1, 2):
            if live_today and now_min < bar_end + k:
                continue
            cl = (later.get(c) or {}).get(k)
            if live_today and (fresh is None or fresh < bar_end + k):
                late = True
                continue
            if cl is not None:
                mp[k] = (cl - b["open"]) / b["open"] * 100
        pending_later += late
        by = [k for k, ok in (("open", pct >= rise_pct), ("pre", pre_pct is not None and pre_pct >= pre_rise_pct),
                              ("m2", 1 in mp and mp[1] >= m_pcts[1]), ("m3", 2 in mp and mp[2] >= m_pcts[2])) if ok]
        if by:
            k = 1 if ("open" in by or "pre" in by) else 2 if "m2" in by else 3
            out[c] = {"pct": round(pct, 2), "pre": pp, "prePct": round(pre_pct, 2) if pre_pct is not None else None,
                      "m2Pct": round(mp[1], 2) if 1 in mp else None, "m3Pct": round(mp[2], 2) if 2 in mp else None, "by": by, "k": k,
                      "open": b["open"], "close": b["close"], "high": b["high"], "volume": b["volume"]}
    return out, pending, no_bar, pending_later, pre is None, (len(pre) if pre is not None else None)


def decided_at(proxy, day, codes, open_min):
    """그날 초반상승을 정한 때 {code: 「HH:MM:00」} — 오늘 룰은 굳히는 시간(win_min) 끝 · 지난 룰은 처음 걸린 봉 끝(시가부터 1 · 2 · 3분) · 그 셈으로 걸린 종목만 · 1분봉이 없으면 안 냄(붙인 시각 그대로 — dt30 조합 된 때)."""
    if how() == "old":
        today = day == proxy._minutes_trade_day() and day == datetime.now(KST).strftime("%Y%m%d")
        hit = old_eval(proxy, day, list(codes), open_min, live_today=today, now=datetime.now(KST) if today else None)[0]
        return {c: "%02d:%02d:00" % divmod(open_min + v["k"], 60) for c, v in hit.items()}
    n = win_min()
    today = day == proxy._minutes_trade_day() and day == datetime.now(KST).strftime("%Y%m%d")
    wr = window_rise(proxy, day, codes, open_min, n, fresh_check=today)
    at = "%02d:%02d:00" % divmod(open_min + n, 60)
    import dart
    cap = {r["stock_code"]: r["market_cap"] for r in dart.universe_rows_on(day)} if wr else {}   # 그날 전일 종가 기준(11-30)
    return {c: at for c, p in wr.items() if p >= rise_pct_of(cap.get(c))}   # 그 종목 시가총액 구간 문턱(11-30)


def _snap_get(day, k, code):
    """봉 끝 묶음 시세 (현재가, 시가) | None."""
    if _snap.get("day") != day:
        return None
    v = ((_snap["k"].get(k) or {}).get("px") or {}).get(code)
    return v if v and v[0] and v[1] else None


def _universe(proxy):
    """순위 목록 → (ETF 뺀 줄, 뺀 ETF 수)."""
    import dart
    with proxy._db_lock, proxy.db_conn() as conn:
        corps = {r[0] for r in conn.execute("SELECT stock_code FROM dart_corps WHERE stock_code <> ''")}
    out, etf = [], 0
    for r in dart.universe_rows_on(datetime.now(KST).strftime("%Y%m%d")):   # 그날 장 열기 전 목록(전일 종가 기준 · 11-30)
        code = r["stock_code"] or ""
        if not (code.isdigit() and len(code) == 6):
            continue
        if corps and code not in corps and code.endswith("0"):
            etf += 1                       # 대응표가 비었으면(못 읽음) 거르지 않는다 — 다 ETF 로 빼지 않게
            continue
        out.append({"code": code, "name": r["name"], "market": r["market"], "cap": r["market_cap"]})
    return out, etf


def build(proxy, now=None):
    """그날 판 — {day, barFrom, barTo, phase, rows, candidates, pending, noBar, capMissing}."""
    now = now or datetime.now(KST)
    day = proxy._minutes_trade_day()
    live_today = day == now.strftime("%Y%m%d")
    t = market_hours.today(proxy, day=day, now=now)
    # 그날 여는 시각의 첫 봉 — 보통 날 09:00(재권님 「그건 아침 9시부터 9시 5분인데」 11-11) · 늦게 여는 날(수능)은 그 시각(11-19 「응 해줘」).
    # 숫자는 market_hours 한 곳. 그 봉이 없으면 nodata(「못 셈」) — 「오른 종목 없음」 으로 내지 않는다(개념정의 검수 11-11)
    bar_hm = t["reg"][0]
    bar_end = int(bar_hm[:2]) * 60 + int(bar_hm[2:]) + BAR_MIN
    head = {"day": day, "barFrom": "%s:%s" % (bar_hm[:2], bar_hm[2:]), "barTo": "%02d:%02d" % divmod(bar_end, 60)}
    empty = dict(head, rows=[], candidates=None, pending=None, noBar=None, capMissing=None, etfOut=None)
    if t["open"] is False:
        return dict(empty, phase="closed")
    if live_today and now.hour * 60 + now.minute < bar_end:
        return dict(empty, phase="before")
    # 리셋 — 그날 판은 넥장이 끝나는 market_hours.AFTER_CLOSE(20:00)까지만 · 그 뒤부터 다음 날 첫 봉까지 「시작 전」
    # (2026-11-13 재권님 「관심안에 초반상승은 아직 시작전이니 전날 장이 마감되면 리셋되게 해줘」 · 「저녁 8시에 리셋」)
    if not live_today or now.strftime("%H%M") >= market_hours.AFTER_CLOSE:
        return dict(empty, phase="before", reset=True)
    uni, etf = _universe(proxy)
    cap_missing = sum(1 for u in uni if u["cap"] is None)
    cap_min = dart.rank_min_cap_eok()
    cand = [u for u in uni if u["cap"] is not None and u["cap"] >= cap_min]
    codes = [u["code"] for u in cand]
    open_min = int(bar_hm[:2]) * 60 + int(bar_hm[2:])
    if how() == "old":                                 # 지난 룰 — 11-29 까지 셈 그대로(첫 1분봉 · 프리장 대비 · 2분 · 3분 중 하나)
        hit, pending, no_bar, pending_later, pre_missing, pre_count = old_eval(proxy, day, codes, open_min, live_today, now)
        by_code = {u["code"]: u for u in cand}
        rows = [dict({"src": "1분봉", "code": c, "name": by_code[c]["name"], "market": by_code[c]["market"], "cap": by_code[c]["cap"], "winMin": None},
                     **{k: v for k, v in h.items() if k != "k"}) for c, h in hit.items()]
        rows.sort(key=lambda x: -x["pct"])
        phase = "pending" if pending else "nodata" if cand and no_bar == len(cand) else "done"
        return dict(head, how="old", phase=phase, rows=rows, candidates=len(cand), pending=pending, noBar=no_bar, capMissing=cap_missing, etfOut=etf,
                    risePct=chip_rules.get("초반상승", "risePct"), preRisePct=chip_rules.get("초반상승", "preRisePct"), preMissing=pre_missing, preCount=pre_count,
                    rise2Pct=chip_rules.get("초반상승", "rise2Pct"), rise3Pct=chip_rules.get("초반상승", "rise3Pct"), lastMin=OLD_LAST_MIN, pendingLater=pending_later,
                    lastTo="%02d:%02d" % divmod(open_min + OLD_LAST_MIN, 60))
    n = win_min()                                      # 굳히는 시간 — 그 분이 끝나야 셈(그 전엔 before)
    if live_today and now.hour * 60 + now.minute < open_min + n:
        return dict(empty, phase="before", winMin=n, barTo="%02d:%02d" % divmod(open_min + n, 60))
    t_last = "%02d%02d" % divmod(open_min + n - 1, 60)
    bars, last = {}, {}
    if codes:
        with proxy._db_lock, proxy.db_conn() as conn:
            q = ",".join("?" * len(codes))
            for r in conn.execute(
                    "SELECT code, ts, open, high, low, close, volume FROM candles WHERE period = ? AND ts IN (?, ?) AND code IN (%s)" % q,
                    [BAR_PERIOD, day + bar_hm, day + t_last] + codes):
                if r["ts"][8:12] == bar_hm:
                    bars[r["code"]] = dict(r)
                if r["ts"][8:12] == t_last:
                    last[r["code"]] = r["close"]
    rows, pending, no_bar, snap_used = [], 0, 0, 0
    end = open_min + n
    for u in cand:
        b = bars.get(u["code"])
        op = b["open"] if b and b["open"] else None
        cl = last.get(u["code"])
        fresh = proxy._minutes_fresh_upto(u["code"]) if live_today else None
        snapped = False
        if live_today and (fresh is None or fresh < end or not op or cl is None):
            s0 = _snap_get(day, n - 1, u["code"])   # 1분봉을 아직 끝난 뒤 못 받았다 — 굳히는 시간이 끝난 순간 받은 묶음 시세(현재가 = 끝 값 · 시가)
            if s0:
                op, cl, snapped = op or s0[1], s0[0], True
            elif op and cl is not None:
                pending += 1                 # 그 봉을 끝난 뒤에 아직 안 받았다 — 덜 찬 값일 수 있다
                continue
        if not op or cl is None:
            no_bar += 1
            continue
        pct = (cl - op) / op * 100
        snap_used += snapped
        if pct >= rise_pct_of(u["cap"]):              # 그 종목 시가총액 구간 문턱(재권님 구간별 11-30)
            rows.append({"src": "봉 끝 시세" if snapped else "1분봉", "code": u["code"], "name": u["name"], "market": u["market"], "cap": u["cap"],
                         "open": op, "close": cl, "high": (b or {}).get("high"), "volume": (b or {}).get("volume"),
                         "pct": round(pct, 2), "winMin": n, "by": ["win"],
                         "pre": None, "prePct": None, "m2Pct": None, "m3Pct": None})   # 옛 칸(프리장 대비 · 2분 · 3분)은 걷음 — 화면이 읽어도 깨지지 않게 null
    rows.sort(key=lambda x: -x["pct"])
    phase = "pending" if pending else "nodata" if cand and no_bar == len(cand) else "done"
    return dict(head, how="new", barTo="%02d:%02d" % divmod(end, 60), phase=phase, rows=rows, candidates=len(cand), pending=pending, noBar=no_bar, capMissing=cap_missing, etfOut=etf,
                risePct=None, riseBands=rise_bands(), winMin=n, lastMin=last_min(), pendingLater=0, lastTo="%02d:%02d" % divmod(end, 60),
                snapUsed=snap_used if live_today else None, snapAt={k: v.get("at") for k, v in _snap["k"].items()} if live_today and _snap.get("day") == day else {})


def fetch(proxy, now=None):
    """(판, 센 시각). CACHE_TTL 안이면 들고 있던 판."""
    import time
    if _st["data"] is None or time.time() - _st["at"] >= CACHE_TTL:
        _st["data"] = build(proxy, now)
        _st["at"] = time.time()
    return _st["data"], _st["at"]


_first = {"day": None, "got": 0, "left": None, "at": None, "error": None, "upto": None, "tday": None, "tat": None, "t": None, "doneDay": None, "doneTo": None, "retryAt": None}


def first_status():
    return {k: v for k, v in _first.items() if k not in ("tday", "tat", "t", "doneDay", "doneTo", "retryAt")}


def _first_once(proxy, now):
    """그날 첫 봉을 끝난 뒤 아직 안 받은 대상 종목을 받는다 → 남은 수. 그날 할 일이 아니면 None."""
    day = proxy._minutes_trade_day()
    if day != now.strftime("%Y%m%d"):
        return None
    import time
    sec = now.hour * 3600 + now.minute * 60 + now.second
    if sec < (int(market_hours.REG_OPEN[:2]) * 60 + int(market_hours.REG_OPEN[2:]) + BAR_MIN) * 60 + FIRST_GRACE_SEC:
        return None                                # 보통 날 첫 봉 끝 전 — 늦게 여는 날은 그보다 늦으니 장 시각도 안 묻는다(고리가 1초마다 돈다 · qa 덧 11-12)
    if _first.get("tday") != day or time.time() - (_first.get("tat") or 0) >= T_RECHECK_SEC:
        # 그날 장 시각 — 자정에 한 번만 붙잡으면 그 뒤 고친 장 시각(수능 공지)을 못 본다(qa 덧 11-12) · T_RECHECK_SEC 마다 다시 읽음
        _first.update(tday=day, tat=time.time(), t=market_hours.today(proxy, day=day, now=now))
    t = _first["t"]
    if t["open"] is False:
        return None                                # 휴장 — 헛호출 안 함
    bar_hm = t["reg"][0]                           # 그날 여는 시각 — 늦게 여는 날(수능 10:00)은 그 시각의 첫 봉(11-19 「응 해줘」)
    open_min = int(bar_hm[:2]) * 60 + int(bar_hm[2:])
    bar_end = open_min + BAR_MIN
    if sec < bar_end * 60 + FIRST_GRACE_SEC or now.hour * 60 + now.minute >= bar_end + FIRST_UNTIL_MIN:
        return None
    # 이번에 채울 끝 — 막 끝난 분(GRACE 지난) · 시가부터 LAST_MIN 분까지(분별 셈 2분 · 3분 · 11-23 「3분까지만」)
    target = min((sec - FIRST_GRACE_SEC) // 60, open_min + win_min())
    if _first.get("doneDay") == day and target <= (_first.get("doneTo") or 0):
        return None                                # 그 끝까지는 이미 다 받았다
    if time.time() < (_first.get("retryAt") or 0):
        return None                                # 앞 바퀴에 못 받은 종목이 있다 — FIRST_RETRY_SEC 뒤 다시(1초마다 KIS 를 두드리지 않게)
    uni, _ = _universe(proxy)
    cap_min = dart.rank_min_cap_eok()
    codes = [u["code"] for u in uni if u["cap"] is not None and u["cap"] >= cap_min]
    todo = [c for c in codes if (proxy._minutes_fresh_upto(c) or 0) < target]
    _first.update(day=day, got=0, error=None, left=len(todo), at=now.strftime("%H:%M:%S"))   # 그날 셈 — 날이 바뀌면 0 부터(개념정의 덧 11-12)
    cfg = proxy.load_secrets()
    for c in todo:
        if datetime.now(KST).hour * 60 + datetime.now(KST).minute >= bar_end + FIRST_UNTIL_MIN:
            break
        try:
            proxy.get_chart(cfg, c, "5m", 1, gap_check=False)
            _first["got"] += 1
        except Exception as e:
            _first["error"] = type(e).__name__
        _first["left"] -= 1
    _st["at"] = 0.0                              # 판을 바로 다시 센다
    _first["upto"] = "%02d:%02d" % divmod(target, 60)
    if _first["left"] == 0 and _first["error"] is None:
        _first.update(doneDay=day, doneTo=target, retryAt=None)   # 다 받았을 때만 그 끝을 닫는다 — 실패한 종목을 그날 다시 안 받는 일이 없게(개념정의 검수 11-23)
    else:
        _first["retryAt"] = time.time() + FIRST_RETRY_SEC
    return _first["left"]


def _snap_once(proxy, now):
    """시가부터 1 · 2 · 3분 봉이 끝나는 순간(+SNAP_GRACE_SEC) 대상 전부의 묶음 시세를 한 번 받는다 → 받은 봉 k | None."""
    day = proxy._minutes_trade_day()
    if day != now.strftime("%Y%m%d"):
        return None
    t = _first.get("t") if _first.get("tday") == day else None
    if t is None:
        t = market_hours.today(proxy, day=day, now=now)
    if t["open"] is False:
        return None
    open_min = int(t["reg"][0][:2]) * 60 + int(t["reg"][0][2:])
    sec = now.hour * 3600 + now.minute * 60 + now.second
    if _snap.get("day") != day:
        _snap.update(day=day, k={})
    if not (open_min * 60 < sec < (open_min + last_min() + 1) * 60):
        return None                                   # 굳히는 시간이 될 수 있는 창 밖 — 셈 칸도 안 읽음
    for k in (win_min() - 1,):                        # 굳히는 시간(win_min)이 끝나는 순간 한 번
        end = (open_min + k + 1) * 60
        if k in _snap["k"] or not (end + SNAP_GRACE_SEC <= sec < end + SNAP_LATE_SEC):
            continue
        uni, _ = _universe(proxy)
        cap_min = dart.rank_min_cap_eok()
        codes = [u["code"] for u in uni if u["cap"] is not None and u["cap"] >= cap_min]
        with proxy._multi_lock:
            for c in codes:
                proxy._quote_cache.pop(c, None)       # 봉 끝 앞에 받아 둔 값(2초 캐시)을 안 쓰게 — 이 순간 값만
        q, err = proxy.fetch_quotes_multi(proxy.load_secrets(), codes, max_age=0)
        _snap["k"][k] = {"at": datetime.now(KST).strftime("%H:%M:%S"), "from": now.strftime("%H:%M:%S"), "err": len(err or {}),
                         "px": {c: (v.get("price"), v.get("open")) for c, v in (q or {}).items()}}
        _st["at"] = 0.0                               # 판을 바로 다시 센다
        return k
    return None


def start(proxy):
    """쓰는 서버가 뜰 때 한 번 — 날마다 첫 봉이 끝나는 순간 대상 종목 첫 봉을 먼저 받는다."""
    import threading
    import time
    if not proxy.marketdb.writable():
        return False

    def loop():
        while True:
            now = datetime.now(KST)
            try:
                left = _first_once(proxy, now)           # 시가부터 LAST_MIN 분까지 분마다 한 번 — 이미 받은 끝이면 None
                if left is not None:
                    print("  [초반상승] %s 첫 봉 먼저 받기(%s 끝까지) — %d종목 받음 · 남음 %d" % (now.strftime("%H:%M:%S"), _first["upto"], _first["got"], left), flush=True)
            except Exception as e:
                _first["error"] = type(e).__name__
            time.sleep(1)

    def snap_loop():
        while True:
            now = datetime.now(KST)
            try:
                k = _snap_once(proxy, now)               # 봉 끝 묶음 시세 — 1분봉 받기(위 고리 · 몇 분 걸림)와 따로 돈다
                if k is not None:
                    v = _snap["k"][k]
                    print("  [초반상승] 굳히는 시간(시가부터 %d분) 끝 시세 %s~%s — %d종목 · 못 받음 %d" % (k + 1, v["from"], v["at"], len(v["px"]), v["err"]), flush=True)
            except Exception as e:
                print("  [초반상승] 봉 끝 시세 못 받음 — %s" % type(e).__name__, flush=True)
            time.sleep(0.25)

    threading.Thread(target=loop, daemon=True, name="open-rise-first").start()
    threading.Thread(target=snap_loop, daemon=True, name="open-rise-snap").start()
    return True
