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
PRE_RISE_PCT = chip_rules.RULES["초반상승"]["preRisePct"][0]   # 기본값(2%) — 「또는」 셈: 첫 봉 종가가 프리장 마지막 값(nxt_pre 08:51 저장 표 price)보다 이만큼 높음 · 지금 값은 chip_rules.get · 재권님 「지금룰에 걸리거나/ 프리장보다 2%이상 오를때」(11-23) → 안에 「응 커밋해」
RISE_PCT = chip_rules.RULES["초반상승"]["risePct"][0]   # 기본값(1.5%) — 첫 봉 시가 대비 종가 상승률 문턱 · 지금 값은 chip_rules.get(「초반상승」, risePct) · 룰 문서로 고침(2026-11-20)
LAST_MIN = 3             # 분별 셈을 시가부터 몇 분까지 하나 — 재권님 「3분까지만 하자」(11-23) · 첫 1분봉(1분) 뒤 2분 · 3분 봉 끝 값 · 첫 봉 먼저 받기도 이 분까지 돈다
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


def _by(pct, pre_pct, mp, pcts):
    """걸린 셈 목록 — open 첫 봉 시가 대비 · pre 프리장 대비 · m2 · m3 시가부터 2 · 3분(build · decided_at 한 셈)."""
    rise_pct, pre_rise_pct, m_pcts = pcts
    return [k for k, ok in (("open", pct >= rise_pct), ("pre", pre_pct is not None and pre_pct >= pre_rise_pct),
                            ("m2", 1 in mp and mp[1] >= m_pcts[1]), ("m3", 2 in mp and mp[2] >= m_pcts[2])) if ok]


def _pcts():
    return (chip_rules.get("초반상승", "risePct"), chip_rules.get("초반상승", "preRisePct"),
            {1: chip_rules.get("초반상승", "rise2Pct"), 2: chip_rules.get("초반상승", "rise3Pct")})


def decided_at(proxy, day, codes, open_min):
    """그날 초반상승을 정한 봉이 끝난 때 {code: 「HH:MM:00」} — 1분봉으로(시가부터 1분 봉이 open · pre 로 걸리면 +1분 · 아니면 2분 m2 +2 · 3분 m3 +3).
    오늘이면 그 봉을 끝난 뒤 받은 종목만 · 1분봉이 없으면 안 냄(붙인 시각 그대로 — dt30 조합 된 때)."""
    codes = [c for c in codes if c]
    if not codes:
        return {}
    hms = ["%02d%02d" % divmod(open_min + k, 60) for k in range(LAST_MIN)]
    bars = {}
    with proxy._db_lock, proxy.db_conn() as conn:
        for r in conn.execute("SELECT code, ts, open, close FROM candles WHERE period = ? AND ts IN (%s) AND code IN (%s)"
                              % (",".join("?" * len(hms)), ",".join("?" * len(codes))), [BAR_PERIOD] + [day + h for h in hms] + codes):
            bars.setdefault(r["code"], {})[hms.index(r["ts"][8:12])] = (r["open"], r["close"])
    import nxt_pre
    try:
        pre, _d, _src = nxt_pre.last_prices(proxy, day)
    except Exception:
        pre = None
    today = day == proxy._minutes_trade_day() and day == datetime.now(KST).strftime("%Y%m%d")
    pcts = _pcts()
    out = {}
    for c, bs in bars.items():
        if 0 not in bs or not bs[0][0] or bs[0][1] is None:
            continue
        fresh = proxy._minutes_fresh_upto(c) if today else None
        op, cl0 = bs[0]
        pp = (pre or {}).get(c)
        for k in range(LAST_MIN):
            end = open_min + k + 1
            if today and (fresh is None or fresh < end):
                break
            mp = {j: (bs[j][1] - op) / op * 100 for j in (1, 2) if j <= k and j in bs and bs[j][1] is not None}
            by = _by((cl0 - op) / op * 100, (cl0 - pp) / pp * 100 if pp else None, mp, pcts)
            if by:
                out[c] = "%02d:%02d:00" % divmod(end, 60)
                break
    return out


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
    for r in dart.universe_rows(None):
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
    hms = ["%02d%02d" % divmod(open_min + k, 60) for k in range(LAST_MIN)]   # 시가부터 1 · 2 · 3분 봉의 여는 시각
    bars, later = {}, {}                   # later[code][k] — 시가부터 k+1 분 봉(k = 1 · 2)
    if codes:
        with proxy._db_lock, proxy.db_conn() as conn:
            q = ",".join("?" * len(codes))
            for r in conn.execute(
                    "SELECT code, ts, open, high, low, close, volume FROM candles WHERE period = ? AND ts IN (%s) AND code IN (%s)" % (",".join("?" * len(hms)), q),
                    [BAR_PERIOD] + [day + h for h in hms] + codes):
                k = hms.index(r["ts"][8:12])
                if k == 0:
                    bars[r["code"]] = dict(r)
                else:
                    later.setdefault(r["code"], {})[k] = r["close"]
    rows, pending, no_bar, pending_later, snap_used = [], 0, 0, 0, 0
    pcts = _pcts()
    rise_pct, pre_rise_pct, m_pcts = pcts                  # 시가 대비 · 프리장 대비 · 시가부터 2분 · 3분 문턱
    now_min = now.hour * 60 + now.minute
    import nxt_pre
    try:                                   # 그날 프리장 마지막 값 — 08:51 저장 표 · 거래량 0 은 체결 없음이라 「프리장 대비」 를 안 센다
        pre, _d, _src = nxt_pre.last_prices(proxy, day)   # 자기 표가 비면 8765 것(메인 · 세션 서버는 이 표를 안 채운다)
    except Exception:
        pre = None                         # 못 읽음 — 「시가 대비」 만 센다 · 응답 preMissing 으로 알린다
    for u in cand:
        b = bars.get(u["code"])
        fresh = proxy._minutes_fresh_upto(u["code"]) if live_today else None
        snapped = False
        if live_today and (fresh is None or fresh < bar_end or not b or not b["open"] or b["close"] is None):
            s0 = _snap_get(day, 0, u["code"])   # 1분봉을 아직 끝난 뒤 못 받았다 — 봉이 끝난 순간 받은 묶음 시세가 있으면 그 값(현재가 = 끝 값 · 시가)
            if s0:
                b = {"open": (b or {}).get("open") or s0[1], "close": s0[0], "high": None, "volume": None}
                snapped = True
            elif b and b["open"] and b["close"] is not None:
                pending += 1                 # 그 봉을 끝난 뒤에 아직 안 받았다 — 덜 찬 값일 수 있다
                continue
        if not b or not b["open"] or b["close"] is None:
            no_bar += 1
            continue
        pct = (b["close"] - b["open"]) / b["open"] * 100
        pp = (pre or {}).get(u["code"])
        pre_pct = (b["close"] - pp) / pp * 100 if pp else None
        mp, late = {}, False                 # 시가부터 2분 · 3분 끝 값의 시가 대비 % — 그 봉이 끝나고 끝난 뒤 받은 것만(덜 찬 봉으로 안 고름)
        for k in (1, 2):
            if live_today and now_min < bar_end + k:
                continue                     # 그 봉이 아직 안 끝났다
            c = (later.get(u["code"]) or {}).get(k)
            if live_today and (fresh is None or fresh < bar_end + k):
                sk = _snap_get(day, k, u["code"])
                if sk:
                    c, snapped = sk[0], True     # 그 봉이 끝난 순간 묶음 시세
                else:
                    late = True              # 끝났는데 아직 안 받았다 — 먼저 받기가 곧 채운다
                    continue
            if c is not None:
                mp[k] = (c - b["open"]) / b["open"] * 100
        pending_later += late                # 종목 수로 센다(분마다 따로 세지 않는다 · 개념정의 검수 11-23)
        by = _by(pct, pre_pct, mp, pcts)
        snap_used += snapped
        if by:                             # 하나라도 걸리면 든다 · by = 걸린 셈(open 시가 대비 · pre 프리장 대비 · m2 2분 · m3 3분)
            rows.append({"src": "봉 끝 시세" if snapped else "1분봉","code": u["code"], "name": u["name"], "market": u["market"], "cap": u["cap"],
                         "open": b["open"], "close": b["close"], "high": b["high"], "volume": b["volume"],
                         "pct": round(pct, 2), "pre": pp, "prePct": round(pre_pct, 2) if pre_pct is not None else None,
                         "m2Pct": round(mp[1], 2) if 1 in mp else None, "m3Pct": round(mp[2], 2) if 2 in mp else None, "by": by})
    rows.sort(key=lambda x: -x["pct"])
    phase = "pending" if pending else "nodata" if cand and no_bar == len(cand) else "done"
    return dict(head, phase=phase, rows=rows, candidates=len(cand), pending=pending, noBar=no_bar, capMissing=cap_missing, etfOut=etf,
                risePct=rise_pct, preRisePct=pre_rise_pct, preMissing=pre is None, preCount=len(pre) if pre is not None else None,
                rise2Pct=m_pcts[1], rise3Pct=m_pcts[2], lastMin=LAST_MIN, pendingLater=pending_later,
                snapUsed=snap_used if live_today else None, snapAt={k: v.get("at") for k, v in _snap["k"].items()} if live_today and _snap.get("day") == day else {},
                lastTo="%02d:%02d" % divmod(open_min + LAST_MIN, 60))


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
    target = min((sec - FIRST_GRACE_SEC) // 60, open_min + LAST_MIN)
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
    for k in range(LAST_MIN):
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
                    print("  [초반상승] 시가부터 %d분 봉 끝 시세 %s~%s — %d종목 · 못 받음 %d" % (k + 1, v["from"], v["at"], len(v["px"]), v["err"]), flush=True)
            except Exception as e:
                print("  [초반상승] 봉 끝 시세 못 받음 — %s" % type(e).__name__, flush=True)
            time.sleep(0.25)

    threading.Thread(target=loop, daemon=True, name="open-rise-first").start()
    threading.Thread(target=snap_loop, daemon=True, name="open-rise-snap").start()
    return True
