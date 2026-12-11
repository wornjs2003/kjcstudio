# -*- coding: utf-8 -*-
"""단타 30 판 — 평일 09:06 단타 상위 30 을 그날 판으로 굳히고 30분마다 값을 적는다 · 30거래일 (2026-11-11).

재권님(시황분석1 창 17:4x) — 「단타 목록 상위 30개를 소팅해서 9시 6분에 배수(매수)하고 9시반 10시 등 30분 단위로 2시까지 가격 추적하도록
셋팅해줘」 → 「위에 날짜도 넣어줘 30일 추적가능하도록」 → 「관심을 제외하고 지난 20일의 정보가 필요해」(18:0x) · 서버 몫은 작업우선순위가
개발2 에 배분(18:15) → 안에 「시가총액순이 아니고 칩이 많이 걸린순으로 해줘」 · 「칩이 많이 걸리고 등락이 높고 시총이 높은순」(18:1x) → 「단타칩에 걸리는 우선순위 소팅하는룰 체크해서 그룰대로 하면되」 → 「칩수가 많은순 초반상승이높은순 시총순 이렇게 해서 올려」(19:1x).
화면은 Insight 「종목 고르는 룰」(company-setup/js/strategy-dt30.js · 시황분석1)이 읽는다.

    단타       아래 ov_chips() 중 **하나라도** 든 종목(재권님 18:5x 「100개까지」 — 홈 「단타」 는 둘 이상 · 화면이 칩을 끄고 켜며 다시 셈).
               칩 재료는 홈과 같다(holdings/js/home.js 의 OV_CHIPS · ovList — 칩 목록은 둘 다 칩 룰 표 한 곳).
               재료는 화면이 받는 서버 값 그대로 — 관심 · 수급(watchlist 문서 · 자동 묶음이 수급) · 프리장(pre_flow) · VI·급등(intraday_alerts) ·
               매수(「매수」 판 rows 전부) · 초반상승(open_rise) · 장외(순위 목록 시세의 regPct > 0 · 11-18 더함 — 서버가 평일 07:30~15:30 비워 아침 판에는 보통 안 든다).
               관심 · 프리장 · 매수는 시가총액 cap_min_eok() 억원 아래를 뺀다(화면 capBelowMin · 시가총액을 모르면 안 뺀다)
               **화면과 이 파일 두 곳에 셈이 있다** — 값 한 곳으로 모으는 것은 개발1 카드 「관심 아래 칩 룰 값 한 곳」(화면이 서버를 받는 쪽)
    차례       시가 대비 등락률(openRise) 높은 순 → 칩 수(점수표면 점수 합) 많은 순 → 시가총액 큰 순 — 상위 TOP_N(11-23 재권님 · sort_rows)
               (재권님 19:1x 「칩수가 많은순 초반상승이높은순 시총순 이렇게 해서 올려」 · 초반상승에 안 든 종목은 같은 칩 수 안에서 뒤)
               홈 「단타」 칩은 칩 수 → 시가총액이다 — 이 판만 초반상승을 둘째로 둔다
    VI 값     rows[].viPx {at, px, src 「vi」(VI 발동가) | 「1m」(그 분 1분봉 시가)} | null — VI 없음 · 못 잼 · 매수 시점 「VI 발동」 고르기용
               (재권님 「매수 타이밍을 9시1분 과 vi발동 두개를 고를수 있게 해줘. 그것에 맞춰서 차익도 달라지게」 11-18 19:2x · 차익 셈은 화면)
    09:01 값   rows[].px1 {at, px, src 「1m」 | 「now」} | null — 첫 1분봉(여는 시각 ~ +1분) 종가 · 1분봉이 없으면 그때 현재가 · 그것도 없으면 null ·
               지난 판은 1분봉이 남은 날(11-12 부터)만 읽을 때 채움 — 재권님 「9시 1분 등락도 넣어줘 이쯤 살거니깐」(11-18 19:1x) · meta.px1At
    N분 뒤 값  rows[].pxMin {"1"~"5": {at, px, src} | null} · meta.pxMinAt {"1": "HH:MM" …} — 정규장 여는 시각 + N분의 값(그 분 1분봉 종가 ·
               없으면 그때 현재가 src 「now」 · 못 재면 null) · px1 은 pxMin "1" 과 같은 값 — 재권님 「사는 시간도 쓸수있게 해줘 9시 1분~ 5분 사이에 살거야」(11-19 12:2x)
               늦게 여는 날(수능 10:00)은 여는 시각 + N분(10:01~10:05) — 11-19 「응 해줘」
    수급       rows[].flow {HHMM: {ff, pg, fr, inst, at} | null} — 30분 칸마다 그때 외국계 창구(주) · 프로그램(원) · 외국인 · 기관 추정가집계(주) 순매수를 적어 굳힘 ·
               rows[].flowNow · meta.flowNowAt — 그날 판(안 끝남)은 09:00 뒤 FLOW_NOW_SEC 마다 지금 값 · 못 받은 칸 · 지난 시각은 null(못 잼) — 묶음 ③
    칩 시각    rows[].chipAt {칩: "HH:MM"} — 그 칩이 그날 판의 그 줄에서 처음 보인 시각 — 칩이 생긴 때가 아니라 판이 처음 본 때다(판을 짓는 08:00 ·
               다시 세는 1분마다 · 늦게 나온 칩은 채운 때 — 08:00 전에 이미 있던 칩은 「08:00」 · 서버가 늦게 뜨면 그 시각) · 다시 세어 빠진 칩은 지운다 ·
               지난 날 다시 센 판은 칸이 없다(그때 언제 붙었는지 기록이 없다) — 묶음 ② 재권님 「응 만들어」(11-18 18:0x)
    처음 시각  rows[].viAt · surgeAt — VI · 급등이 그날 처음 난 시각(HH:MM:SS · 없으면 null) · 오늘 판은 VI · 급등 알림이 본 시각(급등은 이 서버가 처음 본 때) ·
               지난 날 다시 센 판은 VI 는 KIS VI 현황의 발동 시각 · 급등은 5분봉이라 그 봉 시작 「HH:MM~」(surgeApprox true) — 묶음 ① 재권님 「응 만들어」(11-18 18:0x)
    하위 칩    rows[].subs {칩: [하위]} — VI·급등: VI · 급등 / 매수: ①~④(「매수」 판 tier) / 관심: 든 묶음 이름(자동 묶음 빼고)
    칩 이름    rows[].chips 는 그때 걸린 칩 이름 전부(셈에 안 드는 볼린저 · 현재상승도 적는다 — 시황분석1 「관심 하위의 룰들」)
    매수가     09:06 그때 현재가(buy) — 시세는 fetch_quotes_multi(캐시 먼저 · 30종목씩 묶음)
    지금 값    그날 판(closed false)은 주소가 부를 때 rows[].now(현재가) · nowAt · meta.refreshMs(다시 받을 주기 · 서버 값) — 14:00 칸을 다 적으면 closed true 로 굳힘
    값        px{HHMM} — TIMES 각 시각에 끝난 5분봉 종가(DB candles · 그 봉을 끝난 뒤 받았으면) · 없으면 그때 현재가(pxSrc 「now」)
    저장      market.db dt30(날 · 판 JSON) — 쓰기 되는 서버(8765)만 · 한 번 굳힌 날은 다시 안 굳힌다 · DAYS_KEEP 거래일 넘으면 지운다
    주소      GET /api/kis/dt30?day=YYYYMMDD — day 를 빼면 마지막 날 · meta.days 는 남긴 날(최근 먼저)

하락 뺌    전일 종가 대비 등락률(pct)이 drop_below_pct() 아래인 종목은 판에 안 넣는다 — 재권님 「단타에 하락인 종목은 필요없어」 →
               「거래량 많은 종목중에 하락인건 제외한다는 룰 넣어봐」(11-12) · 09:35 굳히기 전까지 1분마다 다시 셀 때 그때 값으로 넣고 뺀다 ·
               굳힌 뒤 내려간 종목은 그대로 둔다(이미 산 값) · 등락률을 모르면 안 뺀다(못 잼은 하락이 아니다) · 뺀 수는 meta.dropDown
               판에 들었다가 빠진 종목도 굳히기 전 다시 셀 때 다시 들 수 있다(「다시 안 넣음」 meta.out 은 11-20 없앰 · 빠짐은 meta.gone) ·
               없다가 조건이 맞게 된 종목은 넣는다 — 재권님 「처음 들었다가 빠지면 제외하고 없다가 값이 적용되는 목록은 넣는다」(11-12 11:3x) →
               「밀린건 넣지 않는다로 룰 만들자」(11-13 · qa 가 09:07↔09:32 판에서 다시 든 18 종목 매수가가 바뀐 것을 찾음)

못 받은 칩은 meta.missing 에 이름으로 남긴다(「0 종목」 과 「못 받음」 을 가른다).
"""
import json
import re
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone

import chip_rules      # 칩 목록 · 문턱 한 곳(11-20)
import market_hours    # 휴장 셈 · 보관 거래일(KEEP_TRADE_DAYS) 한 곳
import dart            # 시가총액 문턱(UNIVERSE_MIN_CAP_EOK) 한 곳 — 모듈을 읽을 때 쓴다(dart 는 이 파일을 안 부른다)

KST = timezone(timedelta(hours=9))
TOP_N = 100                  # 재권님 18:5x 「상위 30개면 소팅에 걸리는게 적을수 있으니 지금 100개까지 늘려놔」
BUY_AT = (8, 0)              # 판 짓기 시작 — 재권님 「단타 목록은 8시부터 계속 리스트 나오게 해줘」(11-18 · 시황분석 창 · 작업우선순위 경유 · 안에 「응」 17:0x) · 그 전 09:01 — 재권님 「9시 6분에 배수」 → 「9시 5분에 무조건 갱신」(11-12 09:1x) → 「9시 1분에 바로 단타 리스트 뜨도록 … 못가져온 값은 못가져온대로 … 무슨값인지만 인지되도록」(09:2x · 작업우선순위 경유) · 빠진 칩은 meta.missing · 들어오면 patch_late 가 채움
TRACK_FROM = (9, 30)         # 값 적는 첫 시각
TRACK_TO = (14, 0)           # 값 적는 끝 시각 — 「2시까지」
TRACK_STEP = 30              # 분 — 「30분 단위로」
BAR_MIN = 5                  # 5분봉 길이(분)
BUY_LATE = (10, 30)          # 굳히는 시각 — 재권님 「굳히기는 10시반으로」(11-18 · 안에 「응」 17:0x) · 그 전 「9시 35분에 굳히는걸로」(11-12 09:2x) · BUY_AT 부터 이때까지 판을 다시 세고 이 뒤로는 줄을 안 바꾼다 · 서버가 이 뒤에 뜨면 그날 판은 안 짓는다 · 늦게 여는 날(수능)에도 10:30 그대로 — 재권님 「가」(11-20 09:0x · 11-19 에 11:30 까지 밀려 판이 바뀐 일)
OPEN_AT = (9, 0)             # 정규장 첫 값 — 그 전(BUY_AT ~ 09:00)에 든 종목의 매수가는 이 시각 정규장 시가(rows[].buyWait 가 그 표시 · 09:00 뒤 첫 다시 세기에 채움)
# 「한 번 빠지면 그날 다시 안 넣음」(OUT_FROM 09:01 · meta.out)은 없앴다 — 재권님 「9시 1분 뒤 한 번 빠진 종목은 다시 넣지 않는다 - 이룰없애」
# (11-20 10:2x · 한미약품이 09:23 하락뺌으로 빠진 뒤 +5% 인데 판에 못 듦). 굳히기 전 다시 셀 때 빠진 종목도 다시 들 수 있다 · 다시 들면 새로 든 줄(매수가는 다시 든 순간 값) ·
# 빠짐은 meta.gone 에 그대로 쌓인다 · 굳힌 줄(세 번 굳히기)은 그대로 안 빠진다. 옛 판의 meta.out 은 읽지 않는다.
PRE_WAIT = ("초반상승",)   # 09:00 전에는 값이 날 수 없는 칩 — 못 받음(missing)이 아니라 기다림(meta.wait)
# 「매수」 는 어림을 08:00 부터 — 재권님 「매수 목록중에 초반에 받을수 있는게 있지않나? 프리장에서」 → 「아니 매수는 그전에 받을수 있는 값 받으라고 했는데」
# (11-18 17:2x · 시황분석1 경유). 장 전은 프로그램만(early_buy pre) — 외국계 창구는 거래소(J) 창구라 장 전 체결이 없어 오늘 값이 없고 어제 값이 올 수 있다.
# 어림을 하나도 못 받으면 그때만 wait 에 「매수」(못 받음 아님) · 가집계(①~④)는 09:30 첫 입력이라 그대로 기다림(patch_late 가 채움)
# VI·급등 은 08:00 부터 — 재권님 「8시부터 받을수 있는 정보는 다 받으면 좋을거같은데. 단타 칩들은 정보가 빠르게 들어올수록 좋아」 →
# 장 전 VI(KIS VI 현황 08시대 — 넥스트 프리장으로 보임 · 11-19 08시대에 잴 것) · 장 전 급등(통합 등락률 순위 · 전일 종가 대비 SURGE_PCT 이상)에 「응 해줘」
# (11-18 17:2x · 시황분석1 경유). 텔레그램 알림(intraday_alerts)은 정규장만 그대로 — 단타 판만 pre_vi_surge 로 따로 읽는다 · 매수 어림(외국계 창구 · 프로그램)도 안 부른다
PAST_BUY_AT = (9, 1)         # 지난 날 다시 세기(rebuild)의 기준 시각 — 11-18 전 판 셈 그대로 둔다(지난 날을 10:30 기준으로 다시 세지 않는다 · 지시 밖)
PAST_LATE = (9, 35)          # 〃 VI·급등 창 끝
DAYS_KEEP = market_hours.KEEP_TRADE_DAYS   # 판을 들고 있는 거래일 — 1년(11-20 재권님 「한달로 지정됬지만 1년으로 넓히고 점점 늘려갈수 있다」 · 그 전 30) · 값은 market_hours 한 곳
# 칩 목록 · 문턱 — 서버 표 한 곳(chip_rules · 룰 문서 rules.chips 가 있으면 그것 · 11-20 개발1 표 · 개발2 받기로) · 부를 때마다 지금 값
def cap_min_eok():
    """시가총액 문턱(억원) — dart.rank_min_cap_eok() 한 곳(재권님 「3000으로 통일」 11-20)."""
    return dart.rank_min_cap_eok()


def now_rise_pct():
    """「현재상승」 — 시가 대비 %(화면도 /api/kis/chip-rules 로 같은 값)."""
    return chip_rules.get("현재상승", "nowRisePct")


def drop_below_pct():
    """하락 뺌 — 전일 종가 대비 이 % 아래는 판에 안 넣는다(0 이면 보합은 남긴다 · 재권님 11-12)."""
    return chip_rules.get("단타", "dropBelowPct")


def ov_chips():
    """단타 셈에 드는 칩과 차례(tuple) — 11-18 뒤 판은 「수급」 이 「관심」 으로 합쳐져 안 나온다(지난 날 판에는 남는다)."""
    return tuple(chip_rules.get("단타", "ovChips"))
TICK = 20
NX_AT = (8, 5)               # 다음 날 프리장 값 시각 — 재권님 「이종목들 내일 프리장에 8시 5분에 얼마인지 체크해서 넣어줘 … 어제에 프리장 8시5분 이라고 칸이 있어야 되고」(11-18 16:3x · 시황분석1 창 · 작업우선순위 경유)
NX_NOW_UNTIL = (8, 20)       # 이때까지는 넥스트레이드 현재가(src 「now」) · 넘으면 그날 08:05 1분봉 종가(src 「1m」)
NX_SKIP = ((8, 55), (9, 40)) # 1분봉 되찾기를 미루는 때 — 판 굳히기 · 다시 세기(BUY_AT ~ BUY_LATE)에 KIS 몫을 비켜선다

_SCHEMA = "CREATE TABLE IF NOT EXISTS dt30 (day TEXT PRIMARY KEY, saved_at TEXT, board TEXT NOT NULL)"
_status = {"frozen": None, "error": None}


def _now():
    return datetime.now(KST)


_late = {"day": None, "at": 0.0, "min": 0}


def late_min(proxy, now=None, day=None):
    """그날 정규장이 보통 날보다 몇 분 늦게 여나 — 0 보통 · 수능(10:00)이면 60. market_hours 표 한 곳 · 못 읽으면 0(보통 날로 본다) · 5분 둘레로 다시 읽음.
    늦게 여는 날은 판의 정규장 시각들(OPEN_AT · 값 적는 시각)을 그만큼 뒤로 민다 — 굳히는 시각(BUY_LATE)은 안 민다(재권님 「가」 11-20 09:0x · 10:30 그대로) —
    재권님 「가로 해줘」(11-19 08:3x · (가) 1시간 미룸 — 매수가 10:00 시가). BUY_AT(판 짓기 08:00) · 지난 날 다시 세기(PAST_*)는 그대로."""
    now = now or _now()
    other = day is not None and day != now.strftime("%Y%m%d")     # 지난 날(다시 세기) — 그날 표를 읽고 캐시는 안 씀
    day = day or now.strftime("%Y%m%d")
    if not other and _late["day"] == day and time.time() - _late["at"] < 300:
        return _late["min"]
    m = 0
    try:
        import market_hours
        t = market_hours.today(proxy, day=day, now=now)
        if t.get("open") is not False:
            a, u = t["reg"][0], t["usual"]["reg"][0]
            m = max(0, (int(a[:2]) * 60 + int(a[2:])) - (int(u[:2]) * 60 + int(u[2:])))
    except Exception:
        m = 0
    if not other:
        _late.update(day=day, at=time.time(), min=m)
    return m


def _sh(hm, off):
    """(시, 분) 을 off 분 뒤로 — (시, 분)."""
    return divmod(hm[0] * 60 + hm[1] + off, 60)


def times(off=0):
    """값 적는 시각들 ['0930', '1000', … '1400'] · off 분 늦게 여는 날은 그만큼 뒤로."""
    out, m = [], TRACK_FROM[0] * 60 + TRACK_FROM[1] + off
    while m <= TRACK_TO[0] * 60 + TRACK_TO[1] + off:
        out.append("%02d%02d" % divmod(m, 60))
        m += TRACK_STEP
    return out


def _six(code):
    code = str(code or "")
    return code if code.isdigit() and len(code) == 6 else None


def chips_now(proxy, cfg, early=True, pre=False):
    """지금 걸린 칩 — ({코드: {이름, 칩 집합}}, 못 받은 칩 이름 목록, 시가총액 {코드: 억원}).
    pre — 09:00 전: PRE_WAIT 칩(매수 · 초반상승)과 볼린저는 안 부르고 못 받음에도 안 넣는다(build 가 meta.wait 로) · VI·급등 은 장 전 것(pre_vi_surge)."""
    import dart, docstore, intraday_alerts, open_rise, pre_flow, signal_watch
    uni = dart.universe_rows_on(_now().strftime("%Y%m%d"))   # 그날 장 열기 전 목록(전일 종가 기준 · 11-30)
    cap = {r["stock_code"]: r["market_cap"] for r in uni}
    mkt = {r["stock_code"]: r["market"] for r in uni}
    try:                                   # 순위 목록 밖은 KIS 종목 마스터(nxt_pre 가 받아 둔 전 종목 시장 표)로 채운다
        import nxt_pre
        for c, m in list(nxt_pre.MARKET_OF.items()):
            mkt.setdefault(c, str(m).upper())
    except Exception:
        pass
    # 시가총액 문턱 — 감시 목록(dart · 3천억 이상 전부)에 없거나 문턱 아래면 칩 종류와 관계없이 뺀다(아래 return 둘 · _cap_keep).
    # 전에는 「감시 목록에 시총이 있고 문턱 아래」 만 걸러 목록 밖(사실상 3천억 아래) VI·급등 · 매수 어림 종목이 판에 들었다
    # (11-23 09:13 판 16줄 중 12줄 · 재권님 「단타칩에 3천억 미만인 종목들이 많이 걸려있는데 이거 필터링 안되고 있는건가?」 → 「빼고 굳힌거에도 빠져야돼」)
    # 감시 목록을 못 읽었으면(빈 표) 거르지 않는다 — 다 빼면 판이 빈다
    small = lambda c: bool(cap) and (cap.get(c) is None or cap[c] < cap_min_eok())
    hit, missing = {}, []

    def put(code, name, chip, sub=None, at=None, px=None):
        code = _six(code)
        if code:
            g = hit.setdefault(code, {"name": name or "", "chips": set(), "subs": {}})
            g["chips"].add(chip)
            if sub and sub not in g["subs"].setdefault(chip, []):
                g["subs"][chip].append(sub)
            if not g["name"] and name:
                g["name"] = name
            if at and chip == "VI·급등" and sub in ("VI", "급등"):
                _first_at(g, sub, at, px)

    try:
        watch_chips(docstore.read_doc("watchlist"), put, small)
    except Exception:
        missing.append("관심")
    pf = None
    try:
        pf, _, _ = pre_flow.fetch(proxy, cfg)
        if pf is None:
            missing.append("프리장")
        for r in (pf or {}).get("rows") or []:
            if not small(r.get("code")):
                put(r.get("code"), r.get("name"), "프리장")
    except Exception:
        missing.append("프리장")
    if pre:                                # 「거래비율」 장 전 — 넥스트레이드 프리장 거래로(재권님 「단타창이 8시 프리장 시작되면 그때부터 동작하도록」 → 「응」 11-26)
        try:                               # 프리장 누적 거래량 ÷ 풀린 주식수 × 100 ≥ 칩 룰 거래비율.turnPct(장중과 같은 문턱 · 11-18~26 셈으로 하루 3~7 종목)
            t_pct = float(chip_rules.get("거래비율", "turnPct"))
            tn = (pf or {}).get("turn")
            if tn is None:
                missing.append("거래비율")
            for c, t in (tn or {}).items():
                if t >= t_pct and not small(c):
                    put(c, None, "거래비율", "프리장")
        except Exception:
            missing.append("거래비율")
        try:                               # 「거래비율급증」 장 전 — 프리장 누적 거래량 ÷ 앞 거래일 같은 시각까지 프리장 누적 거래량 × 100 ≥ 칩 룰 거래비율급증.turnPrevPct
            p_pct = float(chip_rules.get("거래비율급증", "turnPrevPct"))   # 장중과 같은 문턱 — 재권님 「가」(11-26 · 하루 12~111 종목인 줄 아시고)
            vols = (pf or {}).get("vols")
            pd, pv = pre_flow.prev_vols_at(proxy, _now().strftime("%Y%m%d"), _now().strftime("%H%M"))
            if vols is None or not pv:
                missing.append("거래비율급증")     # 오늘 값 · 앞 날 같은 시각 값이 없음(앞 날 값은 11-27 부터 쌓임) — 0 이 아니라 못 받음
            for c, v in (vols or {}).items():
                if pv.get(c) and v / pv[c] * 100 >= p_pct and not small(c):
                    put(c, None, "거래비율급증", "프리장")
        except Exception:
            missing.append("거래비율급증")
        try:                               # 「돈몰림」 장 전 — 섹터 수급 판 프리장 칸(08:00~08:45 · 넥스트레이드)으로 같은 셈 · 프리장 칸은 매수 · 매도가 없어 묶음 등락 오름으로(money_chip 한 곳)
            import money_chip              # (재권님 「단타창이 8시 프리장 시작되면 그때부터 동작하도록」 → 「응」 11-26 · 지난 날 셈 08:45 에 0~12 묶음 · 08:15 에 많게 59)
            mh, why = money_chip.hits(proxy, [c for c in cap if not small(c)])
            for c, subs in mh.items():
                for sb in subs:
                    put(c, None, money_chip.CHIP, sb)
            if why:
                missing.append(money_chip.CHIP)
        except Exception:
            missing.append("돈몰림")
    try:                                   # 장외 — 홈 「장외」 칩과 같은 값(순위 목록 시세의 regPct · 정규장 종가 대비) · 오른 것만 · 시가총액 문턱 아래 뺌
        # 재권님 「한곳에서 받는건데 이미 받은값은 그걸 가져와야 하고」(11-18 17:3x · 시황분석1 경유) — 시세 캐시를 함께 탄다(PRICE_CACHE_TTL)
        # 서버가 평일 07:30~15:30 장외 값을 비우므로(kis_proxy after_cleared) 08:00 ~ 10:30 판에는 보통 안 든다
        if not proxy.after_cleared():
            names = {r["stock_code"]: r["name"] for r in uni if not small(r["stock_code"])}   # 문턱 아래는 처음부터 안 물음(KIS 몫)
            q, _ = proxy.fetch_quotes_multi(cfg, list(names), max_age=proxy.PRICE_CACHE_TTL)
            for c, v in q.items():
                if v.get("regPct") is not None and v["regPct"] > 0 and not small(c):
                    put(c, names.get(c) or v.get("name"), "장외")
    except Exception:
        missing.append("장외")
    try:
        pre_vi_surge(proxy, cfg, _now().strftime("%Y%m%d"), put, pre)
    except Exception:
        missing.append("VI·급등")
    try:                                   # 「미국강세」 — 어제 미국 상위 묶음의 국내 짝 업종 · 테마 종목(셈은 us_kr · 장 전에도 셈 — 미국 값은 밤에 이미 있음 · KIS 안 부름)
        uh, uwhy = us_strong(proxy, _now().strftime("%Y%m%d"), [c for c in cap if not small(c)])
        for c, subs in uh.items():
            for sb in subs:
                put(c, None, US_CHIP, sb)
        if uwhy:
            missing.append(US_CHIP)                      # 오늘 한국 장날 짝이 없음(쉬는 날 · 미국 일봉 못 받음) — 0 이 아니라 못 받음
    except Exception:
        missing.append(US_CHIP)
    if pre:
        if early and early_buy(proxy, cfg, [c for c in hit if not small(c)], put, pre=True) is not None:
            missing.append("매수어림")                 # build 가 meta.early · approx 로
        else:
            missing.append("매수대기")                 # 장 전에 어림을 하나도 못 받음 — build 가 wait 로
        try:
            pre_log_put(proxy, hit, (pf or {}).get("rows") or [])
        except Exception as e:
            print("  [단타 프리장 기록] 못 씀 — %s" % type(e).__name__, flush=True)
        try:
            hit = _day_fix(proxy, hit, missing)       # 장 전 — 하루 고정 칩을 바퀴마다 적어 둠(프리장은 08:50 뒤 그 값으로)
        except Exception as e:
            print("  [단타 30] 하루 고정 칩 못 적음 — %s" % proxy.safe_message(e, 120), flush=True)
        return _cap_keep(hit, small), missing, cap, mkt
    try:
        for it in intraday_alerts.today().get("items") or []:
            put(it.get("code"), it.get("name"), "VI·급등", "VI" if it.get("kind") == "vi" else "급등", at=it.get("t"), px=it.get("price"))
    except Exception:
        missing.append("VI·급등")
    try:
        jd, _ = proxy.fetch_joint_buy(cfg)
        if jd is None or not jd.get("rows"):
            missing.append("매수")
        for r in (jd or {}).get("rows") or []:
            if not small(r.get("code")):
                put(r.get("code"), r.get("name"), "매수", "①②③④"[r["tier"] - 1] if r.get("tier") in (1, 2, 3, 4) else None)
    except Exception:
        missing.append("매수")
    if "매수" in missing and early and early_buy(proxy, cfg, [c for c in hit if not small(c)], put) is not None:
        missing.remove("매수")
        missing.append("매수어림")                     # build 가 meta.early 로 옮긴다 — 못 받은 칩이 아니다
    try:
        b, _ = open_rise.fetch(proxy)
        if b.get("phase") in ("pending", "nodata"):
            missing.append("초반상승")
        for r in b.get("rows") or []:
            put(r.get("code"), r.get("name"), "초반상승")
            if _six(r.get("code")) and r.get("pct") is not None:
                hit[r["code"]]["rise"] = r["pct"]          # 첫 5분봉 시가 대비 % — 줄 세우기 둘째 열쇠
    except Exception:
        missing.append("초반상승")
    try:                                   # 「거래비율」 · 「거래비율급증」 — 따로 붙는다 (server/vol_chip.py · 재권님 11-23 「각각 칩으로」 · 「두개야」 16:3x)
        import vol_chip
        vb, _ = vol_chip.hits(proxy, cfg)
        for r in vb.get("rows") or []:
            for c in r.get("chips") or []:
                put(r.get("code"), r.get("name"), c)
    except Exception:
        missing.extend(["거래비율", "거래비율급증"])
    try:
        day = _now().strftime("%Y%m%d")
        for it in signal_watch.today_lows(proxy).get("items") or []:
            if str(it.get("ts", ""))[:8] == day and not small(it.get("code")):
                put(it.get("code"), it.get("name"), "볼린저")   # 셈에 안 듦 · 다른 칩 없어도 혼자 붙음(11-25 재권님 「각 칩은 독자로 적용되어야 하는데」 → 「응 해줘」)
    except Exception:
        pass
    if not pre:
        try:                               # 「돈몰림」 — 돈이 몰리는 업종 · 테마 묶음의 종목(셈은 money_chip · 값 칸은 chip_rules 「돈몰림」 · 11-25 재권님 「처음부터 셈이되도록 켜줘」)
            import money_chip
            mh, why = money_chip.hits(proxy, [c for c in cap if not small(c)])
            for c, subs in mh.items():
                for sb in subs:
                    put(c, None, money_chip.CHIP, sb)
            if why:
                missing.append(money_chip.CHIP)
        except Exception:
            missing.append("돈몰림")
        try:                               # 「현재상승」 — 감시 목록(3천억 이상) 전부의 시가 대비 % · 다른 칩 없어도 혼자 붙음(11-25 · 위와 같은 말씀)
            import turnover                # 시세는 turnover 장중 바퀴(TURN_INTERVAL)가 받아 둔 묶음 캐시를 그 나이 안에서 그대로 씀 — 새 호출은 캐시에 없는 종목만
            codes = [c for c in cap if c.isdigit() and len(c) == 6 and not small(c)]
            import market_hours
            age = turnover.TURN_INTERVAL if market_hours.in_regular(proxy) else 24 * 3600   # 정규장 가름은 market_hours 한 곳(쉬는 날 · 늦게 여는 날 · 개념정의 덧 11-25)   # 장 밖(마감 뒤 · 주말 · 쉬는 날)은 값이 안 바뀜 — 들고 있는 값을 쓰고 없는 종목만 한 번 받음(qa 덧 11-25 · 1분마다 27건 새로 부르던 것)
            qs, _ = proxy.fetch_quotes_multi(cfg, codes, max_age=age) if codes else ({}, {})
            for c, q in qs.items():
                if q.get("open") and q.get("price") and (q["price"] / q["open"] - 1) * 100 >= now_rise_pct():
                    put(c, q.get("name"), "현재상승")   # 셈에 안 듦 — 이름만(_live_calc 가 그 바퀴 시세로 다시 봄)
        except Exception:
            missing.append("현재상승")
    try:
        hit = _day_fix(proxy, hit, missing)           # 하루 고정 칩 — 여는 시각에 굳힌 목록으로(재권님 「응」 11-26)
    except Exception as e:
        print("  [단타 30] 하루 고정 칩 못 굳힘 — %s" % proxy.safe_message(e, 120), flush=True)
    return _cap_keep(hit, small), missing, cap, mkt


def _cap_keep(hit, small):
    return {c: g for c, g in hit.items() if not small(c)}


def drop_small(proxy, b):
    """그날 판(굳힌 줄 포함)에서 시가총액 문턱 밖 종목을 뺀다 — 감시 목록에 없거나 문턱 아래 · 감시 목록을 못 읽으면 안 뺌.
    뺀 줄은 meta.capDrop [{code, name, at}] 에 남기고 남은 줄 rank 를 다시 1부터 → 뺀 수(재권님 「빼고 굳힌거에도 빠져야돼」 11-23)."""
    import dart
    cap = {r["stock_code"]: r["market_cap"] for r in dart.universe_rows_on(b["day"])}   # 그날 전일 종가 기준(11-30)
    if not cap:
        return 0
    lo = cap_min_eok()
    out = [r for r in b.get("rows") or [] if cap.get(r["code"]) is None or cap[r["code"]] < lo]
    if not out:
        return 0
    at = _now().strftime("%H:%M:%S")
    b["meta"].setdefault("capDrop", []).extend({"code": r["code"], "name": r.get("name"), "cap": cap.get(r["code"], r.get("cap")), "at": at} for r in out)   # 목록 밖이면 줄의 시총(qa 덧)
    gone = {r["code"] for r in out}
    b["rows"] = [r for r in b["rows"] if r["code"] not in gone]
    for i, r in enumerate(sorted(b["rows"], key=lambda r: r.get("rank") or 1e9)):
        r["rank"] = i + 1
    return len(out)


def _first_at(g, sub, at, px=None):
    """VI · 급등 처음 시각을 줄에 — viAt · surgeAt(HH:MM:SS · 가장 이른 것). 단타 판 묶음 ① — 재권님 「응 만들어」(11-18 18:0x).
    VI 는 그때 발동가도(viPrice) — 매수 시점 「VI 발동」 고르기(재권님 「매수 타이밍을 9시1분 과 vi발동 두개를 고를수 있게」 11-18 19:2x)."""
    k = "viAt" if sub == "VI" else "surgeAt"
    if not g.get(k) or at < g[k]:
        g[k] = at
        if sub == "VI":
            g["viPrice"] = px


_pre_hits = {}        # 날 → {코드: (이름, {하위})} — 장 전(08:00~09:00)에 본 VI · 급등 · 09:00 뒤에도 그날 판 칩으로 남긴다(서버 재시작이면 VI 는 다시 읽고 급등은 잃음)


def pre_vi_surge(proxy, cfg, day, put, pre):
    """장 전 VI · 급등을 「VI·급등」 칩으로 — 정규장 것은 intraday_alerts 몫(chips_now). 그날 처음 부를 때와 장 전 동안은 VI 현황을 다시 읽는다.
    VI — KIS VI 현황(상승 · 그날 · 최근 30건)에서 발동 시각이 09:00 전인 것 · 급등 — 장 전에만 통합 등락률 순위(전일 종가 대비) SURGE_PCT 이상."""
    import intraday_alerts as ia
    seen = _pre_hits.setdefault(day, {})
    for k in [d for d in _pre_hits if d != day]:
        _pre_hits.pop(k, None)
    if pre or "_vi" not in seen:
        for r in ia._vi_rows(proxy, day):
            h = (r.get("cntg_vi_hour") or "").strip().zfill(6)
            code = _six((r.get("mksc_shrn_iscd") or "").strip())
            if code and h < "%02d%02d00" % _sh(OPEN_AT, late_min(proxy)):
                v = seen.setdefault(code, [(r.get("hts_kor_isnm") or "").strip(), set(), {}, None])
                v[1].add("VI")
                t = "%s:%s:%s" % (h[0:2], h[2:4], h[4:6])
                if not v[2].get("VI") or t < v[2]["VI"]:
                    v[2]["VI"] = t
                    try:
                        v[3] = float(r.get("vi_prc") or 0) or None    # VI 발동가
                    except (TypeError, ValueError):
                        v[3] = None
        seen["_vi"] = True
    if pre:
        for r in proxy.fetch_movers(cfg, "up", "all") or []:
            code = _six(r.get("code"))
            if code and r.get("pct") is not None and r["pct"] >= ia.SURGE_PCT:
                v = seen.setdefault(code, [r.get("name") or "", set(), {}, None])
                v[1].add("급등")
                v[2].setdefault("급등", _now().strftime("%H:%M:%S"))      # 이 서버가 처음 본 때(넘은 때가 아니다 · 순위 캐시만큼 늦을 수 있다)
    for code, v in seen.items():
        if code != "_vi":
            for sub in sorted(v[1]):
                put(code, v[0], "VI·급등", sub, at=(v[2] if len(v) > 2 else {}).get(sub), px=v[3] if len(v) > 3 and sub == "VI" else None)


def watch_chips(doc, put, small, merged=True):
    """관심 목록 문서 → 칩.
    merged(오늘 판 · 11-18 뒤) — 자동 관심 룰에 든 종목만 「관심」(하트 종목은 안 씀 · 하위 없음 · 시가총액 문턱은 자동 룰 그대로) —
        재권님 「관심 하트 없애고 자동으로 관심」 · 「응 맞아」(11-18 16:4x · 작업우선순위 경유 · 안에 「응」 17:0x)
    merged=False(지난 날 다시 세기 · 11-18 전 셈) — 하트 종목은 「관심」(하위 = 든 묶음 이름 · 시가총액 cap_min_eok() 아래 뺌) · 자동 묶음은 「수급」."""
    if not isinstance(doc, dict):
        raise ValueError("관심 문서 없음")              # 못 읽음을 0 종목으로 두지 않는다(qa 11-11)
    auto = set((doc.get("auto") or {}).keys()) if isinstance(doc.get("auto"), dict) else set()
    if merged:
        names = {it.get("code"): it.get("name") for it in doc.get("items") or [] if isinstance(it, dict)}
        for c in sorted(auto):
            a = doc["auto"].get(c)
            put(c, names.get(c) or (a.get("name") if isinstance(a, dict) else None), "관심")
        return
    grp = [(g.get("name"), set(g.get("codes") or [])) for g in doc.get("groups") or []
           if isinstance(g, dict) and g.get("id") != "auto"]          # 관심 하위 = 그 종목이 든 묶음(자동 묶음은 수급이라 뺀다)
    for it in doc.get("items") or []:
        if isinstance(it, dict):
            c = it.get("code")
            if c in auto:
                put(c, it.get("name"), "수급")
            elif not small(c):
                put(c, it.get("name"), "관심")
                for gn, gc in grp:
                    if c in gc:
                        put(c, it.get("name"), "관심", gn)


def watch_at(day):
    """day 09:01 직전의 관심 목록 문서 — 보드 문서 저장 기록(docstore 의 git · 2026-10-26 부터)에서 꺼낸다. 기록이 없으면 None."""
    import subprocess, docstore
    at = "%s-%s-%s %02d:%02d:00 +0900" % (day[:4], day[4:6], day[6:], PAST_BUY_AT[0], PAST_BUY_AT[1])
    r = subprocess.run(["git", "log", "-1", "--before=" + at, "--format=%H", "--", "watchlist.json"],
                       cwd=docstore.DOC_ROOT, capture_output=True, timeout=10)
    h = r.stdout.decode().strip() if r.returncode == 0 else ""
    if not h:
        return None
    r = subprocess.run(["git", "show", h + ":watchlist.json"], cwd=docstore.DOC_ROOT, capture_output=True, timeout=10)
    if r.returncode != 0:
        return None
    d = json.loads(r.stdout.decode("utf-8"))
    return d.get("data") if isinstance(d, dict) and isinstance(d.get("data"), dict) and "items" not in d else d


def rules_meta(proxy, merged=True):   # 이름 — 칩 룰 표 모듈 chip_rules 를 가리지 않게(11-20)
    """화면 룰 표에 내줄 칩 룰 값 — 자동 관심 룰은 auto_watch 룰 문서 한 곳에서 읽는다.
    merged(11-18 뒤 판) — 「관심」 = 자동 관심 룰 · merged=False(지난 날) — 관심은 이 파일 문턱 · 수급 = 자동 관심 룰."""
    out = {"하락뺌": {"dropBelowPct": drop_below_pct()}}
    if not merged:
        out["관심"] = {"capMinEok": cap_min_eok(), "what": "하트 누른 종목 · 하위는 든 묶음 이름 · 자동 묶음은 수급"}
    key = "관심" if merged else "수급"
    try:
        import auto_watch
        r, src = auto_watch.rules(proxy)
        out[key] = dict(r, src=src, what="자동 관심 룰에 든 종목(하트 안 씀)") if merged else dict(r, src=src)
    except Exception:
        out[key] = None                                 # 못 읽음 — 빈 룰로 두지 않는다
    return out


EARLY_WORKERS = 6
_early_seen = {}              # code → (외국계 창구 순매수, 프로그램 순매수, 프로그램 값 시각) — 가장 최근 early_buy 가 받은 값(프리장 기록 pre_log_put 이 읽음)

# ── 프리장 칩 정보 기록 (2026-11-24 재권님 「프리장에 정보는 필요해 8시부터 8시 50분까지 단타칩에 필요한 정보들은 다 저장해둬야해
#    다만 표기할지 말지만 단타판에서 정의하면 되니 너는 정보를 저장할수있게 코딩해줘」) ──
# 단타 목록 셈(chips_now)이 장 전에 돌 때마다(LIVE_TTL 둘레) 그 분의 값을 종목마다 한 줄 — 칩 · 하위 · 프리장 줄 값(가격 · 등락률 · 거래대금 ·
# 거래량 · 앞 날 대비 · 프로그램 순매수) · 매수 어림이 받은 프로그램 값과 그 시각. 한 번 적은 분은 다시 셈하지 않는다(그 분 마지막 셈이 남음).
# 어떤 칩을 판에 보일지는 단타 판(화면 · 셈 칸)이 정한다 — 여기는 값만 남긴다. 읽기 /api/kis/dt30-pre?day=YYYYMMDD
PRE_LOG_FROM, PRE_LOG_TO = (8, 0), (8, 50)
_PL_SCHEMA = ("CREATE TABLE IF NOT EXISTS dt30_pre_log (day TEXT NOT NULL, hm TEXT NOT NULL, code TEXT NOT NULL, data TEXT NOT NULL, "
              "PRIMARY KEY (day, hm, code))")
PF_KEYS = ("price", "pct", "amt", "vol", "ratio", "program")
# 남기는 날 수는 쌓는 자료 보관 거래일 한 곳(market_hours.KEEP_TRADE_DAYS · 1년) — 그 표에 남은 날 중 최근 그만큼만 두고 앞 날은 그날 처음 적을 때 지운다
# (재권님 「전부다 1년을 쌓는다」 11-23 · 개념정의 덧 11-24 — 달력 366 을 따로 두지 않음)


def _log_prune(conn, table):
    return                                             # 보관 정리 끔 — 받은 정보는 더하기만(재권님 「지우는것도 절대 안된다」 · 「이건 고쳐」 11-30 16:1x · CLAUDE.md 「서버는 받은 정보를 더하기만 한다」)
_pl_pruned = {"day": None}


def pre_log_put(proxy, hit, pf_rows, now=None):
    """그 분의 프리장 칩 정보를 dt30_pre_log 에 — 쓰는 서버만 · PRE_LOG_FROM~TO 안만 · 적은 줄 수."""
    now = now or _now()
    m = now.hour * 60 + now.minute
    if not (PRE_LOG_FROM[0] * 60 + PRE_LOG_FROM[1] <= m <= PRE_LOG_TO[0] * 60 + PRE_LOG_TO[1]) or not proxy.marketdb.writable():
        return 0
    day, hm = now.strftime("%Y%m%d"), now.strftime("%H%M")
    pf = {_six(r.get("code")): r for r in pf_rows if _six(r.get("code"))}
    out = []
    for code in sorted(set(hit) | set(pf)):
        g, r = hit.get(code) or {}, pf.get(code)
        d = {"at": now.strftime("%H:%M:%S"), "name": g.get("name") or (r or {}).get("name"),
             "chips": sorted(g.get("chips") or []), "subs": g.get("subs") or {}}
        if r:
            d["pf"] = {k: r.get(k) for k in PF_KEYS}
        e = _early_seen.get(code)
        if e:
            d["early"] = {"foreign": e[0], "program": e[1], "programAt": e[2]}
        out.append((day, hm, code, json.dumps(d, ensure_ascii=False)))
    if not out:
        _status["preLogHm"] = day + hm                 # 적을 줄이 없어도 이 분은 셈 — 고리가 20초마다 다시 세지 않게(개념정의 덧 11-25)
        return 0
    with proxy._db_lock, proxy.db_conn() as conn:
        conn.execute(_PL_SCHEMA)
        conn.executemany("INSERT OR REPLACE INTO dt30_pre_log (day, hm, code, data) VALUES (?,?,?,?)", out)
        if _pl_pruned["day"] != day:                   # 하루 한 번 — 남기는 날 수를 넘은 앞 날 지움
            _log_prune(conn, "dt30_pre_log")
            _pl_pruned["day"] = day
    _status["preLogHm"] = day + hm                     # 이 분은 적었음 — 고리가 분마다 빈 분을 채우게(11-25)
    return len(out)


def pre_log_get(proxy, day):
    """→ ({code: [{hm, …}]}, 못 읽은 까닭 | None) — 그날 프리장 기록 · 분 순. 표가 아직 없으면(한 번도 안 적힘) ({}, None) ·
    읽다 터지면 ({}, 까닭) — 「없음」 과 「못 잼」 을 가른다(qa 덧 11-24)."""
    try:
        with proxy.db_conn() as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dt30_pre_log'").fetchone():
                return {}, None
            rows = conn.execute("SELECT hm, code, data FROM dt30_pre_log WHERE day = ? ORDER BY hm", (day,)).fetchall()
    except Exception as e:
        return {}, type(e).__name__
    out = {}
    for hm, code, data in rows:
        out.setdefault(code, []).append(dict(json.loads(data), hm="%s:%s" % (hm[:2], hm[2:])))
    return out, None


def early_buy(proxy, cfg, codes, put, pre=False):
    """「매수」 판이 아직 없을 때(외 · 기 장중 가집계가 09:30 · 10:00 에 처음 나온다) 후보 종목의 외국계 창구 순매수 · 종목 프로그램 순매수가
    둘 다 양수면 「매수」 어림(하위 「어림」)으로 넣는다 — 재권님 「프로그램은 받을수 있지않나? 외국계창구랑」 · 「차트에서 읽고 있잖아」(11-12 09:1x).
    값은 큰 차트 바닥 줄이 읽는 것과 같은 함수(fetch_investor_member 의 foreignFirms.net · _program_net_today) — 새 받는 길을 만들지 않는다.
    매수 판이 서면 patch_late 가 이 어림을 걷고 그 판으로 바꾼다. 넣은 종목 수(못 받으면 None)."""
    from concurrent.futures import ThreadPoolExecutor

    now_hms = _now().strftime("%H:%M:%S")

    def one(c):
        try:
            if pre:
                # 장 전(09:00 전) — 프로그램만 · 외국계 창구는 거래소 창구라 장 전 오늘 값이 없다(어제 값이 올 수 있어 안 부름) — 재권님 11-18 17:2x
                pg = proxy._program_net_today(cfg, c)
                at = (getattr(proxy, "_program_at", {}) or {}).get(c)
                if pg is not None and (not at or at > now_hms):
                    pg = None                          # 마지막 체결 줄이 지금보다 늦다 = 어제 줄(체결 줄에 날짜 칸이 없다) — 못 잼
                return c, None, pg
            m = proxy.fetch_investor_member(cfg, c) or {}
            fn = (m.get("foreignFirms") or {}).get("net")
            pg = proxy._program_net_today(cfg, c)
        except Exception:
            return c, None, None
        return c, fn, pg
    try:
        with ThreadPoolExecutor(EARLY_WORKERS) as ex:
            got = list(ex.map(one, codes))
    except Exception:
        return None
    if codes and all(fn is None and pg is None for _, fn, pg in got):
        return None                                    # 하나도 못 받았다 — 「어림」 으로 두지 않고 못 받은 칩으로 남긴다(qa 11-12 · KIS 몰림 때)
    n = 0
    pga = getattr(proxy, "_program_at", {}) or {}
    for c, fn, pg in got:
        _early_seen[c] = (fn, pg, pga.get(c) if pg is not None else None)
    for c, fn, pg in got:
        if pre and pg is not None and pg > 0:
            put(c, None, "매수", "어림")               # 장 전 어림 — 프로그램 순매수만(meta.earlyNote)
            n += 1
        elif fn is not None and fn > 0 and pg is not None and pg > 0:
            put(c, None, "매수", "어림")
            n += 1
    return n


MIN_CHIPS = 2                 # 단타 목록 문턱 — 단타 셈 칩 이 수 이상 · 홈 「단타」 · 투자 전략 단타 칩 · 단타 판(build) 셋 다 이 값(meta.minChips) —
                              # 재권님 안 「단타 목록을 서버 한 곳에서 셈해 … 문턱은 홈처럼 칩 둘 이상으로」 에 「응 이거 바로 해야할거같아」(11-18 17:4x · 시황분석1 창 · 작업우선순위 경유)
MIN_CHIPS_LATE = 1            # 장이 늦게 여는 날(수능 · 정규장 10:00 · 넥스트레이드 프리마켓 없음) 문턱 — 08시대 칩이 관심 하나뿐이라 둘 문턱이면 목록 · 판이 다 빔
                              # 재권님 「암것도 안보이네 나로 해줘」(11-19 08:22 · 작업우선순위 창 · (나) 칩 하나도 보이게)


def min_chips(proxy, now=None):
    """그날 단타 문턱 한 곳 — 보통 MIN_CHIPS · 정규장이 보통 날보다 늦게 여는 날(late_min > 0)은 MIN_CHIPS_LATE.
    「늦게 여는 날인가」 는 late_min 한 곳(개념정의 덧 11-19) · 못 읽으면 0 이라 MIN_CHIPS."""
    return MIN_CHIPS_LATE if late_min(proxy, now) > 0 else MIN_CHIPS


LIVE_TTL = 60                 # 단타 목록(live) 캐시(초) — 홈 「단타」 · 단타 판이 같은 셈을 이 나이 안이면 함께 쓴다 · 화면은 롱폴 열쇠 dt30.LIVE_TTL

# 줄 세우기 — 재권님 「응」(11-18 19:3x · 시황분석1 창 · 작업우선순위 경유): 룰 문서 strategy-rules 의 rules.dt30.score
# {칩 이름: 점수, "칩|HH:MM 전": 점수, "칩|HH:MM 이후": 점수} 를 읽어 「시가 대비 등락률 높은 순 → 점수 합 큰 순 → 시가총액 순」(sort_rows).
# 표가 비었거나 못 읽으면 지금 셈(칩 수 많은 순). 칩 이름은 화면 chipName 과 같게 — 서버 「수급」 은 화면 「자동」 이라 둘 다 받는다.
# 시각 조건은 그 칩이 처음 붙은 때로 가른다 — VI·급등 은 viAt · surgeAt 중 이른 것, 그 밖은 rows[].chipAt. 시각을 모르면 그 조건은 안 셈.
SCORE_ALIAS = {"수급": "자동"}


def score_table(proxy=None):
    """룰 문서의 점수표 — 숫자 값만 남긴 dict · 비었거나 못 읽으면 None."""
    try:
        import docstore
        d = chip_rules.rules_doc() or {}
        t = ((d.get("rules") or {}).get("dt30") or {}).get("score") or {}
    except Exception:
        return None
    t = {str(k).strip(): float(v) for k, v in t.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return t or None


def _chip_time(r, chip):
    if chip == "VI·급등":
        ts = [t for t in (r.get("viAt"), r.get("surgeAt")) if t]
        return min(ts) if ts else None
    return (r.get("chipAt") or {}).get(chip)


def score_conflicts(tab):
    """한 칩에 「칩」 점수와 「칩|HH:MM 전/이후」 점수가 함께 적힌 칩 이름 — 재권님 「함께 있을수 없는 값이야 둘중 하나만 기입하도록 해줘」(11-18 20:2x).
    입력은 화면이 하나만 받게 막는다 · 서버는 둘 다 있으면 시각 점수만 쓰고(화면 셈과 같게) 이 목록을 meta.scoreConflict 로 낸다."""
    if not tab:
        return []
    plain = {k.strip() for k in tab if "|" not in k}
    split = {k.partition("|")[0].strip() for k in tab if "|" in k}
    return sorted(plain & split)


VI_SPLIT_AT = (9, 25)        # VI·급등 「09:25 전 · 이후」 나누는 보통 날 시각 — 늦게 여는 날은 late_min 만큼 뒤(meta.viSplit) · 점수표 열쇠 이름은 그대로
                             # 재권님 「응 만들어」(11-19 · 시황분석1 창 · 늦게 여는 날 VI 나누기 옮기기 — 화면만 밀면 서버 점수와 갈림)
#: VI·급등 칩의 하위 이름 — 처음 VI · 급등 시각이 나누는 시각 전 · 이후 · 모름(화면 VI_SUBS 와 같은 이름) · _subs_of 와 셈 한 벌 재료(calc_input consts.viSubs)가 함께 읽는 한 곳(12-09)
VI_SUBS = {"chip": "VI·급등", "unknown": "시각 모름", "before": "09:25 전", "after": "09:25 이후", "drop": ["VI", "급등"]}


def vi_split(off=0):
    """나누는 시각 「HH:MM」 — 보통 09:25 · off 분 늦게 여는 날은 그만큼 뒤."""
    return "%02d:%02d" % _sh(VI_SPLIT_AT, off)


def row_score_by(r, tab, off=0):
    """칩마다의 몫 {칩: 점수} — 칩마다 「칩」 열쇠 또는 맞는 「칩|HH:MM 전/이후」 열쇠(둘 다 적혔으면 시각 열쇠만 · score_conflicts).
    점수가 안 걸린 칩은 안 넣는다. 화면은 끈 칩 몫만 빼서 차례를 세운다 — 셈은 이 한 곳(시황분석1 과 맞춤 11-18 20:3x)."""
    by = {}
    bad = set(score_conflicts(tab))
    for c in r.get("chips") or []:
        total = 0.0
        hit = False
        names = {c, SCORE_ALIAS.get(c, c)}
        for k, v in tab.items():
            name, _, cond = k.partition("|")
            if name.strip() not in names:
                continue
            if not cond:
                if name.strip() in bad:
                    continue
                total += v
                hit = True
                continue
            m = re.fullmatch(r"\s*(\d{1,2}):(\d{2})\s*(전|이후)\s*", cond)
            t = _chip_time(r, c)
            if not m or not t:
                continue
            hm = "%02d:%02d" % _sh((int(m.group(1)), int(m.group(2))), off)   # 열쇠 시각을 늦게 연 분만큼 뒤로(열쇠 이름은 그대로)
            if (t[:5] < hm) == (m.group(3) == "전"):
                total += v
                hit = True
        if hit:
            by[c] = round(total, 4)
    return by


def row_score(r, tab, off=0):
    """그 줄의 점수 합 — row_score_by 의 합."""
    return round(sum(row_score_by(r, tab, off).values()), 4)


ORD_KEYS = {                  # 차례 점수 기준 — 룰 문서 rules.dt30.set.ordScore {열쇠: 점수} · 열쇠 이름은 화면(시황분석1 f526d19)과 같게
    "chips": "칩 수(점수표가 있으면 점수 합)", "rise": "초반상승 %", "cap": "시가총액", "floatCap": "풀린 시총",
    "turn": "거래 비율", "turnPrev": "거래 비율 전날 같은 시각 대비", "pre": "오늘 프리장 %"}


def ord_score():
    """룰 문서의 차례 점수 {열쇠: 점수} — 0 이 아닌 숫자만 · 비었거나 못 읽으면 None(지금 차례 그대로)."""
    try:
        import docstore
        d = chip_rules.rules_doc() or {}
        t = (((d.get("rules") or {}).get("dt30") or {}).get("set") or {}).get("ordScore") or {}
    except Exception:
        return None
    t = {k: float(v) for k, v in t.items() if k in ORD_KEYS and isinstance(v, (int, float)) and not isinstance(v, bool) and v}
    return t or None


def _ord_val(r, k):
    if k == "chips":
        return r["score"] if r.get("score") is not None else r.get("n")
    if k == "turnPrev":
        return r.get("turnPrevPct")
    if k == "pre":
        return (r.get("pre") or {}).get("pct") if isinstance(r.get("pre"), dict) else None
    return r.get(k)


def _ord_total(rows, ws):
    """종목마다 Σ 점수 × 그 기준의 판 안 순위 0~1(1등 1 · 꼴찌 0 · 값 없음 0 · 값 있는 종목이 하나면 1) — 재권님 「이거를 옆에 점수로 넣을수 있게하고
    점수가 높은게 순위가 높게 해줘」 → (가)(11-23 09:20 · 시황분석1 창) · 판 안 = 지금 세우는 줄들끼리."""
    tot = {id(r): 0.0 for r in rows}
    for k, w in ws.items():
        vals = [_ord_val(r, k) for r in rows if _ord_val(r, k) is not None]
        m = len(vals)
        for r in rows:
            v = _ord_val(r, k)
            if v is None:
                continue
            i = sum(1 for x in vals if x > v)          # 자기보다 큰 값의 수 — 같은 값끼리는 같은 순위(qa 덧 11-23 · 들어온 차례로 앞이 이기던 것)
            tot[id(r)] += w * (1.0 if m == 1 else 1 - i / (m - 1))
    return tot


def sort_rows(rows, tab, off=0):
    """줄 세우기 한 곳 — 시가 대비 등락률(openRise) 높은 순 → 칩 수(tab 점수표가 있으면 점수 합) 많은 순 → 시가총액 큰 순.
    재권님 「단타 목록 나오는 순서 다시 정의」 → 등락률은 「시가대비」 · 「가로해서 높은 순으로 하고 칩에따라 소팅되면 됨」 → 목록 · 판 굳힘 둘 다 「응」(11-23 13:5x).
    openRise 가 없는 줄(못 잼)은 맨 뒤. rows 를 제자리에서 세우고 order 글을 낸다.
    룰 문서에 차례 점수(ord_score)가 있으면 그 합이 큰 순이 맨 앞 열쇠 · 같으면 위 차례(ordTotal 을 줄에 적음)."""
    orise = lambda r: -(r["openRise"] if r.get("openRise") is not None else -1e9)
    cap = lambda r: -(r["cap"] if r.get("cap") is not None else -1)
    ws = ord_score()
    if tab:
        for r in rows:
            r["scoreBy"] = row_score_by(r, tab, off)
            r["score"] = round(sum(r["scoreBy"].values()), 4)
        base, text = (lambda r: (orise(r), -r["score"], cap(r))), "시가 대비 등락률 높은 순 → 점수 합 큰 순 → 시가총액 순"
    else:
        for r in rows:
            r.pop("score", None)
            r.pop("scoreBy", None)
        base, text = (lambda r: (orise(r), -r["n"], cap(r))), "시가 대비 등락률 높은 순 → 칩 수 많은 순 → 시가총액 순"   # 재권님 11-23 13:5x
    if ws:
        tot = _ord_total(rows, ws)
        for r in rows:
            r["ordTotal"] = round(tot[id(r)], 4)
        rows.sort(key=lambda r: (-r["ordTotal"],) + base(r))
        return "차례 점수 합 큰 순(%s) → %s" % (" · ".join("%s %g" % (ORD_KEYS[k], w) for k, w in ws.items()), text)
    for r in rows:
        r.pop("ordTotal", None)
    rows.sort(key=base)
    return text

_live = {"at": 0.0, "pre": None, "data": None, "busy": False}
LIVE_STALE_SEC = 300         # 가진 목록이 이만큼 넘게 묵었으면 바로 내주지 않고 새로 셀 때까지 기다렸다 답한다(초) — 물음이 한동안 없다가 오면
                             # 몇십 분 전 목록이 나갔다(11-19 11:29~12:09 물음 0 → 12:10 에 40분 묵은 목록 · 재권님 「응 해줘」 11-19)
                             # 셈이 수십 초라(11-18 49초) 넘기는 서버의 시간 한도(60초) 안이다

_ext = {"cap": {}, "q": [], "busy": False}   # 순위 목록 밖 종목 시가총액(억원) — {코드: (날, 값 | None)} · 그날 한 번 단건 시세(hts_avls)
_ext_lock = threading.Lock()  # 대기열 · busy 를 셈(물음마다 스레드)과 받는 스레드가 함께 만짐 — 같은 종목 두 번 넣기 · 받는 스레드 둘 뜨기 막음(단타 리뷰 ④ 11-26)
EXT_CAP_GAP_SEC = 0.5        # 한 종목 받고 다음까지 — KIS 예산을 몰아 쓰지 않게


def _ext_cap_want(proxy, cfg, codes):
    """순위 목록 밖 종목의 시가총액 {코드: 억원 | None} — 쥔 것만 바로 내고, 그날 아직 안 받은 것은 뒤에서 받는다(다음 셈부터 보임).
    못 받으면 그날은 None(「못 잼」 · 0 아님)."""
    day = _now().strftime("%Y%m%d")
    with _ext_lock:
        got = {c: _ext["cap"][c][1] for c in codes if (_ext["cap"].get(c) or (None,))[0] == day}
        need = [c for c in codes if c not in got and c not in _ext["q"]]
        start = False
        if need:
            _ext["q"].extend(need)
            if not _ext["busy"]:
                _ext["busy"] = start = True
    if start:
        def run():
            try:
                while True:
                    with _ext_lock:
                        if not _ext["q"]:
                            _ext["busy"] = False   # 비었음을 보고 내리는 것을 한 잠금 안에서 — 그 사이 들어온 종목이 안 받히고 남지 않게
                            break
                        c = _ext["q"][0]
                    try:
                        v = (proxy.fetch_price(cfg, c) or {}).get("marketCap")
                    except Exception:
                        v = None
                    with _ext_lock:
                        _ext["cap"][c] = (_now().strftime("%Y%m%d"), v)
                        if _ext["q"] and _ext["q"][0] == c:
                            _ext["q"].pop(0)       # 받은 뒤에 뺌 — 받는 동안 같은 종목을 또 넣지 않게
                    time.sleep(EXT_CAP_GAP_SEC)
            except Exception:
                with _ext_lock:
                    _ext["busy"] = False
                raise

        threading.Thread(target=run, daemon=True, name="dt-ext-cap").start()
    return got

_live_lock = threading.Lock()
_calc_lock = threading.Lock()   # 셈은 한 번에 하나 — 셈이 수십 초 걸려(11-18 19:5x 8765 49초) 동시에 온 물음마다 따로 세면 서로 늦춰 넘기는 서버(8764)가 시간 한도에 걸렸다(창구 잼)


def _live_bg(proxy, cfg):
    try:
        with _calc_lock:
            _live_calc(proxy, cfg)
    except Exception:
        pass                                           # 못 셈 — 가진 목록을 그대로 두고 다음 물음 때 다시
    finally:
        with _live_lock:
            _live["busy"] = False


def live(proxy, cfg, force=False):
    """단타 목록 — 캐시가 LIVE_TTL 을 넘었어도 가진 목록을 바로 내주고 뒤에서 한 번만 다시 센다(meta.at 이 그 목록을 센 때).
    가진 목록이 없거나(뜬 직후 · 장 전 ↔ 장중이 바뀜) LIVE_STALE_SEC 넘게 묵었거나 force 면 셈을 기다린다 — 그 사이 다른 셈이 끝났으면 그것을 쓴다."""
    ub = getattr(proxy, "upstream_base", None)
    if (ub() if callable(ub) else getattr(proxy, "KIS_UPSTREAM_RAW", "")):
        return _live_calc(proxy, cfg)                  # 넘기는 서버(8764 · 중간 · 세션)는 자기 캐시 없이 상류를 바로 넘긴다 — 낡은 목록을 두 겹으로 쌓지 않게(qa 덧 11-18 · 상류가 이미 바로 답한다)
    now = _now()
    pre = now.hour * 60 + now.minute < OPEN_AT[0] * 60 + OPEN_AT[1] + late_min(proxy, now)
    with _live_lock:
        if not force and _live["data"] is not None and _live["pre"] == pre and time.time() - _live["at"] < LIVE_STALE_SEC:
            if time.time() - _live["at"] >= LIVE_TTL and not _live["busy"]:
                _live["busy"] = True
                threading.Thread(target=_live_bg, args=(proxy, cfg), daemon=True).start()
            return _live["data"]
    t0 = time.time()
    with _calc_lock:
        with _live_lock:
            if _live["data"] is not None and _live["pre"] == pre and _live["at"] >= t0:
                return _live["data"]                   # 기다리는 사이 다른 셈이 끝남
        return _live_calc(proxy, cfg)


def _live_calc(proxy, cfg):
    """단타 목록 한 곳 — 지금 걸린 칩(chips_now) · 시세 · 하락 표시 · 차례. 홈 「단타」 와 단타 판(build)이 같이 쓴다
    — 재권님 「홈에 있는 칩을 단타에도 추가해서 동기화하고 한곳에서 받도록 해」(11-18 17:4x) · 「둘이 동기화해서 홈이든 단테든 한곳에 있어야 하는 정본」.
    {"rows": [{code, name, market, cap, sector, chips, subs, n, price, open, pct, rise, down}], "meta": {at, pre, missing, wait, early, approx, earlyNote, candidates, dropBelowPct, capMinEok, order}}
    rows 는 단타 셈 칩(ov_chips())이 하나 이상 든 종목 전부(하락도 down true 로 남김) · 문턱(둘 이상 · 상위 몇)은 읽는 쪽이 정한다(지금 홈 둘 이상 · 단타 판 하나 이상 · TOP_N)."""
    import company_profile
    now = _now()
    off = late_min(proxy, now)
    pre = now.hour * 60 + now.minute < OPEN_AT[0] * 60 + OPEN_AT[1] + off
    ub = getattr(proxy, "upstream_base", None)
    up = ub() if callable(ub) else getattr(proxy, "KIS_UPSTREAM_RAW", "")   # 자기 자신을 가리키는 상류는 거른다(kis_proxy._resolve_upstream · 창구 덧 11-18)
    if up:
        # 넘기는 서버(메인 8764 · 중간 · 세션)는 셈하지 않고 상류(8765)의 목록을 그대로 받는다 — 셈은 한 곳 ·
        # 관심 문서는 8765 에만 있다(qa 검수 11-18 — 8767 이 자기 폴더 관심 문서를 못 읽어 「관심」 이 빠짐 · 첫 셈 33초)
        import urllib.request
        req = urllib.request.Request(up + "/api/kis/dt-list", headers={"X-KJC-Prio": "low"})
        with urllib.request.urlopen(req, timeout=60) as r:
            j = json.loads(r.read().decode("utf-8"))
        data = {"rows": j.get("data") or [], "meta": dict(j.get("meta") or {}, via="상류")}
        with _live_lock:
            _live.update(at=time.time(), pre=pre, data=data)
        return data
    hit, missing, cap, mkt = chips_now(proxy, cfg, pre=pre)
    ov = {c: g for c, g in hit.items() if g["chips"] & (set(ov_chips()) | {"현재상승", "볼린저"})}   # 현재상승 · 볼린저 혼자 붙은 종목도 목록에(n 은 0 · 11-25 「각 칩은 독자로」)
    prices, _ = proxy.fetch_quotes_multi(cfg, list(ov), max_age=proxy.PRICE_CACHE_TTL) if ov else ({}, {})   # 30종목씩 묶음 · 시세 캐시 함께
    sec = company_profile.sectors()
    out = [c for c in ov if cap.get(c) is None]            # 순위 목록 밖 — 시가총액은 단건 시세(그날 한 번) · 업종은 회사 정보 채우기에 맡긴다(11-19 「응 해줘」)
    if out:
        ext = _ext_cap_want(proxy, cfg, out)
        cap = dict(cap, **{c: v for c, v in ext.items() if v is not None})
        company_profile.want_sectors([c for c in out if not sec.get(c)])
    rows = []
    for code, g in ov.items():
        p = prices.get(code) or {}
        chips = set(g["chips"])
        if p.get("open") and p.get("price"):                   # 그 바퀴 시세로 다시 가름(chips_now 의 현재상승은 묶음 캐시 값) · 시세를 못 받았으면 chips_now 것 그대로
            chips.discard("현재상승")
            if (p["price"] / p["open"] - 1) * 100 >= now_rise_pct():
                chips.add("현재상승")
        if not chips:
            continue                                           # 혼자 붙었던 현재상승이 이 바퀴 시세로 빠짐
        rows.append({"code": code, "name": g["name"] or p.get("name") or "", "market": mkt.get(code), "cap": cap.get(code), "sector": sec.get(code),
                     "chips": [c for c in ov_chips() + ("현재상승", "볼린저") if c in chips], "subs": g["subs"], "n": len(chips & set(ov_chips())),
                     "price": p.get("price"), "open": p.get("open"), "pct": p.get("pct"), "rise": g.get("rise"),
                     "openRise": round((p["price"] / p["open"] - 1) * 100, 2) if p.get("open") and p.get("price") else None,   # 시가 대비 등락률 — 차례 맨 앞 열쇠(sort_rows)
                     "viAt": g.get("viAt"), "surgeAt": g.get("surgeAt"),
                     "viPx": {"at": g["viAt"], "px": g.get("viPrice"), "src": "vi"} if g.get("viAt") and g.get("viPrice") else None,
                     "down": p.get("pct") is not None and p["pct"] < drop_below_pct()})      # 하락 — 모르면 안 뺀다(재권님 11-12)
    try:
        import turnover
        turnover.fill(rows, prices, proxy)                     # 풀린 시총 · 거래 비율 — 받은 현재가 · 누적 거래대금 그대로(실시간 · 11-23 재권님)
    except Exception as e:
        print("  [거래 비율] 단타 목록 칸 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)   # 칸은 안 붙음(화면은 「못 잼」)
    _cf_live(proxy, now, rows, off)                    # 칩 처음 본 때 — 판 밖 종목까지 날마다(11-23 「응」)
    try:
        chip_log_put(proxy, now, rows, missing)        # 칩 붙음 · 빠짐 기록 — 단타 화면이 불러 셈(11-24 「서버에 적고 단타가 그값을 호출한다」)
    except Exception as e:
        print("  [단타 칩 기록] 못 남김 — %s" % proxy.safe_message(e, 120), flush=True)
    tab = score_table(proxy)
    order = sort_rows(rows, tab, off)
    early = ["매수"] if "매수어림" in missing else []
    data = {"rows": rows, "meta": {
        "at": now.strftime("%H:%M:%S"), "pre": pre, "openAt": "%02d:%02d" % _sh(OPEN_AT, off), "lateMin": off, "viSplit": vi_split(off),
        "missing": [c for c in missing if c not in ("매수어림", "매수대기")],
        "wait": (list(PRE_WAIT) + (["매수"] if "매수대기" in missing else [])) if pre else [],
        "early": early, "approx": list(early),
        "earlyNote": "매수 어림 — 09:00 전은 프로그램 순매수 > 0 만(외국계 창구 장 전 값 없음) · 09:00 뒤는 외국계 창구 · 프로그램 둘 다 > 0" if pre and early else None,
        "candidates": len(ov), "chips": [c for c in ov_chips() if c != "수급"], "minChips": min_chips(proxy),   # 수급은 11-18 관심으로 합쳐짐(지난 판에만)
        "dropBelowPct": drop_below_pct(), "capMinEok": cap_min_eok(), "watchRule": "자동",
        "order": order, "score": tab, "scoreConflict": score_conflicts(tab), "ttl": LIVE_TTL, "turnNote": TURN_NOTE}}
    with _live_lock:
        _live.update(at=time.time(), pre=pre, data=data)
    return data


# ── 칩이 처음 붙은 시각 — 날마다 · 판 밖 목록 종목까지 (2026-11-23) ─────────────────────
# 재권님 「응 전부다 해놔야해」(18:1x · 시황분석1 창) → 안에 「응」(18:4x · 개발2 창). 판 줄 chipAt 은 「판이 처음 본 때」 라 판 밖 종목 · 판에 늦게 든 종목은
# 칩 시각이 없거나 늦었다(지난 판 32일 초반상승 1012 중 19 등 · 시황분석1 잼). 그래서 단타 목록(_live_calc)이 셀 때마다 칩마다 처음 본 때를 표에 남긴다.
#     at   칩 출처의 실제 시각이 있으면 그것(VI · 급등 viAt · surgeAt · 초반상승 첫 봉 끝) · 없으면 서버가 처음 본 때 — src 로 가름
#     수급 「외국계 순매수」 · 「프로그램 순매수」 — 판 줄을 FLOW_NOW_SEC 마다 확인해 처음 순매수(> 0)로 돈 때(src 「1분 확인」)
#     외국인 · 기관 장중 가집계는 KIS 가 하루 네 번만 내 그보다 잘게는 못 셈(영영 · 그 출처로는)
# 지난 판은 셀 수 있는 것만 — VI(vi_day · 정규장 첫 발동) · 초반상승(첫 봉 끝) · 거래비율 · 거래비율급증(5분봉 · vol_past_attach) / 못 채운 칸은 비움(짐작 안 넣음).
_CF_SCHEMA = ("CREATE TABLE IF NOT EXISTS chip_first (day TEXT NOT NULL, code TEXT NOT NULL, chip TEXT NOT NULL, at TEXT NOT NULL, src TEXT, "
              "PRIMARY KEY (day, code, chip))")


def chip_first_put(proxy, day, items):
    """[(code, chip, 「HH:MM:SS」, src)] 를 처음 것만 남긴다(이미 있으면 더 이른 것으로) — 쓰는 서버만 · 남긴 수."""
    if not items or not proxy.marketdb.writable():
        return 0
    with proxy._db_lock, proxy.db_conn() as conn:
        conn.execute(_CF_SCHEMA)
        n0 = conn.total_changes
        conn.executemany("INSERT INTO chip_first (day, code, chip, at, src) VALUES (?,?,?,?,?) "
                         "ON CONFLICT(day, code, chip) DO UPDATE SET at = excluded.at, src = excluded.src WHERE excluded.at < chip_first.at",
                         [(day, c, ch, at, src) for c, ch, at, src in items if c and ch and at])
        return conn.total_changes - n0


def chip_first_get(proxy, day, codes=None):
    """{code: {chip: 「HH:MM:SS」}} — 표가 없거나 못 읽으면 {}."""
    try:
        with proxy.db_conn() as conn:
            q, a = "SELECT code, chip, at FROM chip_first WHERE day = ?", [day]
            if codes:
                q += " AND code IN (%s)" % ",".join("?" * len(codes))
                a += list(codes)
            got = conn.execute(q, a).fetchall()
    except Exception:
        return {}
    out = {}
    for c, ch, at in got:
        out.setdefault(c, {})[ch] = at
    return out


def _hms(t):
    t = str(t or "").replace(":", "").replace("~", "")
    return "%s:%s:%s" % (t[:2], t[2:4], t[4:6] or "00") if len(t) >= 4 and t[:4].isdigit() else None


def _cf_live(proxy, now, rows, off):
    """단타 목록 한 바퀴에서 칩 처음 본 때를 남긴다."""
    import open_rise
    hms = now.strftime("%H:%M:%S")
    o_end = _hhmm(OPEN_AT[0] * 60 + OPEN_AT[1] + off + send_min()) + ":00"   # 초반상승은 굳히는 시간이 끝난 때 생긴다(11-30)
    items = []
    for r in rows:
        for ch in r.get("chips") or []:
            if ch == "VI·급등":
                at = min([x for x in (_hms(r.get("viAt")), _hms(r.get("surgeAt"))) if x] or [hms])
                src = "VI 기록" if r.get("viAt") or r.get("surgeAt") else "서버"
            elif ch == "초반상승":
                at, src = (o_end, "첫 봉 끝") if o_end <= hms else (hms, "서버")
            else:
                at, src = hms, "서버"
            items.append((r["code"], ch, at, src))
    try:
        chip_first_put(proxy, now.strftime("%Y%m%d"), items)
    except Exception as e:
        print("  [단타 30] 칩 처음 시각 못 남김 — %s" % proxy.safe_message(e, 120), flush=True)


# ── 칩 붙음 · 빠짐 기록 (2026-11-24 재권님 「종목별로 칩이 쌓이는 시간과 칩의 셈이 달라지는 시간을 서버에 저장하도록 해서 그걸 단타창에서 호출해야
#    값이 안바뀔거같은데」 → 「서버는 정보만 있고 셈은 화면에서 한다」 → 「서버에 적고 단타가 그값을 호출한다」) ──
# 단타 목록 셈(_live_calc · 쓰는 서버)이 돌 때마다 앞 바퀴와 견주어 종목마다 칩(하위 칩 포함)이 붙거나 빠진 것을 한 건씩 남긴다 —
# 시각(그 바퀴 시각 · 초) · 칩 · 하위 · 붙음/빠짐 · 그 뒤 칩 수(단타 셈 칩) · 그 순간 값(그 바퀴 시세 · 장 전은 프리장 값). 적은 것은 다시 셈하지 않는다.
# 그 바퀴에 못 받은 칩(missing)은 「빠짐」 으로 적지 않는다(못 받음 ≠ 빠짐). 서버가 다시 뜨면 그날 기록을 되짚어 앞 상태를 잡는다(헛 「붙음」 없게).
# 바퀴 사이(LIVE_TTL 둘레) 안에 붙었다 빠진 칩은 못 본다 · 시각은 그 바퀴 시각이라 실제보다 늦을 수 있다. 읽기 /api/kis/dt30-chiplog?day=
_CL_SCHEMA = ("CREATE TABLE IF NOT EXISTS dt30_chip_log (day TEXT NOT NULL, at TEXT NOT NULL, code TEXT NOT NULL, chip TEXT NOT NULL, sub TEXT NOT NULL DEFAULT '', "
              "kind TEXT NOT NULL, n INTEGER, px REAL, PRIMARY KEY (day, at, code, chip, sub, kind))")
_cl = {"day": None, "state": {}}
PX_CHIPS = ("현재상승",)      # 단타 목록 셈이 그 바퀴 시세로 붙이는 칩 — 시세를 못 받은 바퀴엔 빠짐을 안 적음


def _cl_keys(r):
    """줄의 (칩, 하위) 묶음 — 하위가 없으면 하위 ''."""
    out = set()
    subs = r.get("subs") or {}
    for ch in r.get("chips") or []:
        ss = subs.get(ch) or []
        out.add((ch, ""))
        for sb in ss:
            out.add((ch, str(sb)))
    return out


_DC_SCHEMA = ("CREATE TABLE IF NOT EXISTS dt30_day_chip (day TEXT NOT NULL, chip TEXT NOT NULL, code TEXT NOT NULL, subs TEXT, at TEXT, "
              "PRIMARY KEY (day, chip, code))")      # code '' 줄 = 그 칩을 그날 굳혔다는 표시(종목이 0 이어도)


CHIP_ONCE = ("초반상승", "VI·급등", "볼린저")   # 한 번 붙으면 그날 안 빠지는 칩 — 처음 시각만 알면 정확(11-26 칩 기록: 빠짐 0)


def chip_prec(b, log_ok):
    """{칩: 「정확 — 하루 고정」 · 「정확 — 한 번 붙으면 그대로」 · 「기록 — 장중 붙음 · 빠짐」 · 「5분 어림 — 섹터 수급 판」 · 「처음 시각만」} — 판 meta.chipPrec.
    log_ok 는 그날 칩 붙음 · 빠짐 기록을 쓸 수 있나(chip_spans_get) · 다시 지은 판의 돈몰림은 섹터 수급 판 5분 칸으로 다시 셈한 구간."""
    dc, out = set(day_chips()), {}
    money = any(((r.get("chipSpans") or {}).get("돈몰림")) for r in (b.get("rows") or []))
    sf = ((b.get("meta") or {}).get("spanFill") or {}).get("src") or {}
    for ch in ov_chips() + ("현재상승", "볼린저"):
        if ch in dc:
            out[ch] = "정확 — 하루 고정"
        elif ch in CHIP_ONCE:
            out[ch] = "정확 — 한 번 붙으면 그대로"
        elif log_ok:
            out[ch] = "기록 — 장중 붙음 · 빠짐"
        elif ch == "돈몰림" and money:
            out[ch] = "5분 어림 — 섹터 수급 판"
        elif sf.get(ch):
            out[ch] = "다시 셈 — " + " · ".join("%s %d종목" % (k, v) for k, v in sorted(sf[ch].items()))
        elif ch == "관심" and (b.get("meta") or {}).get("watchSrc") == "지금 룰":
            out[ch] = "어림 — 그날 관심 목록 하루 고정(장중 바뀜 기록 없음)"   # 다시 지은 판 — 그날 자료에 지금 자동 관심 룰 · 목록은 장 뒤에 한 번 바뀜(auto_watch_add) · 11-26 「셀수 있는정보들 다 세서」 → 안에 「응」
        else:
            out[ch] = "처음 시각만"
    return out


def day_chips():
    """하루 고정 칩(chip_rules 「단타」 dayChips 한 곳) — 장 여는 시각에 붙어 있던 종목을 그날 끝까지."""
    try:
        return tuple(chip_rules.get("단타", "dayChips"))
    except Exception:
        return ()


def day_fix_at(proxy, day, ch):
    """하루 고정 칩을 굳히는 때(분) — 그 앞 마지막 바퀴 값이 그날 값. 프리장은 프리장 끝(pre_flow.PRE_CLOSE · 08:50 끝 값으로 고름 · 11-25 는 08:50 에 다 빠졌다) · 그 밖은 정규장 여는 시각."""
    if ch == "프리장":                                 # 그날 프리마켓 끝은 장 시각 표 한 곳(market_hours · 장 시각 룰 1번) · 프리마켓 없는 날(11-19)은 여는 시각 · 못 읽으면 보통 날 값(개념정의 덧)
        try:
            import market_hours
            pre = market_hours.today(proxy, day=day).get("pre")
            if pre is None:
                return _open_min(proxy, day)
            if pre and pre[1]:
                return int(pre[1][:2]) * 60 + int(pre[1][2:4])
        except Exception:
            pass
        import pre_flow
        return pre_flow.PRE_CLOSE[0] * 60 + pre_flow.PRE_CLOSE[1]
    return _open_min(proxy, day)


def _day_fix(proxy, hit, missing, now=None):
    """chips_now 끝 — 하루 고정 칩(day_chips)을 굳히는 때(day_fix_at) 앞에는 바퀴마다 그 값을 dt30_day_chip 에 덮어 적고(쓰는 서버만),
    그 뒤에는 적힌 값(그 앞 마지막 바퀴)으로 바꾼다 — 서버가 다시 떠도 같은 목록(11-26 미국강세가 낮에 미국 일봉이 더 들어와 상위 묶음이 바뀜).
    못 받은 칩(missing)은 그 바퀴 적지 않음 · 굳힐 때까지 한 번도 못 적었으면 그 뒤 처음 받은 바퀴가 적음. code '' 줄 = 그 칩을 그날 적었다는 표시."""
    now = now or _now()
    day, hm = now.strftime("%Y%m%d"), now.hour * 60 + now.minute
    chs = day_chips()
    if not chs:
        return hit
    stored = {}
    try:
        with proxy.db_conn() as conn:
            if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dt30_day_chip'").fetchone():
                for ch, code, subs in conn.execute("SELECT chip, code, subs FROM dt30_day_chip WHERE day = ?", (day,)):
                    m = stored.setdefault(ch, {})
                    if code:
                        m[code] = json.loads(subs or "[]")
    except Exception as e:
        print("  [단타 30] 하루 고정 칩 못 읽음 — %s" % proxy.safe_message(e, 120), flush=True)
        return hit
    put, apply = {}, {}
    for ch in chs:
        live = {code: list(g["subs"].get(ch) or []) for code, g in hit.items() if ch in g["chips"]}
        if hm < day_fix_at(proxy, day, ch):
            if ch not in missing:
                put[ch] = live                         # 굳히기 전 — 바퀴마다 덮어 적고 판은 지금 값 그대로
        elif ch in stored:
            apply[ch] = stored[ch]
        elif ch not in missing:
            put[ch] = apply[ch] = live                 # 굳힐 때가 지나 처음 받은 바퀴(그 앞에 서버가 안 떠 있었음)
    if put and proxy.marketdb.writable():
        at = now.strftime("%H:%M:%S")
        with proxy._db_lock, proxy.db_conn() as conn:
            conn.execute(_DC_SCHEMA)
            for ch, m in put.items():
                conn.execute("DELETE FROM dt30_day_chip WHERE day = ? AND chip = ?", (day, ch))
                conn.executemany("INSERT INTO dt30_day_chip (day, chip, code, subs, at) VALUES (?,?,?,?,?)",
                                 [(day, ch, "", None, at)] + [(day, ch, code, json.dumps(sb, ensure_ascii=False), at) for code, sb in m.items()])
    for ch, m in apply.items():
        for code, g in hit.items():
            if ch in g["chips"] and code not in m:
                g["chips"].discard(ch)
                g["subs"].pop(ch, None)
        for code, sb in m.items():
            g = hit.setdefault(code, {"name": "", "chips": set(), "subs": {}})
            g["chips"].add(ch)
            if sb:
                g["subs"][ch] = list(sb)
        if ch in missing:
            missing.remove(ch)                         # 굳힌 값이 있음 — 못 받음 아님
    return {c: g for c, g in hit.items() if g["chips"]}


def chip_log_put(proxy, now, rows, missing=()):
    """한 바퀴의 칩 붙음 · 빠짐을 dt30_chip_log 에 — 쓰는 서버만 · 적은 건수."""
    if not proxy.marketdb.writable():
        return 0
    day, at = now.strftime("%Y%m%d"), now.strftime("%H:%M:%S")
    if now.hour * 60 + now.minute >= _close_min(proxy, now):
        return 0                                       # 정규장 끝 뒤는 안 적음 — 장 끝 뒤 셈이 바뀌어 한꺼번에 「빠짐」 이 적혔다(11-25 20:52 · 재권님 「응」 11-26)
    if _cl["day"] != day:
        _cl.update(day=day, state=_cl_replay(proxy, day))
    prev, cur, px = _cl["state"], {}, {}
    for r in rows:
        cur[r["code"]] = _cl_keys(r)
        px[r["code"]] = r.get("price")
    miss = set(missing or ())
    ovs = set(ov_chips())
    out = []
    for code in sorted(set(prev) | set(cur)):
        a, b = prev.get(code, set()), cur.get(code, set())
        no_px = code in cur and px.get(code) is None       # 그 바퀴 시세를 못 받음 — 시세로 붙이는 칩(현재상승)의 빠짐은 못 잼(qa 덧 · 헛 off → on)
        on, off = b - a, {k for k in a - b if k[0] not in miss and not (no_px and k[0] in PX_CHIPS)}
        if not on and not off:
            continue
        keep = (a & b) | on | (a - b - off)            # 못 받은 칩은 그대로 붙은 것으로 둔다
        n = len({k[0] for k in keep if k[0] in ovs})
        for ch, sb in sorted(on):
            out.append((day, at, code, ch, sb, "on", n, px.get(code)))
        for ch, sb in sorted(off):
            out.append((day, at, code, ch, sb, "off", n, px.get(code)))
        if keep:
            prev[code] = keep
        else:
            prev.pop(code, None)
    if not out:
        return 0
    with proxy._db_lock, proxy.db_conn() as conn:
        conn.execute(_CL_SCHEMA)
        if not _cl.get("pruned") == day:
            _log_prune(conn, "dt30_chip_log")
            _cl["pruned"] = day
        conn.executemany("INSERT OR IGNORE INTO dt30_chip_log (day, at, code, chip, sub, kind, n, px) VALUES (?,?,?,?,?,?,?,?)", out)
    return len(out)


def _cl_replay(proxy, day):
    """그날 기록을 차례로 되짚어 지금 붙은 (칩, 하위) 상태 — 서버가 다시 떴을 때 앞 상태(없으면 빈 상태)."""
    st = {}
    try:
        with proxy.db_conn() as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dt30_chip_log'").fetchone():
                return st
            for code, ch, sb, kind in conn.execute("SELECT code, chip, sub, kind FROM dt30_chip_log WHERE day = ? ORDER BY at", (day,)):
                (st.setdefault(code, set()).add if kind == "on" else st.setdefault(code, set()).discard)((ch, sb))
    except Exception as e:
        print("  [단타 칩 기록] 그날 앞 상태를 못 되짚음 — 이 바퀴 칩이 「붙음」 으로 한 번 더 적힐 수 있음 · %s" % proxy.safe_message(e, 120), flush=True)
    return {c: s for c, s in st.items() if s}


def chip_log_get(proxy, day, codes=None):
    """→ ({code: [{at, chip, sub, kind, n, px}]}, 못 읽은 까닭 | None) — 시각 순. 표가 아직 없으면 ({}, None) · 지난 날 · 기록 전 날도 그 날 기록만."""
    try:
        with proxy.db_conn() as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dt30_chip_log'").fetchone():
                return {}, None
            q, a = "SELECT at, code, chip, sub, kind, n, px FROM dt30_chip_log WHERE day = ?", [day]
            if codes:
                q += " AND code IN (%s)" % ",".join("?" * len(codes))
                a += list(codes)
            rows = conn.execute(q + " ORDER BY at, code", a).fetchall()
    except Exception as e:
        return {}, type(e).__name__
    out = {}
    for at, code, ch, sb, kind, n, px in rows:
        out.setdefault(code, []).append({"at": at, "chip": ch, "sub": sb or None, "kind": kind, "n": n, "px": px})
    return out, None


def chip_spans_get(proxy, day, codes=None, since=None):
    """→ ({code: {칩: [[「HH:MM」 붙음 | None, 「HH:MM」 빠짐 | None] …]}}, 못 잰 까닭 | None) — dt30_chip_log 의 칩 단위(하위 '') 붙음 · 빠짐을 구간으로.
    빠짐 None = 지금도 붙어 있음 · 붙음 None = 기록 전부터 붙어 있던 칩(buy930_fill 이 처음 붙은 시각으로 채움). 그날 기록이 하나도 없으면(11-24 전 판) ({}, 「그날 기록 없음」)."""
    log, why = chip_log_get(proxy, day, codes)
    if why:
        return {}, why
    if not log:
        return {}, "그날 기록 없음"
    first = min(e["at"] for v in log.values() for e in v)[:5]
    if since and first > since:
        return {}, "그날 기록이 %s 부터 — 그 앞 붙음 · 빠짐 못 잼" % first   # 칩 기록을 만든 날(11-24 14:33 부터)처럼 장 앞이 빈 날
    dt = datetime.strptime(day, "%Y%m%d").replace(hour=12, tzinfo=KST)
    c = _hhmm(_close_min(proxy, dt))
    dc = set(day_chips())
    fx = {ch: _hhmm(day_fix_at(proxy, day, ch)) for ch in dc}
    out = {}
    for code, evs in log.items():
        m = {}
        for e in evs:
            if e["sub"]:
                continue
            if e["at"][:5] >= c:
                continue                               # 장 끝 뒤 기록(11-25 20:52 한꺼번에 빠짐) — 안 셈
            if e["chip"] in dc and e["at"][:5] >= fx[e["chip"]]:
                continue                               # 하루 고정 칩 — 굳히는 때(day_fix_at) 앞 마지막 상태를 그날 끝까지(그 뒤 붙음 · 빠짐은 안 셈)
            sp, t = m.setdefault(e["chip"], []), e["at"][:5]
            if e["kind"] == "on":
                if not sp or sp[-1][1] is not None:
                    sp.append([t, None])
            elif sp and sp[-1][1] is None:
                sp[-1][1] = t
            elif not sp:
                sp.append([None, t])                   # 기록 전부터 붙어 있던 칩의 빠짐 — 빠짐이 두 번 연달아 온 것은 버림(개념정의 덧 11-25)
        out[code] = {k: v for k, v in m.items() if v}
    return out, None


def _spans4(r, ct, cs):
    """줄의 칩 구간 [(「HHMM」 붙음, 「HHMM」 빠짐 | None)] — cs 칩만. 구간 기록이 없는 칩은 지금 붙어 있으면 처음 붙은 때부터 열림 · 빠졌으면 안 셈(화면 시황분석1 과 같은 셈 · 11-25)."""
    e, sp, iv = _in4(r), r.get("chipSpans") or {}, []
    for c in cs:
        s = sp.get(c)
        if s:
            iv += [(a.replace(":", ""), b.replace(":", "") if b else None) for a, b in s if a]   # 붙음 모름 구간은 안 셈(죽지 않게)
        elif c in (r.get("chips") or []) or (r.get("spanChips") and (ct or {}).get(c)):   # 구간이 일부 칩만 있는 줄(다시 지은 판 — spanChips)은 다른 칩을 예전 셈(한 번 붙은 칩도 셈)
            iv.append(((ct or {}).get(c) or e or "0000", None))
    return iv


def _live_names(r, ct, cs, t):
    """t 「HHMM」 에 붙어 있던 칩 이름들(cs 차례) — _live_at 과 같은 셈을 칩마다."""
    if r.get("chipSpans") is None:
        return [c for c in cs if ((ct or {}).get(c) or _in4(r) or "0000") <= t]
    return [c for c in cs if any(a <= t and (b is None or b > t) for a, b in _spans4(r, ct, [c]))]


def _reg_fill(r, ct, cs, need, o, l4, hold=0):
    """매수 「정규장」 — 프리장에 칩 N개가 다 찬 종목의 찬 때를 여는 시각 뒤로 다시 셈 「HHMM」 | None.
    여는 시각부터 l4 까지 분마다 칩 N개가 붙어 있는(hold 분 동안 이어지는) 첫 분 — 프리장에 붙은 칩도 그때 붙어 있으면 셈(재권님 「정규장이여도 프리장에 찬 칩은 셈으로 들어가야해」 → 「나」 12-02)."""
    end = int(l4[:2]) * 60 + int(l4[2:])
    h4 = lambda m: "%02d%02d" % divmod(m, 60)
    for m in range(o, end + 1):
        if all(len(_live_names(r, ct, cs, h4(m + k))) >= need for k in range(hold + 1)):
            return h4(m)
    return None


def _set_win(proxy, day):
    """{frozenset(칩들): 오른 비율 %} — 그날 앞 마지막 날까지 셈한 조합 표(combo_day_get · 조합 날 고르기와 같은 표) · 칩 개수 날 「상승확률」(재권님 12-01 「응 그렇게 해주고」 · 차례 통일 카드).
    표가 없으면 {} — 승률을 못 잰 줄은 그 열쇠 맨 아래(0 으로 안 침)."""
    tab, _d, _sig = combo_day_get(proxy, day)
    return {frozenset(t.get("chips") or []): t.get("upPct") for t in tab or [] if t.get("upPct") is not None}


def _nth_live(r, ct, cs, need, lim=None):
    """칩 N개가 「동시에」 붙어 있던 첫 순간 「HHMM」 | None — cs 칩만 · lim 「HHMM」 까지.
    rows[].chipSpans 가 없는 줄(칩 기록 전 판 · 승률 셈)은 예전 셈 — 처음 붙은 시각을 세워 N번째(한 번 붙었던 칩도 셈)."""
    if r.get("chipSpans") is None:
        ts = sorted((ct or {}).get(c) or _in4(r) or "0000" for c in cs)
        return ts[need - 1] if len(ts) >= need else None
    iv = _spans4(r, ct, cs)
    for t in sorted({a for a, _ in iv}):
        if lim and t > lim:
            break
        if sum(1 for a, b in iv if a <= t and (b is None or b > t)) >= need:
            return t
    return None


def _nth_hold(r, ct, cs, need, lim, hold, o):
    """칩 N개가 동시에 붙은 첫 순간 「HHMM」 중 사는 분(_arrive_hm)까지 N개 아래로 안 내려간 것 | None — 「들어온 때 + N분」.
    hold 0 · 칩 구간 기록이 없는 줄은 _nth_live 그대로. 사는 분(그 분 0초) 전에 빠진 칩만 셈 — 그 분 안에 빠진 것은 산 뒤."""
    if not hold or r.get("chipSpans") is None:
        return _nth_live(r, ct, cs, need, lim)
    iv = _spans4(r, ct, cs)
    live = lambda t: sum(1 for a, b in iv if a <= t and (b is None or b > t))
    for t in sorted({a for a, _ in iv}):
        if lim and t > lim:
            break
        if live(t) < need:
            continue
        e4 = "%02d%02d" % divmod(_arrive_hm(t, o, hold), 60)
        if all(live(z) >= need for _a, z in iv if z and t < z < e4):
            return t
    return None


def _live_at(r, ct, cs, t):
    """t 「HHMM」 에 붙어 있던 칩들의 붙은 시각(오른차순) — chipSpans 가 없는 줄은 예전 셈(t 까지 한 번이라도 붙은 칩)."""
    if r.get("chipSpans") is None:
        return sorted(x for x in ((ct or {}).get(c) or _in4(r) or "0000" for c in cs) if x <= t)
    return sorted(a for a, b in _spans4(r, ct, cs) if a <= t and (b is None or b > t))


def _cf_flow(proxy, day, rows, at):
    """판 줄 수급 지금 값 — 외국계 창구(ff) · 프로그램(pg) 순매수가 처음 > 0 이 된 때."""
    items = []
    for r in rows:
        f = r.get("flowNow") or {}
        if (f.get("ff") or 0) > 0:
            items.append((r["code"], "외국계 순매수", at, "1분 확인"))
        if (f.get("pg") or 0) > 0:
            items.append((r["code"], "프로그램 순매수", at, "1분 확인"))
    try:
        chip_first_put(proxy, day, items)
    except Exception:
        pass


# ── 사는 셈 — 서버 한 곳 (2026-11-23) ─────────────────────────────────────────────
# 재권님 「9시 30분까지 칩이 적용된것들이야 9시 30분에 사는게 아니고」 · 「내가 칩 갯수 바꿀때마다 사는게 바뀌게 되야돼」(시황분석1 창 · 화면 822778f)
# → 셈을 서버 한 곳에(개발2 안 「응 그래」 19:0x). 판 · 승률 표(dt30_win) · 매수 목록(trade_signal)이 이것을 받고 화면은 rows[].buy930 을 받는다.
#     칩        단타 셈 칩(ov_chips) 중 CHIP_UNTIL 까지 붙은 것 — 칩 시각은 chip_times(모르면 판에 든 때 · 그것도 모르면 장 전으로 봄 · 짐작해 빼지 않음)
#     사는 순간  칩 시각을 세워 N번째(N = 셈 칸 rules.dt30.set.minChip · 빈칸 · 0 이면 1) — 모자라면 안 삼(None)
#     사는 값    그 순간이 9시 1분(pxMinAt["1"]) 이하면 9시 1분 값 · 여는 시각 + 1~5분 안이면 그 분 값 · 그 뒤 판에 든 때(그 순간 이후)면 든 때 값(buy) · 아니면 다음 30분 칸 값
#     화면이 끈 칩(브라우저마다)은 서버가 못 본다 — 서버 셈은 칩을 다 켠 것으로 센다
CHIP_UNTIL = (9, 30)


def _hm4(t):
    t = str(t or "").replace(":", "").replace("~", "").strip()
    return t[:4] if len(t) >= 4 and t[:4].isdigit() else ""


def chip_times(b, cf=None):
    """{code: {chip: 「HHMM」}} — 칩이 붙은 가장 이른 시각: 판 줄 chipAt · VI·급등은 viAt · surgeAt · 칩 처음 시각 표(cf = chip_first_get) 중 가장 이른 것 · 모르면 칸 없음."""
    out = {}
    for r in b.get("rows") or []:
        m, f = {}, (cf or {}).get(r["code"]) or {}
        for ch in list(dict.fromkeys(list(r.get("chips") or []) + [k for k in f if k in ov_chips()])):   # 한 번 붙었다 없어진 칩도 그 시각 그대로(재권님 「조건이 달성되면 그 종목은 순위가 고정」 19:2x)
            c = [_hm4((r.get("chipAt") or {}).get(ch)), _hm4(f.get(ch))]
            if ch == "VI·급등":
                c += [_hm4(r.get("viAt")), _hm4(r.get("surgeAt"))]
            c = [x for x in c if x]
            if c:
                m[ch] = min(c)
        out[r["code"]] = m
    return out


def buy_need():
    """사는 순간의 칩 수 N — 셈 칸 rules.dt30.set.minChip(화면과 같은 칸 한 곳) · 빈칸 · 0 · 못 읽음이면 1."""
    try:
        import dt30_win
        return max(1, int(dt30_win._set().get("minChip") or 0))
    except (TypeError, ValueError, ImportError):
        return 1


def buy_until():
    """칩을 세는 끝 — 셈 칸 rules.dt30.set.buyLate930 이 참이면 장 끝까지(09:30 뒤에 찬 종목도 삼) · 없거나 거짓 · 못 읽음이면 CHIP_UNTIL.
    재권님 「살지말지 내가 정할수 있어야해」(11-23 · 시황분석1 화면 bb01c41 과 같은 열쇠)."""
    try:
        import dt30_win
        return (23, 59) if dt30_win._set().get("buyLate930") is True else CHIP_UNTIL
    except ImportError:
        return CHIP_UNTIL


def _in4(r):
    t = str(r.get("buyTs") or "").replace(":", "")
    return t[:4] if len(t) >= 4 and t[:4].isdigit() else _hm4(r.get("buyAt"))


def chips930(r, ct, until=CHIP_UNTIL):
    """그 줄의 단타 셈 칩 중 until 까지 붙은 것 — 시각 모르는 칩은 판에 든 때로 보고(그것도 모르면 남김) 든 때가 until 뒤면 뺀다(개념정의 덧 ② 11-23)."""
    lim, e = "%02d%02d" % until, _in4(r)
    cs = list(dict.fromkeys(list(r.get("chips") or []) + list(ct or {})))    # 판 칩 + 시각이 남은 칩(붙었다 없어진 것)
    return [c for c in cs if c in ov_chips() and not (((ct or {}).get(c) or e or "") > lim)]


def buy_mode():
    """매수 단추 — 셈 칸 rules.dt30.set.buy 「open」(들어온 때 — 판에 든 때 값) · 그 밖 · 빈칸은 칩 N개 찬 때(p1 셈) · 화면 단추와 같은 칸 한 곳(시황분석1 · qa 11-23)."""
    try:
        import dt30_win
        return "open" if dt30_win._set().get("buy") == "open" else "p1"
    except ImportError:
        return "p1"


def _p9(r):
    """줄의 「9시 1분 값」 한 곳 — DB 의 여는 분 1분봉 종가(px1Db) · 없으면 판에 적힌 pxMin["1"] · px1 · 없으면 None(단타 리뷰 ① 11-26 — 매수 · 조합 표 · 줄 조합 값이 같이 씀)."""
    v = r.get("px1Db")
    if isinstance(v, (int, float)) and v > 0:
        return v
    for x in ((r.get("pxMin") or {}).get("1"), r.get("px1")):
        x = x.get("px") if isinstance(x, dict) else x
        if isinstance(x, (int, float)) and x > 0:
            return x
    return None


def _starts(r, ct, c):
    """칩 c 의 붙은 분들 「HHMM」 — 구간이 있으면 구간 시작 · 없으면 처음 붙은 시각."""
    s = (r.get("chipSpans") or {}).get(c)
    if s:
        return {a.replace(":", "")[:4] for a, _z in s if a}
    t = (ct or {}).get(c)
    return {t} if t else set()


def _moment_px(r, ct, cs, T, need=None):
    """칩 조합이 T 분에 다 찬 순간의 산 값 → (값 | None, 「HH:MM:SS」 | None, 셈 이름) — 화면 · 서버 · 조합 표 한 셈.
    그 분에 붙은 칩 중 가장 늦게 안 칩(초까지 · rows[].chipSec)으로 가름(재권님 「칩조합이 들어온시간이 가장 중요 … 들어온 시각에 산다」 16:4x → 안에 「응 만들어」 11-26):
        장중 기록에 그 순간 본 값이 있음(rows[].seenPx · 그 분 1분봉 고가 ~ 저가 안만)  → 그 값(가장 정확)
        정각에 안 칩(초 00 — 봉 끝 · 첫 봉 끝 · 5분봉)    → 그 시각 값 = 앞 분 1분봉 종가(chipPx[T-1])
        그 밖(초 모름 · 59초 · 본 값 없음)                → 그 분 1분봉 종가(chipPx[T] — 늦지만 앞당기지 않음 · qa 11-26)"""
    hm = "%s:%s" % (T[:2], T[2:])
    done = [c for c in cs if T in _starts(r, ct, c)]
    secs = sorted(x for x in ((r.get("chipSec") or {}).get(c, {}).get(hm) for c in done) if x)
    k = len(done) if need is None else max(1, need - (len(cs) - len(done)))   # 그 분에 붙은 칩 중 몇 번째가 N개(조합)를 채웠나 — 앞서 붙어 있던 칩을 빼고
    last = secs[k - 1] if len(secs) >= k else None    # N개(조합)를 채운 칩의 초를 모르면 앞 칩의 순간 값으로 사지 않고 그 분 종가로(단타 리뷰 ③ 11-26)
    cpx = r.get("chipPx") or {}
    if last and (r.get("seenPx") or {}).get(last):
        return r["seenPx"][last], last, "칩 찬 순간 본 값" + (" · 봉 없어 못 가름" if last in (r.get("seenNoBar") or []) else "")
    if last and last.endswith(":00") and len(secs) >= min(k, len(done)):
        m = int(T[:2]) * 60 + int(T[2:]) - 1
        v = cpx.get("%02d:%02d" % divmod(m, 60))
        return v, last, "칩 찬 시각 값(앞 분 1분봉 종가)" + (" · 첫 체결가" if "%02d:%02d" % divmod(m, 60) in (r.get("chipPxFirst") or []) else "")
    return cpx.get(hm), last, "칩 찬 분 1분봉 종가" + (" · 첫 체결가" if hm in (r.get("chipPxFirst") or []) else "")


def buy_point(b, r, ct, need, open_min=None, until=CHIP_UNTIL, mode="p1"):
    """→ {px, at 「HH:MM」, chipAt 「HH:MM」(N번째 칩 시각), need, src} | None — 위 「사는 셈」 한 곳."""
    e = _in4(r)
    T = _nth_live(r, ct, chips930(r, ct, until), need, "%02d%02d" % until)   # 칩 N개가 동시에 붙어 있던 첫 순간(chipSpans 없는 줄은 예전 셈 · 11-25 재권님 「응」)
    if not T:
        return None
    at = (b.get("meta") or {}).get("pxMinAt") or {}
    o = open_min if open_min is not None else OPEN_AT[0] * 60 + OPEN_AT[1]
    p1_ = _hm4(at.get("1")) or _hhmm(o + 1).replace(":", "")
    lv = [c for c in chips930(r, ct, until) if any(a <= T and (z is None or z > T) for a, z in _spans4(r, ct, [c]))] if r.get("chipSpans") is not None else chips930(r, ct, until)
    cpx, csec, csrc = _moment_px(r, ct, lv, T, need) if r.get("chipPx") is not None and T >= p1_ else (None, None, None)
    if r.get("chipPx") is not None and not cpx and T > p1_ and (b.get("meta") or {}).get("chipPx", {}).get("ok"):
        return None                                    # 그 분 1분봉 값이 없음 — 어림으로 안 삼(화면과 같게 · 재권님 「산값은 정확해야」) · 장중이면 굳는 1분 남짓을 기다렸다 삼(재권님 「가인데 1분으로 해줘」 11-25)
    if cpx:                                            # 칩 N개가 다 찬 순간의 값(_moment_px) — 9시 1분 분에 찬 줄도(초까지 가름 · 9시 1분 0초 값으로 앞당기지 않게 · qa 11-26)
        return {"px": cpx, "at": "%s:%s" % (T[:2], T[2:]), "atSec": csec, "chipAt": "%s:%s" % (T[:2], T[2:]), "need": need, "src": csrc}
    mh = lambda k: _hm4(at.get(str(k))) or _hhmm(o + k).replace(":", "")

    def mv(k):
        if k == 1:
            return _p9(r)                              # 9시 1분 값 한 곳(_p9 · DB 여는 분 1분봉 종가 먼저 — 대주전자재료 86,900 ↔ 87,900)
        v = (r.get("pxMin") or {}).get(str(k))
        v = v.get("px") if isinstance(v, dict) else v
        return v if isinstance(v, (int, float)) and v > 0 else None

    if mode == "open" and not (T <= mh(1) and mv(1)):   # 「들어온 때」 — 판에 든 때 값 · 시각(r.buy · buyAt) · 칩 N개 문턱 · 차례는 그대로
        if e and isinstance(r.get("buy"), (int, float)) and r["buy"] > 0:   # 9시 1분 이하에 찬 줄은 아래 9시 1분 값(11-26 재권님 「응 만들어」 · 화면 feced18 과 같게 · RFHIC 08:05 찬 줄을 09:45 든 때 값으로 샀음)
            return {"px": r["buy"], "at": "%s:%s" % (e[:2], e[2:]), "chipAt": "%s:%s" % (T[:2], T[2:]), "need": need, "src": "들어온 때 값"}
        return None

    hm = lambda x: "%s:%s" % (x[:2], x[2:])
    out = lambda px, a, src: {"px": px, "at": hm(a), "chipAt": hm(T), "need": need, "src": src}
    p1 = mh(1)
    v1 = mv(1) if T <= p1 else None
    if v1:
        return out(v1, p1, "9시 1분 값" + (" · 첫 체결가" if r.get("px1First") else ""))   # 거래 없는 분이면 다음 첫 체결가(값은 맞음 · 이름만 · 단타 리뷰 ③ 11-26)
    for k in PX_MIN:                                   # 9시 1분 값이 없는 날(1분봉 11-12 전)은 아래로 흘림 — 든 때 → 다음 30분 칸(화면 0a9603c 와 같게 · 재권님 「응」 20:2x)
        if k == 1 and T <= p1:
            break
        if T <= mh(k):
            v = mv(k)
            if v:
                return out(v, mh(k), "%d분 값" % k)
            break
    if e and e >= T and isinstance(r.get("buy"), (int, float)) and r["buy"] > 0:
        return out(r["buy"], e, "든 때 값")
    for t in b.get("times") or []:
        v = (r.get("px") or {}).get(t)
        if t >= T and isinstance(v, (int, float)) and v > 0:
            return out(v, t, "%s 칸 값" % hm(t))
    return None


def buy930_fill(proxy, b):
    """판 줄마다 rows[].chipTime {칩: 「HH:MM」} · chips930 · buy930(buy_point) · meta.buy930 — 읽을 때마다(저장 안 함).
    빠진 종목(meta.outRows)도 같은 셈 · 같은 차례에 든다 — 한 번 찬 차례가 당겨지지 않게."""
    rows = (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or [])
    try:
        cf = chip_first_get(proxy, b["day"], [r["code"] for r in rows])
    except Exception:
        cf = {}
    ct, need, o, until, mode = chip_times(dict(b, rows=rows), cf), buy_need(), _open_min(proxy, b["day"], b), buy_until(), buy_mode()   # 빠진 줄(outRows)의 칩 시각도(개념정의 걸림)
    lm = o - (OPEN_AT[0] * 60 + OPEN_AT[1])
    late = until != CHIP_UNTIL
    if not late and lm > 0:
        until = _sh(CHIP_UNTIL, lm)                    # 늦게 연 날(수능 10:00)은 09:30 마감도 그만큼 뒤(10:30) — 화면 27fe7f9 와 같게 · 시황분석1 덧 11-24
    try:
        sp, why = chip_spans_get(proxy, b["day"], None, _hhmm(o))   # 그날 전부 — 기록 첫 시각을 가르려고(여는 시각 뒤에 시작한 날은 못 잼)
    except Exception as e:
        sp, why = {}, type(e).__name__
    m0 = b.get("meta") or {}
    if not why and m0.get("rebuilt"):                  # 다시 지은 판인데 장중 칩 기록이 있는 날 — 그때 룰과 지금 판 룰이 다른 칩은 기록을 안 씀(옛 룰로 붙은 것 · 11-26)
        drop = rule_diff(((m0.get("liveBefore") or {}).get("meta") or {}).get("ruleSig"), m0.get("ruleSig"))
        if "*" in drop:
            sp, why = {}, "룰이 바뀌어 다시 셈한 판 — 장중 칩 기록은 옛 룰이라 안 씀"
        elif drop:
            sp = {c: {k: v for k, v in d.items() if k not in drop} for c, d in sp.items()}
    ds = data_since(proxy)
    b["meta"]["dataSince"] = ds                        # 정보마다 쌓기 시작한 날 — 화면은 읽기만(재권님 11-26)
    b["meta"]["noData"] = [k for k, v in ds.items() if not v["since"] or b["day"] < v["since"]]
    if why and "칩 붙음·빠짐" not in b["meta"]["noData"]:
        b["meta"]["noData"].append("칩 붙음·빠짐")       # 그 판에서 못 쓴 까닭은 meta.chipSpans.why
    b["meta"]["chipSpans"] = {"ok": True} if not why else {"ok": False, "why": why}   # 못 잼이면 줄에 chipSpans 를 안 싣고 매수 셈은 예전대로(한 번 붙은 칩)
    if (_status.get("closeMiss") or {}).get(b["day"]):
        b["meta"]["closeMiss"] = "장 시각 못 읽음 — 정규장 끝을 보통 날(%s)로 셈 · %s" % (__import__("market_hours").REG_CLOSE, _status["closeMiss"][b["day"]])   # 개념정의 덧 11-26
    b["meta"]["chipPrec"] = chip_prec(b, not why)     # 칩마다 붙음 · 빠짐을 얼마나 정확히 아나(재권님 「지난칩들의 등락이 언제인지 정확히 알수있는건지」 11-26)
    for r in rows:
        c = ct.get(r["code"]) or {}
        r["chipTime"] = {k: "%s:%s" % (v[:2], v[2:]) for k, v in c.items()}
        if r.get("spanChips"):                         # 다시 지은 판 — 구간이 돈몰림만 있는 줄은 그 밖 칩을 처음 시각부터 열린 구간으로 채움(서버 _spans4 와 화면 spansOf 가 같은 값을 보게 · qa 덧 11-25)
            sp_ = r.setdefault("chipSpans", {})
            for k, v in r["chipTime"].items():
                sp_.setdefault(k, [[v, None]])
        if not why:
            s = {k: [list(x) for x in v] for k, v in (sp.get(r["code"]) or {}).items()}
            for k, v in s.items():
                t0 = r["chipTime"].get(k)
                if v[0][0] is None or (t0 and t0 < v[0][0]):
                    v[0][0] = t0 or v[0][0] or "00:00"   # 기록 전부터 붙어 있었거나 처음 붙은 시각이 기록보다 이름 — 첫 구간을 처음 붙은 시각부터
            r["chipSpans"] = dict(r.get("chipSpans") or {}, **s) if r.get("spanChips") else s   # 다시 지은 구간(돈몰림 · 기록을 안 쓴 칩)은 남기고 기록이 있는 칩만 기록으로 · {칩: [[붙음, 빠짐 | None] …]} — 칩 빠진 시각(11-25 재권님 「칩 빠진 시각도 넣어줘」)
    try:                                               # 칩마다 붙은 순간(초까지) · 그 순간 본 값 — 산 값 가름(_moment_px · 11-26 「들어온 시각에 산다」)
        lg, _w = chip_log_get(proxy, b["day"], [r["code"] for r in rows])
    except Exception:
        lg = {}
    for r in rows:
        sec, seen = {}, {}
        for ch, at in (cf.get(r["code"]) or {}).items():
            h = _hms(at)
            if h:
                sec.setdefault(ch, {})[h[:5]] = h
        for e in lg.get(r["code"]) or []:
            if e["sub"] or e["kind"] != "on":
                continue
            h = _hms(e["at"])
            if not h:
                continue
            d = sec.setdefault(e["chip"], {})
            if h[:5] not in d or h < d[h[:5]]:
                d[h[:5]] = h
            if isinstance(e.get("px"), (int, float)) and e["px"] > 0:
                seen.setdefault(h, e["px"])
        r["chipSec"], r["seenPx"] = sec, seen
    try:                                               # 9시 1분 값을 지금 DB 의 여는 분 1분봉 종가로(rows[].px1Db · 판에 적힌 pxMin 과 다를 수 있음 · 지난 판 · 오늘 09:02 뒤)
        nw = _now()
        f1 = set()
        p1d = {} if (b["day"] == nw.strftime("%Y%m%d") and nw.hour * 60 + nw.minute < o + 2) else _px1_of(proxy, b["day"], [r["code"] for r in rows], o, f1)   # 오늘 여는 분 봉이 아직 굳기 전(+2분 앞)은 판 값 그대로
        for r in rows:
            if p1d.get(r["code"]):
                r["px1Db"] = p1d[r["code"]]
                if r["code"] in f1:
                    r["px1First"] = True               # 여는 분 봉이 거래 없는 채움 봉 — 값은 다음 첫 체결가
    except Exception:
        pass
    try:                                               # 본 값이 그 분 1분봉 고가 ~ 저가 밖이면 버림(시세 캐시가 묵은 값 · qa 11-26 — 3,035 중 158) → 그 분 1분봉 종가로
        want = {(r["code"], b["day"] + h[:2] + h[3:5]) for r in rows for h in (r.get("seenPx") or {})}
        if want:
            with proxy.db_conn() as conn:
                rng = {}
                cs_, ts_ = sorted({c for c, _ in want}), sorted({t for _, t in want})
                for code, ts, hi, lo in conn.execute("SELECT code, ts, high, low FROM candles WHERE period = '1m' AND ts IN (%s) AND code IN (%s)"
                                                     % (",".join("?" * len(ts_)), ",".join("?" * len(cs_))), ts_ + cs_):
                    if (code, ts) in want:
                        rng[(code, ts)] = (lo, hi)
            for r in rows:
                for h in list(r.get("seenPx") or {}):
                    lo, hi = rng.get((r["code"], b["day"] + h[:2] + h[3:5]), (None, None))
                    if lo and hi and not (lo <= r["seenPx"][h] <= hi):
                        r["seenPx"].pop(h)
                    elif not (lo and hi):
                        r.setdefault("seenNoBar", []).append(h)   # 그 분 봉이 없어 묵은 값인지 못 가름 — 산 값 src 에 남김(개념정의 덧 11-26)
    except Exception:
        pass                                           # 봉을 못 읽으면 본 값 그대로
    if True:                                           # 구간이 없는 판(11-25 전)도 칩 처음 붙은 분(chipTime)으로 — 산 값 어림(30분 칸)을 없앰(qa 덧 · 재권님 「산값은 정확해야」)
        try:
            st = _chip_px_fill(proxy, b["day"], rows, o)
            if st is None and not any(r.get("chipPx") for r in rows):
                b["meta"]["chipPx"] = {"ok": False, "why": "그날 1분봉 없음"}   # 1분봉이 아예 없는 날 — 줄 칸을 빼고 화면 · 서버 둘 다 옛 어림 셈
                for r in rows:
                    r.pop("chipPx", None)
            else:
                b["meta"]["chipPx"] = {"ok": True, "settledTo": st, "have": sum(1 for r in rows if r.get("chipPx")), "rows": len(rows)}   # settledTo 「HH:MM」 — 이 분부터는 아직 굳는 중(열쇠 없음) · 지난 날은 null(다 굳음) · 시황분석1 11-25
        except Exception as e:
            b["meta"]["chipPx"] = {"ok": False, "why": type(e).__name__}
    for r in rows:
        c = ct.get(r["code"]) or {}
        r["chips930"] = chips930(r, c, until)
        r["buy930"] = buy_point(b, r, c, need, o, until, mode)
    _buy930_send(proxy, b, rows, o)
    got = sorted((r for r in rows if r["buy930"]), key=lambda r: (r["buy930"]["chipAt"], r.get("rank") or 1e9))
    for i, r in enumerate(got, 1):
        r["buy930"]["rank"] = i                        # 산 차례 — 칩 N개 먼저 찬 순(같은 분이면 판 차례) · 한 번 차면 고정 · 뒤에 찬 종목은 아래로(재권님 19:2x 「칩이 먼저찬 순서대로 순위」)
    b["meta"]["buy930"] = {"until": "%02d:%02d" % (CHIP_UNTIL if late else until), "late": late, "lateMin": lm, "need": need, "mode": mode,
                           "note": "칩은 %02d:%02d 까지 붙은 것만 · 칩 %d개가 동시에 붙어 있던 첫 순간에 삼(칩 구간 rows[].chipSpans · 그 구간 기록이 없는 판은 한 번 붙은 칩도 셈) · 산 차례(buy930.rank) = 칩 먼저 찬 순 — 차면 고정 · 뒤에 찬 종목은 아래로 · 몇 종목 살지는 화면 · 그 순간이 9시 1분 이하면 9시 1분 값 · 여는 시각 + 1~5분 안이면 그 분 값 · "
                                   "그 뒤 판에 든 때면 든 때 값 · 아니면 다음 30분 칸 값 · 칩 시각 모르면 판에 든 때(그것도 모르면 장 전) · 화면이 끈 칩은 서버 셈에 안 듦(브라우저마다)" % (tuple(CHIP_UNTIL if late else until) + (need,))}
    return b


def _buy930_send(proxy, b, rows, o):
    """칩 개수로 사는 날 — 굳히는 시각(여는 시각 + sendMin) 앞에 사게 된 줄은 그 시각에 끝난 1분봉(se − 1 분) 종가로 산다 · 뒤에 찬 줄은 찬 순간 값 그대로.
    재권님 「종목 굳히는 시간을 바꾸면 사는값도 바뀌어야 하는데」(12-01 11:2x) → 「응」(11:5x) · 조합으로 사는 날(_buy_combo)과 같은 값 · 같은 봉(_m1_px · 채움 봉이면 다음 첫 체결가).
    그 봉이 아직 안 굳었거나(오늘 굳히는 시각 + 1분 앞) 없으면 px None — 어림으로 안 삼(재권님 「산값은 정확해야」)."""
    if _set_val("comboOn") is True:
        return                                         # 조합 날은 _buy_combo 가 사는 분 값을 씀
    se = o + send_min()
    hit = [r for r in rows if r.get("buy930") and r["buy930"].get("at") and int(r["buy930"]["at"][:2]) * 60 + int(r["buy930"]["at"][3:5]) < se]
    if not hit:
        return
    nw = _now()
    if b["day"] == nw.strftime("%Y%m%d") and nw.hour * 60 + nw.minute < se + 1:
        px, why = {}, "굳히는 시각 1분봉이 아직 안 굳음"
    else:
        try:
            with proxy.db_conn() as conn:
                px, why = _m1_px(conn, b["day"], [r["code"] for r in hit], b["day"] + _hhmm(se - 1).replace(":", ""), "close"), "굳히는 시각 1분봉 없음"
        except Exception as e:
            print("  [단타 30] 굳히는 시각 1분봉 못 읽음 — %s" % proxy.safe_message(e, 120), flush=True)
            px, why = {}, "굳히는 시각 1분봉 못 읽음(%s)" % type(e).__name__
    for r in hit:
        B = r["buy930"]
        B["chipPx"], B["chipPxAt"] = B.get("px"), B.get("at")   # 칩 찬 순간 값 — 보기만(산 값 아님)
        B["px"], B["at"] = px.get(r["code"]), _hhmm(se)
        B.pop("atSec", None)                           # 초까지 가른 찬 순간은 이제 산 때가 아님
        B["src"] = "굳히는 시각 값(그때 끝난 1분봉 종가)" if B["px"] else why


_cpx = {}                              # (날, 종목, 「HHMM」) → 1분봉 종가 — 굳은 봉만 들고 있음(그 뒤로는 안 바뀜)
_cpx_first = set()                     # 칩 찬 분 값 중 그 분이 채움 봉이라 다음 첫 체결가인 것(day, code, HHMM)
_cpx_lock = threading.Lock()
_cpx_days = {}                         # 최근 읽은 날 차례(오래된 것 먼저) — 메모는 이 날 수(COMBO_MEMO_DAYS · 조합 메모와 같은 수)만 · 넘으면 가장 오래 안 읽은 날 몫부터 지움
# 끄고 재 보니 오늘 판 다시 받기 0.30 → 0.5~0.6초라 메모는 두었다(8772 · 11-26 19:05 · 단타 리뷰 ④ · 재권님 「응」 19:00)
# 처음 판은 「오늘 · 읽는 날 몫만」 이었는데 여러 날 판을 함께 읽으면 서로 상대 날 몫을 지워 매번 DB 를 다시 읽었다 — 요청 20개 동시 40 → 56초(qa 11-26 19:2x)
# 굳은 봉 — 그 종목 다음 분 봉이 DB 에 있으면(그 분이 끝난 뒤 받은 것) 앞 봉은 끝 값이다. 칩 1분봉 받기가 매 분 1초에 돌아(chip_live)
# 봉이 끝나고 1분 남짓이면 굳는다 — 재권님 「가인데 1분으로 해줘」(11-25 17:4x · 그 전에는 고정 3분 · 셈 탓에 실제 3~4분)


def _chip_px_fill(proxy, day, rows, o):
    """줄마다 rows[].chipPx {「HH:MM」: 원} — chipSpans 의 붙음 · 빠짐 분마다 그 분 1분봉 종가(정규장 · 여는 시각 ~ 마감 · _m1_px 셈 — 거래 없는 채움 봉은 다음 첫 체결 시가).
    1분봉이 없는 분은 열쇠를 뺀다(0 안 넣음) · 재권님 「산값은 정확해야 할거같은데. 서버에 해당종목의 분봉을 읽어서 셈해야해」(11-25 14:3x) → 개발2 창 「응」."""
    import market_hours
    now = _now()
    live = day == now.strftime("%Y%m%d")              # 오늘 — 종목마다 다음 분 봉이 들어온 봉만(진행 중 봉을 받기가 끝 값으로 다시 쓸 틈 · 개념정의 덧 11-25)
    close = _close_min(proxy, datetime.strptime(day, "%Y%m%d").replace(hour=12, tzinfo=KST))   # 그날 정규장 끝 — 한 곳(_close_min · 늦게 여는 날도 그날 표)
    want = {}
    def times_of(r):
        if r.get("chipSpans") is not None:             # 구간이 일부 칩만 있는 줄(다시 지은 판의 돈몰림)은 다른 칩 처음 시각도 — _spans4 와 같게
            return [t for v in r["chipSpans"].values() for a, z in v for t in (a, z)] + list((r.get("chipTime") or {}).values())
        return list((r.get("chipTime") or {}).values())   # 구간 없는 판 — 처음 붙은 시각만
    for r in rows:
        for t in times_of(r):
                    if t:
                        m = int(t[:2]) * 60 + int(t[3:5])
                        for mm in (m, m - 1):          # 앞 분 봉 종가도 — 정각에 안 칩은 그 시각 값(_moment_px · 11-26)
                            if o <= mm < close:
                                want.setdefault("%02d%02d" % divmod(mm, 60), set()).add(r["code"])
    got = {}
    with _cpx_lock:
        _cpx_days.pop(day, None)
        _cpx_days[day] = True
        if len(_cpx_days) > COMBO_MEMO_DAYS:
            drop = set(list(_cpx_days)[:len(_cpx_days) - COMBO_MEMO_DAYS])
            for d in drop:
                del _cpx_days[d]
            for k in [k for k in _cpx if k[0] in drop]:
                del _cpx[k]
            _cpx_first.difference_update({k for k in _cpx_first if k[0] in drop})
    with proxy.db_conn() as conn:
        for hm, codes in want.items():
            need = [c for c in codes if (day, c, hm) not in _cpx]
            if need and live:                      # 그 뒤 분 봉이 아직 없는 종목은 굳는 중 — 안 읽음
                q = ",".join("?" * len(need))
                need = [c for (c,) in conn.execute("SELECT DISTINCT code FROM candles WHERE period = '1m' AND ts > ? AND ts LIKE ? AND code IN (%s)" % q,
                                                    [day + hm, day + "%"] + need)]
            if need:
                fs = set()
                px = _m1_px(conn, day, need, day + hm, "close", fs)
                with _cpx_lock:                    # 넣기도 지우기와 한 잠금 — 겹친 물음의 지우기 훑기가 크기 바뀜으로 터지지 않게(개념정의 덧 11-26)
                    for c, v in px.items():
                        _cpx[(day, c, hm)] = v
                        if c in fs:
                            _cpx_first.add((day, c, hm))  # 그 분이 채움 봉 — 다음 첫 체결가(이름 가름)
            for c in codes:
                v = _cpx.get((day, c, hm))
                if v:
                    got.setdefault(c, {})["%s:%s" % (hm[:2], hm[2:])] = v
    for r in rows:
        r["chipPx"] = got.get(r["code"], {})
        r["chipPxFirst"] = sorted(k for k in r["chipPx"] if (day, r["code"], k.replace(":", "")) in _cpx_first) or None
    return (now - timedelta(minutes=1)).strftime("%H:%M") if live else None   # 장중 표시 — 이 분 언저리부터는 굳는 중일 수 있음(종목마다 다음 분 봉이 들어오면 굳음) · 지난 날은 null(다 굳음)


def _out_px(proxy, b, outs):
    """빠진 종목 줄의 비어 있는 시각 칸(px)을 그 시각에 끝난 5분봉 종가로 채운다(pxSrc 「5m」 · 없으면 비움) — 승률 표가 읽을 때만(저장 안 함)."""
    with proxy.db_conn() as conn:
        for r in outs:
            px, src = dict(r.get("px") or {}), dict(r.get("pxSrc") or {})
            for t in b.get("times") or []:
                if px.get(t) is not None:
                    continue
                m = int(t[:2]) * 60 + int(t[2:]) - BAR_MIN
                got = conn.execute("SELECT close FROM candles WHERE period = '5m' AND code = ? AND ts = ?", (r["code"], b["day"] + "%02d%02d" % divmod(m, 60))).fetchone()
                if got and got[0]:
                    px[t], src[t] = got[0], "5m"
            r["px"], r["pxSrc"] = px, src


def bars_get(proxy, day, codes, lo, end):
    """{code: (「1m」 | 「5m」, [[「HH:MM」 봉 시작, 시가, 고가, 저가, 종가], …])} — lo(HHMM) 부터 end(HHMM) 앞까지 · 1분봉이 있으면 1분봉(거래량 0 채움 봉은 뺌) ·
    없으면 5분봉 · 둘 다 없으면 칸 없음 · 값이 빈 봉은 뺀다(0 아님). 봉 줄 · 승률 표 매도 셈이 함께 쓴다."""
    got = {}
    if not codes:
        return got
    with proxy.db_conn() as conn:
        for per in ("1m", "5m"):
            need = [c for c in codes if c not in got]
            if not need:
                break
            a = lo if per == "1m" else "%02d%02d" % divmod((int(lo[:2]) * 60 + int(lo[2:])) // BAR_MIN * BAR_MIN, 60)
            for c, ts, o, h, l, cl, v in conn.execute(
                    "SELECT code, ts, open, high, low, close, volume FROM candles WHERE period = ? AND ts >= ? AND ts < ? AND code IN (%s) ORDER BY ts" % ",".join("?" * len(need)),
                    [per, day + a, day + end] + need):
                if per == "1m" and not v:
                    continue                           # 체결 없이 앞 값으로 채운 봉
                if o and h and l and cl:
                    got.setdefault(c, (per, []))[1].append([ts[8:10] + ":" + ts[10:12], o, h, l, cl])
    return got


def bars_after(per, bs, at):
    """산 시각 at(「HH:MM」)부터의 봉 — 5분봉이면 산 분이 든 봉부터 · 그 첫 봉이 산 분보다 앞에서 시작하면 종가 하나로 줄인다
    (산 앞의 고가 · 저가로 손절 · 고점이 걸리지 않게 · 개념정의 덧 ① 11-23)."""
    if per != "5m":
        return [x for x in bs if x[0] >= at]
    a5 = "%02d:%02d" % divmod((int(at[:2]) * 60 + int(at[3:])) // BAR_MIN * BAR_MIN, 60)
    out = [x for x in bs if x[0] >= a5]
    if out and out[0][0] < at:
        out[0] = [out[0][0], out[0][4], out[0][4], out[0][4], out[0][4]]
    return out


# ── 칩 조합 셈 값 (2026-11-26) ─────────────────────────────────────────────────
# 재권님 「응 해」(11-24 · 시황분석1 창 · 시황분석1 부탁) → 개발2 안에 「응 만들어」(11-26 11:5x).
#     칩 묶음   화면 strategy-dt30.js comboEvents 와 같은 셈 — 구간 있는 줄은 그 시각에 함께 붙어 있던 켜진 칩 · 없는 줄은 그 시각까지 처음 붙은 켜진 칩
#               켜진 칩 = 저장된 셈 칸(chipOff · subOff · chipCols — 매수 룰과 같은 chip_filter · _chip_on) · 칩 = 단타 셈 칩 + 현재상승 · 볼린저(화면 칸과 같게)
#     n개 된 분  묶음이 처음 n개(1~COMBO_N) 이상이 된 시각 — 한꺼번에 둘이 붙으면 1 · 2 가 같은 분
#     산 값     그 분(여는 시각 앞이면 여는 분) 1분봉 종가(_m1_px · 거래량 0 채움 봉은 건너뜀) — 1분봉이 없으면 산 값 · 결과 null(「1분봉 없음」 · 0 아님)
#     결과      산 다음 분부터 판 끝(times 마지막) 앞까지 1분봉 — 익절 COMBO_TP × 손절 COMBO_SL 칸마다 수익률(%)
#               먼저 닿은 쪽 · 한 봉에 둘 다 닿으면 손절 · 봉 시가가 이미 넘었으면 시가(화면 매도 셈과 같은 꼴) · 끝까지 안 닿으면 판 끝 값(판 마지막 시각 값)
#               세금 · 수수료는 안 뺌(화면이 meta.tax 로)
#     실음      rows[] · outRows[] 의 combo {「n」: {at 「HH:MM」, chips [..], px, res [[익절 칸마다 손절 칸 값] …] | null, why}} · meta.comboDef {tp, sl, note}
#               읽을 때만(저장 안 함) · 지난 판은 같은 판 · 같은 셈 칸이면 메모리에 둠
COMBO_N = 5
COMBO_TP = (None, 1.5, 2, 3, 4, 5)       # 익절 % — None 은 「없음」
COMBO_SL = (None, -1, -1.5, -2, -3)      # 손절 %
COMBO_LIVE_SEC = 60                      # 그날 판(안 끝남) 셈을 다시 쓰는 초 — 1분봉이 1분마다 늘어서
COMBO_UNTIL_MIN = 30                     # 「조합으로 사기」 날 상위 ( )종목을 채우는 끝 — 여는 시각 + 이 분(9시 30분 · 늦게 연 날은 그만큼 뒤) · 기준 시각(ruleMin)과 따로 — 재권님 「개수가 부족하면 부족한것 먼저 메세지가 나가고 9시 30분까지 칩조건이 들어오는 순서대로 갯수를 채운다」(11-26)
CT_PRE_MIN = 60                          # 「조합으로 사기」 날 장 전 이 분 앞부터 여는 시각까지 — 조합 표를 한 번 새로 셈(셈이 30초 남짓 · 11-26 8765 잼)
COMBO_MEMO_DAYS = 60                     # 메모리에 두는 판 수 — 화면이 판을 열 때 지난 판을 다 받아서(끝난 판은 저장 시각 · 셈 칸이 같으면 다시 안 셈 · 개념정의 덧 ③)
_combo_memo = {}
_combo_lock = threading.Lock()   # 메모 읽고 넣고 오래된 것 빼기 — 여러 물음이 함께 넣고 빼다 없는 열쇠를 빼는 드문 오류(개념정의 덧 · 단타 리뷰 ④ 11-26)


def _combo_res(px, bars):
    """익절 × 손절 칸 수익률(%) — bars [[HHMM, 시가, 고가, 저가, 종가] …] 산 다음 분부터."""
    out = []
    for tp in COMBO_TP:
        line = []
        for sl in COMBO_SL:
            up = px * (1 + tp / 100) if tp is not None else None
            dn = px * (1 + sl / 100) if sl is not None else None
            v = None
            for _t, o, h, l, c in bars:
                if dn is not None and l <= dn:
                    v = o if o < dn else dn            # 손절 먼저(한 봉에 둘 다면 손절)
                    break
                if up is not None and h >= up:
                    v = o if o > up else up
                    break
            if v is None and bars:
                v = bars[-1][4]
            line.append(round((v / px - 1) * 100, 2) if v else None)
        out.append(line)
    return out


def combo_fill(proxy, b):
    """판 줄마다 combo — 위 「칩 조합 셈 값」 한 곳. 읽을 때만 · 셈한 줄 수."""
    import json as _j
    rows = (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or [])
    day = b["day"]
    cf = chip_filter()
    o = _open_min(proxy, day, b)
    split = ((b.get("meta") or {}).get("viSplit") or vi_split(o - OPEN_AT[0] * 60 - OPEN_AT[1])).replace(":", "")   # 늦게 여는 날은 그만큼 뒤(buy_order 와 같은 셈 · 창구 기계 검사 덧)
    end = (b.get("times") or times(o - OPEN_AT[0] * 60 - OPEN_AT[1]))[-1]
    key = (day, (b.get("meta") or {}).get("savedAt"), _j.dumps([sorted(cf[0]), sorted(cf[1]), sorted(cf[2]) if cf[2] is not None else None], ensure_ascii=False),
           len(rows), end)
    with _combo_lock:
        hit = _combo_memo.get(day)
    live = b.get("closed") is False
    if hit and hit[0] == key and (not live or time.time() - hit[1] < COMBO_LIVE_SEC):
        vals = hit[2]
    else:
        o4 = _hhmm(o).replace(":", "")
        dc, wr_auto = day_chips(), (b.get("meta") or {}).get("watchRule") == "자동"
        plan = {}
        for r in rows:
            got = {}
            for t, on in _ct_row(r, b, cf, split, dc, wr_auto) or []:   # 조합 사건 셈 한 곳(_ct_row — 조합 표 · comboBuy 와 같게 · 시각 없는 켜진 칩 줄은 뺌 · 단타 리뷰 ① 11-26)
                for n in range(1, COMBO_N + 1):
                    if str(n) not in got and len(on) >= n:
                        got[str(n)] = (t, list(on))
            if got:
                plan[r["code"]] = got
        mins = {max(t, o4) for g in plan.values() for t, _ in g.values()}
        px, bars = {}, {}
        codes = list(plan)
        try:
            with proxy.db_conn() as conn:
                for m in mins:
                    want = [c for c in codes if any(max(t, o4) == m for t, _ in plan[c].values())]
                    for c, v in _m1_px(conn, day, want, day + m, "close").items():
                        px[(c, m)] = v
                if codes:
                    for c, ts, op, h, l, cl, v in conn.execute(
                            "SELECT code, ts, open, high, low, close, volume FROM candles WHERE period = '1m' AND ts >= ? AND ts < ? AND code IN (%s) ORDER BY ts"
                            % ",".join("?" * len(codes)), [day + o4, day + end] + codes):
                        if v and op and h and l and cl:
                            bars.setdefault(c, []).append([ts[8:12], op, h, l, cl])
        except Exception as e:
            print("  [단타 30] 칩 조합 1분봉 못 읽음 — %s" % proxy.safe_message(e, 120), flush=True)
            px, bars = None, {}
        vals = {}
        byc = {r["code"]: r for r in rows}
        p1 = _hhmm(o + 1).replace(":", "")
        for c, g in plan.items():
            out = {}
            r = byc.get(c) or {}
            ct4 = {k: _hm4(v) for k, v in (r.get("chipTime") or {}).items()}
            for n, (t, on) in g.items():
                m = max(t, o4)
                p = px.get((c, m)) if px is not None else None
                if t < p1:
                    p = _p9(r) or p                    # 9시 1분 값 한 곳(_p9 · 단타 리뷰 ① 11-26)
                cut = m                                # 이 분 봉 뒤부터 익절 · 손절
                if t >= p1 and r.get("chipPx") is not None:   # 칩 찬 순간 값(_moment_px — 매수 셈 · 조합 표와 한 셈 · 11-26 「들어온 시각에 산다」)
                    mv, _sec, src = _moment_px(r, ct4, on, t, int(n))   # 칩 n개째를 채운 순간
                    if mv:
                        p = mv
                        if src.startswith("칩 찬 시각 값"):
                            cut = _hhmm(int(t[:2]) * 60 + int(t[2:]) - 1).replace(":", "")   # 정각 값 — 그 분 봉부터
                after = [x for x in bars.get(c, []) if x[0] > cut]
                ex = (r.get("px") or {}).get(end)
                if after and isinstance(ex, (int, float)) and ex > 0:
                    after = after + [[end, ex, ex, ex, ex]]   # 끝까지 안 닿으면 판 값(판 마지막 시각 값) — 조합 표 _ct_add 와 한 셈(단타 리뷰 ① 11-26)
                why = None if p else ("1분봉 못 읽음" if px is None else "그 분 1분봉 없음")
                out[n] = {"at": "%s:%s" % (t[:2], t[2:]), "buyAt": "%s:%s" % (m[:2], m[2:]), "chips": on, "px": p,
                          "res": _combo_res(p, after) if p and after else None, "why": why or (None if after else "산 뒤 1분봉 없음")}
            vals[c] = out                              # 산 뒤 봉이 없으면 res 는 표 대신 null(다른 없음 줄과 같은 꼴 · qa 덧 ③)
        with _combo_lock:
            _combo_memo.pop(day, None)
            _combo_memo[day] = (key, time.time(), vals)
            while len(_combo_memo) > COMBO_MEMO_DAYS:
                _combo_memo.pop(next(iter(_combo_memo)))   # 가장 먼저 넣은 판부터
    for r in rows:
        r["combo"] = vals.get(r["code"])
    b["meta"]["comboDef"] = {"n": COMBO_N, "tp": list(COMBO_TP), "sl": list(COMBO_SL),
                             "note": "combo[「n」] — 칩 n개 이상이 된 첫 시각(at) · 그때 칩 묶음(chips · 켜진 칩만 · 셈 칸 chipOff · subOff · chipCols) · 산 시각 buyAt(여는 시각 앞이면 여는 분) · "
                                     "산 값 px(칩 찬 순간 값 — buy930 과 같은 셈 · 없으면 그 분 1분봉 종가) · res[익절 칸][손절 칸] 수익률 %(산 다음 분부터 판 끝 앞까지 1분봉 · 먼저 닿은 쪽 · 한 봉에 둘이면 손절 · 봉 시가가 넘었으면 시가 · "
                                     "끝까지 안 닿으면 판 끝 값(판 마지막 시각 값 — 조합 표와 같게) · 세금 · 수수료 안 뺌) · tp · sl 의 null 은 「없음」 · 1분봉이 없으면 px · res null(why)"}
    return len(vals)


# ── 칩 조합 표 — 서버가 지난 판 전부로 한 번 셈해 저장 (2026-11-26) ──────────────────
# 재권님 「칩조합은 한번 셈해놓고 저장해놓으면 그냥 볼러오면 되잖아」(12:12 · 시황분석1 창) → 개발2 안에 「응 이게 맞아」(13:3x · 칩 들고 남 체크 뒤)
#     셈      화면 strategy-dt30.js comboLoad 그대로 — 굳은 판(closed)마다 줄마다 그 시각 붙은 칩 묶음의 부분 묶음(칩 6개까지 · subKeys) 전부 · 같은 조합은 처음 품은 때 한 번(comboEvents · seen · 11-26 「품음」)
#             구간 있는 줄은 칩이 붙은 시각마다 그때 함께 붙어 있던 켜진 칩 · 없는 줄은 그 시각까지 처음 붙은 켜진 칩
#             켜진 칩 = 저장된 셈 칸(chip_filter · _chip_on) · 「수급」(화면 「자동」)은 판이 자동 관심(watchRule 「자동」)이 아니면 셈(화면 colsOf 와 같게)
#             시각 없는 켜진 칩이 하나라도 있는 줄은 뺌(untimed · 하루 고정 칩 · 「수급」 은 시각 없어도 됨)
#             산 값 = 그 시각이 9시 1분 이하면 9시 1분 값 · 아니면 칩 찬 분 1분봉(chipPx) · 여는 시각 + 1~5분 값 · 없으면 그 조합은 그 줄에서 안 셈
#             판 값 = 판 마지막 시각 값(px[times 끝]) · 없으면 그 줄 안 셈 · 세금 · 수수료 빼기 전
#             익절 × 손절(COMBO_TP × COMBO_SL) = 산 다음 분부터 판 끝 앞까지 1분봉 · 먼저 닿은 쪽 · 한 봉에 둘이면 손절 · 끝까지 안 닿으면 판 값 · 1분봉 없는 건은 그 칸 셈에서 뺌(resN)
#     저장    dt30_combo(열쇠 sig + 판 저장 시각들) 한 줄 · 열쇠가 바뀌면(셈 칸 저장 · 판이 새로 굳음 · 되채움) 뒤에서 다시 셈 · 그동안은 지난 값(busy)
COMBO_VER = 7                           # 조합 셈 판 — 2: 부분 묶음마다 처음 품은 때(11-26 화면 2d877ad 와 같게) · 3: 「수급」 도 저장된 칩 칸을 따름(qa 대조 11-26) · 4: 산 값을 칩 찬 순간 값으로(_moment_px · 11-26) · 5: 조합마다 그 조합 칩만으로 순간을 가름 · 6: 판에서 빠진 줄(outRows)도 셈 · 7 — 날마다 「그날까지」 표를 남기려 한 번 다시 셈(11-27)
COMBO_DAYS = 60                         # 셈에 드는 굳은 판 수(최근부터) — 화면이 받던 지난 판(st.days)과 같은 범위
_ctab = {"key": None, "val": None, "busy": False, "lock": threading.Lock()}
_CT_SCHEMA = "CREATE TABLE IF NOT EXISTS dt30_combo (id INTEGER PRIMARY KEY CHECK (id = 1), key TEXT, body TEXT, at TEXT)"
_CTD_SCHEMA = "CREATE TABLE IF NOT EXISTS dt30_combo_day (day TEXT PRIMARY KEY, sig TEXT, at TEXT, used TEXT, body TEXT, src TEXT)"   # 날마다 조합 승률 — day 는 셈에 든 마지막 굳은 판 · src 는 그 표를 셈한 칩 룰 · 칩 칸 · 셈 판(_ctd_src)


def combo_pick():
    """(오른 비율 문턱 % | None, 건수 문턱 | None) — 셈 칸 rules.dt30.set.comboUp · comboN(화면과 같은 칸).
    칸이 아예 없으면(한 번도 저장 안 함) 기본 · 칸을 비워 저장했으면 None = 문턱 없음 · 안 고름(화면 19e5a5d 와 같은 뜻 · 개념정의 덧 11-26) · 못 읽으면 기본.
    그날 굳힌 셈 칸(meta.buySet)은 안 씀 — 늘 지금 저장값이라 문턱을 바꾸면 판 읽기 · 지난 판 · 오늘 매수 알림이 다음 바퀴부터 함께 따라감(재권님 「아니 내가 문턱을 조정하면 다 되도록 해야해」 → 「응」 11-27 12:1x)."""
    import dt30_win                                    # 기본값은 셈 칸 기본 한 곳(dt30_win.SET_DEF · /api/kis/chip-rules meta.sellDef 로 화면에 감)
    dfu, dfn = dt30_win.SET_DEF["comboUp"], dt30_win.SET_DEF["comboN"]
    try:
        st = dt30_win._set(live=True) or {}
    except Exception:
        st = {}
    def num(k, d, f):
        if k not in st:
            return d
        v = st.get(k)
        try:
            return f(v) if v not in (None, "") else None
        except (TypeError, ValueError):
            return None
    return num("comboUp", float(dfu), float), num("comboN", int(dfn), int)


def combo_tiers():
    """(보라 문턱 % | None, 안 사는 노랑 아래 끝 % | None) — 셈 칸 rules.dt30.set.comboTop · comboLow(지금 저장값 · combo_pick 과 같은 읽기).
    산 줄: comboTop 이상 「보라」 · combo_yellow() 미만 「노랑」(사되 칠만 노랑 · 11-30 (가)) · 그 사이 「보통」 · 승률 없음 「못 잼」.
    안 산 줄: comboLow 이상 comboUp(사는 문턱) 미만 → rows[].comboLow 「노랑」(사지 않음)(재권님 「90~100 은 보라색」 · 65~70 노랑 → 「응」 11-27 18:2x)."""
    import dt30_win
    try:
        st = dt30_win._set(live=True) or {}
    except Exception:
        st = {}
    def num(k):
        if k not in st:
            return float(dt30_win.SET_DEF[k])
        v = st.get(k)
        try:
            return float(v) if v not in (None, "") else None
        except (TypeError, ValueError):
            return None
    return num("comboTop"), num("comboLow")


def combo_yellow():
    """산 종목 노랑 경계 % | None — 셈 칸 rules.dt30.set.comboYellow(기본 dt30_win.SET_DEF · 70). 사는 문턱(comboUp)과 따로:
    산 조합 승률이 이 값 미만이면 comboBuy.tier 「노랑」(사되 칠만 노랑) — 재권님 「승률 70% 미만은 노랑색으로 하라고 한건」 → (가) 사는 문턱 65 그대로 · 65~70 은 사되 칠만 노랑(11-30 18:4x)."""
    import dt30_win
    try:
        st = dt30_win._set(live=True) or {}
    except Exception:
        st = {}
    v = st.get("comboYellow", dt30_win.SET_DEF["comboYellow"])
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def combo_at_mode():
    """(조합 된 때 셈 「seen」 | 「chip」, 프리장부터 셈 참 | 거짓, 빠져도 남김 참 | 거짓) — 셈 칸 comboAt · preChk · comboKeep 지금 저장값(문턱과 같은 길)."""
    import dt30_win
    try:
        st = dt30_win._set(live=True) or {}
    except Exception:
        st = {}
    d = dt30_win.SET_DEF
    at = st.get("comboAt", d["comboAt"])
    return (at if at in ("seen", "chip") else d["comboAt"]), bool(st.get("preChk", d["preChk"])), bool(st.get("comboKeep", d["comboKeep"]))


def chip_seen_mode():
    """(칩 든 시각 「first」 | 「last」 | 「avg」, avg 일 때 시각 「first」 | 「mean」) — 셈 칸 chipSeen · chipSeenAt 지금 저장값."""
    import dt30_win
    try:
        st = dt30_win._set(live=True) or {}
    except Exception:
        st = {}
    d = dt30_win.SET_DEF
    m, a = st.get("chipSeen", d["chipSeen"]), st.get("chipSeenAt", d["chipSeenAt"])
    return (m if m in ("first", "last", "avg") else d["chipSeen"]), (a if a in ("first", "mean") else d["chipSeenAt"])


def _sec(t):
    return int(t[:2]) * 3600 + int(t[3:5]) * 60 + int(t[6:8])


def open_rise_until():
    """초반상승이 늦게 붙을 수 있는 창(여는 시각부터 분) — 굳히는 시간 끝 + 먼저 받기 창(send_min + FIRST_UNTIL_MIN)."""
    import open_rise
    return send_min() + open_rise.FIRST_UNTIL_MIN


def chip_seen(log, open_s, pre, mode=("first", "first")):
    """그 종목 칩 기록 → {칩: 「HH:MM:SS」 든 시각} — 하위(sub) 줄은 뺌.
    pre 참이면 기록 그대로 · 거짓이면 여는 시각(open_s) 앞 기록은 「그때 붙어 있었나」 로만 — 붙어 있었으면 여는 시각에 붙은 것.
    mode = (chipSeen, chipSeenAt): first 처음 붙은 시각 · last 마지막에 다시 붙은 시각 · avg 붙음 수 > 빠짐 수일 때만(처음 붙은 뒤로 셈) · 시각은 처음 · 평균(mean)."""
    ons, offs, pre_on = {}, {}, {}
    for e in log or []:
        if e.get("sub"):
            continue
        c, at, k = e["chip"], e["at"], e["kind"]
        if not pre and at < open_s:
            pre_on[c] = k == "on"
            continue
        if not pre and c in pre_on and c not in ons:
            if pre_on.pop(c):
                ons.setdefault(c, []).append(open_s)    # 여는 시각에 붙어 있던 칩 — 여는 시각에 든 것
        if k == "on":
            ons.setdefault(c, []).append(at)
        elif c in ons:
            offs[c] = offs.get(c, 0) + 1                # 처음 붙은 뒤의 빠짐만 셈
    for c, v in pre_on.items():
        if v and c not in ons:
            ons[c] = [open_s]                           # 장 전에 붙어 여는 시각 뒤 기록이 없음 — 여는 시각에 든 것
    m, a = mode
    out = {}
    for c, ts in ons.items():
        if m == "first":
            out[c] = ts[0]
        elif m == "last":
            out[c] = ts[-1]
        elif len(ts) > offs.get(c, 0):                  # avg — 붙음 수가 빠짐 수보다 많음(지금 붙어 있음)
            if a == "mean":
                v = sum(_sec(t) for t in ts) // len(ts)
                out[c] = "%02d:%02d:%02d" % (v // 3600, v // 60 % 60, v % 60)
            else:
                out[c] = ts[0]
    return out


def combo_day_get(proxy, before):
    """(그 날 앞 마지막 날의 조합 표 rows | None, 그 날 「YYYYMMDD」 | None, sig) — 그날 고르기는 전날까지 셈한 표로(그날 결과를 미리 보지 않게)."""
    try:
        with proxy.db_conn() as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dt30_combo_day'").fetchone():
                return None, None, None
            r = conn.execute("SELECT day, sig, body FROM dt30_combo_day WHERE day < ? ORDER BY day DESC LIMIT 1", (before,)).fetchone()
    except Exception:
        return None, None, None
    return (json.loads(r[2]), r[0], r[1]) if r else (None, None, None)


def buy_cut(proxy, b, o=None):
    """조합으로 사는 날(확정 · 정규장) 「차례가 굳는 순간」 「HH:MM:SS」 | None — 그 순간까지 서버가 실제로 받은 칩 기록 · 그때 판에 든 종목으로만 산 차례를 셈한다.
    보낸 날은 실제로 보낸 순간(meta.buyDoneAt)을 사는 분이 바뀐 만큼 옮김(늦게 보낸 초는 그대로) · 안 보낸 지난 판은 사는 분이 끝난 때 · 오늘 보내기 전이면 None(지금까지 다).
    재권님 「응」(12-02 11:3x) — 12-02 아침 매수 알림(09:02:54) 다섯과 판 차례가 갈림: 그 뒤 09:04~06 에 붙은 초반상승을 봉 끝 09:01 로 앞당기고 · 그 뒤 판에 든 종목도 셈에 넣었음(11-30 룰 「그날 차례는 굳히는 시간에 정해진 그대로」)."""
    if _set_val("comboOn") is not True or _set_val("buySession") == "pre" or buy_when() == "arrive":
        return None                                    # 프리장 · 들어온 때는 종목마다 사는 순간이 달라 아직 안 셈(지금 셈 그대로)
    import dt30_win
    o = _open_min(proxy, b["day"], b) if o is None else o
    m = b.get("meta") or {}
    ps = (o + send_min() + 1) * 60                     # 사는 분이 끝난 때(초)
    bd = m.get("buyDoneAt")
    if bd:
        try:
            v = (m.get("buySet") or {}).get("sendMin")
            old = int(v) if v not in (None, "") and not isinstance(v, bool) and SEND_MIN_LO <= int(v) <= SEND_MIN_HI else dt30_win.SET_DEF["sendMin"]
        except (TypeError, ValueError):
            old = dt30_win.SET_DEF["sendMin"]
        t = ps + max(0, _sec(bd) - (o + old + 1) * 60)   # 보낸 순간 − 그날 사는 분 끝 = 늦게 보낸 초
    else:
        now = _now()
        if b["day"] == now.strftime("%Y%m%d"):
            return None                                # 오늘 아직 안 보냄 — 지금까지 받은 것 다(보내는 바퀴와 같은 셈)
        t = ps
    return "%02d:%02d:%02d" % (t // 3600, t // 60 % 60, t % 60)


def combo_buy_fill(proxy, b):
    """판 줄마다 rows[].comboBuy {key · chips · at 「HH:MM:SS」 · buyAt · px · src · upPct · tier} | null — 고른 조합(전날까지 표 · 문턱)을 처음 품은 순간 산 값(_moment_px 한 셈).
    tier — 맞은 조합 승률이 보라 문턱(comboTop) 이상 「보라」 · 아니면 「보통」. 고른 조합이 없는 줄은 rows[].comboLow — 노랑 칸(comboLow 이상 comboUp 미만 · 사지 않음 · 같은 셈 · tier 「노랑」) | null.
    표가 없거나 셈 칸이 표를 셈한 때와 다르면 싣지 않고 meta.comboPick.why — 화면이 셈."""
    up, nn = combo_pick()
    top, low = combo_tiers()
    yel = combo_yellow()
    tab, fday, sig = combo_day_get(proxy, b["day"])
    cur = combo_sig()
    pk = {"up": up, "n": nn, "from": fday, "sig": cur, "top": top, "low": low, "yellow": yel,
          "tierNote": "comboBuy.tier — 승률 없음 「못 잼」 · top 이상 「보라」 · yellow 미만 「노랑」(산 종목 · 사되 칠만 노랑 · 사는 문턱 up 과 따로 · 재권님 (가) 11-30 18:4x) · 그 사이 「보통」 · comboLow — low 이상 up 미만 「노랑」(사지 않음) · 재권님 「90~100 은 보라색」 → 「응」 11-27"}
    b["meta"]["comboSig"], b["meta"]["comboPick"] = cur, pk
    if tab is None or sig != cur or up is None or nn is None:
        pk["why"] = "전날까지 조합 표 없음" if tab is None else "셈 칸이 표를 셈한 때와 다름" if sig != cur else "문턱 칸이 빔 — 안 고름"
        for r in (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or []):
            r["comboBuy"] = r["comboLow"] = None
        return 0
    rows = (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or [])
    cf, dc = chip_filter(), day_chips()
    o = _open_min(proxy, b["day"], b)
    now = _now()
    opened = b["day"] < now.strftime("%Y%m%d") or now.hour * 60 + now.minute >= o + 1
    miss = set((b.get("meta") or {}).get("missing") or [])   # 그날 못 받은 칩(미국 휴장 날 미국강세 — us_strong 「그날 짝 미국 값 없음」)
    dead = sorted(c for c in dc if (c in miss) or (opened and rows and not any(c in (r.get("chips") or []) or (r.get("chipTime") or {}).get(c) for r in rows)))
    # 그날 생길 수 없는 칩 — 하루 고정 칩(dayChips · 여는 시각에 정해짐) 중 여는 시각 뒤 판에 한 줄도 없는 것(미국 휴장 날 미국강세처럼) · 그 칩이 든 조합은 그날 고르지 않음(재권님 「가」 11-27 09:3x)
    ups = {t["key"]: t.get("upPct") for t in tab}
    upk = lambda t: t.get("upPct") is not None        # 오른 비율을 못 잰 조합은 고르지 않음 — 「0% 라 문턱 미달」 이 아니라 「못 잼」(단타 리뷰 ③ 11-30 · 표 줄에 upMissing)
    sel = [(t["key"], t["chips"]) for t in tab if upk(t) and t["upPct"] >= up and t.get("cnt", 0) >= nn and not set(t["chips"]) & set(dead)]
    sel.sort(key=lambda x: -len(x[1]))
    pk["keys"] = [k for k, _ in sel]
    lsel = [(t["key"], t["chips"]) for t in tab if low is not None and upk(t) and low <= t["upPct"] < up and t.get("cnt", 0) >= nn and not set(t["chips"]) & set(dead)]
    lsel.sort(key=lambda x: (-len(x[1]), -(ups.get(x[0]) or 0)))
    pk["lowKeys"] = [k for k, _ in lsel]
    if dead:
        pk["dead"] = dead
        pk["deadNote"] = "그날 판에 한 줄도 없는 하루 고정 칩 — 그 칩이 든 조합은 고르지 않음"
    if not sel:                                        # 다 빠져 고를 조합 0 — 조용히 0 으로 두지 않음(개념정의 덧 11-27)
        pk["why"] = "고를 조합 없음 — 문턱(%s%% · %s건) 넘는 조합이 없음%s" % (up, nn, " · 그날 없는 칩(%s)이 든 조합 뺌" % " · ".join(dead) if dead else "")
    split = ((b.get("meta") or {}).get("viSplit") or vi_split(o - OPEN_AT[0] * 60 - OPEN_AT[1])).replace(":", "")
    wr_auto = (b.get("meta") or {}).get("watchRule") == "자동"
    n = 0
    mode, pre, _keep = combo_at_mode()
    log = {}
    if mode == "seen":
        log, why = chip_log_get(proxy, b["day"], [r["code"] for r in rows])
        first_log = min((e["at"] for v in log.values() for e in v), default=None) if log and not why else None
        if first_log and first_log > _hhmm(o) + ":59":
            pk["atNote"] = "그날 칩 기록이 %s 부터 — 장 시작을 덮지 않아 칩이 정한 시각으로 셈" % first_log[:5]   # 11-24(기록 14:33 부터)에 모든 조합이 14:33 으로 셈돼 산 종목 0 이었음(재권님 「응 고쳐」 11-30 15:3x)
            mode, log = "chip", {}
        elif why or not log:
            mode = "chip"                              # 칩 기록이 없는 날(11-24 전) · 못 읽음 — 칩이 정한 시각으로(pk.atNote)
            pk["atNote"] = "그날 칩 기록 없음 — 칩이 정한 시각으로 셈" if not why else "칩 기록 못 읽음(%s) — 칩이 정한 시각으로 셈" % why
    smode = chip_seen_mode()
    pk["at"], pk["preChk"], pk["chipSeen"], pk["chipSeenAt"] = mode, pre, smode[0], smode[1]
    blog, blog_err = board_log_get(proxy, b["day"]) if mode == "seen" else ({}, None)   # 프리장 매수 — 조합 찬 그 순간 판에 들어 있던 종목만(재권님 「응」 12-03 12:2x 개발2 창)
    codes_in = {r["code"] for r in b.get("rows") or []}
    if mode == "seen" and not blog:
        pk["boardLogNote"] = "그날 판 들고 빠짐 기록 없음 — 프리장 매수의 판 확인 못 함" if not blog_err else "판 들고 빠짐 기록 못 읽음(%s) — 프리장 매수의 판 확인 못 함" % blog_err
    open_s = _hhmm(o) + ":00"
    p1s = _hhmm(o + 1) + ":00"
    o_dec = {}
    if mode == "seen":
        import open_rise                               # 초반상승을 정한 봉 끝(1분봉) — 서버가 첫 봉을 늦게 받아 늦게 붙인 시각 대신(재권님 「응」 11-30 13:4x)
        try:
            o_dec = open_rise.decided_at(proxy, b["day"], [r["code"] for r in rows if "초반상승" in (r.get("chips") or []) or "초반상승" in str(log.get(r["code"]) or "")], o)
        except Exception as e:
            pk["openRiseNote"] = "초반상승 봉 끝 못 셈(%s) — 붙인 시각 그대로" % type(e).__name__
        pk["openRiseAt"] = "초반상승 든 시각 = 그 칩을 정한 봉(시가부터 1 · 2 · 3분)이 끝난 때 · 봉이 없으면 붙인 시각"

    cut = buy_cut(proxy, b, o)                         # 차례가 굳는 순간 — 그 뒤 붙은 칩은 봉 끝으로 앞당기지 않음(재권님 「응」 12-02 11:3x)
    pk["cutAt"] = cut
    arr_m = arrive_min() if buy_when() == "arrive" else None   # 「들어온 때 + N분」 — 조합 된 때 + N분까지 살아 있어야(재권님 「응 좋아 들어온때 로 해줘」 → 「확정 으로 해서 하면되」(12-01 20:5x~21:0x))
    psend = _hhmm(o + send_min() + 1) + ":00"          # 매수 메시지를 보내는 순간 — 셈 칸 sendMin 분(여는 시각 + 분)이 끝나는 때 · 그 전에 찬 조합은 이때까지 살아 있어야(개념정의 덧 11-30)
    pre_ck = _hhmm(int(market_hours.PRE_OPEN[:2]) * 60 + int(market_hours.PRE_OPEN[2:]) + send_min()) + ":59"   # 프리장 사는 순간 — 프리장 여는 시각 + 확정 N분에 시작하는 1분봉이 끝날 때(룰 탭 「체크하는 분」 글)(재권님 「나」 12-03 · 늦게 여는 날 프리장은 안 옮김 — 아직 안 정함)
    bl_start = min((v[0][0] for v in blog.values() if v), default=None) if blog else None
    if blog and bl_start and pre_ck < bl_start:
        pk["boardLogNote"] = "프리장 사는 순간(%s)이 그날 판 들고 빠짐 기록 시작(%s)보다 앞 — 프리장 매수의 판 확인 못 함" % (pre_ck[:5], bl_start[:8])

    def held(ev, ch, t0, raw_on, keep=True):
        """조합 칩 ch 가 모두 함께 붙어 있는 첫 순간 ≥ t0 「HH:MM:SS」 | None — 메시지 처음 보내는 순간(psend · 여는 시각 + sendMin) 앞에 찼으면 그때까지 하나도 안 빠져야(사는 순간까지 조합이 살아 있어야).
        빠졌다 다시 차면 다시 찬 때(재권님 「응」 11-30 14:1x — 클로봇 08:36 에 찼다가 09:00:19 칩 둘 빠짐 · 매수 메시지 땐 조합 없음). raw_on {칩: 기록 시각 → 셈 시각}(초반상승 봉 끝)."""
        es = []
        for e in ev or []:
            if e.get("sub") or e["chip"] not in ch:
                continue
            at = e["at"] if pre or e["at"] >= open_s else open_s   # 프리장 셈 끔이면 장 전 기록은 여는 시각에
            if e["kind"] == "on" and raw_on.get(e["chip"], {}).get(e["at"]):
                at = raw_on[e["chip"]][e["at"]]
            es.append((at, e["chip"], e["kind"] == "on"))
        es.sort(key=lambda x: x[0])
        st, i = {}, 0
        ts = sorted({t0} | {a for a, _c, _k in es if a >= t0})
        for T in ts:
            while i < len(es) and es[i][0] <= T:
                st[es[i][1]] = es[i][2]
                i += 1
            if not all(st.get(c) for c in ch):
                continue
            pe = psend if arr_m is None else _hhmm(_arrive_hm(T, o, arr_m)) + ":00"   # 들어온 때 + N분 — 그 사는 분 0초까지
            if keep and T < pe and any(not on and T < a < pe for a, c, on in es):
                continue                               # 사는 순간 전에 하나라도 빠짐 — 사는 순간엔 조합이 없다
            return T
        return None

    def on_at(ev, ch, T, raw_on):
        """조합 칩 ch 가 T 순간에 모두 붙어 있나 — held 와 같은 기록 셈."""
        st = {}
        for e in sorted((x for x in ev or [] if not x.get("sub") and x["chip"] in ch), key=lambda x: x["at"]):
            at = e["at"] if pre or e["at"] >= open_s else open_s
            if e["kind"] == "on" and raw_on.get(e["chip"], {}).get(e["at"]):
                at = raw_on[e["chip"]][e["at"]]
            if at <= T:
                st[e["chip"]] = e["kind"] == "on"
        return all(st.get(c) for c in ch)

    def first_seen(r, cand):
        """서버가 칩을 실제로 붙인 시각으로 — 조합마다 그 칩들이 다 찬 때(가장 늦게 붙은 칩 · 모두 함께 붙어 있을 때 · held) · 가장 이른 조합(같으면 칩 많은 · 승률 높은 것)."""
        seen = chip_seen(log.get(r["code"]), open_s, pre, smode)
        raw = dict(seen)                               # 서버가 실제로 붙인 시각(봉 끝으로 당기기 전) — 같은 다 찬 초면 이것이 이른 것 위(재권님 「처음 들어온 순서대로 정렬해줘」 11-30 14:0x)
        dt = o_dec.get(r["code"])
        if dt and seen.get("초반상승") and dt <= seen["초반상승"] <= _hhmm(o + open_rise_until()) + ":59" and (cut is None or seen["초반상승"] <= cut):
            seen["초반상승"] = dt
        raw_on = {"초반상승": {raw["초반상승"]: dt}} if seen.get("초반상승") != raw.get("초반상승") else {}   # 정한 봉 끝 ≤ 붙인 시각 · 받기 창(첫 봉 먼저 받기) 안에 붙은 것만 — 그 뒤 붙은 것은 붙인 시각 그대로   # 판에 든 때는 안 섞음 — 조합 된 때는 그 조합의 마지막 칩이 찬 때 하나(재권님 「판에 처음든때를 칩 조합으로 하면 칩조합의 마지막 칩이 찬때여야」 11-30 10:0x)
        pre_best = None                                # 매수 「프리장」 — 한 순간(프리장 여는 시각 + 확정 N분 · 재권님 「나」 12-03)에 조합이 붙어 있고 판에 든 종목만 · 조합 찬 때(preFill)는 기록
        ev_ = log.get(r["code"])
        tp = pre_ck
        if tp and tp < open_s and board_on(blog, codes_in, r["code"], tp) is not False:
            for k, ch in cand:
                ts = [seen.get(c) for c in ch]
                if not ts or None in ts:
                    continue
                t0 = max(ts)
                if t0 > tp or not on_at(ev_, ch, tp, raw_on):
                    continue
                if pre_best is None or (t0, -len(ch), -(ups.get(k) or 0)) < pre_best[0]:
                    pre_best = ((t0, -len(ch), -(ups.get(k) or 0)), k, t0)
        pre_d = {}
        if pre_best:
            _, pk_, tf = pre_best
            hk_ = [_k for _k, c2 in cand if all(seen.get(c) for c in c2) and on_at(ev_, c2, tp, raw_on)]
            ua_ = [ups[_k] for _k in hk_ if ups.get(_k) is not None]
            px_ = next((e.get("px") for e in reversed(ev_ or []) if not e.get("sub") and e["at"] <= tp and e.get("px")), None)   # 사는 순간 값 — 그 앞 마지막 칩 기록 값(서버가 본 프리장 체결가)
            pre_d = {"preAt": tp, "preFill": tf, "preKey": pk_, "preN": max(1, len(hk_)), "preUpAvg": round(sum(ua_) / len(ua_), 2) if ua_ else None, "prePx": px_}
        best = None
        for k, ch in cand:
            ts = [seen.get(c) for c in ch]
            if not ts or None in ts:
                continue
            t = held(log.get(r["code"]), ch, max(ts), raw_on)
            if t is None:
                continue                               # 함께 붙어 있던 적이 없음 · 9시 1분 전에 깨지고 다시 안 참
            key = (t, -len(ch), -(ups.get(k) or 0))
            if best is None or key < best[0]:
                best = (key, k, ch, t, {c: seen[c] for c in ch})
        if best is None:
            return dict(pre_d, key=pre_d["preKey"], chips=None, at=None, buyAt=None, px=None, nCombo=pre_d["preN"], upAvg=pre_d["preUpAvg"], upPct=ups.get(pre_d["preKey"])) if pre_d else None
        _, k, ch, t, cat = best
        hk = [_k for _k, c2 in cand if all(seen.get(c) for c in c2) and on_at(log.get(r["code"]), c2, t, raw_on)]   # 그 순간 맞은 고른 조합들(재권님 「조합칩의 묶음이 많은순」 11-30 14:3x)
        nk = len(hk)
        ua = [ups[_k] for _k in hk if ups.get(_k) is not None] or ([ups[k]] if ups.get(k) is not None else [])
        mx = max(seen[c] for c in ch)
        rt = max(raw.get(c) or t for c in ch) if t == mx else t   # 실제로 붙인 시각 — 다시 찬 때(held 가 미룸)면 그 시각
        if t < p1s:
            px, src = _p9(r), "9시 1분 값"             # 장 전 · 여는 분에 다 참 — 9시 1분 값
        else:
            px = next((e.get("px") for e in log.get(r["code"]) or [] if not e.get("sub") and e["at"] == t and e.get("kind") == "on" and e["chip"] in ch and e.get("px")), None)
            src = "칩 붙인 순간 값(서버가 본 시세)"
            if not px:                                 # 그 순간 기록에 값이 없음 — 그 순간 본 값 · 없으면 그 분 1분봉 종가(chipPx)
                px = (r.get("seenPx") or {}).get(t) or (r.get("chipPx") or {}).get(t[:5])
                src = "그 순간 본 값" if (r.get("seenPx") or {}).get(t) else ("그 분 1분봉 종가" if px else "산 값 없음")
        bt = max(t, p1s)[:5]
        return {"key": k, "chips": ch, "at": t, "seenAt": rt, "nCombo": max(1, nk),
                **pre_d,                                 # 프리장에 찬 순간(preAt) · 그 값(prePx — 칩 기록 · 넥스트레이드 프리장 체결가) — 매수 「프리장」 셈(재권님 「매수를 프리장 정규장 버튼이 필요해 …」 11-30 17:47)
                "upAvg": round(sum(ua) / len(ua), 2) if ua else None,
                "buyAt": bt, "px": px, "src": src, "upPct": ups.get(k), "chipAt": cat}

    def first(r, ev, cand):
        """그 줄이 cand 조합 중 하나를 처음 품은 순간 — {key · chips · at · buyAt · px · src · upPct} | None."""
        for t, cs in ev or []:
            has = set(cs)
            hit = next(((k, ch) for k, ch in cand if set(ch) <= has), None)
            if not hit:
                continue
            p, _cut = _ct_px(r, b, t, o, hit[1])       # 고른 조합의 칩만으로 다 찬 순간(같은 분에 붙은 다른 칩 시각에 끌려가지 않게)
            ct = {c: _hm4(v) for c, v in (r.get("chipTime") or {}).items()}
            _v, sec, src = _moment_px(r, ct, hit[1], t) if t >= _hhmm(o + 1).replace(":", "") else (None, None, "9시 1분 값")
            ua = [ups[_k] for _k, c2 in cand if set(c2) <= has and ups.get(_k) is not None]
            return {"key": hit[0], "chips": hit[1], "nCombo": sum(1 for _k, c2 in cand if set(c2) <= has), "upAvg": round(sum(ua) / len(ua), 2) if ua else None,
                    "at": sec or "%s:%s:00" % (t[:2], t[2:]), "buyAt": "%s:%s" % (t[:2], t[2:]),
                    "px": p, "src": src if p else "산 값 없음", "upPct": ups.get(hit[0])}   # upPct — 맞은 조합 오른 비율(같은 분이면 높은 것 위 · 재권님 「고쳐」 11-27 12:0x)
        return None

    for r in rows:
        r["comboBuy"] = r["comboLow"] = None
        if not sel and not lsel:
            continue
        ev = _ct_row(r, b, cf, split, dc, wr_auto) if mode == "chip" else None
        pick = (lambda cand: first(r, ev, cand)) if mode == "chip" else (lambda cand: first_seen(r, cand))
        hit = pick(sel) if sel else None
        if hit:
            _u = hit.get("upPct")
            hit["tier"] = ("못 잼" if _u is None else                   # 승률 없음 — 0 으로 쳐 노랑으로 칠하지 않음(개념정의 덧 18:42 · 「못 쟀으면 0 이 아니라 「못 쟀다」」)
                           "보라" if top is not None and _u >= top else "노랑" if yel is not None and _u < yel else "보통")   # 노랑 — 사되 칠만 노랑(사는 문턱과 따로 · combo_yellow)
            r["comboBuy"] = hit
            n += 1
            continue
        lo = pick(lsel) if lsel else None     # 노랑 — 고른 조합은 안 됐고 그 아래 칸 조합만 된 줄(사지 않음 · 따로 보이기만)
        if lo:
            lo["tier"] = "노랑"
            r["comboLow"] = lo
    return n





def combo_sig():
    """화면 chipSig() 와 같은 글자 — JSON.stringify({chipOff, subOff, chipCols, chipKnown}) · 저장된 셈 칸 값 그대로(차례까지)."""
    v = lambda k: _set_val(k) if isinstance(_set_val(k), list) else []
    return json.dumps({"chipOff": v("chipOff"), "subOff": v("subOff"), "chipCols": v("chipCols"), "chipKnown": v("chipKnown")}, ensure_ascii=False, separators=(",", ":"))


def _ct_key(proxy):
    ds = [d for d in days(proxy)[:COMBO_DAYS]]
    with proxy.db_conn() as conn:
        sv = dict(conn.execute("SELECT day, saved_at FROM dt30 WHERE day IN (%s)" % ",".join("?" * len(ds)), ds).fetchall()) if ds else {}
    return "v%d|" % COMBO_VER + combo_sig() + "|" + ",".join("%s@%s" % (d, sv.get(d)) for d in ds)   # 셈이 바뀌면 COMBO_VER 를 올려 저장한 표를 다시 셈


def _ct_row(r, b, cf, split, dc, wr_auto):
    """화면 comboEvents · chipTimed · comboPx 와 같은 셈 → (시각 없는 칩이 있어 뺌 | [(「HHMM」, [칩 …])]) — 켜진 칩만."""
    pool = ov_chips() + ("현재상승", "볼린저")
    off, sub_off, _cols = cf
    def on(c):
        if c == "수급" and not wr_auto and c not in off:   # 화면 「자동」 — 자동 관심 판이 아니면 칸에 듦(colsOf) · 다만 저장된 칩 칸(chipCols)에 없으면 안 셈(화면 chipSave 가 「자동」 을 칸에서 빼 · qa 대조 11-26 — 갈린 59 조합 전부 이 자리)
            if _cols is not None and c not in _cols:
                return False
            return c in (r.get("chips") or []) or bool((r.get("chipTime") or {}).get(c))
        return _chip_on(r, c, cf, split)
    cs = [c for c in pool if (c in (r.get("chips") or []) or (r.get("chipTime") or {}).get(c)) and on(c)]
    at = dict(r.get("chipAt") or {}, **(r.get("chipTime") or {}))
    span = isinstance(r.get("chipSpans"), dict)
    no_time = set(dc) | {"수급"}
    for c in cs:
        if not (c in no_time or (span and r["chipSpans"].get(c)) or at.get(c) or (c == "VI·급등" and r.get("viAt"))):
            return None
    if span:
        def sps(c):
            s = r["chipSpans"].get(c)
            if s:
                return s
            if c not in (r.get("chips") or []):
                return []
            t = (r.get("chipTime") or {}).get(c) or (r.get("chipAt") or {}).get(c)
            return [[t, None]] if t else []
        iv = {c: [(_hm4(a), _hm4(z) if z else None) for a, z in sps(c) if _hm4(a)] for c in cs}
        ts = sorted({a for v in iv.values() for a, _z in v})
        return [(t, [c for c in cs if any(a <= t and (z is None or t < z) for a, z in iv[c])]) for t in ts]
    e = _in4(r)
    tm = {}
    for c in cs:
        tm[c] = _hm4(at.get(c) or (r.get("viAt") if c == "VI·급등" else "")) or ("0000" if c in no_time else (e or "0000"))
    return [(t, [c for c in cs if tm[c] <= t]) for t in sorted(set(tm.values()))]


def _ct_px(r, b, t, o, cs=()):
    """→ (산 값 | None, 그 뒤 봉을 셀 첫 분 「HHMM」) — 9시 1분 값은 여는 분 봉 종가라 9시 1분 봉부터 · 칩 찬 분 1분봉 종가는 다음 분 봉부터 · N분 값은 그 분 봉부터(qa 덧 — 산 앞 봉이 익절 · 손절에 섞임).
    9시 1분 분부터는 칩 찬 순간 값(_moment_px — 매수 셈과 한 셈 · 11-26) · 정각 값이면 그 분 봉부터."""
    pm, at = r.get("pxMin") or {}, (b.get("meta") or {}).get("pxMinAt") or {}
    mh = lambda n: _hm4(at.get(str(n))) or _hhmm(o + n).replace(":", "")
    v1 = lambda x: x.get("px") if isinstance(x, dict) and isinstance(x.get("px"), (int, float)) and x["px"] > 0 else None
    p9 = lambda: (_p9(r), mh(1))                       # 9시 1분 값 한 곳(_p9)
    if t < mh(1):
        return p9()
    ct = {c: _hm4(v) for c, v in (r.get("chipTime") or {}).items()}
    v, _sec, src = _moment_px(r, ct, list(cs), t)
    if isinstance(v, (int, float)) and v > 0:
        nx = _hhmm(int(t[:2]) * 60 + int(t[2:]) + 1).replace(":", "")
        return v, (t if src.startswith("칩 찬 시각 값") else nx)
    if t == mh(1):
        return p9()                                    # 9시 1분 분인데 그 분 값이 없는 판 — 예전처럼 9시 1분 값
    k = next((n for n in range(1, 6) if mh(n) == t), None)
    return (v1(pm.get(str(k))) if k else None), t


def combo_table_calc(proxy, snaps=None):
    """굳은 판 전부로 조합 표 — 위 「칩 조합 표」 한 곳. → {rows, used, untimed, rowsN}.
    snaps 를 주면 오래된 날부터 쌓아 가며 날마다 「그날까지」 표를 [(날, 표 rows, used)] 로 남긴다 — 지난 판도 그날 앞까지 표로 고르게(재권님 「응」 11-27 10:0x)."""
    cf = chip_filter()
    dc = day_chips()
    M, used, untimed, rows_n = {}, [], 0, 0
    for d in sorted(days(proxy)[:COMBO_DAYS]):
        b = board(proxy, d)
        if not b or b.get("closed") is not True:
            continue
        used.append(d)
        o = _open_min(proxy, d, b)
        split = ((b.get("meta") or {}).get("viSplit") or vi_split(o - OPEN_AT[0] * 60 - OPEN_AT[1])).replace(":", "")
        wr_auto = (b.get("meta") or {}).get("watchRule") == "자동"
        T = b.get("times") or []
        if not T:
            continue                                   # 값 적는 시각이 없는 판 — 판 값을 못 셈(그 판은 안 씀)
        last = end = T[-1]
        evs = {}
        for r in (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or []):   # 판에서 빠진 줄도 — 산 셈(buy930 · 승률 표 · comboBuy)이 빠진 줄도 세므로 같은 범위(qa 11-26)
            ev = _ct_row(r, b, cf, split, dc, wr_auto)
            if ev is None:
                if any((c in (r.get("chips") or [])) for c in ov_chips()):
                    rows_n += 1
                    untimed += 1
                continue
            if not any(cs for _t, cs in ev):
                continue
            rows_n += 1
            ex = (r.get("px") or {}).get(last) if last else None
            if not (isinstance(ex, (int, float)) and ex > 0):
                continue
            evs[r["code"]] = (r, ex, ev)
        bars = {}
        if evs:
            codes = list(evs)
            with proxy.db_conn() as conn:
                for c, ts, op, h, l, cl, v in conn.execute(
                        "SELECT code, ts, open, high, low, close, volume FROM candles WHERE period = '1m' AND ts >= ? AND ts < ? AND code IN (%s) ORDER BY ts"
                        % ",".join("?" * len(codes)), [d + _hhmm(o).replace(":", ""), d + end] + codes):
                    if v and op and h and l and cl:
                        bars.setdefault(c, []).append([ts[8:12], op, h, l, cl])
        for code, (r, ex, ev) in evs.items():
            seen = set()
            for t, cs in ev:
                if not cs:
                    continue
                for sub in _ct_subs(cs):           # 그 시각 붙은 칩의 부분 묶음마다 · 같은 조합은 처음 품은 때 한 번(화면 subKeys · 11-26 재권님 「고른 조합을 다 품으면 됨」 → 「응 그렇게 해」)
                    key = " + ".join(sub)
                    if key in seen:
                        continue
                    seen.add(key)                  # 처음 품은 때 산 값이 없으면 그 조합은 이 줄에서 안 셈(화면과 같게)
                    p, cut = _ct_px(r, b, t, o, sub)   # 그 조합의 칩만으로 다 찬 순간 값(같은 분에 붙은 다른 칩에 끌려가지 않게 · 11-26)
                    if not p:
                        continue
                    _ct_add(M, key, sub, d, ex, p, cut, bars.get(code, []), end)
        if snaps is not None:
            snaps.append((d, _ct_out(M, used[::-1], untimed, rows_n)["rows"], used[::-1]))
    return _ct_out(M, used[::-1], untimed, rows_n)   # used 는 최근 먼저(전과 같게 · 오래된 날부터 돌아 뒤집힌 것을 되돌림 · qa 덧 11-27)


CT_SUB_MAX = 6                          # 부분 묶음 칩 수 끝 한 곳 — /api/kis/dt30-combo meta.comboDef.subMax 로 화면에 냄(화면 CB_SUB_MAX 는 서버 값이 없을 때만 · 개념정의 덧 11-26)


def _ct_subs(cs):
    """칩 묶음의 부분 묶음(차례는 cs 그대로 · 칩 CT_SUB_MAX 개까지) — 화면 subKeys 와 같은 차례."""
    out = []
    def go(i, pick):
        if pick:
            out.append(list(pick))
        if len(pick) >= CT_SUB_MAX:
            return
        for j in range(i, len(cs)):
            go(j + 1, pick + [cs[j]])
    go(0, [])
    return out


def _ct_add(M, key, cs, d, ex, p, cut, bars, end):
    """조합 하나에 한 건 더함 — 판 값에 판 셈 + 산 뒤 1분봉으로 익절 × 손절(끝까지 안 닿으면 판 값)."""
    g = M.setdefault(key, {"key": key, "chips": list(cs), "n": len(cs), "cnt": 0, "up": 0, "sum": 0.0, "days": set(),
                           "rs": [[0.0] * len(COMBO_SL) for _ in COMBO_TP], "ru": [[0] * len(COMBO_SL) for _ in COMBO_TP], "rn": 0})
    ret = (ex / p - 1) * 100
    g["cnt"] += 1
    g["up"] += ret > 0
    g["sum"] += ret
    g["days"].add(d)
    after = [x for x in bars if x[0] >= cut]
    if after:
        res = _combo_res(p, after + [[end, ex, ex, ex, ex]])
        g["rn"] += 1
        for i, line in enumerate(res):
            for j, v in enumerate(line):
                if v is not None:
                    g["rs"][i][j] += v
                    g["ru"][i][j] += v > 0


def _ct_out(M, used, untimed, rows_n):
    out = []
    for g in M.values():
        rn = g["rn"]
        out.append({"key": g["key"], "chips": g["chips"], "n": g["n"], "cnt": g["cnt"], "days": len(g["days"]),
                    "upPct": round(g["up"] / g["cnt"] * 100, 2), "avg": round(g["sum"] / g["cnt"], 3), "resN": rn,
                    "res": [[round(v / rn, 3) for v in line] for line in g["rs"]] if rn else None,
                    "resUp": [[round(v / rn * 100, 2) for v in line] for line in g["ru"]] if rn else None})
    out.sort(key=lambda x: (-x["cnt"], x["key"]))
    return {"rows": out, "used": used, "untimed": untimed, "rowsN": rows_n}


def _ct_run(proxy, key):
    try:
        snaps = []
        val = combo_table_calc(proxy, snaps)
        val["sig"], val["at"] = combo_sig(), _now().strftime("%Y-%m-%d %H:%M:%S")
        _ctab.update(key=key, val=val)
        if proxy.marketdb.writable():
            with proxy._db_lock, proxy.db_conn() as conn:
                conn.execute(_CT_SCHEMA)
                conn.execute("INSERT OR REPLACE INTO dt30_combo (id, key, body, at) VALUES (1, ?, ?, ?)", (key, json.dumps(val, ensure_ascii=False), val["at"]))
                if val.get("used"):                    # 날마다 남김 — 셈에 든 마지막 굳은 판 날로(재권님 「하루하루 칩조합 승률을 갱신하고 그것중 70%이상만 단타창에서 적용」 16:45 → 안에 「응 해」 11-26)
                    conn.execute(_CTD_SCHEMA)          # 날마다 「그날까지」 표도 — 지난 판(그 다음 날)이 그 표로 고름(11-27 · 오늘 고른 조합을 지난 날에 쓰던 것)
                    try:
                        conn.execute("ALTER TABLE dt30_combo_day ADD COLUMN src TEXT")   # 옛 표(src 칸 전) — 한 번 더함
                    except Exception:
                        pass
                    src = _ctd_src(proxy)
                    have = dict(conn.execute("SELECT day, src FROM dt30_combo_day").fetchall())
                    # 값 고정 — 이미 남긴 날 표는 칩 룰 · 칩 칸 · 셈 판(src)이 같으면 다시 안 씀: 지난 판 되채움(거래비율 칩 시각 채우기 같은)으로 표가 낮에 다시 세어져
                    # 고른 조합이 바뀌던 것(11-27 12:11 · 0 → 2) — 재권님 「칩에 걸리는 것들로 인한 갯수나 보여지는 목록만 달라져야해」 → 「응 만들어」(11-30 07:5x) · 칩 룰 · 칸이 바뀌면 다시 씀
                    conn.executemany("INSERT OR REPLACE INTO dt30_combo_day (day, sig, at, used, body, src) VALUES (?,?,?,?,?,?)",
                                     [(d, val["sig"], val["at"], json.dumps(u), json.dumps(rws, ensure_ascii=False), src) for d, rws, u in snaps if u and (d not in have if PAST_FROZEN else (src is None or have.get(d) != src))])   # PAST_FROZEN — 남긴 날 표는 덮지 않고 없는 날만 더함(12-01 · 11-30 21:14 전 날 덮어 지난 판 고른 조합이 바뀌었음)
    except Exception as e:
        print("  [단타 30] 칩 조합 표 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)
    finally:
        _ctab["busy"] = False


def combo_table(proxy):
    """주소 /api/kis/dt30-combo — (data, meta). 열쇠가 같으면 저장된 값 · 다르면 뒤에서 다시 셈하고 그동안 지난 값(busy True)."""
    key = _ct_key(proxy)
    if _ctab["val"] is None:
        try:
            with proxy.db_conn() as conn:
                if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dt30_combo'").fetchone():
                    row = conn.execute("SELECT key, body FROM dt30_combo WHERE id = 1").fetchone()
                    if row:
                        _ctab.update(key=row[0], val=json.loads(row[1]))
        except Exception:
            pass
    stale = _ctab["key"] != key
    if stale:
        with _ctab["lock"]:
            if not _ctab["busy"]:
                _ctab["busy"] = True
                threading.Thread(target=_ct_run, args=(proxy, key), daemon=True, name="dt30-combo").start()
    v = _ctab["val"] or {"rows": [], "used": [], "untimed": 0, "rowsN": 0, "sig": None, "at": None}
    up, nn = combo_pick()
    rows = [dict(x, sel=bool(up is not None and nn is not None and x.get("upPct") is not None and x["upPct"] >= up and x.get("cnt", 0) >= nn),
                 **({"upMissing": "오른 비율 못 잼 — 문턱 미달이 아님(고르지 않음)"} if x.get("upPct") is None else {}))
            for x in (v.get("rows") or [])]   # 서버가 고른 조합(문턱 넘음 · 11-26 「70%이상만」 · 칸이 비면 안 고름)
    meta = {"sig": v.get("sig"), "at": v.get("at"), "busy": bool(stale), "comboDef": {"n": COMBO_N, "tp": list(COMBO_TP), "sl": list(COMBO_SL), "subMax": CT_SUB_MAX, "ver": COMBO_VER, "up": up, "pickN": nn},
            "note": "굳은 판 전부로 조합마다 건수(cnt) · 날 수 · 오른 비율(upPct · 판 마지막 시각 값 ÷ 산 값) · 평균(avg %) · 익절 × 손절 평균 수익률(res) · 오른 비율(resUp)(1분봉 있는 건만 · resN) · "
                    "조합은 화면 comboLoad 와 같은 셈 · chips 는 서버 칩 이름(화면이 이름 바꾸고 제 칸 차례로 key 다시 지음) · sig 는 셈 칸(chipOff · subOff · chipCols · chipKnown) 글자 — 화면 chipSig 와 다르면 화면이 셈 · "
                    "busy 면 다시 세는 중이고 지금 값은 지난 셈"}
    return {"rows": rows, "used": v.get("used") or [], "untimed": v.get("untimed", 0), "rowsN": v.get("rowsN", 0)}, meta


def bars_fill(proxy, b):
    """판 줄마다(빠진 줄도) rows[].bars [[「HH:MM」, 시가, 고가, 저가, 종가], …] · barSrc 「1m」 · 「5m」 · null — 산 줄(buy930)은 산 분부터 · 그 밖은 여는 시각부터 판 끝(times 마지막) 앞까지(bars_get).
    매도 타점을 30분 칸이 아니라 봉으로 — 재권님 「매도에서 해당룰이 적용안되는거 같은데. 3%나 4%를 맞으면 안되는데 이거 왜이래? 매도타점 정확히 계산해」(11-23 19:1x) ·
    「손절이 2%가 넘는건 이유가 뭐지?」(19:4x). 읽을 때만(저장 안 함)."""
    rows = (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or [])
    if not rows:
        return 0
    o = _hhmm(_open_min(proxy, b["day"], b))          # 산 줄이 없는 종목은 여는 시각부터 — 판에 든 종목 전부(조합으로 산 종목이 비어 화면이 30분 칸으로 팔던 것 · 재권님 「이미 서버에 있는걸 굳이 따로 있을 이유를 물어본건데」 19:13 → 「응 그래」 11-26)
    B9 = lambda r: r.get("buy930") or {}
    at_of = lambda r: o if B9(r).get("chipPxAt") else (B9(r).get("at") or o)   # 굳히는 시각으로 옮긴 줄은 여는 시각부터 — 화면 저장 전 미리 보기가 다른 굳히는 시각 봉을 찾게(qa d077988 · 12-01) · 화면 매도 셈은 산 분 앞 봉을 건너뜀
    lo = min(at_of(r) for r in rows).replace(":", "")
    got = bars_get(proxy, b["day"], [r["code"] for r in rows], lo, (b.get("times") or ["1400"])[-1])
    n = 0
    for r in rows:
        per, bs = got.get(r["code"], (None, []))
        r["bars"] = bars_after(per, bs, at_of(r))
        r["barSrc"] = per if r["bars"] else None
        n += bool(r["bars"])
    return n


def live_merge(b, data_only=False):
    """data_only — 칩 룰이 바뀌어 다시 센 판(meta.ruleRedo): 두 판에 다 있는 줄의 값(산 값 · 시각 칸 값 · VI 시각 …)만 되돌리고
    칩 · 칩 붙은 시각 · 장중에만 있던 줄은 안 되살림(옛 룰로 붙은 칩이라 · 재권님 「지난 날 값이 바뀌는건 정상」 11-26).
    라이브로 굳힌 날을 다시 지은 판(meta.liveBefore 가 있는 판)에 장중에 실제로 적은 값을 되돌린다 — 다시 지은 셈(5분봉 어림)이 덮은 것.
    줄마다(코드로) 매수가 · 든 시각 · 시각 칸 값 · 칩 붙은 시각(앞 것 · 이른 쪽)을 장중 기록으로 · 장중에만 있던 종목은 줄째 되살림 ·
    다시 지어 새로 든 종목(3천억 이상 · 칩 하나라도)은 그대로. meta.liveMerged 를 찍는다 → 되돌린 줄 수.
    재권님 「목록 왜 또 바뀐거지?」(11-24 08:0x) — 0시에 11-23 라이브 판이 다시 지어져 장중 값이 어림으로 바뀌었다."""
    m = b.get("meta") or {}
    lb = m.get("liveBefore") or {}
    if m.get("liveMerged") or not lb.get("rows"):
        return 0
    rows = {r["code"]: r for r in b.get("rows") or []}
    n = 0
    for o in lb["rows"]:
        r = rows.get(o["code"])
        if r is None and data_only:
            continue
        if r is None:
            r = dict(o)                                # 장중에만 있던 종목 — 그 줄 그대로
            r.setdefault("px", {})
            r.setdefault("pxSrc", {})
            b["rows"].append(r)
            rows[o["code"]] = r
        else:
            for k in ("buy", "buyAt", "buyTs", "buySrc", "pct", "rise", "subAt", "viAt", "surgeAt", "viPx", "pxMin", "px1", "turnMin", "volDay"):
                if o.get(k) is not None and not (data_only and k in ("buyAt", "buyTs", "subAt", "rise")):
                    r[k] = o[k]                        # 장중에 적은 값 — 든 시각 초(buyTs) · 산 값 출처 · 하위 붙은 시각 · VI 시각까지(개념정의 덧 11-24)
            ca = dict(r.get("chipAt") or {})
            for c, t in (o.get("chipAt") or {}).items() if not data_only else ():
                if t and (not ca.get(c) or t < ca[c]):
                    ca[c] = t
            r["chipAt"] = ca
            for t, v in (o.get("px") or {}).items():
                if v is not None:
                    r.setdefault("px", {})[t] = v
                    r.setdefault("pxSrc", {})[t] = (o.get("pxSrc") or {}).get(t) or "live"
            if not data_only:
                r["chips"] = list(dict.fromkeys(list(r.get("chips") or []) + list(o.get("chips") or [])))
        r["live"] = True                               # 장중 판에 있던 줄
        n += 1
    m["liveMerged"] = "data" if data_only else True
    return n


TRADE_VER = "t1"              # 지난 판 거래 값 셈(_past_trade)이 바뀌면 올린다 — 남은 되채운 판마다 한 번 다시 채운다(meta.tradeVer)
CF_VER = "f2"                 # f2: 늦게 연 날 1분봉 판정을 그날 여는 시각으로(11-19 10:00 개장이 「1분봉 없음」 으로 읽혀 초반상승이 10:05 · 재권님 「응 고쳐」 11-30 15:3x) · 칩 시각 공식(chip_first_backfill)이 바뀌면 올린다 — 남은 판마다 한 번 다시 채운다(meta.cfVer)


def chip_first_backfill(proxy, day, b):
    """지난 판 줄 — 셀 수 있는 칩 처음 시각을 표에 · VI 는 vi_day(정규장 · 가장 이른 발동) · 초반상승은 첫 봉 끝(1분봉이 있는 날 1분 · 아니면 5분). 남긴 수."""
    import open_rise
    rows = b.get("rows") or []
    codes = [r["code"] for r in rows]
    if not codes:
        return 0
    lm = (b.get("meta") or {}).get("lateMin")
    lm = lm if isinstance(lm, int) else 0
    items = []
    try:
        with proxy.db_conn() as conn:
            vi = dict(conn.execute("SELECT code, MIN(at) FROM vi_day WHERE day = ? AND regular = 1 AND code IN (%s) GROUP BY code"
                                   % ",".join("?" * len(codes)), [day] + codes).fetchall())
            has1m = conn.execute("SELECT 1 FROM candles WHERE period = '1m' AND ts = ? LIMIT 1",
                                 (day + _hhmm(OPEN_AT[0] * 60 + OPEN_AT[1] + lm).replace(":", ""),)).fetchone() is not None   # 그날 여는 분 1분봉(늦게 연 날은 그 시각 — 전에는 9시대만 봐 11-19 를 「없음」 으로 읽음)
    except Exception:
        vi, has1m = {}, False
    o_end = _hhmm(OPEN_AT[0] * 60 + OPEN_AT[1] + lm + (send_min() if has1m else open_rise.PAST_BAR_MIN)) + ":00"   # 1분봉 있는 날 — 굳히는 시간 끝(11-30)
    for r in rows:
        ch = r.get("chips") or []
        if "VI·급등" in ch and vi.get(r["code"]):
            items.append((r["code"], "VI·급등", _hms(vi[r["code"]]), "VI 기록"))
        if "초반상승" in ch:
            items.append((r["code"], "초반상승", o_end, "첫 봉 끝"))
        if US_CHIP in ch and (b.get("meta") or {}).get("rebuilt"):
            items.append((r["code"], US_CHIP, "%02d:%02d:00" % BUY_AT, US_SRC))   # 전날 밤 미국 값으로 장 전에 정해지는 칩 — 판 짓기 시작(장중 판과 같은 때)
        for c in ("거래비율", "거래비율급증"):
            t = (r.get("chipAt") or {}).get(c)
            if c in ch and t and (r.get("volAt") or b["meta"].get(VOL_MARK)):
                items.append((r["code"], c, t + ":00", "5분봉"))
    items += _cf_formula(proxy, day, b, lm)
    return chip_first_put(proxy, day, items)


def _cf_formula(proxy, day, b, lm=0):
    """기록이 없을 때 칩 시각을 셀 공식 — 재권님 「9시 30분 이후에 붙는 칩들도 다 기록되어야해. 기록이 안되면 계산할 수 있는 공식도 있어야해」(11-23 19:0x).
        프리장    룰 시각 — 프리장 끝(pre_flow.PRE_CLOSE · 08:50) 값으로 고른다
        관심      룰 시각 — 09:01 직전 목록(여는 시각 + 1분 앞 59초)
        매수      그날 칩 판 쌓기(flow_rank joint · first) · 없으면 앞 거래일 확정치로 고른 것이라 장 전(여는 시각 앞 1초)
        볼린저    신호 보낸 때(signal_sent · sent_at 가장 이른 것)
        급등      5분봉 고가가 앞 거래일 종가 대비 SURGE_PCT 를 처음 넘은 봉의 끝(어림 · 5분 단위)
        현재상승  5분봉 종가가 그날 시가 대비 now_rise_pct 를 처음 넘은 봉의 끝(어림)
    표에 더 이른 기록이 있으면 그것이 남는다(chip_first_put 은 이른 것만) · 못 셈 칸은 안 넣는다(짐작 안 함). → [(code, chip, 「HH:MM:SS」, src)]"""
    import intraday_alerts, pre_flow
    rows = b.get("rows") or []
    codes = [r["code"] for r in rows]
    if not codes:
        return []
    o = OPEN_AT[0] * 60 + OPEN_AT[1] + (lm or 0)
    pre_at = "%02d:%02d:00" % pre_flow.PRE_CLOSE
    watch_at = _hhmm(o) + ":59"
    early_at = _hhmm(o - 1) + ":59"
    q = ",".join("?" * len(codes))
    bb, joint, bars, base = {}, {}, {}, {}
    try:
        with proxy.db_conn() as conn:
            for c, t in conn.execute("SELECT code, MIN(sent_at) FROM signal_sent WHERE day = ? AND code IN (%s) GROUP BY code" % q, [day] + codes):
                if t:
                    bb[c] = datetime.fromtimestamp(t, KST).strftime("%H:%M:%S")
            got = conn.execute("SELECT board FROM flow_rank WHERE day = ? AND who = 'joint'", (day,)).fetchone()
            if got:
                for c, v in (json.loads(got[0]).get("acc") or {}).items():
                    h = _hm4((v or {}).get("first"))
                    if h:
                        joint[c] = "%s:%s:00" % (h[:2], h[2:])
            for c, ts, op5, h, cl in conn.execute("SELECT code, ts, open, high, close FROM candles WHERE period = '5m' AND ts >= ? AND ts < ? AND code IN (%s) ORDER BY ts" % q,
                                                  [day + "0900", day + "1530"] + codes):
                bars.setdefault(c, []).append((ts[8:12], h, cl, op5))
            prev = (b.get("meta") or {}).get("prevDay")
            if prev:
                base = {c: v for c, v in conn.execute("SELECT code, close FROM auto_watch_day WHERE day = ? AND code IN (%s)" % q, [prev] + codes)}
    except Exception:
        pass
    end5 = lambda t: _hhmm(int(t[:2]) * 60 + int(t[2:]) + BAR_MIN) + ":00"
    items = []
    for r in rows:
        c, ch = r["code"], r.get("chips") or []
        if "프리장" in ch:
            items.append((c, "프리장", pre_at, "룰"))
        if "관심" in ch:
            items.append((c, "관심", watch_at, "룰"))
        if "매수" in ch:
            items.append((c, "매수", joint.get(c) or early_at, "칩 판 쌓기" if c in joint else "룰"))
        if "볼린저" in ch and c in bb:
            items.append((c, "볼린저", bb[c], "신호 보낸 때"))
        bs = bars.get(c) or []
        if "VI·급등" in ch and base.get(c) and not r.get("viAt"):
            hit = next((t for t, h, _, _o in bs if h and (h / base[c] - 1) * 100 >= intraday_alerts.SURGE_PCT), None)
            if hit:
                items.append((c, "VI·급등", end5(hit), "5분봉 공식"))
        if "현재상승" in ch and bs:
            op = (r.get("open") or (bs[0][3] if bs else None))   # 줄에 시가가 없으면 첫 5분봉 「시가」(전에는 종가를 시가로 씀 · 단타 리뷰 ③ 11-26)
            hit = next((t for t, _, cl, _o in bs if op and cl and (cl / op - 1) * 100 >= now_rise_pct()), None) if op else None
            if hit:
                items.append((c, "현재상승", end5(hit), "5분봉 공식"))
    return items


def build(proxy, cfg, day, skip=()):
    """09:06 판 — {day, buyAt, times, rows, meta}. skip — 그날 판에 들었다가 빠진 종목(다시 안 넣음 · 까닭 무관)."""
    lv = live(proxy, cfg, force=True)                  # 단타 목록 한 곳(홈 「단타」 와 같은 셈) — 판은 그 목록에 매수가 · 30분 값 · 손익만 더한다
    lm = lv["meta"]
    pre = bool(lm["pre"]) and _now().strftime("%Y%m%d") == day
    rows, down = [], []
    drop = {}                                          # 단타 목록에는 있는데 판에서 뺀 종목 → 까닭(refresh 가 빠진 줄 outWhy 로 · 판에는 안 남김)
    mc = min_chips(proxy)
    for x in lv["rows"]:
        if x["code"] in skip:
            continue                                   # 들었다가 빠진 종목 — 그날 다시 안 넣음(재권님 11-12 11:3x · 11-13 「밀린건 넣지 않는다」)
        if x["n"] < mc:
            drop[x["code"]] = {"kind": "칩수", "n": x["n"], "pct": x.get("pct"), "chips": list(x.get("chips") or [])}
            continue                                   # 문턱 — 칩 둘 이상(11-18 · 홈과 같게) · 늦게 여는 날은 하나(min_chips)
        if x["down"]:
            down.append(x["code"])                     # 하락 뺌(재권님 11-12) — 모르면 안 뺀다
            drop[x["code"]] = {"kind": "하락", "n": x["n"], "pct": x.get("pct"), "chips": list(x.get("chips") or [])}
            continue
        r = {k: x.get(k) for k in ("code", "name", "market", "cap", "sector", "chips", "subs", "n", "pct", "rise", "open", "openRise", "viAt", "surgeAt", "viPx",
                                   "floatCap", "turn", "turnPrevPct", "turnPrevSrc") + TRADE_KEYS}
        r.update(buy=None if pre else x["price"], px={}, pxSrc={},
                 chipAt={c: _now().strftime("%H:%M") for c in x["chips"]})      # 칩마다 판에 처음 붙은 시각(묶음 ② · 다시 세면 앞 시각 그대로)
        if pre:
            r["buyWait"] = True                        # 09:00 전에 든 종목 — 매수가는 09:00 정규장 시가(refresh 가 09:00 뒤 첫 바퀴에 채움 · 그때까지 buy null)
        rows.append(r)
    missing = lm["missing"] + (["매수어림"] if lm["early"] else [])
    ov = lv["rows"]
    tab = score_table(proxy)
    off = late_min(proxy)
    order = sort_rows(rows, tab, off)
    for r in rows[TOP_N:]:
        drop[r["code"]] = {"kind": "종목수", "n": r.get("n"), "pct": r.get("pct"), "chips": list(r.get("chips") or [])}
    rows = rows[:TOP_N]
    for i, r in enumerate(rows):
        r["rank"] = i + 1
    return {"_drop": drop, "day": day, "buyAt": "%02d:%02d" % BUY_AT, "times": times(off), "rows": rows, "closed": False,
            "meta": {"rebuilt": False, "ruleSig": rule_sig(proxy), "missing": list(lm["missing"]), "wait": list(lm["wait"]) if pre else [], "liveAt": lm["at"], "openAt": "%02d:%02d" % _sh(OPEN_AT, off), "lateMin": off, "lockUntil": "%02d:%02d" % BUY_LATE, "lockDef": ["%02d:%02d" % t for t in LOCK_AT], "viSplit": vi_split(off), "watchRule": "자동", "candidates": len(ov), "dropDown": len(down), "downCodes": sorted(down), "dropBelowPct": drop_below_pct(), "rules": rules_meta(proxy), "minChips": mc,
                     "early": ["매수"] if "매수어림" in missing else [], "earlyNote": "매수 어림 — 09:00 전은 프로그램 순매수 > 0 만(외국계 창구 장 전 값 없음) · 09:00 뒤는 외국계 창구 · 프로그램 둘 다 > 0" if pre else None, "approx": ["매수"] if "매수어림" in missing else [], "topN": TOP_N, "capMinEok": cap_min_eok(),
                     "order": order, "score": tab, "scoreConflict": score_conflicts(tab),
                     "note": "buy 는 굳힌 때(buyAt) 현재가 · pct 는 그때 전일 종가 대비 등락률 · rise 는 초반상승 % (안 들면 null) · px 는 그 시각에 끝난 5분봉 종가(pxSrc now 면 그때 현재가) · "
                             "market KOSPI · KOSDAQ(순위 목록 · 없으면 KIS 종목 마스터 · 둘 다 없으면 null) · cap 억원 · 장외는 09:06 에 비어 안 셈 · 볼린저 · 현재상승은 칩 이름만(셈에 안 듦)"}}


LATE_CHIPS = ("초반상승", "매수")   # 09:06 에 값이 아직 없을 수 있는 칩 — 초반상승은 첫 5분봉이 덜 들어옴 · 매수는 외 · 기 장중 가집계가 09:30 에 처음 나옴
# 재권님 「지금하라고해」(11-12 09:1x · 오늘 판에 두 칩이 빠져 굳음) — 그날 판이 그 칩 없이 굳었으면 값이 나오는 대로 채워 넣고 다시 줄 세운다.
# 초반상승은 09:00 봉이라 09:06 과 같은 값이다. 매수는 채운 시각의 판이라 meta.approx 에 넣고 meta.late 에 시각을 적는다.
# 새로 들어온 종목의 buy 는 09:05 봉 시가(되채우기와 같음 · 없으면 null) · 다른 칩은 채울 때 다시 센 값이다.


def patch_late(proxy, cfg, b):
    """그날 판의 meta.missing 중 LATE_CHIPS 를 값이 나왔으면 채운다. 채운 칩 이름 목록(없으면 빈 목록)."""
    import open_rise
    want = [c for c in LATE_CHIPS if c in (b["meta"].get("missing") or []) + (b["meta"].get("early") or [])]
    if not want:
        return []
    got = {}                                           # 칩 → {코드: (이름, 하위, 초반상승 %)}
    if "초반상승" in want:
        try:
            o, _ = open_rise.fetch(proxy)
            late = _now().hour * 60 + _now().minute >= BUY_LATE[0] * 60 + BUY_LATE[1] + late_min(proxy)
            if o.get("phase") == "done" or (late and o.get("phase") == "pending"):   # 09:30 이 지나도 덜 받았으면 받은 데까지로
                got["초반상승"] = {r["code"]: (r.get("name"), None, r.get("pct")) for r in o.get("rows") or [] if _six(r.get("code"))}
        except Exception:
            pass
    if "매수" in want:
        try:
            jd, _ = proxy.fetch_joint_buy(cfg)
            if jd is not None and jd.get("rows"):
                got["매수"] = {r["code"]: (r.get("name"), "①②③④"[r["tier"] - 1] if r.get("tier") in (1, 2, 3, 4) else None, None)
                              for r in jd["rows"] if _six(r.get("code"))}
        except Exception:
            pass
    if "매수" in want and "매수" not in got and "매수" in (b["meta"].get("missing") or []):
        # 굳힐 때 어림도 못 했던 판(11-12 오늘 판 · 서버가 어림 전 코드였다) — 판 안 종목에 어림을 지금 넣는다
        rows0 = {r["code"]: r for r in b["rows"]}

        def put0(code, name, chip, sub=None):
            r = rows0.get(code)
            if r is not None and chip not in r["chips"]:
                r["chips"].append(chip)
                r["subs"][chip] = [sub] if sub else []
        if early_buy(proxy, cfg, [r["code"] for r in b["rows"] if not (r.get("cap") is not None and r["cap"] < cap_min_eok())], put0) is not None:
            b["meta"]["missing"] = [c for c in b["meta"]["missing"] if c != "매수"]
            b["meta"]["early"] = sorted(set(b["meta"].get("early") or []) | {"매수"})
            ap = b["meta"].setdefault("approx", [])
            if "매수" not in ap:
                ap.append("매수")
            b["meta"].setdefault("late", {})["매수어림"] = _now().strftime("%H:%M")
            got["매수어림"] = {}
    if not got:
        return []
    # 굳힌 판에 있는 종목에만 칩을 붙인다 — 다시 셀 재료(chips_now)가 필요 없다
    if "매수" in got:                                  # 09:05 어림(하위 「어림」)을 걷고 판 값으로 바꾼다
        for r in b["rows"]:
            if r["subs"].get("매수") == ["어림"]:
                r["subs"].pop("매수", None)
                r["chips"] = [c for c in r["chips"] if c != "매수"]
        b["meta"]["early"] = [c for c in b["meta"].get("early") or [] if c != "매수"]
    rows = {r["code"]: r for r in b["rows"]}
    small = lambda c: rows[c].get("cap") is not None and rows[c]["cap"] < cap_min_eok()
    for chip, m in got.items():
        for code, (name, sub, rise) in m.items():
            r = rows.get(code)
            if r is None or (chip == "매수" and small(code)):                              # 굳힌 판에는 새 종목을 안 넣는다 — 뒤늦게 안 신호로 앞 가격에 산 셈이 되므로(개념정의 덧 11-12)
                continue
            if chip not in r["chips"]:
                r["chips"].append(chip)
                r.setdefault("chipAt", {}).setdefault(chip, _now().strftime("%H:%M"))     # 늦게 나온 칩이 붙은 시각(묶음 ②)
            if sub:
                r["subs"].setdefault(chip, [])
                if sub not in r["subs"][chip]:
                    r["subs"][chip].append(sub)
                if chip in SUB_KEEP:
                    r.setdefault("subAt", {}).setdefault(chip, {}).setdefault(sub, _now().strftime("%H:%M:%S"))
            if rise is not None:
                r["rise"] = rise
    order = ov_chips() + ("현재상승", "볼린저")
    for r in rows.values():
        r["chips"] = [c for c in order if c in r["chips"]]
        r["n"] = len(set(r["chips"]) & set(ov_chips()))
    out = list(rows.values())
    tab = score_table(proxy)
    off = late_min(proxy)
    b["meta"]["order"] = sort_rows(out, tab, off)
    b["meta"]["viSplit"] = vi_split(off)
    b["meta"]["score"] = tab
    b["meta"]["scoreConflict"] = score_conflicts(tab)
    b["rows"] = out[:TOP_N]
    for i, r in enumerate(b["rows"]):
        r["rank"] = i + 1
    b["meta"]["missing"] = [c for c in b["meta"]["missing"] if c not in got]
    late = b["meta"].setdefault("late", {})
    for chip in got:
        if chip == "매수어림":
            continue
        late[chip] = _now().strftime("%H:%M")
        if chip == "매수":
            ap = b["meta"].setdefault("approx", [])
            if chip not in ap:
                ap.append(chip)
    b["meta"]["candidates"] = max(b["meta"].get("candidates") or 0, len(rows))
    return list(got)


RESCAN_SEC = 60               # BUY_AT ~ BUY_LATE 동안 판을 다시 세는 간격(초) — 칩 재료(프리장 · 수급 · VI · 매수 어림 …) 캐시 둘레
# 재권님 「궅히지말고 정보가 들어오는대로 개선되게 해줘」 → 「9시 35분에 굳히는걸로」(11-12 09:2x) — 굳히는 시각(BUY_LATE) 전까지는 판을 굳히지 않고
# RESCAN_SEC 마다 칩을 다시 세어 줄을 다시 세운다. 이미 든 종목의 buy 는 처음 든 때 값 그대로 · 새로 든 종목은 든 때 현재가(rows[].buyAt).
# BUY_LATE 뒤로는 줄을 바꾸지 않고 늦게 나온 칩(patch_late)만 채운다 — 30분 값을 적는 동안 종목이 바뀌면 그 칸을 견줄 수 없다.
# 09:30 칸은 굳히기 전에 오므로 그 뒤에 든 종목은 그 칸을 09:30 에 끝난 5분봉 종가로 채운다(track).


SUB_KEEP = ("매수", "수급")      # 하위가 바뀌어도 앞 하위를 지우지 않는 칩 — 「매수」 ①~④(외국인 · 기관 갈래) · 옛 판 「수급」
# 재권님 「단타판에 수급칩이 외국인이였다나 외국인 기관으로 바뀌면 둘다 있어야해 수급칩은 각각 다 보이게 해주고 추가된 칩은 추가된 시간도 보여지게 해줘」
# (11-20 10:0x · 작업우선순위 경유) — rows[].subs[칩] 은 붙은 차례대로 쌓고 · rows[].subAt {칩: {하위: HH:MM:SS}} 에 처음 붙은 시각(칩 자체가 빠지면 하위도 함께 빠짐 · meta.gone)


def _sub_keep(r, o, ts):
    """다시 셀 때 — r(새 셈 줄)의 SUB_KEEP 하위에 o(옛 줄) 하위를 앞에 이어 붙이고 · 새로 붙은 하위에 시각을 적는다."""
    at = {c: dict(v) for c, v in ((o or {}).get("subAt") or {}).items()}
    for chip in SUB_KEEP:
        if chip not in (r.get("chips") or []):
            continue
        old = list(((o or {}).get("subs") or {}).get(chip) or []) if o and chip in (o.get("chips") or []) else []
        new = list((r.get("subs") or {}).get(chip) or [])
        merged = old + [x for x in new if x not in old]
        if any(x != "어림" for x in merged):
            merged = [x for x in merged if x != "어림"]      # 장 전 자리표 「어림」 은 진짜 하위(①~④)가 오면 걷는다(qa 걸림 11-20)
        r.setdefault("subs", {})[chip] = merged
        r.setdefault("subNow", {})[chip] = new[-1] if new else None   # 지금 셈의 하위 — subs 는 붙은 차례로 쌓여 끝이 지금 등급이 아니다(qa 덧 11-20 · 현대글로비스 ② → ④)
        m = at.setdefault(chip, {})
        if "어림" not in merged:
            m.pop("어림", None)
        first = ((o or {}).get("chipAt") or {}).get(chip) if not m else None   # 시각 기록이 아직 없는 칩(새 코드 전에 붙음) — 첫 하위는 칩이 붙은 시각(HH:MM)으로
        for x in merged:
            m.setdefault(x, first or ts)
            first = None
    r["subAt"] = {c: v for c, v in at.items() if c in (r.get("chips") or []) and v}
    r["subNow"] = {c: v for c, v in (r.get("subNow") or {}).items() if c in (r.get("chips") or [])}


LOCK_AT = ((9, 5), (9, 30), (10, 0))   # 기본 굳힘 시각(셈 칸 rules.dt30.set.lockAt 이 빈 차례 · lock_at() · 재권님 「값이 없으면 9시 5분 9시 30분 10시로 고정되게 하고 값이 있으면 그 값을 오버라이드」 11-20 14:0x) — 세 번 굳히기 — 이 시각마다 굳지 않은 줄 중 순위 위 LOCK_N 개를 굳힌다(lock 1 · 2 · 3)
LOCK_N = 10
# 재권님 「단타 목록 9시 5분에 굳히고 상위 10개만 보인다. 그이후로 추가된건 그아래로 추가되고 9시 30분에 10개 굳힌다. 그이후로 추가된건 그아래로
# 추가되고 10시 30분에 10개 굳힌다」(11-20 08:44) → 새로 다는 10개는 「(가) 그때까지 굳지 않은 종목 전체에서 순위대로」(11-20 10:1x).
# 굳힌 줄은 그날 빠지지 않고(다시 셀 때 빠져도 되살림 · 빠짐 셈 밖) 차례도 그대로 · 마지막(10:30)은 BUY_LATE 와 같아 그 뒤 판이 안 바뀐다.
# 늦게 여는 날은 여는 시각만큼 밀되 BUY_LATE(10:30)를 넘지 않는다 — 수능(10:00)이면 10:05 · 10:30 · 10:30(둘째 · 셋째가 한 바퀴에 차례로)
# (재권님 「나로 해줘」 11-20 10:2x — 「여는 시각만큼 밀어 10:05 · 10:30」 · 마지막은 「가」 굳히기 10:30 그대로). 칸: rows[].lock(1~3) · lockAt · lockRank · meta.lockDone · lockAt · lockN.


WIN_ENDS = ((9, 10), (9, 30), (10, 0), (10, 30), (11, 0))   # 시간 창 끝 — 재권님 「굳힘이 아니고 이걸 필터로 만들어야 할거같은데 9시~30분까지 목록 9시 31~10 00시 10시 31분~11 00시 장중」
                                                            # → 「09시 09시 10분도 추가해주고 그렇게 나누고 해당시간에 필터가 들어온 애들만 적용되게 나누면 돼」 → 안에 「응 해」(11-23 17:2x)
                                                            # 창은 09:00~09:10 · 09:11~09:30 · 09:31~10:00 · 10:01~10:30 · 10:31~11:00 · 그 뒤 「장중」 · 늦게 여는 날은 lateMin 만큼 뒤


def win_bounds(b):
    """그 판의 시간 창 [(번호, 이름, 시작 분, 끝 분 | None)] — 마지막은 「장중」(끝 없음)."""
    lm = (b.get("meta") or {}).get("lateMin")
    lm = lm if isinstance(lm, int) else 0
    out, start = [], OPEN_AT[0] * 60 + OPEN_AT[1] + lm
    for i, (h, m) in enumerate(WIN_ENDS, 1):
        end = h * 60 + m + lm
        out.append((i, "%s~%s" % (_hhmm(start), _hhmm(end)), start, end))
        start = end + 1
    out.append((len(WIN_ENDS) + 1, INTRA_NAME, start, None))
    return out


def _qual_at(r, n, ov):
    """그 줄이 필터(단타 셈 칩 n 개 이상)에 처음 든 시각 「HH:MM」 — 칩 시각(chipAt) 중 n 번째로 이른 것. 칩 시각이 없는 옛 줄은 든 때(_in_hms) · 그래도 없으면 None."""
    ts = sorted(t for c, t in (r.get("chipAt") or {}).items() if c in ov and isinstance(t, str) and re.fullmatch(r"\d\d:\d\d", t))
    if len(ts) >= n:
        return ts[n - 1]
    if not r.get("chipAt") and (r.get("n") or 0) >= n:
        t = _in_hms(r)
        return t[:5] if t else None
    return None


def apply_windows(proxy, b):
    """굳힘 대신 시간 창으로 나눈다 — 줄마다 필터에 처음 든 시각(_qual_at)이 든 창 하나에만(lock = 창 번호 · lockAt = 창 이름 · lockRank = 창 안 차례 · lockTs = 든 시각).
    칩이 늦게 와도 칩 시각으로 다시 나눈다(읽을 때마다 · 같은 판이면 같은 결과) · 아직 문턱 밑인 줄은 묶음 없음(진행 중).
    필터에 든 분이 판에 든 분과 다르면(늦게 온 칩 — 거래비율 등 · 칩이 빠졌다 다시 듦) 산 값을 그 분 1분봉 종가로 — 재권님 안 「산 값은 그 시각 1분봉 값」(17:2x) · 여는 시각 전이면 그대로(9시 1분 값) · 1분봉이 없으면 그대로.
    옮긴 줄 수."""
    rows = b.get("rows") or []
    if not rows:
        return 0
    m = b.setdefault("meta", {})
    n = m.get("minChips") if isinstance(m.get("minChips"), int) else MIN_CHIPS
    ov = set(ov_chips())
    wins = win_bounds(b)
    try:                                               # 칩 처음 시각 표(chip_first)가 판이 처음 본 때보다 이르면 그것으로 — 판 밖에서 먼저 붙은 칩(11-23 「응」)
        cf = chip_first_get(proxy, b["day"], [r["code"] for r in rows])
    except Exception:
        cf = {}
    for r in rows:
        for ch, at in (cf.get(r["code"]) or {}).items():
            if ch in (r.get("chips") or []) and at:
                old = (r.get("chipAt") or {}).get(ch)
                if not old or at[:5] < old:
                    r.setdefault("chipAt", {})[ch] = at[:5]
    open_m = OPEN_AT[0] * 60 + OPEN_AT[1] + ((m.get("lateMin") if isinstance(m.get("lateMin"), int) else 0))
    fix = []
    for r in rows:
        q = _qual_at(r, n, ov)
        old = (r.get("lock"), r.get("lockAt"))
        if not q:
            for k in ("lock", "lockAt", "lockRank", "lockTs"):
                r.pop(k, None)
            r.pop("winAt", None)
        else:
            qm = int(q[:2]) * 60 + int(q[3:])
            w = next((x for x in wins if x[3] is None or qm <= x[3]), wins[-1])
            r["lock"], r["lockAt"], r["winAt"] = w[0], w[1], q
            r["lockTs"] = q + ":00"
            ent = _in_hms(r)
            if ent and qm > open_m and q != ent[:5]:        # 필터에 든 분이 판에 든 분과 다르면(늦게 온 칩으로 앞 · 칩이 빠졌다 다시 들어 뒤) 그 분 값 · 같은 분이면 그대로
                fix.append((r, q))
        r["_moved"] = old != (r.get("lock"), r.get("lockAt"))
    if fix:                                            # 필터에 든 분 ≠ 판에 든 분 — 그 분 1분봉 값
        try:
            with proxy.db_conn() as conn:
                for r, q in fix:
                    px = _m1_px(conn, b["day"], [r["code"]], b["day"] + q.replace(":", ""), "close").get(r["code"])
                    if px:
                        r["buy"], r["buyAt"], r["buyTs"], r["buySrc"] = px, q, q + ":00", "창 1분봉"
        except Exception:
            pass
    for i, _name, _s, _e in wins:
        grp = sorted([r for r in rows if r.get("lock") == i], key=lambda r: r.get("rank") or 1e9)
        for k, r in enumerate(grp, 1):
            r["lockRank"] = k
    moved = sum(1 for r in rows if r.pop("_moved", False))
    m["lockAt"] = [w[1] for w in wins]
    m["windows"] = [{"lock": w[0], "name": w[1], "from": _hhmm(w[2]), "to": _hhmm(w[3]) if w[3] is not None else None} for w in wins]
    m["lockN"] = None                                  # 창에는 종목 수 한도가 없다(필터에 든 것 전부)
    m["lockMode"] = "window"                           # 굳힘(lockDone · 그 시각 스냅숏) 대신 시간 창 — 11-23 17:2x
    _lock_order(b)
    return moved


def _lock_keep(old_rows, nb_rows):
    """다시 셀 때 — 굳힌 줄이 새 셈에서 빠졌으면 옛 줄 그대로 되살린다. 되살린 수."""
    have = {r["code"] for r in nb_rows}
    back = [dict(o) for o in old_rows if o.get("lock") and o["code"] not in have]
    nb_rows.extend(back)
    return len(back)


def _lock_order(b):
    """굳힌 줄(lock · lockRank 차례)을 위에 · 나머지는 지금 순위대로 아래 · rank 를 1부터 다시 매긴다."""
    rows = b.get("rows") or []
    lk = sorted([r for r in rows if r.get("lock")], key=lambda r: (r["lock"], r.get("lockRank") or 1e9))
    rest = sorted([r for r in rows if not r.get("lock")], key=lambda r: r.get("rank") or 1e9)
    b["rows"] = lk + rest
    for i, r in enumerate(b["rows"], 1):
        r["rank"] = i


def lock_at():
    """굳히는 시각 셋 — 룰 문서 strategy-rules 의 셈 칸 rules.dt30.set.lockAt(["HH:MM" 또는 null] 셋 · 재권님이 단타 판 매수 칸 「굳힘 시각」 셋에서 정함(화면 시황분석1) ·
    11-20 「굳힘 시간은 내가 지정하면 바꿀수 있게」 → 「굳힘 시간 3개 넣어야대」). 빈 칸 · 틀린 꼴 · 못 읽음은 그 차례의 LOCK_AT 값. 이른 차례로."""
    try:
        import docstore
        v = ((((chip_rules.rules_doc() or {}).get("rules") or {}).get("dt30") or {}).get("set") or {}).get("lockAt")
    except Exception:
        v = None
    v = v if isinstance(v, list) else []
    out = []
    for i, d in enumerate(LOCK_AT):
        x = v[i] if i < len(v) else None
        ok = isinstance(x, str) and re.fullmatch(r"\d\d:\d\d", x) and int(x[:2]) < 24 and int(x[3:5]) < 60
        out.append((int(x[:2]), int(x[3:5])) if ok else d)
    return tuple(sorted(out))


def _lock_times(b):
    """그날 굳히는 시각들(분) — lock_at() + 그 판의 lateMin · BUY_LATE 를 넘지 않음."""
    lm = (b.get("meta") or {}).get("lateMin")
    lm = lm if isinstance(lm, int) else 0
    cap = BUY_LATE[0] * 60 + BUY_LATE[1]
    return [min(h * 60 + m + lm, cap) for h, m in lock_at()]


INTRA_LOCK = len(WIN_ENDS) + 1  # 「장중」 묶음(시간 창 마지막 · 11-23 17:2x 부터 창 번호) — 원래는 — 마지막 굳힘(BUY_LATE) 뒤 칩에 걸린 종목을 매도 시각까지 판에 더함 · 든 때 가격에 산 것
INTRA_NAME = "장중"            # 재권님 「10시 30분 이후에 걸리는 종목은 10시 30분 옆에 장중 이라고 칸 만들어서 거기에 걸리게 해줘」(11-23 10:3x) → 안에 「응」


def intraday_add(proxy, cfg, b, hm):
    """굳힌 뒤(BUY_LATE 뒤) — 단타 목록(live)에 새로 걸린 종목을 판에 더해 「장중」 묶음으로 → 더한 수.
    문턱은 그날 판 문턱(min_chips)과 장중 칸 칩 조건(lock_cfg 넷째) 중 큰 쪽 · 하락 뺌 · 장중 칸 수(lock_cfg 넷째)까지 · 매도 시각(dt30_win.end_at · 없으면 SELL_AT) 전까지 ·
    매수가는 든 그 순간 현재가(_buy_now) · lockTs · buyAt 은 든 때. RESCAN_SEC 마다 한 번."""
    import dt30_win
    end = dt30_win.end_at() or dt30_win.SELL_AT
    if hm >= int(end[:2]) * 60 + int(end[2:]) or time.time() - _status.get("intra", 0) < RESCAN_SEC:
        return 0
    _status["intra"] = time.time()
    cap_n, min_c = lock_cfg()[len(LOCK_AT)]           # 「장중」 칸 = lock_cfg 넷째(굳힘 셋 다음) — 전에는 창 번호(INTRA_LOCK 6)로 찾아 늘 기본값(단타 리뷰 ③ 11-26)
    have = {r["code"] for r in b.get("rows") or []}
    room = cap_n - sum(1 for r in b.get("rows") or [] if r.get("lock") == INTRA_LOCK)
    if room <= 0:
        return 0
    floor = max(min_chips(proxy), min_c)
    new = []
    for x in live(proxy, cfg)["rows"]:
        if len(new) >= room:
            break
        if x["code"] in have or x["down"] or x["n"] < floor:
            continue
        r = {k: x.get(k) for k in ("code", "name", "market", "cap", "sector", "chips", "subs", "n", "pct", "rise", "open", "openRise", "viAt", "surgeAt", "viPx",
                                   "floatCap", "turn", "turnPrevPct", "turnPrevSrc") + TRADE_KEYS}
        r.update(buy=None, px={}, pxSrc={}, chipAt={c: _now().strftime("%H:%M") for c in x["chips"]})
        new.append(r)
    if not new:
        return 0
    _buy_now(proxy, cfg, new)
    k0 = max([r.get("lockRank") or 0 for r in b["rows"] if r.get("lock") == INTRA_LOCK] + [0])
    for k, r in enumerate(new, k0 + 1):
        ts = r.get("buyTs") or _now().strftime("%H:%M:%S")
        r.update(lock=INTRA_LOCK, lockAt=INTRA_NAME, lockRank=k, lockTs=ts, buyAt=ts[:5])
        _sub_keep(r, None, ts)
    b["rows"].extend(new)
    b["meta"]["intra"] = {"lock": INTRA_LOCK, "name": INTRA_NAME, "from": "%02d:%02d" % BUY_LATE, "until": "%s:%s" % (end[:2], end[2:]),
                          "n": cap_n, "minChip": floor}
    _lock_order(b)
    return len(new)


def lock_cfg():
    """굳힘마다 (굳힐 종목 수, 칩 몇 개 이상) — 룰 문서 셈 칸 rules.dt30.set.lockNs · lockMinChip(굳힘 차례마다 [첫째, 둘째, 셋째] · null 은 기본).
    재권님 「각 굳힘 칸별로 사는 금액과 종목 조건 다르게 셋팅할수 잇게 해줘」 → 종목 조건 「다」(굳힐 종목 수 · 칩 몇 개 이상 둘 다 · 11-23 10:34 · 시황분석1 창 · 열쇠는 화면 셈 칸과 같게).
    기본 — 수는 LOCK_N · 칩 조건 없음(0). 못 읽으면 기본."""
    try:
        import docstore
        S = ((((chip_rules.rules_doc() or {}).get("rules") or {}).get("dt30") or {}).get("set") or {})
    except Exception:
        S = {}
    num = lambda v, lo: int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= lo else None
    ns, mc = S.get("lockNs"), S.get("lockMinChip")
    ns, mc = (ns if isinstance(ns, list) else []), (mc if isinstance(mc, list) else [])
    out = []
    for i in range(len(LOCK_AT) + 1):                  # 굳힘 셋 + 「장중」 칸(INTRA_LOCK)
        n = num(ns[i], 1) if i < len(ns) else None
        c = num(mc[i], 0) if i < len(mc) else None
        out.append((n or LOCK_N, c or 0))
    return out


def _in_hms(r):
    """판에 든 때 「HH:MM:SS」 — buyTs · 없으면 buyAt · 없으면 칩이 처음 붙은 때 · 다 없으면 ''(가장 이름 — 굳힘에서 안 밀림)."""
    t = str(r.get("buyTs") or "")
    if re.fullmatch(r"\d\d:\d\d:\d\d", t):
        return t
    a = str(r.get("buyAt") or "")
    if re.fullmatch(r"\d\d:\d\d", a):
        return a + ":00"
    c = sorted(v for v in (r.get("chipAt") or {}).values() if isinstance(v, str) and re.fullmatch(r"\d\d:\d\d", v))
    return c[0] + ":00" if c else ""


def lock_fix(b):
    """**11-23 17:2x 부터 안 씀** — 굳힘을 시간 창(apply_windows)으로 바꿈. 0 을 낸다.
    굳힘 시각보다 뒤에 든 줄이 그 굳힘에 묶여 있으면 다음 굳힘으로 옮긴다 — 다음 굳힘이 이미 지났으면 그 묶음 끝으로 · 마지막 묶음이면 풂(진행 중).
    11-23 오늘 판 — 09:05 굳힘이 09:05:55 에 돌아 그 바퀴에 든 이수페타시스가 · 09:30 굳힘이 09:30:37 에 돌아 그 바퀴에 든 일곱이 묶였다(재권님 「그 이후에 든 종목은 9시 30분 굳힘 으로 이동되어야지」 → 「응」).
    옮긴 줄 수 · 여러 번 불러도 같다."""
    return 0                                           # 시간 창(apply_windows)이 대신 — 재권님 「굳힘이 아니고 필터로」(11-23 17:2x)
    m = b.get("meta") or {}
    ats, done = list(m.get("lockAt") or []), set(m.get("lockDone") or [])
    n = 0
    for _ in range(len(ats)):
        moved = 0
        for r in sorted(b.get("rows") or [], key=lambda x: -(x.get("lock") or 0)):   # 늦은 묶음부터 — 뒤 묶음 자리를 먼저 비워야 앞 묶음 줄이 들어감
            i = r.get("lock")
            if not i or i > len(ats) or not ats[i - 1] or _in_hms(r) < ats[i - 1] + ":00":
                continue
            j = i + 1
            grp = [x for x in b["rows"] if x.get("lock") == j and x is not r]
            cap_n, min_c = (lock_cfg() + [(LOCK_N, 0)] * 3)[j - 1] if j <= len(ats) else (LOCK_N, 0)
            if j <= len(ats) and j in done and len(grp) < cap_n and (r.get("n") or 0) >= min_c:   # 다음 묶음이 이미 굳었고 자리가 있으면 그 끝으로 — 묶음은 LOCK_N 을 안 넘김(개념정의 덧 11-23)
                r["lock"], r["lockAt"] = j, ats[j - 1]
                r["lockRank"] = max([x.get("lockRank") or 0 for x in grp] + [0]) + 1
                ts = [x.get("lockTs") for x in grp if x.get("lockTs")]
                if ts:
                    r["lockTs"] = min(ts)                  # 그 묶음이 실제로 굳힌 때 — 옛 묶음 시각이 남지 않게(개념정의 덧)
                else:
                    r.pop("lockTs", None)
                r["lockMoved"] = "%s → %s" % (ats[i - 1], ats[j - 1])
            else:
                for k in ("lock", "lockAt", "lockRank", "lockTs"):
                    r.pop(k, None)
                r["lockMoved"] = "%s → 진행 중" % ats[i - 1]   # 다음 굳힘이 아직이거나 자리가 없음 — 다음 굳힘이 든 때 순서로 다시 묶음
            moved += 1
        n += moved
        if not moved:
            break
    for r in b.get("rows") or []:                      # 옮겨진 줄의 lockTs 가 그 묶음 시각보다 앞이면(adff9e2 가 옮긴 판 · qa 11-23 09:49) 그 묶음이 실제로 굳힌 때로
        i = r.get("lock")
        if i and i <= len(ats) and ats[i - 1] and str(r.get("lockTs") or "") < ats[i - 1] + ":00":
            ts = [x.get("lockTs") for x in b["rows"] if x.get("lock") == i and str(x.get("lockTs") or "") >= ats[i - 1] + ":00"]
            if ts:
                r["lockTs"] = min(ts)
                n += 1
    if n:
        _lock_order(b)
    return n


def _lock_due(b, nm):
    """굳힐 때가 지난 차례를 굳힌다 — 굳지 않은 줄 중 순위 위 LOCK_N 개. 굳힌 차례 목록(이번에 한 것)."""
    return []                                          # 시간 창(apply_windows)이 대신 — 재권님 「굳힘이 아니고 필터로」(11-23 17:2x)
    done = list(b["meta"].get("lockDone") or [])
    old_at = list(b["meta"].get("lockAt") or [])         # 이미 굳힌 차례의 시각은 그대로 — 그날 중간에 시각을 바꿔도 지난 묶음 이름이 안 바뀜
    did = []
    at = _lock_times(b)
    for i, t in enumerate(at, 1):
        if i in done or nm < t:
            continue
        _lock_order(b)
        cut = _hhmm(t) + ":00"
        cfg_n, cfg_c = (lock_cfg() + [(LOCK_N, 0)] * 3)[i - 1]
        pick = [r for r in b["rows"] if not r.get("lock") and _in_hms(r) < cut     # 그 굳힘 시각 전에 든 줄만 — 뒤 든 줄은 다음 굳힘(재권님 「응」 11-23 09:4x)
                and (r.get("n") or 0) >= cfg_c][:cfg_n]                            # 굳힘마다 칩 몇 개 이상 · 종목 수(lock_cfg · 11-23 10:34)
        for k, r in enumerate(pick, 1):
            r["lock"], r["lockAt"], r["lockRank"] = i, _hhmm(t), k
            r["lockTs"] = _now().strftime("%H:%M:%S")      # 실제로 굳힌 때 — 서버가 늦게 떠 정한 시각(lockAt)보다 뒤에 굳힌 줄을 가르게(qa 덧 11-20)
        m = b["meta"]
        m.setdefault("lockMiss", {})[str(i)] = {                    # 굳힌 그 순간 못 받은 값 — meta.missing 은 값이 오면 지워져 굳힘 때 무엇이 빠졌는지 못 가린다
            "at": _now().strftime("%H:%M:%S"),                       # 재권님 「못가져온 값은 못가져온대로 … 무슨값인지만 인지되도록」(09:18) → 「9시 5분에 굳히는걸로」(14:19)
            "missing": [c for c in m.get("missing") or [] if c != "매수어림"],   # 못 받은 칩 — 뒤에 오면 그 줄에 채워짐(굳힌 줄은 안 빠짐)
            "approx": list(m.get("approx") or []),                   # 어림 값으로 든 칩(매수 — 장 전 값)
            "wait": list(m.get("wait") or [])}                       # 시각이 안 와 기다리는 칩(초반상승 — 여는 시각 전)
        done.append(i)
        did.append(i)
    if did:
        b["meta"]["lockDone"] = done
        b["meta"]["lockAt"] = [old_at[i - 1] if i in done and i not in did and i - 1 < len(old_at) else _hhmm(t) for i, t in enumerate(at, 1)]
        b["meta"]["lockN"] = LOCK_N
        b["meta"]["lockCfg"] = [{"n": n, "minChip": c} for n, c in lock_cfg()]   # 굳힘마다 쓴 수 · 칩 조건(그때 값)
        _lock_order(b)
    return did


def _close_hhmm(proxy, day):
    """그날 정규장 끝 「HHMM」 — _close_min 한 곳(단타 리뷰 ① · 11-26 · 늦게 연 날은 그날 표)."""
    return _hhmm(_close_min(proxy, datetime.strptime(day, "%Y%m%d").replace(hour=12, tzinfo=KST))).replace(":", "")


def _close_min(proxy, now=None):
    """그날 정규장 끝(분) — 장 시각 표(market_hours) · 못 읽으면 REG_CLOSE · 서버 단타 셈의 정규장 끝은 이 한 곳(단타 리뷰 ① 11-26)."""
    import market_hours
    now = now or _now()
    try:
        c = (market_hours.today(proxy, day=now.strftime("%Y%m%d"), now=now).get("reg") or ["", ""])[1]
    except Exception:
        c = None
    if not c:                                          # 장 시각 표를 못 읽음 — 보통 날 끝으로 셈하되 조용히 안 넘어감(장 시각 룰 4번 꼴 · 개념정의 덧 11-26)
        _status.setdefault("closeMiss", {})[now.strftime("%Y%m%d")] = _now().strftime("%H:%M:%S")
        c = market_hours.REG_CLOSE
    return int(c[:2]) * 60 + int(c[2:4])


def sub_track(proxy, cfg, b):
    """굳힌 뒤에도(BUY_LATE 뒤 · 다시 셈 없음) 「매수」 하위 ①~④ 를 판 줄에 이어 쌓는다 — 매수 판(fetch_joint_buy · 캐시)만 읽음.
    판 안 종목만 · 새 하위는 subs 끝에 · subAt 에 그 시각 · 매수 칩이 없던 줄은 칩을 더하고 chipAt ·
    subNow 에 지금 하위(매수 판에서 빠졌으면 null — 칩 · subs 는 그대로). 바뀐 수.
    재권님 「이거 된거맞아? 중간에 바뀐거같은데 바뀐값이 없네?」(11-20 10:54) — 10:30 굳힌 뒤 다시 셈이 멈춰 하위가 안 쌓이던 것."""
    try:
        jd, _ = proxy.fetch_joint_buy(cfg)
    except Exception:
        return 0
    if not jd or not jd.get("rows"):
        return 0
    tier = {r["code"]: "①②③④"[r["tier"] - 1] for r in jd["rows"] if r.get("tier") in (1, 2, 3, 4)}
    now = _now()
    ts, hm = now.strftime("%H:%M:%S"), now.strftime("%H:%M")
    n = 0
    for r in b.get("rows") or []:
        t = tier.get(r["code"])
        if r.get("cap") is not None and r["cap"] < cap_min_eok():
            continue
        if not t:
            if "매수" in (r.get("chips") or []) and (r.get("subNow") or {}).get("매수") is not None:
                r["subNow"]["매수"] = None                    # 지금 매수 판에 없음 — 칩 · 쌓인 하위는 그대로 둔다
                n += 1
            continue
        if (r.get("subNow") or {}).get("매수") != t:
            r.setdefault("subNow", {})["매수"] = t
            n += 1
        if "매수" not in r["chips"]:
            r["chips"].append("매수")
            r.setdefault("chipAt", {}).setdefault("매수", hm)
            order = ov_chips() + ("현재상승", "볼린저")
            r["chips"] = [c for c in order if c in r["chips"]]
            r["n"] = len(set(r["chips"]) & set(ov_chips()))
        subs = [x for x in (r.setdefault("subs", {}).get("매수") or []) if x != "어림"]
        if t not in subs:
            subs.append(t)
            r.setdefault("subAt", {}).setdefault("매수", {})[t] = ts
            n += 1
        r["subs"]["매수"] = subs
        (r.get("subAt") or {}).get("매수", {}).pop("어림", None)
    return n


def out_why(o, d, mc):
    """판에서 빠진 까닭 — {kind, text, gone, n, pct} · 화면은 text 를 그대로 붙인다(시황분석1 제안 꼴 · 11-30).
    kind  칩수(칩이 빠져 판 문턱 mc 개 아래) · 하락(등락률이 drop_below_pct() 아래) · 종목수(상위 TOP_N 밖으로 밀림) · 칩없음(단타 칩이 다 빠져 목록에서 사라짐)
    gone  빠지기 전 줄에 있던 칩 중 지금 없는 것 · n 지금 단타 칩 수(현재상승 · 볼린저는 안 셈) · pct 그때 전일 대비 등락률(칩없음은 모름 null)"""
    was = list(o.get("chips") or [])
    if d is None:
        kind, now, n, pct = "칩없음", [], 0, None
    else:
        kind, now, n, pct = d["kind"], d.get("chips") or [], d.get("n"), d.get("pct")
    gone = [c for c in was if c not in now]
    lost = " · ".join(gone)
    if kind == "칩수":
        text = "%s 빠져 칩 %s개(판은 %s개 이상)" % (lost, n, mc) if lost else "칩 %s개(판은 %s개 이상)" % (n, mc)
    elif kind == "하락":
        text = "등락률 %s · %s%% 아래라 뺌" % ("%.1f%%" % pct if isinstance(pct, (int, float)) else "모름", ("%g" % drop_below_pct()))
    elif kind == "종목수":
        text = "상위 %d종목 밖으로 밀림" % TOP_N
    else:
        text = "%s 빠져 단타 칩이 다 빠짐" % lost if lost else "단타 칩이 다 빠짐"
    return {"kind": kind, "text": text, "gone": gone, "n": n, "pct": pct}


def _out_why_back(proxy, b):
    """outWhy 가 없는 빠진 줄(까닭을 적기 전에 빠짐)에 칩 기록으로 까닭을 채운다 → 채운 수. 빠진 분 + WHY_LAG_MIN 분 끝까지의 붙음 · 빠짐으로
    그때 남은 단타 칩 수를 세어 — 0 이면 칩없음 · 판 문턱 아래면 칩수 · 아니면 빠진 분에 끝난 1분봉 종가의 전일 대비(전일 종가 = 산 값 ÷ (1 + 산 때 등락률))가
    drop_below_pct() 아래면 하락 · 아니면 종목수(어림) · 봉이 없으면 「모름」. src 「칩 기록」(· 1분봉).
    칩 기록의 빠짐은 판 다시 세기보다 1분 남짓 늦게 적힐 때가 있다(11-30 신성델타테크 판 09:06 · 돈몰림 빠짐 기록 09:07:39) — 그래서 창을 둔다."""
    want = [o for o in (b.get("meta") or {}).get("outRows") or [] if "outWhy" not in o and o.get("outAt")]
    for o in want:
        k = (b["day"], o["code"], o["outAt"])
        if k in _why_memo:
            o["outWhy"] = _why_memo[k]
    want = [o for o in want if "outWhy" not in o]
    if not want:
        return 0
    if len(_why_memo) > 20000:
        _why_memo.clear()
    log, why = chip_log_get(proxy, b["day"], [o["code"] for o in want])
    mc = (b.get("meta") or {}).get("minChips") or MIN_CHIPS
    ov = set(ov_chips())
    n = 0
    for o in want:
        if why or o["code"] not in log:
            o["outWhy"] = {"kind": "모름", "text": "빠진 까닭 기록 없음(까닭을 적기 전)", "gone": [], "n": None, "pct": None, "src": "없음"}
            continue
        on = {}
        lim = _hhmm(int(o["outAt"][:2]) * 60 + int(o["outAt"][3:5]) + WHY_LAG_MIN) + ":59"
        for e in log[o["code"]]:
            if e.get("sub") or e["at"] > lim:
                continue
            if e["at"] > o["outAt"] + ":59" and e["kind"] == "on":
                continue                               # 빠진 뒤 창 안에서는 빠짐만 셈(늦게 적힌 빠짐) — 새로 붙은 것은 안 셈
            on[e["chip"]] = e["kind"] == "on"
        now = [c for c, v in on.items() if v]
        cnt = len([c for c in now if c in ov])
        d = {"kind": "칩수" if cnt else None, "n": cnt, "pct": None, "chips": now}
        w = out_why(o, d if cnt else None, mc)
        w["src"] = "칩 기록"
        if cnt and cnt >= mc:
            pct = _pct_at(proxy, b["day"], o)
            if pct is None:
                w = dict(w, kind="모름", text="그때 칩 %d개 — 하락 · 상위 %d종목 밖 중 무엇인지 기록 없음" % (cnt, TOP_N))
            elif pct < drop_below_pct():
                w = dict(out_why(o, {"kind": "하락", "n": cnt, "pct": round(pct, 2), "chips": now}, mc), src="칩 기록 · 1분봉")
            else:
                w = dict(out_why(o, {"kind": "종목수", "n": cnt, "pct": round(pct, 2), "chips": now}, mc), src="칩 기록 · 1분봉")
                w["text"] += "(어림 — 칩 %d개 · 등락률 %.1f%%)" % (cnt, pct)
        o["outWhy"] = _why_memo[(b["day"], o["code"], o["outAt"])] = w
        n += 1
    return n


WHY_LAG_MIN = 2   # 빠진 줄 까닭 채우기 — 빠진 분 뒤 이만큼 안에 적힌 칩 빠짐도 그때 빠진 것으로(칩 기록이 늦게 적힘)


def _pct_at(proxy, day, o):
    """빠진 분(outAt)에 끝난 1분봉 종가의 전일 대비 % — 전일 종가는 산 값 ÷ (1 + 산 때 등락률) · 못 셈 None."""
    buy, p0 = o.get("buy"), o.get("pct")
    if not (isinstance(buy, (int, float)) and buy > 0 and isinstance(p0, (int, float))):
        return None
    prev = buy / (1 + p0 / 100)
    m = int(o["outAt"][:2]) * 60 + int(o["outAt"][3:5]) - 1
    try:
        with proxy._db_lock, proxy.db_conn() as conn:   # 다른 봉 읽기와 같게 잠금(개념정의 덧 11-30)
            r = conn.execute("SELECT close FROM candles WHERE period = '1m' AND code = ? AND ts = ?", (o["code"], day + "%02d%02d" % divmod(m, 60))).fetchone()
    except Exception:
        return None
    return (r[0] / prev - 1) * 100 if r and r[0] else None


_why_memo = {}   # (날, 종목, 빠진 때) → 칩 기록으로 센 까닭 — 읽을 때마다 칩 기록을 다시 안 읽게(그 뒤 기록은 바뀌지 않는다)


def _gone(old_rows, new_rows, at):
    """다시 셀 때 빠진 것 — 판에서 빠진 종목(what 「종목」 · 그때 칩) · 줄은 남고 빠진 칩(what 「칩」 · 빠진 칩만). 빠진 순서대로 목록.
    재권님 「응 고쳐」(11-20 08:59 · 작업우선순위 경유) — 11-19 칩 넷 종목 · 11-02 한진칼이 덮어 저장이라 언제 빠졌는지 못 가린 일."""
    new = {r["code"]: r for r in new_rows}
    out = []
    for o in old_rows:
        n = new.get(o["code"])
        if n is None:
            out.append({"at": at, "code": o["code"], "name": o.get("name"), "what": "종목", "chips": list(o.get("chips") or [])})
        else:
            lost = [c for c in o.get("chips") or [] if c not in (n.get("chips") or [])]
            if lost:
                out.append({"at": at, "code": o["code"], "name": o.get("name"), "what": "칩", "chips": lost})
    return out


FAKE_LOOK_MIN = 10           # 거래량 0 1분봉(체결 없이 앞 값으로 채운 봉)을 건너뛰고 첫 체결 봉을 찾는 폭(분) — 넘으면 못 잼(null)


def _m1_px(conn, day, codes, ts, field, firsts=None):
    """그 분(ts · YYYYMMDDHHMM) 1분봉 값 {code: 값} — field 「close」 · 「open」. 그 봉이 거래량 0 이면(채움 봉 · 옛 값) 건너뛰고
    FAKE_LOOK_MIN 분 안 첫 체결 봉의 시가를 쓴다(첫 체결가). 거래량을 모르는(None) 옛 봉은 그대로 믿는다.
    qa 11-20 찾음 — 11-19(10:00 개장) 여섯 종목 10:00 · 10:01 봉이 거래량 0 · 옛 값(스튜디오드래곤 23,700 ↔ 첫 체결 30,750)이라 매수가가 틀렸다."""
    if not codes:
        return {}
    hi = day + _hhmm(int(ts[8:10]) * 60 + int(ts[10:12]) + FAKE_LOOK_MIN).replace(":", "")
    q = ("SELECT code, ts, open, close, volume FROM candles WHERE period = '1m' AND ts BETWEEN ? AND ? AND code IN (%s) ORDER BY ts"
         % ",".join("?" * len(codes)))
    out, first = {}, {}
    for c, t, o, cl, v in conn.execute(q, [ts, hi] + list(codes)):
        if c in out:
            continue
        if t == ts and v != 0:
            out[c] = cl if field == "close" else o
        elif v != 0 and t > ts:
            out[c] = o                                  # 그 분이 채움 봉이었다 — 첫 체결 봉 시가
            if firsts is not None:
                firsts.add(c)                           # 「그 분 값」 이 아니라 다음 첫 체결가 — 이름을 가르려고(단타 리뷰 ③ 11-26)
    return {c: v for c, v in out.items() if v}


def _px1_of(proxy, day, codes, om, first=None):
    """그날 「9시 1분 값」 — 여는 시각(om · 분) 1분봉 종가(= 여는 시각 + 1분의 값 · pxMin "1" 과 같은 셈) · {code: 값} · 없으면 빠짐 · first 에 첫 체결가로 채운 종목."""
    if not codes:
        return {}
    ts = day + "%02d%02d" % divmod(om, 60)
    with proxy.db_conn() as conn:
        return _m1_px(conn, day, list(codes), ts, "close", first)      # 거래량 0 채움 봉은 건너뜀(_m1_px)


def _buy_now(proxy, cfg, rows):
    """판에 막 든 줄(여는 시각 + 1분 뒤) — 매수가를 든 그 순간 현재가로 다시 받는다(시세 묶음 · 가장 짧은 캐시) · buyTs 에 초까지.
    전에는 단타 목록 셈에 실린 값(시세 캐시 PRICE_CACHE_TTL 25초 + 칩 셈 수십 초 앞)이 그대로 매수가가 됐다 —
    재권님 「판에 들어갈때 그때의 가격이 정확히 들어와야해」 · 「판에 들어있으면 9시 1분가격으로 적고 판에 들어오면 들어올때 가격으로」(11-20 09:2x · 작업우선순위 경유).
    못 받은 줄은 셈에 실린 값 그대로 두고 buySrc 「목록 값」."""
    if not rows:
        return 0
    try:
        q, _ = proxy.fetch_quotes_multi(cfg, [r["code"] for r in rows])
    except Exception:
        q = {}
    ts = _now().strftime("%H:%M:%S")
    n = 0
    for r in rows:
        x = q.get(r["code"]) or {}
        v, src = x.get("price"), "현재가"
        if v and x.get("prev") and v == x["prev"] and x.get("open") and x["open"] != x["prev"]:
            # 묶음 시세 현재가가 전일 종가로 옴 · 시가는 다름 — VI 단일가 중 그렇게 왔다(11-23 큐로셀 09:01:12 21,200 · 실제 27,550 상한가 · qa 찾음)
            # 단건 시세로 한 번 더 · 그것도 같으면 쌓인 1분봉 마지막 종가 · 둘 다 없으면 목록 값
            try:
                w = (proxy.fetch_price(cfg, r["code"]) or {}).get("price")
            except Exception:
                w = None
            if w and w != x["prev"]:
                v, src = w, "현재가(단건)"
            else:
                with proxy.db_conn() as conn:
                    m = conn.execute("SELECT close FROM candles WHERE code = ? AND period = '1m' AND ts LIKE ? AND volume > 0 ORDER BY ts DESC LIMIT 1",
                                     (r["code"], _now().strftime("%Y%m%d") + "%")).fetchone()
                v, src = (m[0], "1분봉 종가(시세가 전일 종가로 옴)") if m and m[0] else (None, None)
        r["buyTs"] = ts
        if v:
            r["buy"], r["buySrc"] = v, src
            n += 1
        else:
            r["buySrc"] = "목록 값"
    return n


def _buy_wait_cut(proxy, now=None):
    """이 분(여는 시각 + 1) 전에 판에 든 줄은 「9시 1분 값」 을 기다린다(buyWait) · 그 뒤에 든 줄은 든 순간 현재가."""
    return OPEN_AT[0] * 60 + OPEN_AT[1] + late_min(proxy, now) + 1


def _buy_open_fill(proxy, b):
    """「9시 1분 값」 을 기다리는 줄(buyWait) — 여는 시각 1분봉 종가가 들어왔으면 매수가로 · 1분봉이 없는 종목은 적어 둔 개장 1분 값(px1 · 그때 현재가)으로.
    둘 다 없으면 비워 두고 기다린다 — 지금 값으로 대신 굳히지 않는다(11-20 스튜디오드래곤 · 시세의 시가 칸이 비어 09:03 값 30,800 이 굳은 일). 적은 줄 수."""
    wait = [r for r in b.get("rows") or [] if r.get("buyWait")]
    if not wait:
        return 0
    om = _open_min(proxy, b["day"], b)
    if _now().hour * 60 + _now().minute < om + 1:
        return 0
    got = _px1_of(proxy, b["day"], [r["code"] for r in wait], om)
    n = 0
    for r in wait:
        v, src = got.get(r["code"]), "1m"
        if not v:
            p1 = r.get("px1") or (r.get("pxMin") or {}).get("1") or {}
            v, src = p1.get("px"), p1.get("src")
        if v:
            r["buy"], r["buyAt"], r["buySrc"] = v, _hhmm(om + 1), "9시 1분 값" + ("" if src == "1m" else "(그때 현재가)")
            r.pop("buyWait", None)
            n += 1
    return n


_BL_SCHEMA = ("CREATE TABLE IF NOT EXISTS dt30_board_log (day TEXT NOT NULL, at TEXT NOT NULL, code TEXT NOT NULL, kind TEXT NOT NULL, "
              "PRIMARY KEY (day, at, code, kind))")   # 판에 든(in) · 빠진(out) 순간 — 더하기만(재권님 「응」 12-02 11:3x · 받은 정보 룰 11-30)


def board_log_put(proxy, day, at, ins, outs):
    """판 들고 빠짐을 dt30_board_log 에 더함 — 쓰는 서버만 · 적은 건수(못 적으면 0 · 판 셈은 안 막음)."""
    if not (ins or outs) or not proxy.marketdb.writable():
        return 0
    try:
        with proxy._db_lock, proxy.db_conn() as conn:
            conn.execute(_BL_SCHEMA)
            conn.executemany("INSERT OR IGNORE INTO dt30_board_log (day, at, code, kind) VALUES (?,?,?,?)",
                             [(day, at, c, "in") for c in sorted(ins)] + [(day, at, c, "out") for c in sorted(outs)])
        return len(ins) + len(outs)
    except Exception as e:
        print("  [단타 30] 판 들고 빠짐 못 적음 — %s" % proxy.safe_message(e, 120), flush=True)
        return 0


def board_log_get(proxy, day):
    """그날 판 들고 빠짐 — ({종목: [(「HH:MM:SS」, in|out)] 시각 순}, 못 읽은 까닭 | None). 기록이 없는 날은 빈 표(12-03 전 · 쓰는 서버가 기록을 시작하기 전)."""
    try:
        with proxy._db_lock, proxy.db_conn() as conn:
            if proxy.marketdb.writable():
                conn.execute(_BL_SCHEMA)
            got = conn.execute("SELECT code, at, kind FROM dt30_board_log WHERE day = ? ORDER BY at, kind", (day,)).fetchall()
    except Exception as e:
        return {}, type(e).__name__
    out = {}
    for c, at, k in got:
        out.setdefault(c, []).append((at, k))
    return out, None


def board_on(blog, codes_in, code, T):
    """T 순간 그 종목이 판에 들어 있었나 — True · False · None(그날 판 기록 없음 · 못 가름). 기록 전(첫 기록이 빠짐이면 들어 있던 것) · 기록이 없는 종목은 지금 판 줄이면 들어 있던 것."""
    if not blog:
        return None
    if T < min(v[0][0] for v in blog.values() if v):   # 그날 판 기록이 시작되기 전 순간 — 못 가름(12-03 은 08:03:04 부터 · 그 앞 첫 「in」 을 「판에 없었음」 으로 읽지 않게)
        return None
    ev = blog.get(code) or []
    prior = [k for a, k in ev if a <= T]
    if prior:
        return prior[-1] == "in"
    if ev:
        return ev[0][1] == "out"
    return code in codes_in


def refresh(proxy, cfg, b):
    """그날 판을 지금 들어온 값으로 다시 세운다(종목 · 칩 · 순위). 바뀐 줄 수."""
    nb = build(proxy, cfg, b["day"])                   # 빠졌던 종목도 다시 셈에 든다(「한 번 빠지면 다시 안 넣음」 없앰 · 11-20)
    drop = nb.pop("_drop", None) or {}                 # 판에서 뺀 까닭(단타 목록에 남은 종목만 · 목록에서 아예 사라지면 없음)
    _lock_keep(b["rows"], nb["rows"])                  # 굳힌 줄은 새 셈에서 빠져도 그대로(세 번 굳히기)
    old = {r["code"]: r for r in b["rows"]}
    old_out = {o["code"]: o for o in (b.get("meta") or {}).get("outRows") or []}   # 판에서 빠졌다 다시 든 종목 — 매도 기록은 빠진 줄(outRows)에 있다
    now = _now()
    nm = now.hour * 60 + now.minute
    off = late_min(proxy, now)
    opened = nm >= OPEN_AT[0] * 60 + OPEN_AT[1] + off
    hm = now.strftime("%H:%M")
    hms = now.strftime("%H:%M:%S")
    changed = 0
    for r in nb["rows"]:
        o = old.get(r["code"])
        _sub_keep(r, o, hms)                           # 하위(매수 ①~④)는 바뀌어도 앞 것을 남기고 붙은 시각을 적는다
        if o is None and r["code"] in old_out:         # 다시 든 줄은 「팔 때」 기록만 빠진 줄에서 옮긴다 — 안 옮기면 같은 종목 「팔 때」 가 또 감
            for k in SELL_KEEP:                        # (11-26 RFHIC 09:24 · 09:41 빠졌다 다시 들어 세 통 · 재권님 「응」 12:0x)
                if k in old_out[r["code"]]:
                    r.setdefault(k, old_out[r["code"]][k])
        if o is not None:
            for k, v in o.items():                     # 다시 세어도 그 줄에 적어 둔 것(팔 때 sell · N분 값 pxMin · 프리장 nx 등)은 옮긴다 — 새 셈이 내는 칸만 새 값
                r.setdefault(k, v)                     # (qa 걸림 11-20 — sell 이 지워져 같은 종목 「팔 때」 가 여러 통 · tgTop 이 빈칸)
            r["chipAt"] = dict(r.get("chipAt") or {}, **{c: t for c, t in (o.get("chipAt") or {}).items() if c in r["chips"]})   # 앞에 붙어 있던 칩은 그 시각 그대로 · 빠진 칩은 지움
            for k in ("px1", "flow", "flowNow"):
                if k in o:
                    r[k] = o[k]                        # 다시 세도 적어 둔 09:01 값 · 수급은 그대로
        if o is not None and o.get("buyWait") and opened:
            # 9시 1분 전에 든 종목 — 매수가는 「9시 1분 값」(_buy_open_fill · 여는 시각 1분봉 종가) · 못 받았으면 비우고 기다림(다음 바퀴 · 굳힌 뒤에도)
            # 전에는 시세의 시가 → 없으면 「지금 값」 으로 굳혔다 — 11-20 스튜디오드래곤 시가 칸이 비어 09:03 값 30,800 이 매수가로 굳음 · 재권님 「판에 들어있으면 9시 1분가격으로」
            r["px"], r["pxSrc"] = o["px"], o["pxSrc"]
            r["buy"], r["buyWait"] = None, True
            r.pop("buySrc", None)
            changed += o.get("rank") != r["rank"] or o.get("chips") != r["chips"]
        elif o is not None:
            r["buy"], r["pct"], r["px"], r["pxSrc"] = o["buy"], o["pct"], o["px"], o["pxSrc"]
            r["buyAt"] = o.get("buyAt") or b.get("buyAt")
            for k in ("buyWait", "buySrc"):
                if k in o:
                    r[k] = o[k]
            if o.get("rank") != r["rank"] or o.get("chips") != r["chips"]:
                changed += 1
        else:
            r["buyAt"] = hm
            changed += 1
    if opened:
        fresh = [r for r in nb["rows"] if r["code"] not in old and not r.get("buyWait")]
        if nm < _buy_wait_cut(proxy, now):
            for r in fresh:                            # 여는 시각 그 분에 든 줄 — 9시 1분 값을 기다린다
                r["buy"], r["buyWait"] = None, True
        else:
            _buy_now(proxy, cfg, fresh)
    changed += len(set(old) - {r["code"] for r in nb["rows"]})
    _new = {r["code"] for r in nb["rows"]}
    board_log_put(proxy, b["day"], hms, _new - set(old), set(old) - _new)   # 판에 든 · 빠진 순간 기록(더하기만)
    if opened:
        _buy_open_fill(proxy, nb)
    gone = list(b["meta"].get("gone") or []) + _gone(b["rows"], nb["rows"], hm)   # 빠진 칩 · 종목을 그 시각과 함께 쌓는다(meta.gone)
    have = {r["code"] for r in nb["rows"]}
    outs = {o["code"]: o for o in b["meta"].get("outRows") or [] if o["code"] not in have}   # 다시 든 종목은 뺀다
    for o in b["rows"]:                                # 판에서 빠진 종목은 판 줄이 아니라 meta.outRows 에 그대로 둔다 — 칩 시각 · 산 차례 · 승률이 남게
        if o["code"] not in have:                      # (재권님 「칩이 들어오는 순서를 기억하고 칩의 개수를 조절하면 순위가 소팅되어야함」 11-23 19:3x · 개념정의 덧 ⑥ —
            outs[o["code"]] = dict(o, out=True, outAt=hm, rank=None, outWhy=out_why(o, drop.get(o["code"]), nb["meta"].get("minChips")))   #  판 줄을 도는 곳(수급 · 알림 · 매도 신호 · 차례)은 안 건드림 · 읽는 곳은 buy930_fill · 승률 표 둘)
    b["rows"] = nb["rows"]
    if b.get("times") != nb["times"] and not any(o.get("px") for o in old.values()):
        b["times"] = nb["times"]                       # 값 적는 시각 — 아직 한 칸도 안 적었으면 지금 셈(늦게 여는 날 뒤로 민 시각)으로 · 적기 시작했으면 그대로
    late = b["meta"].get("late") or {}
    keep = {k: v for k, v in (b.get("meta") or {}).items() if k not in nb["meta"]}   # 판에 적어 둔 칸(tgTop · tgTopAt · sellHi · sellChk · px1At · nx…)은 다시 세어도 그대로
    b["meta"] = dict(nb["meta"], late=late, rescanAt=hm, gone=gone)
    for k, v in keep.items():
        b["meta"].setdefault(k, v)
    b["meta"].pop("out", None)                         # 옛 「다시 안 넣음」 목록은 안 옮긴다(규칙 없앰 11-20)
    b["meta"]["outRows"] = list(outs.values())
    _out_why_back(proxy, b)                            # 까닭을 적기 전(11-30 13:4x 앞)에 빠진 줄 — 칩 기록으로 한 번 채움
    _lock_order(b)
    return changed + len(_lock_due(b, nm))            # 굳힌 바퀴는 바뀐 것으로 센다 — 안 세면 저장 안 돼 다음 바퀴에 다시 고름(개념정의 덧 11-20)


def _bar_close(proxy, day, code, hhmm):
    """hhmm 에 끝난 5분봉 종가 — DB 에 있고(오늘이면) 그 봉을 끝난 뒤 받았을 때만."""
    m = int(hhmm[:2]) * 60 + int(hhmm[2:])
    ts = day + "%02d%02d" % divmod(m - BAR_MIN, 60)
    if day == proxy._minutes_trade_day():
        fresh = proxy._minutes_fresh_upto(code)
        if fresh is None or fresh < m:
            return None
    with proxy._db_lock, proxy.db_conn() as conn:
        r = conn.execute("SELECT close FROM candles WHERE period = '5m' AND code = ? AND ts = ?", (code, ts)).fetchone()
    return r[0] if r else None


class LoadFail(Exception):
    """판 DB 를 못 읽음 — 「판 없음」 이 아님(새 판으로 덮지 않게 · 단타 리뷰 ② 11-26)."""


def _load(proxy, day, strict=False):
    """(판, 저장 시각) | None(그날 판 없음). DB 를 못 읽으면 strict 면 LoadFail · 아니면 None(읽기만 하는 자리 — 건너뜀).
    판을 새로 짓거나 덮는 자리(장중 고리 · 되채우기)는 strict — 못 읽음을 「판 없음」 으로 읽어 tgTop · 매도 기록을 덮고 알림이 다시 나가지 않게(단타 리뷰 ② 11-26)."""
    try:
        with proxy.db_conn() as conn:
            got = conn.execute("SELECT board, saved_at FROM dt30 WHERE day = ?", (day,)).fetchone()
    except Exception as e:
        if strict:
            raise LoadFail("%s 판 못 읽음 — %s" % (day, type(e).__name__))
        print("  [단타 30] %s 판 못 읽음 — %s" % (day, type(e).__name__), flush=True)
        return None
    if not got:
        return None
    b = json.loads(got[0])
    return b, got[1]                                   # 시간 창(apply_windows)은 걷음 — 읽을 때 바꾼 산 값 · 든 시각이 _store 로 굳지 않게(qa 덧 11-23 · 사는 셈은 buy930_fill 한 곳)


def _store(proxy, b):
    with proxy._db_lock, proxy.db_conn() as conn:
        conn.execute(_SCHEMA)
        conn.execute("INSERT OR REPLACE INTO dt30 (day, saved_at, board) VALUES (?,?,?)",
                     (b["day"], _now().strftime("%H:%M:%S"), json.dumps(b, ensure_ascii=False)))
        # 지난 판 지우기 — 보관 정리 끔 — 받은 정보는 더하기만(재권님 「지우는것도 절대 안된다」 · 「이건 고쳐」 11-30 16:1x · CLAUDE.md 「서버는 받은 정보를 더하기만 한다」)


NOW_OK_MIN = 10              # 5분봉이 없을 때 현재가로 갈음해도 되는 늦음(분) — 넘으면 그 칸은 「없음」(null)


FLOW_NOW_SEC = 60             # 그날 판 줄의 수급 「지금 값」 다시 받는 간격(초) — 처음 5분(묶음 ③ · 11-18) → 1분(재권님 안 「외국계 · 프로그램 처음 순매수 시각을 1분마다」 「응」 11-23 18:4x · 어림 초당 1건 남짓)
FLOW_WORKERS = 4              # 수급 받기를 겹쳐 묻는 수 — 초당 한도는 kis_get 이 지킨다


def flows(proxy, cfg, codes):
    """종목마다 수급 넷 — {code: {ff, pg, fr, inst, at}} · 못 받은 칸은 null(0 아님).
    ff 외국계 창구 순매수(주 · 거래소 창구) · pg 프로그램 순매수(원 · 통합) · fr · inst 외국인 · 기관 장중 추정가집계 순매수(주 · 최신 입력).
    받는 함수는 큰 차트 바닥 줄 · 「매수」 칩이 쓰는 것 그대로(fetch_investor_member · _program_net_today · fetch_investor_estimate) — 새 받는 길 없음."""
    from concurrent.futures import ThreadPoolExecutor
    at = _now().strftime("%H:%M")

    def one(c):
        out = {"ff": None, "pg": None, "fr": None, "inst": None, "at": at}
        try:
            out["ff"] = ((proxy.fetch_investor_member(cfg, c) or {}).get("foreignFirms") or {}).get("net")
        except Exception:
            pass
        try:
            out["pg"] = proxy._program_net_today(cfg, c)
        except Exception:
            pass
        try:
            lt = (proxy.fetch_investor_estimate(cfg, c) or {}).get("latest") or {}
            out["fr"], out["inst"] = lt.get("foreign"), lt.get("inst")
        except Exception:
            pass
        return c, out
    with ThreadPoolExecutor(FLOW_WORKERS) as ex:
        return dict(ex.map(one, codes))


def track(proxy, cfg, b, hhmm, late):
    """그 시각 값을 적는다 — 5분봉 종가가 없으면 그때 현재가(늦음이 NOW_OK_MIN 분 안일 때만 · 넘으면 null)."""
    need = [r["code"] for r in b["rows"] if hhmm not in r["px"]]
    now_p = {}
    for r in b["rows"]:
        if r["code"] not in need:
            continue
        v = _bar_close(proxy, b["day"], r["code"], hhmm)
        if v is not None:
            r["px"][hhmm], r["pxSrc"][hhmm] = v, "5m"
    left = [r["code"] for r in b["rows"] if hhmm not in r["px"]]
    if left and late > NOW_OK_MIN:
        for r in b["rows"]:
            if hhmm not in r["px"]:
                r["px"][hhmm], r["pxSrc"][hhmm] = None, "none"
    elif left:
        now_p, _ = proxy.fetch_quotes_multi(cfg, left)
        for r in b["rows"]:
            p = (now_p.get(r["code"]) or {}).get("price")
            if hhmm not in r["px"] and p is not None:
                r["px"][hhmm], r["pxSrc"][hhmm] = p, "now"
    # 수급 — 30분 칸마다 그때 값을 적어 굳힌다(묶음 ③). 지난 시각 값은 다시 못 받으므로 늦음이 NOW_OK_MIN 분을 넘으면 null(못 잼)
    fneed = [r["code"] for r in b["rows"] if hhmm not in (r.get("flow") or {})]
    if fneed:
        got = flows(proxy, cfg, fneed) if late <= NOW_OK_MIN else {}
        for r in b["rows"]:
            if r["code"] in fneed:
                r.setdefault("flow", {})[hhmm] = got.get(r["code"])


# ---------------------------------------------------------------- 지난 날 되채우기
# 재권님 「관심을 제외하고 지난 20일의 정보가 필요해 가져올수 있는곳 찾아서 가져와줘」(18:0x) → 「지난 30일 데이터도 적용해서 넣어놔」(19:3x).
# 개발 DB 에 쌓인 것으로 그날 09:06 판을 다시 센다 — VI 만 KIS 에 묻는다. 다시 센 날은 meta.rebuilt true · missing(못 센 칩) · approx(어림한 칩).
#   관심 · 수급  그날 09:01 직전 관심 목록 문서(보드 문서 저장 기록 · watch_at)로 오늘 판과 같게 센다 — meta.watchSrc 「기록」
#              (재권님 「투자 전략 단타안에 관심도 넣어주고 룰도 넣어줘」 11-12 → 안 「응」) · 시가총액은 지금 값
#              기록이 없는 날(2026-10-26 전)은 관심 「못 받음」 · 수급은 앞 거래일 auto_watch_day 값에 **지금** 수급 룰을 댄 어림 — meta.watchSrc 「없음」
#   프리장     그날 pre_flow.PRE_OPEN~PRE_CLOSE 5분봉(끝 봉 빼고) 거래대금(종가 × 거래량)과 마지막 봉 종가 ÷ 앞 거래일 종가 등락률로 pre_flow.pick(오른 것 중 거래대금 큰 순) — 어림
#   VI·급등    급등 — 09:00 ~ BUY_LATE(09:35) 봉 고가가 앞 거래일 종가보다 intraday_alerts.SURGE_PCT % 이상 · VI — KIS 「VI 현황」(날짜 · 종목) 에서 09:00~BUY_LATE 발동
#              (VI_PROBE_PCT % 넘게 오른 종목만 묻는다 · QUIET 밖에서만 돈다)
#   매수       앞 거래일 확정치(investor_daily) 외국인 · 기관 둘 다 순매수인 종목 중 합 상위 JOINT_TOP — 장중 가집계가 없어 어림 · 하위 칸 없음
#   초반상승   09:00 봉 (종가 − 시가) ÷ 시가 ≥ open_rise.RISE_PCT · 시가총액 cap_min_eok() 이상(라이브와 같은 셈)
#   장외       09:06 에는 비어 있다(라이브와 같다)
#   볼린저     그날 09:06 전에 보낸 바닥 신호(signal_sent) — 칩 이름만
#   매수가     09:05 봉 시가(09:06 값에 가장 가까운 쌓인 값) · pct 는 앞 거래일 종가 대비 · 현재상승은 그 값이 09:00 시가보다 now_rise_pct() 이상
#   시가총액 · 섹터 · 시장은 지금 값이다(그날 값 기록이 없다)
# 5분봉이 쌓인 종목은 순위 목록(코스피 200 · 코스닥 150) 둘레뿐이다 — 그 밖 종목은 칩에 못 든다
PAST_FROZEN = True            # 지난 판은 있으면 다시 짓거나 덮지 않는다 — 없는 날만 새로 짓는다(룰 지문 · 문턱 · 공식 판이 바뀌어도) · 재권님 「서버가 그날그날 내려받는 정보는 … 수정되면 안된다 … 지우는것도 절대 안된다」(11-30 16:0x) · 「어제저녁이랑 셈이 같아야해」(12-01 08:4x — 11-30 21:35~21:47 지난 판 통째 다시 지어 덮어 달 합계가 바뀜) · 셈은 읽을 때 그때 룰 탭 값으로
BACKFILL_DAYS = 30            # 되채울 거래일 수 — 「지난 30일」 · 보관(DAYS_KEEP)과 갈랐다(11-20 — 보관을 1년으로 늘려도 지난 날 되채움이 한꺼번에 250일로 늘어 KIS 를 몰아 쓰지 않게)
JOINT_TOP = 30                # 「매수」 어림 — 외 · 기 순매수 합 상위 몇
VI_PROBE_PCT = 3.0            # 지난 날 VI 를 KIS 에 물을 종목 — 09:00 · 09:05 봉 고가가 앞 거래일 종가보다 이 % 이상(동적 VI 가장 낮은 문턱 · 코스피200 3%)
QUIET = ((7, 30), (20, 10))   # 되채우기(VI 를 KIS 에 묻는다)를 안 하는 때 — 장 전 · 장중 · 넥장(20:00)까지 KIS 몫을 안 쓴다
VI_WORKERS = 6                # VI 를 겹쳐 묻는 수
DAY_IX = "CAST(substr(ts, 1, 8) AS INTEGER) = ?"   # 그날 봉만 묻는 조건(값은 int(날)) — 서버 색인 idx_candles_day(kis_proxy SCHEMA)를 이 식으로만 탄다
                              # 종목 없이 그날 5분봉 전부를 묻는 다시 짓기 물음에만 붙인다 — 종목을 넣은 물음은 옛 색인 그대로(qa 11-30 21:0x 찾음 ·
                              # 식 없는 (기간 · 시각) 색인은 종목 물음까지 가져가 판 첫 짓기가 느려졌다 — 재권님 「응 해」 20:4x)
                              # 식을 CAST 로 감싼 까닭 — 다른 물음이 쓰는 「substr(ts, 1, 8)」 그대로면 종목을 준 물음도 이 색인을 골라 오늘 판이 3초 → 8초(사본 잼 21:1x)
# 서버가 뜨면 QUIET 와 상관없이 이번 주(월요일부터 어제까지) 거래일을 먼저 채운다 — 재권님 「어제랑 어그제라도 먼저 넣어노라고해」 → 「이번주꺼만 넣어줘」(11-12 08:4x) · 하루 VI 묻기 150번 남짓 · 사본 DB 로 두 날 65초
RECENT_SKIP = ((7, 59), (8, 3))  # 그래도 이때는 미룬다 — BUY_AT 굳힘이 밀리지 않게


def _trade_days(proxy, before, n):
    with proxy.db_conn() as conn:
        return [d for (d,) in conn.execute(
            "SELECT DISTINCT day FROM auto_watch_day WHERE day < ? ORDER BY day DESC LIMIT ?", (before, n + 1))]


PAST_VOL_UNTIL = (10, 30)    # 지난 날 거래비율 · 거래비율급증 칩을 보는 창 끝 — 재권님 「응 만들어 10시 반까지 만들어」(11-23 12:1x) · 지금 판이 다시 세는 끝(BUY_LATE)과 같다


def past_vol_chip(proxy, day, prev, bars, cap, small, put):
    """지난 날 「거래비율」 · 「거래비율급증」 칩 — 09:00 부터 PAST_VOL_UNTIL 까지 5분봉 끝마다 누적으로 센다 · 칩마다 따로 · 처음 넘은 봉 끝 시각을 volAt 에(둘 중 이른 것).
        거래비율급증  그날 누적 거래량 ÷ 앞 거래일 같은 시각까지 누적 × 100 ≥ 칩 룰 거래비율급증.turnPrevPct — 거래 비율 비를 거래량 비로 어림(라이브 5m 셈과 같은 어림)
                     (앞 날 5분봉이 없거나 그 시각까지 한 칸이라도 빠졌으면 그 칸 못 잼 — 0 아님)
        거래비율      그날 누적 거래대금(5분봉 종가 × 거래량 어림) ÷ (풀린 주식수 × 그 봉 종가) × 100 ≥ 칩 룰 거래비율.turnPct(turnover.calc 셈)
               풀린 주식수는 **지금** 값(company_profile.floats · 그날 값은 안 쌓였다) — 어림 · 없으면 그 칸 못 잼
        대상   감시 목록(시가총액 있음 · 문턱 이상) — 라이브(vol_chip)와 같은 가름
    재권님 「거래량 급증은 지난데이터들을 기반으로 뽑아낼수 있지않나?」 → 안에 「응 만들어 10시 반까지 만들어」(11-23 12:1x).
    → {code: 「HH:MM」} · 문턱을 못 읽으면 None(못 셈)."""
    import chip_rules, company_profile, turnover
    try:
        t_pct, p_pct = float(chip_rules.get("거래비율", "turnPct")), float(chip_rules.get("거래비율급증", "turnPrevPct"))
    except Exception:
        return None
    end = PAST_VOL_UNTIL[0] * 60 + PAST_VOL_UNTIL[1] - BAR_MIN
    o_d = OPEN_AT[0] * 60 + OPEN_AT[1] + late_min(proxy, day=day)
    o_p = OPEN_AT[0] * 60 + OPEN_AT[1] + late_min(proxy, day=prev)    # 「같은 시각」 은 연 뒤 같은 분 — 늦게 연 날(수능)과 견줄 때 어긋나지 않게(11-20 이 앞 날 11-19 10:00 개장과 견주어 528종목이 한꺼번에 걸렸다)
    hm = lambda m: "%02d%02d" % divmod(m, 60)
    slots = [(hm(m), hm(m - o_d + o_p)) for m in range(o_d, end + 1, BAR_MIN)]   # (그날 봉, 앞 날 같은 분 봉)
    if not slots:
        return {}
    pvol = {}
    with proxy.db_conn() as conn:
        for code, ts, v in conn.execute("SELECT code, ts, volume FROM candles WHERE period = '5m' AND " + DAY_IX + " AND ts >= ? AND ts <= ?",
                                        (int(prev), prev + slots[0][1], prev + slots[-1][1])):
            pvol.setdefault(code, {})[ts[8:12]] = v   # 거래량 빈 봉은 None 그대로 — 아래에서 「빠진 칸」(pgap)으로(0주로 더하면 분모가 작아져 헐겁게 걸림 · 단타 리뷰 ② 11-30)
    try:
        fl = company_profile.floats()
    except Exception:
        fl = {}
    out = {}
    for code, d in bars.items():
        if cap.get(code) is None or small(code):
            continue
        vc = val = pc = 0
        got = set()
        pd = pvol.get(code)
        pgap = False                                   # 앞 날 같은 분 봉이 하나라도 빠졌으면 그 뒤 「전일」 은 못 잼 — 빠진 칸을 0주로 더하면 분모가 작아져 헐겁게 걸린다(개념정의 검수 덧 11-23)
        for hm, phm in slots:
            b = d.get(hm)
            if b:
                vc += b[3] or 0
                val += (b[2] or 0) * (b[3] or 0)
            if pd:
                if pd.get(phm) is not None:
                    pc += pd[phm]
                else:
                    pgap = True                        # 봉이 없거나 거래량이 빈 봉
            at = "%02d:%02d" % divmod(int(hm[:2]) * 60 + int(hm[2:]) + BAR_MIN, 60)
            if "거래비율급증" not in got and pd and not pgap and pc > 0 and vc / pc * 100 >= p_pct:
                got.add("거래비율급증")
                out.setdefault(code, at)
                put(code, "거래비율급증", volAt=out[code], vat=at)   # vat — 이 칩이 넘은 시각(volAt 은 두 칩 중 이른 것 · 칩마다 든 시각이 비던 것 11-27)
            _c, turn = turnover.calc(b[2] if b else None, val, fl.get(code))
            if "거래비율" not in got and turn is not None and turn >= t_pct:
                got.add("거래비율")
                out.setdefault(code, at)
                put(code, "거래비율", volAt=out[code], vat=at)
            if len(got) == 2:
                break
    return out


VOL_CHIPS = ("거래비율", "거래비율급증")
VOL_MARK = "volChips3"         # 판 meta 표시 — 두 칩을 붙여 본 판(같은 판을 두 번 안 셈) · 3 — 칩마다 든 시각을 채우려 한 번 다시(11-27 · 2 는 칩마다 시각을 안 남김)
CF_MARK = "chipFirst1"         # 판 meta 표시 — 지난 판 칩 처음 시각을 표(chip_first)에 채워 본 판


def _vol_put(b, code, chip, at):
    """굳힌 판의 그 줄에만 칩을 붙인다 — 새 종목 · 차례 · 매수가는 안 건드린다(재권님 「굳히기 개념을 다시 정의했으니 적용해도 상관없지 않아?」 11-23 16:4x ·
    굳힘은 종목 · 매수가 · 차례를 고정하고 칩 · 거래 값은 뒤에 붙는 정보). 붙였으면 True."""
    for r in b.get("rows") or []:
        if r.get("code") == code:
            if chip in r.get("chips") or []:
                if at and not (r.get("chipAt") or {}).get(chip):
                    r.setdefault("chipAt", {})[chip] = at   # 붙어 있는데 시각이 빈 칩 — 시각만 채움(다시 지은 판 · 11-27)
                    return True
                return False
            r.setdefault("chips", []).append(chip)
            r.setdefault("chipAt", {}).setdefault(chip, at)
            return True
    return False


def vol_live_attach(proxy, cfg, b):
    """그날 판 줄에 「거래비율」 · 「거래비율급증」 을 값이 나오는 대로 붙인다(굳힌 뒤 · 닫힌 뒤도 그날 안이면) — 재권님 「데이터 받는대로 단타에 적용이 되어야 할거같은데」(11-23 16:4x).
    시각은 판이 처음 본 때(chipAt). 붙인 수."""
    import vol_chip
    try:
        vb, _ = vol_chip.hits(proxy, cfg)
    except Exception:
        return 0
    at = _now().strftime("%H:%M")
    n = sum(_vol_put(b, r.get("code"), c, at) for r in vb.get("rows") or [] for c in r.get("chips") or [])
    if n:
        b["meta"]["missing"] = [c for c in b["meta"].get("missing") or [] if c not in VOL_CHIPS]
    return n


def vol_past_attach(proxy, day, b):
    """지난 판(라이브로 굳혀 두 칩이 없던 날) 줄에 쌓인 5분봉으로 두 칩을 붙인다 — PAST_VOL_UNTIL 까지 · past_vol_chip 과 같은 셈 · 판 순서 그대로.
    앞 거래일이 없으면 None(못 셈 · 표시 안 남김) · 붙인 수."""
    import dart
    prev = (_trade_days(proxy, day, 1) or [None])[0]
    if not prev:
        return None
    cap = {r["stock_code"]: r["market_cap"] for r in dart.universe_rows_on(day)}   # 그날 전일 종가 기준(11-30)
    for r in b.get("rows") or []:
        cap.setdefault(r.get("code"), r.get("cap"))   # 감시 목록에서 빠진 종목도 판 줄에 적힌 시가총액으로(판 줄만 보므로 문턱은 안 다시 봄)
    codes = {r.get("code") for r in b.get("rows") or []}
    with proxy.db_conn() as conn:
        bars = {}
        for code, ts, o, h, c, v in conn.execute(
                "SELECT code, ts, open, high, close, volume FROM candles WHERE period = '5m' AND " + DAY_IX + " AND ts >= ? AND ts <= ?",
                (int(day), day + "0800", day + "1400")):
            if code in codes:
                bars.setdefault(code, {})[ts[8:12]] = (o, h, c, v)
    if not bars:
        return None
    n = [0]
    for r in b.get("rows") or []:                     # 옛 이름 「거래량급증」(11-23 낮 몇 시간) — 두 칩으로 갈음하므로 걷는다(개념정의 덧 ③)
        if "거래량급증" in (r.get("chips") or []):
            r["chips"] = [c for c in r["chips"] if c != "거래량급증"]
            (r.get("subs") or {}).pop("거래량급증", None)
            (r.get("chipAt") or {}).pop("거래량급증", None)

    def put(code, chip, sub=None, volAt=None, vat=None, **kw):
        n[0] += _vol_put(b, code, chip, vat or volAt)

    if past_vol_chip(proxy, day, prev, bars, cap, lambda c: False, put) is None:
        return None
    b["meta"][VOL_MARK] = _now().strftime("%Y-%m-%d %H:%M")
    ap = b["meta"].setdefault("approx", [])
    for c in VOL_CHIPS:
        if c not in ap:
            ap.append(c)                               # 풀린 주식수는 지금 값 · 거래대금은 5분봉 종가 × 거래량 어림 · 전날 대비는 거래량 비
    return n[0]


def vol_past_sweep(proxy, today):
    """남긴 판(지난 판 · 닫힌 오늘 판) 중 두 칩을 안 붙여 본 날을 한 번씩 — 붙인 날 수."""
    k = 0
    for d in days(proxy):
        if d > today:
            continue
        if PAST_FROZEN and d < today:
            continue                                   # 있는 지난 판은 그대로(PAST_FROZEN · 12-01)
        got = _load(proxy, d)
        if not got or (d == today and not got[0].get("closed")):
            continue                                   # 오늘 판은 닫힌 뒤(14:00 칸) 한 번 — 10:30 까지 쌓인 봉으로 칩 시각을 채우고, 그 뒤는 vol_live_attach 가 나오는 대로
        b = got[0]
        m = b.get("meta") or {}
        did = False
        if VOL_MARK not in m and vol_past_attach(proxy, d, b) is not None:
            did = True
            if CF_MARK in m and d < today:
                chip_first_backfill(proxy, d, b)       # 시각을 새로 채웠으면 칩 처음 시각 표에도(11-27)
        if CF_MARK not in m and d < today:             # 지난 판 칩 처음 시각(셀 수 있는 것만 · 11-23 「응」) — 표에 남기고 판에 표시
            chip_first_backfill(proxy, d, b)
            b.setdefault("meta", {})[CF_MARK] = _now().strftime("%Y-%m-%d %H:%M")
            did = True
        if did:
            _store(proxy, b)
            k += 1
    return k


def _vi_day_get(proxy, day, codes):
    """쌓인 VI → {code: [(「HHMMSS」, 발동가 | None) …] 시각 순} · 그날 받아 둔 기록이 없으면(vi_day_meta 에 그날 없음 · 표 없음 · 못 읽음) None.
    vi_days.py 가 날마다 KIS 「VI 현황」 을 받아 vi_day 에 쌓는다 — 지난 판 다시 짓기는 이것을 읽고 증권사에 다시 묻지 않는다."""
    try:
        with proxy.db_conn() as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'vi_day_meta'").fetchone():
                return None
            if not conn.execute("SELECT 1 FROM vi_day_meta WHERE day = ? AND error IS NULL", (day,)).fetchone():
                return None
            out = {}
            if codes:
                for c, at, px, up in conn.execute("SELECT code, at, price, up FROM vi_day WHERE day = ? AND code IN (%s) ORDER BY at" % ",".join("?" * len(codes)),
                                                  [day] + list(codes)).fetchall():
                    out.setdefault(c, []).append((str(at or "").strip().zfill(6), float(px) if px else None, None if up is None else bool(up)))
            return out
    except Exception:
        return None


def _vi_events_get(proxy, day, codes):
    """장중 VI 기록(vi_events — intraday_alerts 가 정규장 동안 쌓음) → {code: [「HHMMSS」 …] 시각 순} · 못 읽으면 {}."""
    try:
        with proxy.db_conn() as conn:
            if not codes or not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'vi_events'").fetchone():
                return {}
            out = {}
            for c, at in conn.execute("SELECT code, at FROM vi_events WHERE day = ? AND code IN (%s) ORDER BY at" % ",".join("?" * len(codes)),
                                      [day] + list(codes)).fetchall():
                out.setdefault(c, []).append(str(at or "").replace(":", "").strip().zfill(6)[:6])
            return out
    except Exception:
        return {}


_VA_SCHEMA = "CREATE TABLE IF NOT EXISTS dt30_vi_asked (day TEXT, code TEXT, at TEXT, n INTEGER, PRIMARY KEY (day, code))"   # 지난 판 다시 짓기가 KIS 에 VI 를 물어 둔 종목 — 답이 0건이어도 적어 다시 안 물음(더하기만)


def _vi_asked(proxy, day):
    """그날 VI 를 이미 물어 둔 종목 집합 — 표가 없거나 못 읽으면 빈 집합(그때는 쌓인 기록에 없는 종목을 물음)."""
    try:
        with proxy.db_conn() as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dt30_vi_asked'").fetchone():
                return set()
            return {r[0] for r in conn.execute("SELECT code FROM dt30_vi_asked WHERE day = ?", (day,)).fetchall()}
    except Exception:
        return set()


def _vi_keep(proxy, day, code, out):
    """다시 짓기가 KIS 에 물은 VI 답을 vi_day 에 더하고(vi_days._put 한 셈 · 쌓기만 표) 물어 둔 종목에 적는다 — 쓰는 서버만 · 못 쓰면 다음에 또 물음."""
    try:
        if not proxy.marketdb.writable():
            return
        import vi_days
        reg = vi_days._reg_of(proxy, day)
        with proxy._db_lock, proxy.db_conn() as conn:
            n = sum(vi_days._put(conn, day, r, reg) for r in out or [])
            conn.execute(_VA_SCHEMA)
            conn.execute("INSERT OR IGNORE INTO dt30_vi_asked (day, code, at, n) VALUES (?,?,?,?)", (day, code, _now().strftime("%Y-%m-%d %H:%M:%S"), n))
    except Exception as e:
        print("  [단타 30] 물은 VI 못 쌓음 %s %s — %s" % (day, code, type(e).__name__), flush=True)


def rebuild(proxy, day, prev, cfg=None):
    """day 의 09:06 판을 쌓인 값으로 다시 센다(prev = 앞 거래일). 5분봉이 없으면 None. cfg 를 주면 VI 를 KIS 에서 받는다."""
    import auto_watch, company_profile, dart, intraday_alerts, market_hours, open_rise, pre_flow
    uni = dart.universe_rows_on(day)                   # 그날 전일 종가 기준(11-30)
    cap = {r["stock_code"]: r["market_cap"] for r in uni}
    if not cap:
        return None                                    # 감시 목록을 못 읽으면 다시 짓지 않는다 — 다 「시총 모름」 으로 빠진 빈 판이 allRows 로 굳지 않게(개념정의 덧 11-23)
    mkt = {r["stock_code"]: r["market"] for r in uni}
    small = lambda c: cap.get(c) is not None and cap[c] < cap_min_eok()
    off = late_min(proxy, day=day)                     # 그날 늦게 열었으면(수능 10:00) 봉 시각 · 시각 칸 · VI 창을 그만큼 뒤로 — 장중 판과 같게
    S = lambda hm: "%02d%02d" % _sh((int(hm[:2]), int(hm[2:])), off)   # (재권님 「이건 값을 왜 못가져오는데?」 11-19 판 → 「응 그렇게 해」 11-24 09:5x)
    with proxy.db_conn() as conn:
        bars = {}
        for code, ts, o, h, c, v in conn.execute(
                "SELECT code, ts, open, high, close, volume FROM candles WHERE period = '5m' AND " + DAY_IX + " AND ts >= ? AND ts <= ?",
                (int(day), day + "0800", day + S("1400"))):
            bars.setdefault(code, {})[ts[8:12]] = (o, h, c, v)
        if not any(S("0900") in b for b in bars.values()):
            return None
        pv = {r[0]: r for r in conn.execute("SELECT code, name, close, pct, vol FROM auto_watch_day WHERE day = ?", (prev,))}
        pbar = {}                                          # 앞 거래일 종가를 auto_watch_day 에 없는 종목(대상 밖 작은 종목 · VI 가 잦다)은 앞 날 정규장 끝(market_hours.REG_CLOSE)까지 끝난 마지막 5분봉 종가로
        rc = int(market_hours.REG_CLOSE[:2]) * 60 + int(market_hours.REG_CLOSE[2:])
        for code, ts, c in conn.execute("SELECT code, ts, close FROM candles WHERE period = '5m' AND " + DAY_IX + " AND ts >= ? AND ts < ? ORDER BY ts",
                                        (int(prev), prev + "%02d%02d" % divmod(rc - 30, 60), prev + market_hours.REG_CLOSE)):
            if c:
                pbar[code] = c
        inv = conn.execute("SELECT code, row FROM investor_daily WHERE date = ?", (prev,)).fetchall()
        bb = [r[0] for r in conn.execute("SELECT DISTINCT code FROM signal_sent WHERE day = ? AND ts <= ?",
                                         (day, int(day + S("0906"))))]
    base_of = lambda c: (pv.get(c) or (None, None, None))[2] or pbar.get(c)
    approx_base = {"급등": 0, "VI": 0}    # 앞 거래일 종가 — 없으면 앞 날 마지막 정규장 5분봉 종가(어림)
    names = {c: (r[1] or "") for c, r in pv.items()}
    names.update({r["stock_code"]: r["name"] for r in uni})
    hit, missing, approx = {}, [] if cfg else ["VI"], ["프리장", "매수"]

    def put(code, chip, sub=None, **kw):
        g = hit.setdefault(code, {"name": names.get(code, ""), "chips": set(), "subs": {}})
        g["chips"].add(chip)
        vat = kw.pop("vat", None)
        if vat:
            g.setdefault("chipAtOf", {}).setdefault(chip, vat)   # 칩마다 처음 넘은 시각 — 줄 chipAt 으로(chip_first 가 읽음 · 11-27)
        g.update(kw)
        if sub and sub not in g["subs"].setdefault(chip, []):
            g["subs"][chip].append(sub)

    watch_src = "지금 룰"                                  # 관심 — 하트(손으로 담은 것)는 빼고 앞 거래일 장 마감 값에 지금 자동 관심 룰(11-25 재권님 「1. 관심은 지금룰로만 적용한다」 → 개발2 창 「응 그렇게 해」)
    try:                                                   # 그날 장중 실시간 넣기(상위 ADD_TOP)는 쌓지 않아 다시 못 셈 — approx 「관심」 · meta note
        approx.append("관심")
        live = {"day": prev, "frac": 1, "at": "", "got": {c: {"name": r[1], "close": r[2], "pct": r[3], "vol": r[4]} for c, r in pv.items()}}
        res = auto_watch.compute(proxy, live=live, us_before=day)    # 미국 섹터 조건은 판 날 아침에 본 미국장(판 날 앞 마지막 미국 일봉) — 섹터 룰 뜻이 「어젯밤 미국」 (qa 11-25)
        if not res.get("ready"):
            raise ValueError("관심 룰 못 읽음")             # 룰을 못 읽으면 「없음」 이 아니라 「못 셈」
        for r in res.get("picked") or []:
            if not r.get("nearHighOnly"):                  # 조건 밖인데 신고가 부근이라 더 붙은 종목은 관심 목록에 안 넣는다(auto_watch.apply_watch 와 같게)
                put(r["code"], "관심")
    except Exception:
        missing.append("관심")
    p0, p1 = "%02d%02d" % pre_flow.PRE_OPEN, "%02d%02d" % pre_flow.PRE_CLOSE     # 프리장 창 — 서버 값 한 곳 · 끝 봉(08:50~)은 프리장 밖(day_top_fill 과 같게)
    amt = {c: sum((b[2] or 0) * (b[3] or 0) for hm, b in d.items() if p0 <= hm < p1) for c, d in bars.items()}
    items = []
    for c, a in amt.items():                               # 프리장 — 서버 셈 한 곳(pre_flow.pick · 오른 것 중 거래대금 큰 순 TOP_N · 재권님 11-12)
        if a > 0 and not small(c):
            last = [bars[c][hm][2] for hm in sorted(bars[c]) if p0 <= hm < p1 and bars[c][hm][2]]
            base = base_of(c)
            items.append({"code": c, "amt": a, "pct": (last[-1] / base - 1) * 100 if last and base else None})
    for c in pre_flow.pick(items):
        put(c, "프리장")
    late = PAST_LATE[0] * 60 + PAST_LATE[1] + off - BAR_MIN       # VI · 급등은 굳히는 때(BUY_LATE)까지 본다 — 그날 판이 09:35 까지 다시 세며 넣는 것과 같게
    vi_bars = ["%02d%02d" % divmod(m, 60) for m in range(9 * 60 + off, late + 1, BAR_MIN)]   # (재권님 「vi가 왜 안나오지?」 11-12 → 「응」 11-13 · 전에는 09:00 · 09:05 봉 · 09:01 까지라 28 → 1)
    for c, d in bars.items():                              # 급등
        base = base_of(c)
        hi = max([d[hm][1] for hm in vi_bars if hm in d and d[hm][1]] or [0])
        if base and hi and (hi / base - 1) * 100 >= intraday_alerts.SURGE_PCT:
            first = next(hm for hm in vi_bars if hm in d and d[hm][1] and (d[hm][1] / base - 1) * 100 >= intraday_alerts.SURGE_PCT)
            put(c, "VI·급등", "급등", surgeAt=first[:2] + ":" + first[2:] + "~", surgeApprox=True)   # 5분봉이라 그 봉 시작 시각(5분 단위 어림 · 「~」)
            if c not in pv:
                approx_base["급등"] += 1                   # 어림 종가(앞 날 5분봉)로 센 급등
    vt = "%02d%02d00" % _sh(PAST_LATE, off)
    probe = []
    for c, d in bars.items():
        base = base_of(c)
        hi = max([d[hm][1] for hm in vi_bars if hm in d and d[hm][1]] or [0])
        if base and hi and (hi / base - 1) * 100 >= VI_PROBE_PCT:
            probe.append(c)                            # BUY_LATE 까지 VI_PROBE_PCT % 도 안 오른 종목은 안 본다(상승 VI 문턱 아래 · 묻던 때와 같은 종목)
    # VI — 쌓인 기록(vi_days.py 가 날마다 받아 둔 vi_day)으로 셈 · 증권사에는 쌓인 기록에도 「물어 둔 종목」 표에도 없는 종목만 한 번 묻고 그 답도 쌓는다(다음부터 안 물음)
    #   (재권님 「이미 다 받은 서버데이터를 왜 또 다시 물어봐 · 있는 정보에서 계산만 다시해야지」 · 「vi도 언제 발동하는지 쌓아노라고 했잖아」 11-30 19:0x)
    vi_kept = _vi_day_get(proxy, day, probe)
    asked = _vi_asked(proxy, day) if vi_kept is not None else set()
    have_c = [c for c in probe if vi_kept is not None and (c in vi_kept or c in asked)]
    ask_codes = [c for c in probe if c not in set(have_c)]
    if not ask_codes and "VI" in missing:
        missing.remove("VI")
    lo_ = S("0900") + "00"
    for c in have_c:
        hs = [r for r in vi_kept.get(c) or [] if lo_ <= r[0] <= vt and r[2] is not False]   # 시각 순 · 그날 그 종목 오르는 VI 중 가장 이른 것(묻던 때 「상승」 갈래와 같게)
        if hs:
            h0, p0 = hs[0][0], hs[0][1]
            at0 = "%s:%s:%s" % (h0[0:2], h0[2:4], h0[4:6])
            put(c, "VI·급등", "VI", viAt=at0, viPx={"at": at0, "px": p0, "src": "vi"} if p0 else None)
            if c not in pv:
                approx_base["VI"] += 1
    if ask_codes:                                          # 쌓인 날 기록(vi_day)에 없는 종목 — 장중 VI 기록(vi_events) → 전에 지은 그날 판에 적힌 VI(그때 받은 답) 차례로 · 증권사에 다시 안 물음
        ev = _vi_events_get(proxy, day, ask_codes)        # (재권님 「이걸 다시 왜 증권사에 물어보나」 11-30 19:3x)
        old = {r["code"]: r for r in (((_load(proxy, day) or (None,))[0] or {}).get("rows") or []) if r.get("viAt") and "VI" in ((r.get("subs") or {}).get("VI·급등") or [])}
        left = []
        for c in ask_codes:
            hs = [x for x in ev.get(c) or [] if lo_ <= x <= vt]
            o_ = old.get(c)
            if hs:
                h0 = hs[0]
                at0 = "%s:%s:%s" % (h0[0:2], h0[2:4], h0[4:6])
                put(c, "VI·급등", "VI", viAt=at0, viPx=(o_ or {}).get("viPx") if (o_ or {}).get("viAt") == at0 else None)
            elif o_ and lo_ <= o_["viAt"].replace(":", "") <= vt:
                put(c, "VI·급등", "VI", viAt=o_["viAt"], viPx=o_.get("viPx"))
            else:
                left.append(c)
                continue
            if c not in pv:
                approx_base["VI"] += 1
        ask_codes = [c for c in left if c not in old and vi_kept is None]   # 그날 VI 를 한 번도 받은 적 없는 날(날 기록 · 판 둘 다 없음)만 남김
        if not ask_codes and "VI" in missing:
            missing.remove("VI")
    if cfg and ask_codes:                                  # 그날 VI 를 받은 적이 아예 없는 날만 — KIS 「VI 현황」 에 물음(그 종목의 그날 VI 최근 것부터 30건 · 19:4x 잼) · 답은 vi_day 에 더하고 물어 둔 종목에 적음

        def ask(c):
            return c, proxy.kis_get(cfg, intraday_alerts.VI_PATH,
                                    {"FID_DIV_CLS_CODE": "1", "FID_COND_SCR_DIV_CODE": "20139", "FID_MRKT_CLS_CODE": "0",
                                     "FID_INPUT_ISCD": c, "FID_RANK_SORT_CLS_CODE": "0", "FID_INPUT_DATE_1": day,
                                     "FID_TRGT_CLS_CODE": "", "FID_TRGT_EXLS_CLS_CODE": ""}, intraday_alerts.VI_TR).get("output") or []

        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=VI_WORKERS) as ex:      # 한 건 왕복이 1초 남짓이라 겹쳐 묻는다 — 초당 한도는 kis_get 이 지킨다
            for fut in [ex.submit(ask, c) for c in ask_codes]:
                try:
                    c, out = fut.result()
                except Exception:
                    if "VI" not in missing:
                        missing.append("VI")
                    continue
                _vi_keep(proxy, day, c, out)           # 받은 답은 쌓음(더하기만) · 물어 둔 종목에 적어 다음 다시 짓기는 안 물음
                hs = sorted(((h, r) for h, r in ((str(r.get("cntg_vi_hour") or "").strip().zfill(6), r) for r in out if r.get("bsop_date") == day)
                             if S("0900") + "00" <= h <= vt), key=lambda x: x[0])   # 앞 0 이 빠진 시각(「93012」)도 맞게 견준다(qa 덧 11-18)
                if hs:
                    h0, r0 = hs[0]
                    at0 = "%s:%s:%s" % (h0[0:2], h0[2:4], h0[4:6])
                    try:
                        p0 = float(r0.get("vi_prc") or 0) or None
                    except (TypeError, ValueError):
                        p0 = None
                    put(c, "VI·급등", "VI", viAt=at0,                     # 그날 그 종목 VI 중 가장 이른 것(KIS VI 현황) · 그때 발동가
                        viPx={"at": at0, "px": p0, "src": "vi"} if p0 else None)
                    if c not in pv:
                        approx_base["VI"] += 1             # 어림 종가로 골라 물은 종목에서 나온 VI
    jb = []
    for c, row in inv:                                     # 매수 어림
        try:
            j = json.loads(row)
            f, i = j["foreign"]["netAmt"], j["inst"]["netAmt"]
        except (ValueError, KeyError, TypeError):
            continue
        if f and i and f > 0 and i > 0 and not small(c):
            jb.append((f + i, c))
    for _, c in sorted(jb, reverse=True)[:JOINT_TOP]:
        put(c, "매수")
    o_min = int(S("0900")[:2]) * 60 + int(S("0900")[2:])
    big = [c for c in bars if (cap.get(c) or 0) >= cap_min_eok()]
    if open_rise.how() == "old":                           # 칩 룰 표 「지난 룰」 — 장중 판 짓기와 같은 셈(open_rise.old_eval · 그날 첫 1분봉 · 프리장 대비 · 2분 · 3분 중 하나)
        oh = open_rise.old_eval(proxy, day, big, o_min)[0]  # 다시 짓기가 고르기를 안 봐 11-30 20:58 지난 판이 오늘 룰로 셈됨(12-01) · 재권님 「나 인데 그날그날 초반상승이여야 하면 괜찮은데?」(12-01 11:3x) — 셈은 그날(day) 1분봉으로만
        wr = {c: h["pct"] for c, h in oh.items()}
        rise_ok = lambda c, cp: c in oh
    else:
        wr = open_rise.window_rise(proxy, day, big, o_min, send_min())   # 1분봉 있는 날(11-12 부터) — 장중과 같은 셈(굳히는 시간까지 · 11-30)
        rise_ok = lambda c, cp: c in wr and wr[c] >= open_rise.rise_pct_of(cp)   # 그 종목 시가총액 구간 문턱(11-30)
    has1m = bool(wr) or bool(open_rise.window_rise(proxy, day, big, o_min, 1))   # 그날 1분봉이 있나 — 지난 룰에 하나도 안 걸려도 5분봉 셈으로 떨어지지 않게
    for c, d in bars.items():                              # 초반상승
        cp = cap.get(c)
        if cp is None or cp < cap_min_eok():
            continue
        if has1m:
            if rise_ok(c, cp):
                put(c, "초반상승", rise=round(wr[c], 2))
            continue
        b = d.get(S("0900"))
        if b and b[0] and b[2] is not None:
            pct = (b[2] - b[0]) / b[0] * 100
            if pct >= open_rise.PAST_RISE_PCT:             # 1분봉이 없는 날(11-12 전)은 첫 5분봉 2% 셈 그대로
                put(c, "초반상승", rise=round(pct, 2))
    vol_at = past_vol_chip(proxy, day, prev, bars, cap, small, put)   # 거래비율 · 거래비율급증 — 09:00~PAST_VOL_UNTIL 거래 비율 · 같은 시각 대비(어림)
    if vol_at is None:
        missing.extend(["거래비율", "거래비율급증"])
    else:
        approx.extend(["거래비율", "거래비율급증"])        # 풀린 주식수는 지금 값 · 거래대금은 5분봉 종가 × 거래량 어림 · 전날 대비는 거래량 비
    try:                                                   # 돈몰림 — 그날 섹터 수급 판을 5분 칸마다 장중과 같은 셈(다수결)으로 · 붙음 · 빠짐은 줄 chipSpans 「돈몰림」(money_chip.past_spans)
        import money_chip                                  # (재권님 「지난 섹터 테마를 바탕으로 돈몰림 11월 2일부터 지금까지 적용해줘」 11-25 21:33 → 「진행해」 21:4x)
        ms, mwhy = money_chip.past_spans(proxy, day, [c for c in cap if not small(c)], "%02d:%02d" % _sh(OPEN_AT, off))
        for c, v in ms.items():
            for sb in v["subs"]:
                put(c, money_chip.CHIP, sb)
            hit[c]["moneySpans"] = v["spans"]
        (missing if mwhy else approx).append(money_chip.CHIP)   # 묶음 종목은 지금 목록(그날 목록은 안 남음)
    except Exception:
        missing.append("돈몰림")                        # money_chip 을 못 불러온 때라 이름을 글자로(그 밖 자리는 money_chip.CHIP)
    try:                                                   # 미국강세 — 그날 앞 미국 장날 값으로 장중과 같은 셈(us_strong) · 처음 시각은 판 짓기 시작(chip_first_backfill)
        uh, uwhy = us_strong(proxy, day, [c for c in cap if not small(c)])   # (재권님 「응」 11-26 11:4x — 지난 판 11-02 ~ 11-25 미국강세 채우기)
        for c, subs in uh.items():
            for sb in subs:
                put(c, US_CHIP, sb)
        (missing if uwhy else approx).append(US_CHIP)   # 묶음 종목은 지금 목록(그날 목록은 안 남음)
    except Exception:
        missing.append(US_CHIP)
    for c in bb:
        if c in hit:
            hit[c]["chips"].add("볼린저")
    sec = company_profile.sectors()
    rows, down = [], 0
    for code, g in hit.items():
        if not g["chips"] & set(ov_chips()):
            continue
        if cap.get(code) is None or cap[code] < cap_min_eok():
            continue                                   # 시가총액 문턱(cap_min_eok · 3천억) 아래 · 감시 목록 밖(ETF · 작은 종목) — 칩이 붙어도 판 밖(drop_small 과 같은 가름 · qa 덧 11-23)
        d = bars.get(code) or {}
        buy = (d.get(S("0905")) or (None,))[0]
        base = base_of(code)
        if buy and base and (buy / base - 1) * 100 < drop_below_pct():
            down += 1                                  # 하락 뺌 — 09:05 봉 시가가 앞 거래일 종가 아래
            continue
        o9 = (d.get(S("0900")) or (None,))[0]
        chips = set(g["chips"])
        if buy and o9 and (buy / o9 - 1) * 100 >= now_rise_pct():
            chips.add("현재상승")
        px, src = {}, {}
        for t in times(off):
            m = int(t[:2]) * 60 + int(t[2:]) - BAR_MIN
            b = d.get("%02d%02d" % divmod(m, 60))
            px[t], src[t] = (b[2], "5m") if b and b[2] is not None else (None, "none")
        rows.append({"code": code, "name": g["name"], "market": mkt.get(code), "cap": cap.get(code), "sector": sec.get(code),
                     "chips": [c for c in ov_chips() + ("현재상승", "볼린저") if c in chips], "subs": g["subs"],
                     "n": len(chips & set(ov_chips())), "buy": buy,
                     "pct": round((buy / base - 1) * 100, 2) if buy and base else None, "rise": g.get("rise"),
                     "openRise": round((buy / o9 - 1) * 100, 2) if buy and o9 else None,   # 시가 대비 등락률 — 09:05 봉 시가 ÷ 09:00 봉 시가(되채움 · 차례 열쇠)
                     "viAt": g.get("viAt"), "surgeAt": g.get("surgeAt"), "volAt": g.get("volAt"), "surgeApprox": g.get("surgeApprox"), "viPx": g.get("viPx"),
                     "px": px, "pxSrc": src})
        if g.get("chipAtOf"):
            rows[-1]["chipAt"] = dict(g["chipAtOf"])
        if g.get("moneySpans"):                        # 돈몰림 붙음 · 빠짐(다른 칩은 구간 기록이 없어 처음 붙은 시각 셈 그대로 — _spans4)
            import money_chip                          # 칩 이름은 money_chip.CHIP 한 곳(개념정의 덧 11-25)
            rows[-1]["chipSpans"] = {money_chip.CHIP: g["moneySpans"]}
            rows[-1]["spanChips"] = [money_chip.CHIP]   # 구간 기록이 있는 칩 — 그 밖 칩은 예전 셈(_spans4 · buy930_fill 이 열린 구간으로 채움)
            rows[-1].setdefault("chipAt", {})[money_chip.CHIP] = g["moneySpans"][0][0]
    tab = score_table(proxy)
    order = sort_rows(rows, tab, off)                  # off — 그날 늦게 열었으면 VI·급등 나누는 시각도 그만큼 뒤(개념정의 덧 11-19 — 그날 판과 같게)
    for i, r in enumerate(rows):                       # 지난 판은 자르지 않는다 — 문턱 이상 · 칩 하나라도 든 종목 전부(굳힘 문턱 밑은 lock 없이 · 화면이 칩 · 룰을 바꿔 다시 셀 수 있게)
        r["rank"] = i + 1                              # (재권님 「3000억 이상 모든종목 넣으라고 했는데」 11-23 18:5x · 되채움 카드 ⑨)
    trade_ok = _past_trade(proxy, day, prev, rows)
    approx.append("거래값") if trade_ok else missing.append("거래값")
    return {"day": day, "buyAt": "%02d:%02d" % _sh(PAST_BUY_AT, off), "times": times(off), "rows": rows, "closed": True,
            "meta": {"rebuilt": True, "lateMin": off if market_hours.doc_ok() is not False else None,
                     # openAt — 장 시각 못 잼이면 여는 시각도 null(보통 날 09:00 으로 둔갑시키지 않음 · qa 덧 11-24)
                     "openAt": "%02d:%02d" % _sh(OPEN_AT, off) if market_hours.doc_ok() is not False else None, "viSplit": vi_split(off), "missing": missing, "approx": approx, "prevDay": prev, "candidates": len(hit), "topN": TOP_N, "dropDown": down, "dropBelowPct": drop_below_pct(),
                     "watchSrc": watch_src, "moneyVer": MONEY_VER, "usVer": US_VER, "moneyNote": "돈몰림은 그날 섹터 수급 판으로 다시 셈(5분 칸이 끝나는 때 · 다수결 · 묶음 종목은 지금 목록)", "rules": rules_meta(proxy, merged=False), "viUntil": "%02d:%02d" % _sh(PAST_LATE, off), "volUntil": "%02d:%02d" % PAST_VOL_UNTIL, "approxBase": approx_base,
                     "capMinEok": cap_min_eok(), "allRows": True, "tradeVer": TRADE_VER, "order": order, "score": tab, "scoreConflict": score_conflicts(tab),
                     "note": "쌓인 값으로 다시 셈(VI 만 KIS) · 관심 · 수급은 그날 09:01 직전 관심 목록(watchSrc 기록 · 없으면 관심 못 받음 · 수급 어림) · 프리장 · 매수는 어림(dt30.py 「지난 날 되채우기」) · "
                             "buy 는 09:05 봉 시가(늦게 연 날은 그만큼 뒤 · meta.lateMin) · 시가총액 · 섹터 · 시장은 지금 값"}}


def _past_trade(proxy, day, prev, rows):
    """지난 판 줄의 거래 값 칸(TRADE_KEYS) — 정규장(market_hours.REG_OPEN ~ REG_CLOSE) 5분봉으로 어림해 채운다 · 그날 끝 ÷ 앞 거래일 끝.
    accValue · prevDayValue 는 5분봉 종가 × 거래량 합(억원 · 어림) · prevSameSrc 「5m」 · 봉이 하나도 없는 종목 · 앞 날 봉이 없는 칸은 null(0 아님).
    풀린 시총 · 거래 비율(floatCap · turn · turnPrevPct)은 지금 풀린 주식수 × 그날 종가로 어림(turnApprox true · 재권님 「응」 11-23 20:2x) — 그날 유통주식 기록이 없어서.
    → 셈을 했나(봉을 못 읽으면 False)."""
    import market_hours
    codes = [r["code"] for r in rows]
    if not codes:
        return True
    tot = {}
    try:
        with proxy.db_conn() as conn:
            for d in (day, prev):
                for code, c, v in conn.execute(
                        "SELECT code, close, volume FROM candles WHERE period = '5m' AND ts >= ? AND ts < ? AND code IN (%s) ORDER BY ts" % ",".join("?" * len(codes)),
                        [d + market_hours.REG_OPEN, d + market_hours.REG_CLOSE] + codes):
                    t = tot.setdefault((d, code), [0, 0.0, None, False])
                    if v is None:
                        t[3] = True                    # 거래량 빈 봉 — 그날 합은 못 잼(0 으로 더하지 않음 · 단타 리뷰 ② 11-30)
                    t[0] += v or 0
                    t[1] += (c or 0) * (v or 0)
                    if c:
                        t[2] = c                       # 그날 마지막 5분봉 종가
    except Exception:
        return False
    pct = lambda a, b: round(a / b * 100, 1) if a is not None and b else None
    try:
        import company_profile, turnover
        fl = company_profile.floats()                  # 풀린 주식수 — 지금 값(그날 값은 안 쌓였다 · 어림 · 재권님 「응」 11-23 20:2x)
    except Exception:
        fl, turnover = {}, None
    for r in rows:
        a, p = tot.get((day, r["code"])), tot.get((prev, r["code"]))
        a, p = (None if a and a[3] else a), (None if p and p[3] else p)   # 빈 봉이 섞인 날은 「봉이 없는 종목」 과 같게 null
        av, aa = (a[0], round(a[1] / 1e8, 1)) if a else (None, None)
        pv, pa = (p[0], round(p[1] / 1e8, 1)) if p else (None, None)
        r.update(accVol=av, accValue=aa, prevDayVol=pv, prevDayValue=pa, prevSameVol=pv, prevSameSrc="5m" if p else None,
                 volPrevPct=pct(av, pv), valuePrevPct=pct(a[1], p[1]) if a and p else None)   # 대금 비는 반올림 전 값으로
        f = fl.get(r["code"])
        if turnover and f and a and a[2]:              # 풀린 시총 = 지금 풀린 주식수 × 그날 종가 · 거래 비율 = 그날 거래대금 ÷ 풀린 시총 · 전날 대비 = 두 날 거래 비율 비(어림)
            r["floatCap"], r["turn"] = turnover.calc(a[2], a[1], f)
            pt = turnover.calc(p[2], p[1], f)[1] if p and p[2] else None
            r["turnPrevPct"], r["turnPrevSrc"] = (round(r["turn"] / pt * 100, 1), "5m") if r["turn"] is not None and pt else (None, None)
            r["turnApprox"] = True
    return True


def _redo_gone(proxy, day, b):
    """지난 날을 다시 셀 때 덮이는 옛 판과 갈린 것 — meta.redoGone [{at 「MM-DD HH:MM」 · gone(_gone 꼴) · came(새로 든 코드)}] · 다시 셀 때마다 이어 쌓는다."""
    got = _load(proxy, day)
    if not got:
        return
    old = got[0]
    at = _now().strftime("%m-%d %H:%M")
    oc = {r["code"] for r in old.get("rows") or []}
    hist = list((old.get("meta") or {}).get("redoGone") or [])
    hist.append({"at": at, "gone": _gone(old.get("rows") or [], b["rows"], at),
                 "came": [r["code"] for r in b["rows"] if r["code"] not in oc]})
    b["meta"]["redoGone"] = hist


M1_FILL_TRIES = 3             # 지난 판 1분봉 되받기가 빈 답이면 다시 묻는 끝 번 수(밤 바퀴마다 한 번) — 정지 종목(금양 11-24)처럼 정말 없는 것은 그만 묻게
M1_FILL_SPAN = 40             # 지난 판 1분봉 되받기 — 여는 시각 + 이 분까지(120줄 한 번이면 그 앞 두 시간) · 여는 값(PX_MIN) · 지난 날 VI 창(PAST_LATE)을 덮음


def m1_fill(proxy, cfg, limit=BACKFILL_DAYS):
    """지난 판(오늘 앞 limit 날) 줄 중 여는 시각 1분봉이 없는 종목 — KIS 지난 날 분봉을 한 번씩 받아 1분봉으로 저장 → 받은 (종목 · 날) 수.
    1분봉은 11-11 10:46 부터 쌓여 그 전 판은 「개장 N분 뒤 값」 · VI 값이 비었다 — 셈 칸 매수가 09:01 이면 그 날들이 「매매 없음」(11-23 재권님 「응 그렇게해」).
    받은 뒤 그 판에 여는 값(pxMin · px1) · VI 값(viPx)을 채워 **판에 저장한다** — 1분봉은 5거래일만 남아(holdings/CLAUDE.md 「봉은 기간마다 정한
    길이만 남긴다」) 지워지면 다시 비기 때문이다(개념정의 검수 11-23 · 길 (ㄱ)). 판에 여는 값이 이미 있는 줄은 안 묻는다.
    받아 봤는데 빈 종목(정지 등)은 표를 남겨 다시 안 묻는다."""
    today = _now().strftime("%Y%m%d")
    n = 0
    if PAST_FROZEN:
        return 0                                       # 있는 지난 판에 여는 값을 채워 덮어 저장하지 않음(PAST_FROZEN · 12-01) — 오늘 판은 장중에 쌓음
    for day in [d for d in days(proxy) if d < today][:limit]:
        got = _load(proxy, day)
        if not got or not got[0].get("rows"):
            continue
        b = got[0]
        o = _open_min(proxy, day, b)
        codes = [r["code"] for r in b["rows"] if not all((r.get("pxMin") or {}).get(str(k)) for k in PX_MIN)]
        if not codes:
            continue
        lo, hi = day + _hhmm(o).replace(":", ""), day + _hhmm(o + max(PX_MIN)).replace(":", "")
        with proxy.db_conn() as conn:
            have = {c for (c,) in conn.execute("SELECT DISTINCT code FROM candles WHERE period = '1m' AND ts BETWEEN ? AND ? AND code IN (%s)"
                                                % ",".join("?" * len(codes)), [lo, hi] + codes)}
        for c in codes:
            mk = "m1fill:%s:%s" % (c, day)
            if c in have:
                continue
            v = str(proxy._meta_get(mk) or "")
            tries = int(v[2:]) if v.startswith("빈:") and v[2:].isdigit() else (1 if v else 0)   # 옛 표시(날짜)는 빈 답이어도 남겼음 — 한 번 친 것으로 셈
            if tries >= M1_FILL_TRIES:
                continue
            raw = proxy._kr_past_chunk(cfg, c, day, _hhmm(o + M1_FILL_SPAN).replace(":", "") + "00")
            time.sleep(proxy.BAR_FILL_CALL_GAP)
            mine = [x for x in raw if x["ts"][:8] == day and int(x["ts"][8:10]) * 60 + int(x["ts"][10:12]) >= proxy.MINUTE_DAY_START]
            if mine:
                proxy.save_candles(c, "1m", proxy.aggregate_minutes(mine, 1))
            proxy._meta_set(mk, today if mine else "빈:%d" % (tries + 1))   # 빈 답(물음 실패 · 정지)은 다음 바퀴에 다시 — M1_FILL_TRIES 번까지(11-18 지니언스 · 025980 이 한 번 빈 답에 영영 안 물림 · 재권님 「지니언스는 확인해」 → 「응 그래」 11-26)
            n += 1
        vi0 = [bool(r.get("viPx")) for r in b["rows"]]
        got_px = _pxmin_fill(proxy, b)                 # 쌓인 1분봉(방금 받은 것 · 이미 있던 것)으로 판 줄을 채워 저장 — 1분봉이 지워져도 남게
        if got_px or [bool(r.get("viPx")) for r in b["rows"]] != vi0:   # VI 값만 새로 찬 날도 남김(개념정의 덧 11-23)
            _store(proxy, b)
    return n


SIG_SKIP = {("단타", "dayChips")}   # 판을 읽을 때만 쓰는 칸(하루 고정 칩 — chip_prec · 들고 남 읽기) — 판 짓기를 안 바꾸므로 지문에서 뺌(넣으면 「단타」 바뀜 → 지난 판 전부 다시 지음 · qa 11-26)
RULE_GLOBAL = ("순위", "단타")   # 이 칸이 바뀌면 모든 칩이 바뀐 것으로 본다(시가총액 문턱 · 단타가 세는 칩 목록 · 하락 뺌)
RULE_SETTLE_SEC = 60          # 룰 값이 바뀐 뒤 이만큼 더 안 바뀌면 지난 판을 다시 셈 — 룰 탭에서 값을 이어 고치실 때 판마다 여러 번 다시 짓지 않게(11-30 · 600 → 60 · 장중에도 바로)


def rule_sig(proxy):
    """칩 룰 지문 — {칩: 「그 칩 룰 값 글」} · 룰 문서를 못 읽으면 None(그때는 다시 세지도 지문을 찍지도 않는다 — 기본값으로 판을 다 덮지 않게).
    칩 룰 표(chip_rules) 한 곳 + 관심(자동 관심 룰). 사는 셈 칸(rules.dt30.set)은 판을 읽을 때마다 셈하므로 안 넣는다.
    재권님 「칩 룰 값이 바뀌면 지난 판도 다시 셈」 → 「나 로 해주고 모든값은 서버에 쌓아놓고 단타판에서 읽기만 … 지난 날 값이 바뀌는건 정상」(11-26 08:4x)."""
    import chip_rules
    try:
        if not chip_rules.rules_doc():
            return None
        out = {ch: json.dumps(dict({k: chip_rules.get(ch, k) for k in keys if (ch, k) not in SIG_SKIP}, **({"winMin": send_min()} if ch == "초반상승" else {})), sort_keys=True, ensure_ascii=False)
               for ch, keys in chip_rules.RULES.items()}      # 초반상승은 굳히는 시간(sendMin)도 셈에 듦 — 바꾸면 지난 판 다시 셈(11-30)
        import auto_watch
        w, src = auto_watch.rules(proxy)
        if str(src).startswith("못 읽음"):
            return None
        out["관심"] = json.dumps(w, sort_keys=True, ensure_ascii=False)
        return out
    except Exception:
        return None


def rule_diff(old, new):
    """두 지문 사이 바뀐 칩 — 목록 · 모든 칩이면 ["*"] · 같으면 []. 한쪽이 없으면 ["*"](모름 — 다 바뀐 것으로)."""
    if not old or not new:
        return ["*"]
    ch = sorted(k for k in set(old) | set(new) if old.get(k) != new.get(k))
    return ["*"] if any(k in RULE_GLOBAL for k in ch) else ch


# 지난 날에 쌓지 못한 정보 — 정보마다 쌓기 시작한 첫날을 DB 에서 센다(값을 박지 않음 · 판 meta.dataSince · noData)
# 재권님 「지난날에 쌓지 못한 정보들이 있는데 이건 몇일부턴지 인지되게 해두면 좋아」(11-26 08:4x)
DATA_SRC = (
    ("칩 붙음·빠짐", "SELECT MIN(day) FROM (SELECT day, MIN(at) a FROM dt30_chip_log WHERE n IS NOT NULL GROUP BY day) WHERE a <= '09:05'",
     "칩이 빠진 시각 — 그 전 날(또는 룰이 바뀌어 다시 셈한 칩)은 한 번 붙으면 그날 끝까지 붙은 것으로 셈 · 돈몰림은 섹터 수급 판으로 다시 셈"),
    ("프리장 분마다", "SELECT MIN(day) FROM dt30_pre_log", "08:00~09:00 분마다 단타 목록 — 그 전 날은 09:01 판만"),
    ("1분봉", None,                                    # 표를 통째로 훑으면 16초(색인이 종목 · 주기 · 시각 차례) — 감시 목록 종목마다 색인으로 첫 봉(_m1_since · 0.3초)
     "칩 찬 분 산 값 — 받은 종목만(날마다 수가 다름 · meta.chipPx.have) · 없는 종목은 5분봉 어림"),
    ("섹터 수급 5분 칸", "SELECT MIN(day) FROM sector_flow_day", "돈몰림 칩 — 그 전 날은 돈몰림 없음"),
    ("VI 기록", "SELECT MIN(day) FROM vi_day", "VI·급등 칩 시각"),
)
_ds = {"day": None, "val": None}


def _m1_since(conn):
    """1분봉 첫날 「YYYYMMDD」 | None — 감시 목록(dart_universe) 종목마다 색인(code, period, ts)으로 첫 봉 · 감시 목록 밖 종목 1분봉은 안 셈(단타 판은 감시 목록만)."""
    m = None
    for (c,) in conn.execute("SELECT stock_code FROM dart_universe").fetchall():
        v = conn.execute("SELECT MIN(ts) FROM candles WHERE code = ? AND period = '1m'", (c,)).fetchone()[0]
        if v and (m is None or v < m):
            m = v
    return m[:8] if m else None


def data_since(proxy):
    """{이름: {since 「YYYYMMDD」 | None, what}} — 하루 한 번 셈. 못 읽은 정보는 since None(0 · 빈 날로 꾸미지 않음)."""
    today = _now().strftime("%Y%m%d")
    if _ds["day"] == today and _ds["val"] is not None:
        return _ds["val"]
    out = {}
    try:
        with proxy.db_conn() as conn:
            for name, q, what in DATA_SRC:
                try:
                    d = conn.execute(q).fetchone()[0] if q else _m1_since(conn)
                except Exception:
                    d = None
                if name == "섹터 수급 5분 칸" and d:
                    d = max(d, MONEY_SINCE)            # 돈몰림은 이날부터 셈(재권님 11-25)
                out[name] = {"since": d, "what": what}
    except Exception:
        return {n: {"since": None, "what": w} for n, _q, w in DATA_SRC}
    _ds.update(day=today, val=out)
    return out


MONEY_SINCE = "20261102"     # 지난 판 돈몰림을 다시 세는 첫날(재권님 「돈몰림 11월 2일부터 지금까지 적용해줘」 11-25 21:33)
MONEY_VER = 1                 # 판 meta.moneyVer · moneyFill — 이 값이 아니면 한 번 다시 셈
US_CHIP = "미국강세"
US_SINCE = "20261102"         # 지난 판 미국강세를 채우는 첫날 — us_kr.FROM_DAY(11-01) 뒤 첫 한국 장날(재권님 「응」 11-26 11:4x · 11-02 ~ 11-25) · 돈몰림 첫날과 값만 같음(개념정의 덧)
US_VER = 1                    # 판 meta.usVer(다시 지은 판) · usFill(장중 판) — 이 값이 아니면 한 번 다시 셈 · 채움
US_LIVE_SINCE = "20261126"    # 이 날부터는 장중 판이 아침부터 미국강세를 셈 — 그 앞 장중 판(11-24 · 11-25)만 채움
US_SRC = "미국강세 되채움"
ALL_ROWS_SINCE = "20261124"   # 이 날 앞 판 중 줄을 자르던 것만 한 번 다시 짓는다 — 「3천억 이상 칩 든 종목 전부」 가 들어온 날(11-23 재권님 · 되채움 카드 ⑨)


def us_strong(proxy, day, codes):
    """미국강세 한 곳 — day(한국 장날) 앞 마지막 미국 장날에 오른 묶음 상위(chip_rules 「미국강세」 topN · 업종 · 테마 따로)의 국내 짝 종목.
    → ({code: [「업종 이름」 …]}, 못 받은 까닭 | None). 장중 판(chips_now)과 지난 판(rebuild · us_live_fill)이 같이 쓴다.
    앞 평일 미국 일봉이 없으면(미국이 쉰 날 · 아직 안 받음) 그저께 값으로 조용히 붙이지 않고 못 받음(개념정의 덧 11-25)."""
    import sector_flow, us_kr
    n_top = chip_rules.get(US_CHIP, "topN")
    dt = datetime.strptime(day, "%Y%m%d")
    prev_wd = (dt - timedelta(days=3 if dt.weekday() == 0 else 1)).strftime("%Y%m%d")
    out, got = {}, False
    for by, ko in (("sector", "업종"), ("theme", "테마")):
        data, _m = us_kr.board(proxy, by, day[:6])
        d0 = next((d for d in data.get("days") or [] if d["kr"] == day), None)
        if not d0 or d0["us"] < prev_wd:
            continue
        if not any((r.get("us") or {}).get(d0["us"]) is not None for r in data.get("rows") or []):
            continue                                   # 미국 값이 다 빔 — 「칩 0」 이 아니라 못 받음
        got = True
        ups = sorted(((r["us"].get(d0["us"]), r["name"]) for r in data.get("rows") or [] if (r["us"].get(d0["us"]) or 0) > 0), reverse=True)[:n_top]
        top = {n for _v, n in ups}
        for name, cs in sector_flow._groups(proxy, by, list(codes)).items():
            if name in top:
                for c in cs:
                    out.setdefault(c, []).append("%s %s" % (ko, name))
    return out, (None if got else "그날 짝 미국 값 없음")


def us_live_fill(proxy, day, b):
    """장중에 굳힌 판(rebuilt 아님 · US_LIVE_SINCE 앞)의 미국강세를 그날 값으로 채운다(us_strong) — 넣은 수 · 못 셈이면 None.
    판 줄(rows · outRows)에 칩 · 하위 · 칩 수 · 처음 시각(chip_first · 판 짓기 시작) · 그날 칩 기록이 여는 시각부터 있으면 붙음 한 줄(빠짐 없음 — 하루 내내).
    판 밖 종목(미국강세로 칩 수가 찬 종목)은 줄을 새로 만들지 않는다 — money_log_fill 과 같은 꼴(장중 기록을 덮지 않게)."""
    import dart
    if not proxy.marketdb.writable():
        return None
    cap = {r["stock_code"]: r["market_cap"] for r in dart.universe_rows_on(day)}   # 그날 전일 종가 기준(11-30)
    if not cap:
        return None
    uh, why = us_strong(proxy, day, [c for c, v in cap.items() if v is not None and v >= cap_min_eok()])
    if why:
        return None
    at = "%02d:%02d:00" % BUY_AT
    o = _hhmm(_open_min(proxy, day, b))
    o = "%s:%s" % (o[:2], o[2:])
    with proxy._db_lock, proxy.db_conn() as conn:
        conn.execute(_CL_SCHEMA)
        first = conn.execute("SELECT MIN(at) FROM dt30_chip_log WHERE day = ? AND n IS NOT NULL", (day,)).fetchone()[0]
    log_ok = bool(first) and first[:5] <= o
    ovs = set(ov_chips())
    cf, log = [], []
    for r in (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or []):
        subs = uh.get(r.get("code"))
        if not subs or US_CHIP in (r.get("chips") or []):
            continue
        r["chips"] = [x for x in ov_chips() + ("현재상승", "볼린저") if x in set(r.get("chips") or []) | {US_CHIP}]
        r.setdefault("subs", {})[US_CHIP] = list(subs)
        r["n"] = len(set(r["chips"]) & ovs)
        cf.append((r["code"], US_CHIP, at, US_SRC))
        log.append((day, at, r["code"], US_CHIP, "", "on", None, None))
    if log_ok and log:
        with proxy._db_lock, proxy.db_conn() as conn:
            conn.executemany("INSERT OR IGNORE INTO dt30_chip_log (day, at, code, chip, sub, kind, n, px) VALUES (?,?,?,?,?,?,?,?)", log)
    chip_first_put(proxy, day, cf)
    b["meta"]["missing"] = [c for c in b["meta"].get("missing") or [] if c != US_CHIP]
    b["meta"]["usNote"] = "미국강세는 그날 앞 미국 장날 값으로 다시 셈(판 짓기 시작에 붙음 · 묶음 종목은 지금 목록 · 판 밖 종목은 줄을 안 만듦)"
    return len(cf)


def money_log_fill(proxy, day, b):
    """장중에 굳힌 판(rebuilt 아님)의 돈몰림을 그날 섹터 수급 판으로 다시 셈해 채운다(money_chip.past_spans) — 넣은 수 · 못 셈이면 None.
      칩 처음 시각(chip_first)   그날 처음 붙은 칸(장중 셈 시작 전만 — 더 이른 것으로)
      칩 기록(dt30_chip_log)    붙음 · 빠짐 — n · px 빈 줄이 이것(장중 기록은 n 이 있음) · 그날 장중 기록이 여는 시각부터 있는 날만
                               (11-24 처럼 장 뒤부터 적힌 날에 넣으면 다른 칩 구간이 그 뒤부터만 세어짐 — 그날은 처음 시각만)
                               장중에 돈몰림을 세기 시작한 때(그날 기록의 첫 돈몰림) 뒤는 장중 기록 그대로 — 그 앞만
      판 줄(rows · outRows)     칩 · 하위에 「돈몰림」 — 판 밖 종목(돈몰림으로 칩 수가 찬 종목)은 줄을 새로 만들지 않는다"""
    import dart, money_chip
    if not proxy.marketdb.writable():
        return None
    ch = money_chip.CHIP
    cap = {r["stock_code"]: r["market_cap"] for r in dart.universe_rows_on(day)}   # 그날 전일 종가 기준(11-30)
    if not cap:
        return None
    o = _hhmm(_open_min(proxy, day, b))
    o = "%s:%s" % (o[:2], o[2:])
    sp, why = money_chip.past_spans(proxy, day, [c for c, v in cap.items() if v is not None and v >= cap_min_eok()], o)
    if why:
        return None
    with proxy._db_lock, proxy.db_conn() as conn:
        conn.execute(_CL_SCHEMA)
        first = conn.execute("SELECT MIN(at) FROM dt30_chip_log WHERE day = ? AND n IS NOT NULL", (day,)).fetchone()[0]
        t0 = conn.execute("SELECT MIN(at) FROM dt30_chip_log WHERE day = ? AND chip = ? AND n IS NOT NULL", (day, ch)).fetchone()[0]
        live_on = {r[0] for r in conn.execute("SELECT code FROM dt30_chip_log WHERE day = ? AND chip = ? AND sub = '' AND kind = 'on' AND at = ?",
                                              (day, ch, t0))} if t0 else set()
    cut = t0[:5] if t0 else None
    log_ok = bool(first) and first[:5] <= o
    log, cf = [], []
    for c, v in sp.items():
        sps = [x for x in v["spans"] if not cut or x[0] < cut]
        if not sps:
            continue
        cf.append((c, ch, sps[0][0] + ":00", "돈몰림 되채움"))
        for a, z in sps:
            if cut and (z is None or z > cut):
                z = None if c in live_on else cut
            log.append((day, a + ":00", c, ch, "", "on", None, None))
            if z:
                log.append((day, z + ":00", c, ch, "", "off", None, None))
    if log_ok and log:
        with proxy._db_lock, proxy.db_conn() as conn:
            conn.executemany("INSERT OR IGNORE INTO dt30_chip_log (day, at, code, chip, sub, kind, n, px) VALUES (?,?,?,?,?,?,?,?)", log)
    chip_first_put(proxy, day, cf)
    ovs = set(ov_chips())
    for r in (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or []):
        v = sp.get(r.get("code"))
        if v and ch not in (r.get("chips") or []):
            r["chips"] = [x for x in ov_chips() + ("현재상승", "볼린저") if x in set(r.get("chips") or []) | {ch}]
            r.setdefault("subs", {})[ch] = list(v["subs"])
            r["n"] = len(set(r["chips"]) & ovs)
    b["meta"]["moneyNote"] = "돈몰림은 그날 섹터 수급 판으로 다시 셈(5분 칸이 끝나는 때 · 다수결 · 묶음 종목은 지금 목록)%s" % ("" if log_ok else " · 그날 칩 기록이 장 뒤부터라 붙음 · 빠짐 구간 없이 처음 시각만")
    return len(cf)


SPAN_VER = 2                  # 판 meta.spanFill.ver — 이 값이 아니면 한 번 다시 셈 · 2: 거래비율 더함(11-26 재권님 「셀수있는 값들부터 계산해서 만들어서 채워놔」 → 안에 「응」)
SPAN_CHIPS = ("현재상승", "거래비율급증", "거래비율")   # 칩 기록 전 판에서 봉으로 붙음 · 빠짐을 다시 셀 수 있는 칩(재권님 「다시 셀 수 있는 것은 다시 세고」 11-26)


def past_span_fill(proxy, day, b):
    """칩 기록 전에 다시 지은 판(rebuilt)의 줄 — 이미 붙은 현재상승 · 거래비율급증 · 거래비율만 처음 붙은 때부터 장 끝까지 봉으로 붙음 · 빠짐을 다시 셈해 rows[].chipSpans 에.
    칩 목록 · 종목은 안 바꿈(판에 드는 종목이 바뀌지 않게) · 재권님 「지난칩들의 등락이 언제인지 정확히 알수있는건지 … 다시 셀 수 있는 것은 다시 세고」(11-26 13:4x).
        현재상승      봉 끝마다 종가 ÷ 그날 시가(여는 분 첫 봉 시가) − 1 ≥ 칩 룰 현재상승.nowRisePct — 1분봉이 있는 종목은 1분 · 없으면 5분봉(어림)
        거래비율급증  5분봉 끝마다 그날 누적 거래량 ÷ 앞 거래일 같은 분까지 누적 × 100 ≥ 칩 룰 거래비율급증.turnPrevPct(past_vol_chip 과 같은 어림) · 앞 날 봉이 빠진 칸부터는 그대로 둠
        거래비율      5분봉 끝마다 그날 누적 거래대금(봉 종가 × 거래량 어림) ÷ (풀린 주식수 지금 값 × 그 봉 종가) × 100 ≥ 칩 룰 거래비율.turnPct(past_vol_chip 과 같은 어림)
        시각          봉 끝(그 값을 처음 알 수 있는 때) · 처음 붙은 때(chip_first · chipAt 중 이른 것)부터
    → 셈한 줄 수 · 못 셈이면 None. meta.spanFill {ver, src {칩: {1분봉 · 5분 어림: 종목 수}}}"""
    import chip_rules as _cr
    rows = (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or [])
    want = [r for r in rows if set(r.get("chips") or []) & set(SPAN_CHIPS)]
    prev = (b.get("meta") or {}).get("prevDay")
    if not want:
        b["meta"]["spanFill"] = {"ver": SPAN_VER, "src": {}}
        return 0
    try:
        pct, p_pct, t_pct = now_rise_pct(), float(_cr.get("거래비율급증", "turnPrevPct")), float(_cr.get("거래비율", "turnPct"))
        import company_profile
        fl = company_profile.floats() or {}
    except Exception:
        return None
    codes = [r["code"] for r in want]
    cf = chip_first_get(proxy, day, codes)
    o = _open_min(proxy, day, b)
    dt = datetime.strptime(day, "%Y%m%d").replace(hour=12, tzinfo=KST)
    c = _close_min(proxy, dt)
    o4, c4 = _hhmm(o).replace(":", ""), _hhmm(c).replace(":", "")
    b1, b5, p5 = {}, {}, {}
    q = "SELECT code, ts, open, close, volume FROM candles WHERE period = ? AND ts >= ? AND ts < ? AND code IN (%s) ORDER BY ts" % ",".join("?" * len(codes))
    with proxy.db_conn() as conn:
        for code, ts, op, cl, v in conn.execute(q, ["1m", day + o4, day + c4] + codes):
            if v and op and cl:
                b1.setdefault(code, []).append((int(ts[8:10]) * 60 + int(ts[10:12]), op, cl, v))
        for code, ts, op, cl, v in conn.execute(q, ["5m", day + o4, day + c4] + codes):
            if op and cl:
                b5.setdefault(code, []).append((int(ts[8:10]) * 60 + int(ts[10:12]), op, cl, v or 0))
        if prev:
            po = OPEN_AT[0] * 60 + OPEN_AT[1] + late_min(proxy, day=prev)
            for code, ts, op, cl, v in conn.execute(q, ["5m", prev + _hhmm(po).replace(":", ""), prev + _hhmm(po + c - o).replace(":", "")] + codes):
                p5.setdefault(code, {})[int(ts[8:10]) * 60 + int(ts[10:12]) - po + o] = v   # 빈 봉은 None — 아래 gap 으로(단타 리뷰 ② 11-30)
    hh = lambda m: _hhmm(m)
    src = {}

    def spans(t0, seq):
        """seq [(끝 분, 참 | 거짓 | None)] · t0 분에 붙어 있음 → [[붙음, 빠짐 | None] …]."""
        out, on = [[hh(t0), None]], True
        for t, ok in seq:
            if t <= t0 or ok is None:
                continue
            if on and not ok:
                out[-1][1], on = hh(t), False
            elif not on and ok:
                out.append([hh(t), None])
                on = True
        return out

    n = 0
    for r in want:
        code = r["code"]
        f = cf.get(code) or {}
        sp = r.setdefault("chipSpans", {})
        for ch in SPAN_CHIPS:
            if ch not in (r.get("chips") or []):
                continue
            ts = [x for x in (_hm4((r.get("chipAt") or {}).get(ch)), _hm4(f.get(ch))) if x]
            if not ts:
                continue                               # 처음 붙은 때를 모름 — 구간을 안 만듦(짐작 안 함)
            t0 = int(min(ts)[:2]) * 60 + int(min(ts)[2:])
            if ch == "현재상승":
                bs, per, ln = (b1[code], "1분봉", 1) if b1.get(code) else (b5.get(code) or [], "5분 어림", BAR_MIN)
                if not bs:
                    continue
                op0 = bs[0][1]
                seq = [(m + ln, (cl / op0 - 1) * 100 >= pct) for m, _o, cl, _v in bs]
            elif ch == "거래비율":
                bs, f_, per = b5.get(code) or [], fl.get(code), "5분 어림"
                if not bs or not f_:
                    continue                           # 봉 · 풀린 주식수가 없음 — 처음 시각만 남김(짐작 안 함)
                import turnover
                amt, seq = 0, []
                for m, _o, cl, v in bs:
                    amt += cl * v
                    tv = turnover.calc(cl, amt, f_)[1]   # 거래 비율 셈 한 곳(turnover.calc · 단타 리뷰 ① 11-26)
                    seq.append((m + BAR_MIN, None if tv is None else tv >= t_pct))
            else:
                bs, pv, per = b5.get(code) or [], p5.get(code), "5분 어림"
                if not bs or not pv:
                    continue
                vc = pc = 0
                seq, gap = [], False
                for m, _o, _cl, v in bs:
                    vc += v
                    if pv.get(m) is not None and not gap:
                        pc += pv[m]
                    else:
                        gap = True
                    seq.append((m + BAR_MIN, None if gap or pc <= 0 else vc / pc * 100 >= p_pct))
            sp[ch] = spans(t0, seq)
            if ch not in (r.get("spanChips") or []):
                r["spanChips"] = list(r.get("spanChips") or []) + [ch]
            src.setdefault(ch, {}).setdefault(per, 0)
            src[ch][per] += 1
            n += 1
    b["meta"]["spanFill"] = {"ver": SPAN_VER, "src": src,
                             "note": "칩 기록 전 판 — 이미 붙은 현재상승 · 거래비율급증 · 거래비율만 처음 붙은 때부터 장 끝까지 봉 끝마다 다시 셈(종목 · 칩 목록은 그대로) · src 는 칩마다 1분봉 · 5분 어림 종목 수"}
    return n


MIN_CODES_MAX = 40            # 분마다 값 주소 한 번에 받는 종목 수 끝


def min_series(proxy, day, codes):
    """그날 08:00 ~ 정규장 끝 분마다 값 — 1분봉(candles 1m · 08:00 ~ 20:00 을 이미 쌓음)에서 셈 · 따로 쌓지 않음(같은 값 두 곳 안 됨).
    → {code: {t [「HHMM」 봉 끝], px [종가], vol [누적 거래량], turn [누적 거래대금 어림 ÷ (풀린 주식수 × 종가) × 100 | None], prevVol [앞 거래일 같은 분째 누적 | None]}} ·
    봉이 없는 종목은 빠짐(0 으로 안 채움) · 프리장 분은 넥스트레이드 · 누적은 08:00 부터(프리장 + 정규장) · 같은 분째는 프리장 분은 프리장 연 때 · 정규장 분은 정규장 연 때 기준(늦게 연 날).
    재권님 「프리장부터 종가까지 칩에 필요한 모든 정보는 쌓아지게 해줘」(11-26 14:38) · 「셀수 있는정보들 다 세서 서버에 남겨놔」 → 안에 「응」(15:2x)."""
    import company_profile, market_hours, turnover
    fl = company_profile.floats() or {}
    m4 = lambda t: int(t[:2]) * 60 + int(t[2:4])
    pre0 = m4(market_hours.PRE_OPEN)
    o, dt = _open_min(proxy, day), datetime.strptime(day, "%Y%m%d").replace(hour=12, tzinfo=KST)
    c = _close_min(proxy, dt)
    b = board(proxy, day) or {}
    prev = (b.get("meta") or {}).get("prevDay")
    po = (OPEN_AT[0] * 60 + OPEN_AT[1] + late_min(proxy, day=prev)) if prev else None
    q = "SELECT code, ts, close, volume FROM candles WHERE period = '1m' AND ts >= ? AND ts < ? AND code IN (%s) ORDER BY ts" % ",".join("?" * len(codes))
    hm = lambda m: "%02d%02d" % divmod(m, 60)
    cur, pv = {}, {}
    with proxy.db_conn() as conn:
        for code, ts, cl, v in conn.execute(q, [day + hm(pre0), day + hm(c)] + list(codes)):
            if cl:
                cur.setdefault(code, []).append((m4(ts[8:12]), cl, v or 0))
        if prev:
            import pre_flow
            pp, pt = pre_flow._pre_open_min(proxy, prev), pre_flow._pre_open_min(proxy, day)   # 프리장 분은 프리장 연 뒤 몇 분째 · 정규장 분은 정규장 연 뒤 몇 분째(prev_vols_at 과 한 셈 · 개념정의 덧 11-26)
            for code, ts, _cl, v in conn.execute(q, [prev + hm(pre0), prev + hm(po + c - o)] + list(codes)):
                pm = m4(ts[8:12])
                pv.setdefault(code, []).append((pm - pp + pt if pm < po else pm - po + o, v))   # 빈 봉은 None — 그 뒤 앞 날 누적은 못 잼(단타 리뷰 ② 11-30)
    out = {}
    for code, bars in cur.items():
        f, acc = fl.get(code), 0
        pc = []
        s = 0
        for t, v in pv.get(code, []):
            s = None if s is None or v is None else s + v   # 빈 봉이 나오면 그 뒤 누적은 null(0 으로 더하지 않음)
            pc.append((t, s))
        pc.sort(key=lambda x: x[0])                    # 프리장만 더 옮겨진 날 옮긴 분 차례가 뒤섞임 — 고르는 줄이 차례대로 훑게(개념정의 덧 11-26)
        T, P, V, R, PV = [], [], [], [], []
        amt, j, last = 0, 0, None
        for t, cl, v in bars:
            acc += v
            amt += cl * v
            while j < len(pc) and pc[j][0] <= t:
                last = pc[j][1]
                j += 1
            T.append(hm(t + 1))
            P.append(cl)
            V.append(acc)
            R.append(turnover.calc(cl, amt, f)[1] if f else None)   # 거래 비율 셈 한 곳(turnover.calc · 단타 리뷰 ① 11-26)
            PV.append(last if pc else None)
        out[code] = {"t": T, "px": P, "vol": V, "turn": R, "prevVol": PV}
    return {"day": day, "prevDay": prev, "from": hm(pre0), "to": hm(c), "floatKnown": bool(fl), "rows": out}


def _cf_clear(proxy, day, chips):
    """칩 처음 시각 표에서 그날 룰이 바뀐 칩 줄을 지움(["*"] 면 그날 전부) — 옛 룰로 붙은 시각이 「한 번 붙은 칩」 으로 살아나지 않게. 장중 기록은 dt30_chip_log 에 그대로."""
    with proxy._db_lock, proxy.db_conn() as conn:
        conn.execute(_CF_SCHEMA)
        if "*" in chips:
            conn.execute("DELETE FROM chip_first WHERE day = ?", (day,))
        elif chips:
            conn.execute("DELETE FROM chip_first WHERE day = ? AND chip IN (%s)" % ",".join("?" * len(chips)), [day] + list(chips))


def backfill(proxy, today, limit=BACKFILL_DAYS, since=None, today_too=False):
    """today 앞 limit 거래일 중 판이 없는 날을 다시 세어 남긴다(라이브로 굳힌 날은 안 건드린다). 남긴 날 수."""
    ds = _trade_days(proxy, today, limit)
    have, keep_live, redo, base = set(), {}, {}, []
    sig = rule_sig(proxy)                              # 못 읽으면 None — 룰로는 다시 세지 않는다
    for d in days(proxy):                              # 관심 없이 세어 둔 되채운 날(watchSrc 칸 전)은 한 번 다시 센다(11-12 「응」)
        got = _load(proxy, d, strict=True)            # 못 읽으면 되채우기 통째 멈춤 — 판 없음으로 보고 다시 지어 덮지 않게(단타 리뷰 ②)
        m = (got[0].get("meta") or {}) if got else {}
        if got and PAST_FROZEN and d < today:
            have.add(d)                                # 있는 지난 판은 그대로(PAST_FROZEN)
            continue
        stale = got and (m.get("capMinEok") != cap_min_eok() or (not m.get("allRows") and d < ALL_ROWS_SINCE))   # 문턱이 바뀐 판 · 줄을 자르던 옛 판(라이브로 굳힌 날 포함)은 한 번 다시 센다
                                                       # — 그 뒤 라이브 판(allRows 없음)은 날마다 다시 짓지 않는다(개념정의 덧 11-23 · 장중 기록을 어림 판으로 덮지 않게)
        lm = m.get("lateMin") if isinstance(m.get("lateMin"), int) else 0
        late_old = m.get("rebuilt") and not isinstance(m.get("lateMin"), int) and late_min(proxy, day=d) > 0   # 늦게 연 날을 09:00 기준으로 다시 지은 판(11-24 전) — 한 번 다시 센다
        old_watch = m.get("rebuilt") and m.get("watchSrc") != "지금 룰"   # 관심을 하트 · 그날 문서로 센 옛 판(11-25 전) — 한 번 다시 센다(재권님 「관심은 지금룰로만」)
        old_watch = old_watch or (m.get("rebuilt") and d >= MONEY_SINCE and m.get("moneyVer") != MONEY_VER)   # 돈몰림 없이 지은 판 — 한 번 다시(11-25 21:4x 「진행해」)
        old_watch = old_watch or (m.get("rebuilt") and d >= US_SINCE and m.get("usVer") != US_VER)   # 미국강세 없이 지은 판 — 한 번 다시(11-26 11:4x 「응」)
        if got and sig and d < today:                  # 칩 룰 값이 판을 지은 때와 다르면 다시 셈 — 장중 판도 장중 기록은 남기고(재권님 「나」 11-26)
            if not m.get("ruleSig"):
                base.append(d)                         # 지문이 생기기 전 판 — 지금 룰로 지은 것으로 보고 지문만 찍음(한꺼번에 다 다시 짓지 않게)
            elif rule_diff(m["ruleSig"], sig):
                redo[d] = rule_diff(m["ruleSig"], sig)
                stale = True
        if not stale and not late_old and not old_watch and not (m.get("rebuilt") and ("watchSrc" not in m or m.get("viUntil") != "%02d:%02d" % _sh(PAST_LATE, lm))):   # (재권님 「기준 3000억 이상이라고 몇번을 말했는데」 11-23 19:0x)
            have.add(d)                                # VI 창이 다른 되채운 날(11-13 전)도 한 번 다시 센다
        elif m.get("liveBefore"):
            keep_live[d] = m["liveBefore"]
        elif stale and not m.get("rebuilt"):           # 라이브로 굳힌 날 — 덮이는 장중 기록을 한 벌 남긴다(today_too 와 같은 꼴)
            old = got[0]
            keep_live[d] = {"savedAt": got[1], "buyAt": old.get("buyAt"), "meta": old.get("meta"),
                            "rows": [{k: r.get(k) for k in ("code", "name", "rank", "chips", "subs", "n", "buy", "buyAt", "buyTs", "buySrc", "pct", "rise", "px", "pxSrc", "lock", "lockAt", "chipAt", "subAt", "viAt", "surgeAt", "viPx", "pxMin", "px1", "turnMin", "volDay")}
                                     for r in old.get("rows") or []]}
    n = 0
    cfg = proxy.load_secrets()
    for i, d in enumerate(ds[:limit]):
        if d in have or i + 1 >= len(ds) or (since and d < since):
            continue
        b = rebuild(proxy, d, ds[i + 1], cfg)
        if b and b["rows"]:
            if d in keep_live:                         # 장중에 고른 기록은 다시 세도 이어 남기고 그 값을 되돌린다(live_merge)
                b["meta"]["liveBefore"], b["meta"]["redoneFromLive"] = keep_live[d], True
                live_merge(b, data_only=bool(d in redo or (keep_live[d].get("meta") or {}).get("ruleSig")))   # 룰이 바뀌어 다시 셈 · 지문 있는 장중 판 — 값만 되돌림
            if sig:
                b["meta"]["ruleSig"] = sig
            if d in redo:
                b["meta"]["ruleRedo"] = {"at": _now().strftime("%Y-%m-%d %H:%M"), "chips": redo[d],
                                         "note": "칩 룰 값이 판을 지은 때와 달라 지금 룰로 다시 셈 — 장중 기록은 meta.liveBefore · 칩 기록 표에 그대로"}
                _cf_clear(proxy, d, redo[d])
                chip_first_backfill(proxy, d, b)
                b["meta"]["cfVer"] = CF_VER
            _redo_gone(proxy, d, b)
            _store(proxy, b)
            n += 1
    if PAST_FROZEN:                                    # 있는 지난 판에 지문 찍기 · 공식 채우기 · 장중 값 되돌리기로 덮어 저장하지 않음 — 새로 지은 날은 위에서 지을 때 다 채움
        base = []
    for d in base:                                     # 지문만 찍기
        got = _load(proxy, d)
        if got and not (got[0].get("meta") or {}).get("ruleSig"):
            got[0].setdefault("meta", {})["ruleSig"] = sig
            got[0]["meta"]["ruleSigBase"] = True       # 지문이 생긴 날(11-26) 찍음 — 그때 룰로 지었는지는 모름
            _store(proxy, got[0])
    for d in days(proxy)[:limit]:                      # 칩 시각 공식(CF_VER)을 남은 판마다 한 번 — 기록이 없던 칩도 시각을 갖게(11-23 19:0x 「공식도 있어야해」)
        if PAST_FROZEN and d < today:
            continue                                   # 있는 지난 판은 그대로(PAST_FROZEN) — 오늘 판(닫힌 뒤 돈몰림 · 칩 시각 공식 · 장중 값 되돌리기)은 돈다(개념정의 검수 12-01)
        got = _load(proxy, d)
        m = (got[0].get("meta") or {}) if got else {}
        if got and m.get("liveBefore") and not m.get("liveMerged"):
            try:                                       # 라이브로 굳힌 날을 다시 지은 판 — 장중에 적은 값을 되돌림(재권님 「목록 왜 또 바뀐거지?」 11-24)
                if live_merge(got[0]):
                    _store(proxy, got[0])
            except Exception as e:
                print("  [단타 30] %s 장중 값 못 되돌림 — %s" % (d, proxy.safe_message(e, 120)), flush=True)
        if got and d < today and m.get("prevDay") and m.get("tradeVer") != TRADE_VER:   # 거래 값 · 풀린 시총 어림을 남은 되채운 판마다 한 번(다시 짓지 않고 · 11-23 20:2x 「응」)
            try:
                if _past_trade(proxy, d, m["prevDay"], got[0].get("rows") or []):   # 봉을 못 읽은 날은 표시를 안 찍어 다음 바퀴에 다시(개념정의 덧 ②)
                    got[0]["meta"]["tradeVer"] = TRADE_VER
                    _store(proxy, got[0])
            except Exception as e:
                print("  [단타 30] %s 거래 값 못 채움 — %s" % (d, proxy.safe_message(e, 120)), flush=True)
        if (got and not m.get("rebuilt") and d >= MONEY_SINCE and m.get("moneyFill") != MONEY_VER
                and (d < today or _now().strftime("%H%M") > __import__("sector_flow").END)):   # 오늘은 섹터 수급 마지막 칸이 닫힌 뒤(sector_flow.END 한 곳 · 개념정의 덧 11-25)
            try:
                if money_log_fill(proxy, d, got[0]) is not None:
                    got[0]["meta"]["moneyFill"] = MONEY_VER
                    _store(proxy, got[0])
            except Exception as e:
                print("  [단타 30] %s 돈몰림 못 채움 — %s" % (d, proxy.safe_message(e, 120)), flush=True)
        ls = (data_since(proxy).get("칩 붙음·빠짐") or {}).get("since")
        if got and m.get("rebuilt") and ls and d < ls and m.get("cfVer") == CF_VER and (m.get("spanFill") or {}).get("ver") != SPAN_VER:
            try:                                       # 칩 기록 전 판 — 붙은 현재상승 · 거래비율급증 들고 남을 봉으로(재권님 11-26 「다시 셀 수 있는 것은 다시 세고」)
                if past_span_fill(proxy, d, got[0]) is not None:
                    _store(proxy, got[0])
            except Exception as e:
                print("  [단타 30] %s 칩 구간 다시 못 셈 — %s" % (d, proxy.safe_message(e, 120)), flush=True)
        if got and not m.get("rebuilt") and US_SINCE <= d < US_LIVE_SINCE and m.get("usFill") != US_VER:   # 미국강세 전에 장중에 지은 판(11-24 · 11-25)
            try:
                if us_live_fill(proxy, d, got[0]) is not None:
                    got[0]["meta"]["usFill"] = US_VER
                    _store(proxy, got[0])
            except Exception as e:
                print("  [단타 30] %s 미국강세 못 채움 — %s" % (d, proxy.safe_message(e, 120)), flush=True)
        if got and got[0].get("closed", True) and (got[0].get("meta") or {}).get("cfVer") != CF_VER:
            try:
                chip_first_backfill(proxy, d, got[0])
                got[0]["meta"]["cfVer"] = CF_VER
                _store(proxy, got[0])
            except Exception as e:
                print("  [단타 30] %s 칩 시각 공식 못 채움 — %s" % (d, proxy.safe_message(e, 120)), flush=True)
    if today_too and ds:                               # 오늘 판 — 14:00 칸까지 닫혔는데 오늘 바뀐 룰(meta.rules 칸) 전에 센 판이면 쌓인 값으로 한 번 다시 센다
        got = _load(proxy, today)                      # (재권님 「오늘 마뀐걸로 새로 해서 해줘」 11-12 15:2x · 그때 고른 기록은 덮인다)
        if got and got[0].get("closed") and "rules" not in (got[0].get("meta") or {}):
            b = rebuild(proxy, today, ds[0], cfg)
            if b and b["rows"]:
                b["meta"]["redoneFromLive"] = True
                old = got[0]                           # 덮이는 장중 기록을 한 벌 남긴다 — 되살릴 수 있게(개념정의 덧 11-12)
                b["meta"]["liveBefore"] = {"savedAt": got[1], "buyAt": old.get("buyAt"), "meta": old.get("meta"),
                                           "rows": [{k: r.get(k) for k in ("code", "name", "rank", "chips", "subs", "n", "buy", "buyAt", "pct", "rise", "px", "pxSrc")}
                                                    for r in old.get("rows") or []]}
                _redo_gone(proxy, today, b)
                _store(proxy, b)
                n += 1
    return n


def _nx_1m(proxy, cfg, code, day, hhmm):
    """그날 넥스트레이드 1분봉 중 hhmm 에 끝난 봉(없으면 그 앞 마지막 프리장 봉)의 종가 · 거래량 합 — 못 받으면 (None, None)."""
    import nxt_pre
    data = proxy.kis_get(cfg, "/uapi/domestic-stock/v1/quotations/inquire-time-dailychartprice",
                         {"FID_COND_MRKT_DIV_CODE": "NX", "FID_INPUT_ISCD": code, "FID_INPUT_HOUR_1": hhmm + "00",
                          "FID_INPUT_DATE_1": day, "FID_PW_DATA_INCU_YN": "Y", "FID_FAKE_TICK_INCU_YN": ""},
                         "FHKST03010230")
    if data is None:
        return None, None
    vol, last = 0, None
    for r in data.get("output2") or []:
        t = str(r.get("stck_cntg_hour") or "")[:4]
        if r.get("stck_bsop_date") != day or not (nxt_pre.PRE_FROM <= t <= hhmm):
            continue
        cv = proxy._num(r.get("cntg_vol"), int)
        if cv is None:
            vol = None                                 # 체결량 빈 줄 — 그 시각까지 거래량 못 잼(0 으로 안 더함 · 단타 리뷰 ② 11-30)
        elif vol is not None:
            vol += cv
        if last is None or t > last[0]:
            last = (t, proxy._num(r.get("stck_prpr"), int))
    return (last[1] if last else None), vol


def nx_quotes(proxy, cfg, codes, day, hm):
    """그날(day · 거래일) 넥스트레이드 NX_AT 값 — {code: {day, px, src, vol}} · 08:05 전이면 {} · 지금 못 하면 None(다음 바퀴에 다시).
    NX_AT ~ NX_NOW_UNTIL 은 멀티 시세 현재가(src 「now」 · 30종목 묶음) · 그 뒤는 그 시각까지 1분봉 마지막 종가(src 「1m」 · 종목마다 · NX_SKIP 동안은 None).
    거래가 없던 종목 · 못 받은 종목은 px null(0 아님). 단타 판(nx_fill)과 종가배팅 판(closing_bet)이 함께 쓴다 — 셈은 여기 한 곳."""
    if hm < NX_AT[0] * 60 + NX_AT[1]:
        return {}
    hhmm = "%02d%02d" % NX_AT
    out = {}
    if hm < NX_NOW_UNTIL[0] * 60 + NX_NOW_UNTIL[1]:
        import nxt_pre
        q = nxt_pre.fetch_nx(proxy, cfg, codes, gap=0)
        if not q:
            return None                                # 하나도 못 받음 — 다음 바퀴에 다시(NX_NOW_UNTIL 넘으면 1분봉으로)
        for c in codes:
            v = q.get(c)
            out[c] = ({"day": day, "px": None, "src": None, "vol": None} if v is None          # 못 받음(NX 미상장 · 응답 없음)
                      else {"day": day, "px": v["price"] if v.get("vol") else None, "src": "now", "vol": v.get("vol")})   # 거래 없으면 null
        return out
    lo, hi = NX_SKIP
    if lo[0] * 60 + lo[1] <= hm < hi[0] * 60 + hi[1]:
        return None
    for c in codes:
        px, vol = _nx_1m(proxy, cfg, c, day, hhmm)
        out[c] = {"day": day, "px": px if vol else None, "src": "1m" if vol is not None else None, "vol": vol}
    return out


def nx_fill(proxy, cfg, day, hm):
    """그날(day · 거래일) NX_AT 에 앞 판 종목의 넥스트레이드 값을 그 판에 적는다 — rows[].nx {day, px, src, vol} · meta.nxAt · nxDay.
    값 셈은 nx_quotes 한 곳. 앞 판만 — 지난 날 되채움은 안 함(지시 밖).
    1 적음 · 0 적을 것 없음(앞 판 없음 · 이미 적음 · 08:05 전) · None 지금 못 함(다음 바퀴에 다시)."""
    if hm < NX_AT[0] * 60 + NX_AT[1]:
        return 0
    prev = [d for d in days(proxy) if d < day]
    got = _load(proxy, prev[0]) if prev else None
    if not got:
        return 0
    b = got[0]
    if b.get("meta", {}).get("nxDay") == day:
        return 0                                       # 이미 적었다(현재가든 1분봉이든 한 번)
    q = nx_quotes(proxy, cfg, [r["code"] for r in b["rows"]], day, hm)
    if q is None:
        return None
    asked = {r["code"] for r in b["rows"]}
    got = _load(proxy, prev[0])                        # 값을 받는 동안 그 판이 바뀌었을 수 있음 — 들고 있던 판으로 덮지 않고 지금 판을 다시 읽어 nx 칸만 더함(12-01 10:14 되돌린 11-30 판을 재시작 전 판으로 덮음 · 받은 정보 룰 11-30)
    if not got or (got[0].get("meta") or {}).get("nxDay") == day:
        return 0
    b = got[0]
    for r in b["rows"]:
        if r["code"] in asked:                         # 물은 종목만 — 새로 든 줄은 물은 적이 없어 칸을 안 만듦
            r["nx"] = q.get(r["code"]) or {"day": day, "px": None, "src": None, "vol": None}
    b["meta"].update(nxAt="%02d:%02d" % NX_AT, nxDay=day,
                     nxNote="nx — 다음 거래일 넥스트레이드 %02d:%02d 값(src now = 그때 현재가 · 1m = 그날 그 시각까지의 1분봉 마지막 종가) · 거래가 없거나 못 받으면 px null" % NX_AT)
    _store(proxy, b)
    return 1


PRE_END = (8, 50)            # 오늘 판 rows[].pre — 넥스트레이드 프리장(08:00~08:50)이 닫힌 뒤 마지막 체결 값을 판에 굳힌다(작업우선순위 · 시황분석1 화면 11-20 · 재권님 그림에 「응 맞아」 10:53)
PRE_HOURS = ("084900", "081900")   # 1분봉 끝 시각 — 30줄씩 · 뒤 칸에 체결이 없을 때만 앞 칸을 부른다


def _pre_last(proxy, cfg, code, day):
    """그날 넥스트레이드 1분봉 08:00~08:49 중 마지막 체결 봉 → (종가, "HH:MM") · 체결 없음 ("none", None) · 못 받음 (None, None)."""
    for hour in PRE_HOURS:
        data = proxy.kis_get(cfg, "/uapi/domestic-stock/v1/quotations/inquire-time-itemchartprice",
                             {"FID_ETC_CLS_CODE": "", "FID_COND_MRKT_DIV_CODE": "NX", "FID_INPUT_ISCD": code,
                              "FID_INPUT_HOUR_1": hour, "FID_PW_DATA_INCU_YN": "Y"}, "FHKST03010200")
        if data is None or str(data.get("rt_cd", "0")) != "0":
            return None, None
        best = None
        for r in data.get("output2") or []:
            t = str(r.get("stck_cntg_hour") or "")[:4]
            if r.get("stck_bsop_date") != day or not ("0800" <= t <= "0849") or not proxy._num(r.get("cntg_vol"), int):
                continue
            if best is None or t > best[0]:
                best = (t, proxy._num(r.get("stck_prpr"), int))
        if best:
            m = int(best[0][:2]) * 60 + int(best[0][2:]) + 1      # 1분봉 시각은 그 분의 시작 — 끝난 때로 적는다(08:49 봉 → 08:50)
            return best[1], "%02d:%02d" % divmod(m, 60)
    return "none", None


def pre_fill(proxy, cfg, b, hm):
    """오늘 판(b) 줄 중 rows[].pre 가 없는 줄에 프리장 끝 값을 적는다 — {pct, at, px, prev} · 체결이 없었으면 null(0 아님).
    pct 는 넥스트 전일 종가(멀티 시세 inter2_prdy_clpr) 대비 — 홀딩스 /api/kis/prices pct 와 같은 기준. 1분봉 NX 는 오늘 것만 주므로 지난 판은 못 채운다.
    PRE_END 전 · NX_SKIP 동안은 안 함 · 못 받은 줄은 키를 안 만들어 다음 바퀴에 다시. 적은 줄 수."""
    if hm < PRE_END[0] * 60 + PRE_END[1] or b.get("day") != _now().strftime("%Y%m%d"):
        return 0
    lo, hi = NX_SKIP
    if lo[0] * 60 + lo[1] <= hm < hi[0] * 60 + hi[1]:
        return 0
    todo = [r for r in b.get("rows") or [] if "pre" not in r]
    if not todo:
        return 0
    import nxt_pre
    q = nxt_pre.fetch_nx(proxy, cfg, [r["code"] for r in todo], gap=0)
    n = 0
    for r in todo:
        px, at = _pre_last(proxy, cfg, r["code"], b["day"])
        if px is None:
            continue
        prev = (q.get(r["code"]) or {}).get("prev_close") or None
        if px == "none":
            r["pre"] = None
        elif not prev:
            continue                                   # 전일 종가를 못 받음 — 다음 바퀴에 다시
        else:
            r["pre"] = {"pct": round((px - prev) / prev * 100, 2), "at": at, "px": px, "prev": prev}
        n += 1
    if n:
        b["meta"]["preNote"] = ("pre — 오늘 넥스트레이드 프리장 마지막 체결(%02d:%02d 전) 값 · pct 는 넥스트 전일 종가 대비 · at 그 봉이 끝난 때 · "
                                "체결이 없었으면 null · 키가 없으면 아직 못 받음" % PRE_END)
    return n


def days(proxy):
    try:
        with proxy.db_conn() as conn:
            return [d for (d,) in conn.execute("SELECT day FROM dt30 ORDER BY day DESC LIMIT ?", (DAYS_KEEP,))]
    except Exception:
        return []


PX_MIN = (1, 2, 3, 4, 5)     # 「개장 N분 뒤 값」(rows[].pxMin) — 재권님 「사는 시간도 쓸수있게 해줘 9시 1분~ 5분 사이에 살거야」(11-19 12:2x) ·
                             # N=1 이 「09:01 값」(px1 · 재권님 「9시 1분 등락도 넣어줘 이쯤 살거니깐」 11-18 19:1x)


def _open_min(proxy, day, b=None):
    """그날 정규장 여는 시각(분) — 보통 날 OPEN_AT · 늦게 여는 날(수능 10:00)은 늦은 분만큼 뒤(11-19 「응 해줘」).
    판(b)에 저장된 meta.lateMin 을 먼저 쓴다 — 장 시각 표(market-hours 문서)는 개발 폴더에만 있어 메인 · 중간서버가 읽으면 0 이 된다(qa 걸림 11-19 13:58)."""
    lm = ((b or {}).get("meta") or {}).get("lateMin")
    if not isinstance(lm, int):
        lm = late_min(proxy, day=day)
    return OPEN_AT[0] * 60 + OPEN_AT[1] + lm


def _hhmm(m):
    return "%02d:%02d" % divmod(m, 60)


def _vipx_fill(proxy, b):
    """VI 발동 때 값이 없는 줄(viAt 만 있음) — 그 분 1분봉 시가(src 「1m」 · DB candles) · 없으면 viPx null(못 잼).
    VI 가 없는 줄은 viPx null. 저장 안 함(읽을 때) — 재권님 「매수 타이밍을 9시1분 과 vi발동 두개를 고를수 있게」(11-18 19:2x)."""
    rows = b.get("rows") or []
    for r in rows:
        r.setdefault("viPx", None)
    old = [r for r in rows if not r.get("viAt") and "VI" in ((r.get("subs") or {}).get("VI·급등") or [])]
    if old:                                            # 시각 칸 전 판(11-18 전 · 그날 판 처음 셈) — 그날 쌓인 VI 사건(vi_stats.vi_events)의 첫 발동
        try:
            with proxy.db_conn() as conn:
                ev = {}
                for c, at, px in conn.execute("SELECT code, at, price FROM vi_events WHERE day = ? AND kind = 'VI' ORDER BY at", (b["day"],)):
                    ev.setdefault(c, (at, px))         # 그 종목 그날 첫 발동(이른 시각 먼저 · 개념정의 덧 11-19)
        except Exception:
            ev = {}
        for r in old:
            if r["code"] in ev:
                r["viAt"] = ev[r["code"]][0]
                if ev[r["code"]][1]:
                    r["viPx"] = {"at": ev[r["code"]][0], "px": ev[r["code"]][1], "src": "vi"}
    olds = [r for r in rows if not r.get("surgeAt") and not r.get("surgeApprox") and "급등" in ((r.get("subs") or {}).get("VI·급등") or [])]
    if olds:                                           # 〃 급등 — 그날 쌓인 급등 사건의 첫 시각(이 서버가 처음 본 때 · 판 viAt 과 같은 출처) · 저장 안 함
        try:
            with proxy.db_conn() as conn:
                sv = {}
                for c, at in conn.execute("SELECT code, at FROM vi_events WHERE day = ? AND kind = '급등' ORDER BY at", (b["day"],)):
                    sv.setdefault(c, at)
        except Exception:
            sv = {}
        for r in olds:
            if r["code"] in sv:
                r["surgeAt"] = sv[r["code"]]
    need = [r for r in rows if r.get("viAt") and not r.get("viPx")]
    if not need:
        return 0
    got = {}
    with proxy.db_conn() as conn:
        for r in need:
            ts = b["day"] + r["viAt"][0:2] + r["viAt"][3:5]
            row = conn.execute("SELECT open FROM candles WHERE period = '1m' AND code = ? AND ts = ?", (r["code"], ts)).fetchone()
            if row and row[0]:
                got[r["code"]] = row[0]
    for r in need:
        v = got.get(r["code"])
        r["viPx"] = {"at": r["viAt"], "px": v, "src": "1m"} if v else None
    return len(got)


def _pxmin_fill(proxy, b):
    """줄마다 rows[].pxMin {"N": {at, px, src 「1m」}} — 여는 시각 + N분의 값 = 그 앞 1분봉(여는 시각 + N − 1 분 봉) 종가(DB candles 1m).
    이미 있는 칸은 그대로 · 1분봉이 없는 칸은 비워 둔다(null 은 _pxmin_live · board 가 채움). px1 = pxMin "1"(옛 판에 px1 이 있으면 그대로).
    meta.pxMinAt · px1At 를 적는다. 그날 판은 고리가 분마다 적고(_pxmin_live) · 지난 판은 1분봉이 남은 날만(11-12 부터) 읽을 때 채운다(저장 안 함)."""
    _vipx_fill(proxy, b)
    rows = b.get("rows") or []
    o = _open_min(proxy, b["day"], b)
    at = {str(n): _hhmm(o + n) for n in PX_MIN}
    b["meta"]["pxMinAt"] = at
    b["meta"]["px1At"] = at["1"]
    n_got = 0
    with proxy.db_conn() as conn:
        for n in PX_MIN:
            k = str(n)
            need = [r for r in rows if not (r.get("pxMin") or {}).get(k)]
            if not need:
                continue
            ts = b["day"] + _hhmm(o + n - 1).replace(":", "")
            got = _m1_px(conn, b["day"], [r["code"] for r in need], ts, "close")   # 거래량 0 채움 봉은 건너뜀
            for r in need:
                v = got.get(r["code"])
                if v:
                    r.setdefault("pxMin", {})[k] = {"at": at[k], "px": v, "src": "1m"}
                    n_got += 1
    for r in rows:
        if not r.get("px1") and (r.get("pxMin") or {}).get("1"):
            r["px1"] = r["pxMin"]["1"]
    _trade_min_fill(proxy, b)                          # 사는 때 거래 값 둘(turnMin · volDay) — 같은 1분봉 · 같은 때(11-24)
    return n_got


def _pxmin_live(proxy, cfg, b, n):
    """그날 판 — 여는 시각 + N분이 지난 뒤 한 번: 1분봉 종가를 적고 · 1분봉이 없는 종목은 그때 현재가(src 「now」 · 늦음이 NOW_OK_MIN 분 안일 때만) ·
    그것도 없으면 null(못 잼). 그 칸이 적힌 줄(null 포함)은 다시 안 본다 — 새로 든 종목은 다음 바퀴에."""
    _pxmin_fill(proxy, b)
    k = str(n)
    left = [r for r in b["rows"] if not (r.get("pxMin") or {}).get(k)]
    m = _open_min(proxy, b["day"], b) + n
    late = _now().hour * 60 + _now().minute - m
    if left and late <= NOW_OK_MIN:
        q, _ = proxy.fetch_quotes_multi(cfg, [r["code"] for r in left])
        for r in left:
            p = (q.get(r["code"]) or {}).get("price")
            if p:
                r.setdefault("pxMin", {})[k] = {"at": _hhmm(m), "px": p, "src": "now"}
    for r in b["rows"]:
        r.setdefault("pxMin", {}).setdefault(k, None)
        if n == 1 and not r.get("px1"):
            r["px1"] = r["pxMin"]["1"]


# ── 사는 때 거래 값 둘 (2026-11-24 재권님 「응 해줘」 16:5x · 시황분석1 과 논의 — 「전날 같은 시각 대비」 는 빼고 「전일대비 거래량」 은 9시 25분에)
#    rows[].turnMin {"1"~"5": {at, turn, src} | null} — 여는 시각 + N분까지의 「유통 대비 거래 %」(pxMin 과 같은 칸) ·
#        1분봉(여는 시각 봉 ~ 여는 시각 + N − 1 봉)의 Σ(종가 × 거래량) ÷ (풀린 주식수 × 그 끝 봉 종가) × 100 — 대금은 1분봉 어림(src 「1m」)
#    rows[].volDay {at, pct, vol, prevVol, src} | null — 여는 시각 + VOL_DAY_MIN 분까지 정규장 누적 거래량(한국거래소 · 프리장 뺌 · 거래 값 시각 칸 turnover_slot) ÷
#        전날 하루 거래량(한국거래소 · turnover_day · 화면 prevDayVol 과 같은 기준) × 100 — 재권님 「프리장 미포함으로 하고 전일대비 거래량」(11-24 16:5x · 시황분석1 경유) ·
#        시각 칸은 VOL_SLOT_LOOK 분 안 마지막 칸(at 에 그 칸 시각) · 칸은 오늘 · 전날만 남아(turnover.SLOT_KEEP_DAYS) 지난 판은 장중에 적어 저장한 날만
#    meta.turnMinAt · volDayAt — 그 시각(늦게 연 날은 그만큼 뒤). 그날 판은 그 분이 끝난 뒤에만 적는다(덜 찬 봉으로 안 셈) ·
#    풀린 주식수 · 1분봉 · 전날 일봉이 없으면 null(못 잼 · 0 아님). 지난 판은 1분봉이 남은 날만(11-11 부터) 읽을 때 채운다(저장 안 함).
VOL_DAY_MIN = 25             # 전일대비 거래량을 재는 때 — 여는 시각 + 이 분(보통 09:25 · 재권님 「9시 25분에 보이는걸로」 11-24)
TURN_MIN_UPTO = 30           # 유통 대비 거래를 분마다 적는 끝 — 여는 시각 + 이 분(칩 찬 분 값으로 거르려고 · 11-24 · 옛 기준 시각 끝 30분)
VOL_SLOT_LOOK = 5            # 그 시각 칸이 없으면 이 분 안 앞 칸까지(거래 값 받기가 1분마다라 칸이 1~2분 띄엄)


def _trade_min_fill(proxy, b, now=None):
    """위 「사는 때 거래 값 둘」 한 곳 — 줄에 turnMin · volDay 를 채운다(이미 있는 값은 그대로) · 새로 적은 칸 수."""
    import company_profile
    rows = b.get("rows") or []
    if not rows:
        return 0
    now = now or _now()
    day = b["day"]
    o = _open_min(proxy, day, b)
    today = day == now.strftime("%Y%m%d")
    hm = now.hour * 60 + now.minute - 1 if today else 24 * 60   # 그날 판은 1분 늦게 — 끝난 봉을 1분봉 받기(1분마다)가 가져온 뒤(pxMin 고리 +1 과 같게)
    if day > now.strftime("%Y%m%d"):
        return 0
    b["meta"]["turnMinAt"] = {str(n): _hhmm(o + n) for n in range(1, TURN_MIN_UPTO + 1)}
    b["meta"]["volDayAt"] = _hhmm(o + VOL_DAY_MIN)
    fl = company_profile.floats()
    codes = [r["code"] for r in rows]
    q = ",".join("?" * len(codes))
    lo, hi = day + _hhmm(o).replace(":", ""), day + _hhmm(o + TURN_MIN_UPTO - 1).replace(":", "")
    bars, upto, prev = {}, {}, {}
    import turnover
    try:
        with proxy.db_conn() as conn:
            for c, t, cl, v in conn.execute("SELECT code, ts, close, volume FROM candles WHERE period = '1m' AND ts BETWEEN ? AND ? AND code IN (%s) ORDER BY ts" % q,
                                            [lo, hi] + codes):
                bars.setdefault(c, []).append((t, cl, v))
            if hm >= o + VOL_DAY_MIN and any("volDay" not in r or (r["volDay"] is None and today) for r in rows) \
                    and (today or conn.execute("SELECT 1 FROM turnover_slot WHERE day = ? LIMIT 1", (day,)).fetchone()):   # 지난 판은 시각 칸이 남은 날만 묻는다(이틀만 남음 · 읽을 때마다 종목 수만큼 묻지 않게 · qa 덧 11-24)
                s_hi, s_lo = _hhmm(o + VOL_DAY_MIN).replace(":", ""), _hhmm(o + VOL_DAY_MIN - VOL_SLOT_LOOK).replace(":", "")
                for c, sl, sv in conn.execute("SELECT code, slot, vol FROM turnover_slot WHERE day = ? AND slot BETWEEN ? AND ? AND vol IS NOT NULL AND code IN (%s) ORDER BY slot" % q,
                                              [day, s_lo, s_hi] + codes):
                    upto[c] = (sv, "%s:%s" % (sl[:2], sl[2:]))   # 마지막(가장 늦은) 칸이 남는다
        if upto:
            pdy = turnover._prev_day(proxy, day)
            prev = {c: g.get("vol") for c, g in (turnover.day_rows(proxy, pdy, codes) if pdy else {}).items()}
    except Exception as e:
        print("  [단타 30] 사는 때 거래 값 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)
        return 0
    n_got = 0
    for r in rows:
        c, tm = r["code"], r.setdefault("turnMin", {})
        bs = bars.get(c) or []
        for n in range(1, TURN_MIN_UPTO + 1):
            k = str(n)
            if tm.get(k) or hm < o + n:                # 그 분이 안 끝났으면(그날 판은 1분 더 기다림) 안 적음 · 적힌 값은 그대로
                continue
            end = day + _hhmm(o + n - 1).replace(":", "")
            got = [(t, cl, v) for t, cl, v in bs if t <= end and v is not None]
            f = fl.get(c)
            last = got[-1][1] if got else None
            if not got or not f or not last or any(cl is None for _, cl, _ in got):   # 종가 없는 봉이 하나라도 섞이면 대금이 작게 셈 — 못 잼(개념정의 덧 11-24)
                tm[k] = None                           # 못 잼(1분봉 · 풀린 주식수 없음) — 0 아님
                continue
            val = sum((cl or 0) * v for _, cl, v in got)
            if val <= 0:                               # 거래량 0 봉뿐 — 채움 봉(옛 값 · qa 11-20 11-19 10:00 봉)일 수 있어 0 이 아니라 못 잼
                tm[k] = None
                continue
            tm[k] = {"at": _hhmm(o + n), "turn": turnover.calc(last, val, f)[1], "src": "1m"}   # 거래 비율 셈 한 곳(turnover.calc · 단타 리뷰 ① 11-26)
            n_got += 1
        if ("volDay" not in r or (r["volDay"] is None and today)) and hm >= o + VOL_DAY_MIN:   # 못 잰(None) 칸은 다시 셈 — 그 시각 칸이 늦게 적힌 날(개념정의 덧 11-24 · 고리는 VOL_SLOT_LOOK 분까지만 다시 봄)
            a, p = upto.get(c), prev.get(c)
            r["volDay"] = {"at": a[1], "pct": round(a[0] / p * 100, 1), "vol": a[0], "prevVol": p, "src": "krx"} if a and p else None
            n_got += 1 if r["volDay"] else 0
    return n_got


TG_TOP = 10                  # 텔레그램으로 보내는 상위 종목 수 — 재권님 「단타 목록 상위 10개가 최초로 볼수있는 시간이 어떻게 되지? 그걸 바로 텔레그램으로 보내고 싶은데」 → 「나」(개장 1분 뒤 · 11-19 13:5x)
TG_SEND = True               # 켜기 — 그날 판 상위 TG_TOP 을 개장 1분 값이 적힌 뒤 하루 한 통 · 재권님 「응 해줘」(11-19 14:3x · 시험 한 통 14:01 보신 뒤) · 보내는 서버(8765)만
TG_LATE_MIN = 10             # 개장 1분 값 뒤 이 분 안에서만 보낸다 — 서버가 늦게 뜬 날 묵은 차례를 보내지 않게
TG_PAGE = "/company-setup/strategy.html"   # 단타 판 화면 — 링크는 dart.MAIN_URL + 이 경로(「알림 글의 링크는 메인 주소 한 곳에서」)


def top_text(proxy, b, n=TG_TOP, head=""):
    """그날 판 상위 n 줄을 텔레그램 글로 — 머리(날짜 · 개장 1분 시각 · 못 받은 칩) · 종목마다 한 줄(차례 · 이름 · 점수 · 칩 · 시가 대비) · 끝에 단타 판 링크.
    차례는 판의 rank(점수 합 큰 순) 그대로 · 점수는 지금 점수표로 셈(없으면 칩 수) · 시가 대비는 개장 1분 값(pxMin "1") ÷ 여는 시각 1분봉 시가 − 1(없으면 「—」 · 0 아님)."""
    _pxmin_fill(proxy, b)
    rows = sorted(b.get("rows") or [], key=lambda r: r.get("rank") or 1e9)[:n]
    tab = score_table(proxy)
    off = (b.get("meta") or {}).get("lateMin")
    off = off if isinstance(off, int) else late_min(proxy, day=b["day"])
    at = (b.get("meta") or {}).get("px1At") or ""
    lines = ["%s📈 단타 상위 %d · %s-%s %s" % (head, len(rows), b["day"][4:6], b["day"][6:8], at)]
    miss = [c for c in (b.get("meta") or {}).get("missing") or [] if c != "매수어림"]
    if miss:
        lines.append("아직 못 받은 칩: " + " · ".join(miss))
    ts = b["day"] + _hhmm(_open_min(proxy, b["day"], b)).replace(":", "")
    with proxy.db_conn() as conn:                      # 정규장 시가 = 여는 시각 1분봉 시가(시세의 시가는 장 전 값이 섞일 수 있다) · 그 봉이 거래량 0 채움 봉이면 첫 체결 봉 시가(11-19 CJ ENM 10:00 봉 42,150 은 채움 봉 · 첫 체결 47,000 — qa 11-20)
        o1 = _m1_px(conn, b["day"], [r["code"] for r in rows], ts, "open")
    for i, r in enumerate(rows):
        p1 = ((r.get("pxMin") or {}).get("1") or {}).get("px")
        o = o1.get(r["code"])
        pct = "%+.1f%%" % ((p1 / o - 1) * 100) if p1 and o else "—"
        sc = row_score(r, tab, off) if tab else None
        lines.append("%d. %s(%s) %s · %s · 시가 대비 %s" % (
            i + 1, r.get("name") or "", r.get("code"), ("%g점" % sc) if sc is not None else "%d칩" % (r.get("n") or 0),
            " ".join(r.get("chips") or []) or "칩 없음", pct))
    if not rows:
        lines.append("든 종목 없음")
    lines.append("단타 판 › %s%s" % (dart.MAIN_URL, TG_PAGE))
    return "\n".join(lines)


def send_top(proxy, b, head=""):
    """top_text 를 보낸다 → (보냄?, 까닭). 보내는 자리는 dart.telegram_send 하나(보내는 서버만 · 조용한 시간 · 기록)."""
    return dart.telegram_send(top_text(proxy, b, head=head))


# ── 매수 룰 — 서버 한 곳 (2026-11-24 재권님 · 시황분석1 「매수 룰 정의」 1f47da7 「응 이게 맞아 이대로 만들어줘」 17:5x · 개발2 안 「응」 18:1x) ──
#  1 기준 시각 R = 여는 시각 + sendMin 분(「종목 굳히는 시간」 · 3~10 · 빈칸 3 · ruleMin 칸은 12-01 없앰) — 늦게 연 날은 여는 시각이 밀려 저절로 뒤
#  2 R 전에 칩 N개(셈 칸 minChip · buy_need)가 찬 종목 — 찬 순간(N번째 칩 시각 T) 그 분 유통 대비 거래(rows[].turnMin · T 직전에 끝난 1분 값)가
#    turnMin % 이상이면 「○○ 매수하세요」 · 못 잰 종목은 안 삼(재권님 「유통대비 거래에 안걸리면 목록에 안나와야해」 → 「가」)
#  3 R 에 — 2번 종목이 상위 ( )종목(top)에 모자라면 모자란 만큼 칩이 하나 모자란(N−1) 종목 중(채움 켬 · N > 1)
#    (재권님 「가 상위종목에 지정된 숫자에서 부족한 숫자만큼」 18:2x · 창구 경유 — fillN 칸은 걷음)
#    R 의 유통 대비 거래 조건을 넘은 것 → 상승률(시가 대비 R 1분 값) 높은 순 → 칩 많은 순 → 판 차례로 모자란 만큼
#    (재권님 「상승률이 우선이고 유통대비거래는 조건이야」)
#  4 R 뒤에 칩이 찬 종목 — 안 보냄
#  5 위 차례대로 「총 ( )만원 ÷ 상위 ( )종목」 칸(셈 칸 top · buy_top)의 종목 수까지만 — 화면이 위에서부터 그 수만 사는 것과 같게
#    (재권님 「위에서 순서대로 지정된 숫자만 인데? 총금액과 종목을 정하는 칸이 있는데」 11-24 18:2x — 처음 판은 상한 없음으로 짰음)
#  화면에서 끈 칩 · 칩 칸은 셈 칸 chipOff · subOff · chipCols 로 받아 화면과 같게 셈(chip_filter · 11-24 · 칸이 없으면 다 켠 것). 그 분 거래 값이 아직 안 적혔으면 BUY_WAIT_MIN 분까지 기다렸다 셈.
#  텔레그램(TG_SEND) · 슬랙 매수 목록(trade_signal) · 「팔 때」 대상(meta.tgTop)이 이 한 목록(buy_order)을 쓴다 — 전 「9시 3분부터 · 5종목」(sendFrom · sendN)은 걷음(재권님 「가」 18:0x)
TOP_DEF = 30                 # 「상위 ( )종목」 칸이 비었을 때 — 화면 DEF_SET top(PNL_TOP)과 같은 값 · 〃
TURN_ON_DEF, TURN_MIN_DEF = True, 1.0   # 저장값에 칸이 없을 때 — 화면 DEF_SET turnOn · turnMin(시황분석1 0d0e60f · 재권님 「유통거래대비 1%가 기본」)과 같은 값 · 〃
BUY_WAIT_MIN = 3             # 그 분 유통 대비 거래 값이 아직 없으면 이 분까지 기다렸다 셈(1분봉 받기가 1분마다) · 그 뒤에도 없으면 못 잼 → 안 삼
BUY_PX_FILL_MIN = 60         # 보내기 창 뒤 「매수값 미확인」 값을 더 기다리는 분 — 그 뒤로는 안 셈(판 셈을 바퀴마다 돌리지 않게)
BUY_SEND_LATE = 5            # R + 이 분이 지나면 더 안 보냄(서버가 늦게 뜬 날 묵은 종목을 보내지 않게)


SEND_MIN_LO, SEND_MIN_HI = 1, 10  # 하한 1 — 재권님 「1~10분까지 로만 9시1분 2분 이렇게」(12-01 20:3x) · 그 앞 하한 3(「2 가」 16:5x · 초반상승 2 · 3분 조건을 1 · 2분 굳힘이 가림)을 되돌림 · 종목 굳히는 시간(여는 시각 + 분 · 그 분이 끝날 때 차례가 굳고 매수 메시지) 범위 — 재권님 「1~5분사이에서 내가 조절하게」(11-30 14:1x) → 「종목 굳히는 시간 이라고 만들고 6분까지 추가」(14:3x) → 「7 8 9 10 분까지 만들어줄래?」(12-01 14:2x) · 화면 단추 수는 meta.buyRule.sendMinHi 를 받음


def send_min():
    """매수 메시지를 처음 보내는 분(여는 시각 + 이 분) — 셈 칸 sendMin · 없거나 범위 밖이면 기본(dt30_win.SET_DEF)."""
    import dt30_win
    return _set_int("sendMin", dt30_win.SET_DEF["sendMin"], SEND_MIN_LO, SEND_MIN_HI)


ARRIVE_MIN_LO, ARRIVE_MIN_HI = 0, 10   # 「들어온 때 + N분」 의 N 범위 — 0 은 들어온 그때 삼 · 재권님 「응 좋아 들어온때 로 해줘」 → 「확정 으로 해서 하면되」(12-01 20:5x~21:0x)


def buy_when():
    """사는 방식 — 셈 칸 buyWhen 「arrive」 들어온 때 + N분(종목마다 · 그 N분 동안 조건이 안 깨져야 · 깨지면 다시 찬 때부터) ·
    그 밖 · 빈칸 「fix」 확정 N분(여는 시각 + sendMin 에 그때까지 찬 종목을 정렬해 위 n) — 재권님 「응 좋아 들어온때 로 해줘」 → 「확정 으로 해서 하면되」(12-01 20:5x~21:0x)."""
    return "arrive" if _set_val("buyWhen") == "arrive" else "fix"


def arrive_min():
    """「들어온 때 + N분」 의 N(셈 칸 arriveMin · 0~10) — 빈칸 · 범위 밖이면 기본(dt30_win.SET_DEF)."""
    import dt30_win
    return _set_int("arriveMin", dt30_win.SET_DEF["arriveMin"], ARRIVE_MIN_LO, ARRIVE_MIN_HI)


def _arrive_hm(t, o, m):
    """들어온 때 t 「HHMM」 · 「HH:MM」 · 「HH:MM:SS」 → 사는 분(여는 시각 + 1 앞이면 여는 시각 + 1 · 거기에 m 분) — 분(int)."""
    t = str(t).replace(":", "")
    return max(int(t[:2]) * 60 + int(t[2:4]), o + 1) + m


def _set_int(key, dflt, lo, hi):
    """셈 칸(rules.dt30.set) 정수 — 빈칸 · 틀린 꼴 · 범위 밖 · 못 읽음이면 기본값."""
    v = _set_val(key)
    try:
        v = int(v) if v is not None and v != "" and not isinstance(v, bool) else None
    except (TypeError, ValueError):
        v = None
    return v if v is not None and lo <= v <= hi else dflt


_SET_TL = threading.local()     # 굳힌 셈 칸 — dt30_win._set 이 먼저 본다(그 스레드 · 그 셈 동안만)


class _frozen_set:
    """그날 판 meta.buySet(보내기 시작 때 굳힌 셈 칸)이 있으면 그 셈 동안 셈 칸을 그 값으로 — 재권님 「가」(11-26 12:0x · 매수 알림 창 안에서
    화면 자동 저장(09:03:40)이 셈 칸을 바꿔 알림 차례가 뒤집힘). 지난 날 판(그날 아님)은 안 굳힘 — 지난 판은 지금 룰로 다시 셈(재권님 「나」 11-26)."""
    def __init__(self, b):
        # 굳히지 않는다 — 장중에 룰 탭 값을 바꾸면 그날 판 · 알림도 바꾼 값으로 다시 셈(재권님 「나」 11-30 18:2x · 11-26 「가」 를 거둠).
        # 굳힌 값과 지금 값이 한 셈 안에서 섞여 조합 날 알림이 0 이 되던 것(개념정의 전수검사 ① · ②)을 지금 값 하나로 맞춤 · meta.buySet 은 9시 1분 그때 값 기록으로만 남김
        self.v = None

    def __enter__(self):
        self.prev = getattr(_SET_TL, "v", None)
        if self.v is not None:
            _SET_TL.v = self.v
        return self

    def __exit__(self, *a):
        _SET_TL.v = self.prev
        return False


def buy_set_freeze(proxy, b, hm):
    """여는 시각 + 1분(보내기 창 시작)이 되면 그날 판에 지금 셈 칸을 한 번 굳힌다(meta.buySet · buySetAt) → 새로 굳혔으면 True."""
    import dt30_win
    m = b.setdefault("meta", {})
    if m.get("buySet") is not None or hm < _open_min(proxy, b["day"], b) + 1:
        return False
    m["buySet"], m["buySetAt"] = dict(dt30_win._set()), _now().strftime("%H:%M:%S")
    return True


def _set_val(key):
    try:
        import dt30_win
        return dt30_win._set().get(key)
    except Exception:
        return None


def buy_top():
    """사는 종목 수 상한 — 「총 ( )만원 ÷ 상위 ( )종목」 칸(셈 칸 top · 1 이상) · 없으면 TOP_DEF. 매수 룰 차례대로 이 수까지만 보내고 금액도 이 수로 나눔."""
    return _set_int("top", TOP_DEF, 1, 999)


def turn_rule():
    """(거르나, 몇 %) — 셈 칸 turnOn · turnMin · 칸이 없으면 TURN_*_DEF."""
    on, mn = _set_val("turnOn"), _set_val("turnMin")
    on = TURN_ON_DEF if on is None else on is True
    try:
        mn = TURN_MIN_DEF if mn is None or mn == "" else float(mn)
    except (TypeError, ValueError):
        mn = TURN_MIN_DEF
    return bool(on and mn > 0), mn


def chip_filter():
    """화면에서 끈 칩 · 칩 칸 — 셈 칸 chipOff [칩] · subOff [「칩|하위」] · chipCols [칩] (화면 「저장」 · 여는 시각 + 4분 자동 저장이 넣음 · 11-24 재권님 「카드에 있것들 해」).
    칸이 없으면 다 켠 것 · 칸 목록이 없으면 단타 셈 칩 전부(전과 같음)."""
    lst = lambda k: [str(x) for x in _set_val(k)] if isinstance(_set_val(k), list) else None
    cols = set(lst("chipCols")) if lst("chipCols") else None
    known = lst("chipKnown")
    if cols is not None and known:                     # 저장 뒤 새로 생긴 칩(그때 화면이 몰랐던 칩)은 칸 밖이어도 켬 — 칸 메뉴 「지우기」 로 뺀 칩은 known 안이라 그대로 빠짐(시황분석1 chipKnown · 11-25 재권님 「처음부터 셈이되도록 켜줘」)
        cols |= {c for c in ov_chips() if c not in set(known)}
    return set(lst("chipOff") or []), set(lst("subOff") or []), cols


def _subs_of(r, c, split):
    """줄의 그 칩 하위 이름들 — 화면 strategy-dt30.js subsOf 와 같은 셈(VI·급등은 처음 VI · 급등 시각이 split 전 · 이후 · 모름 + 나머지)."""
    raw = (r.get("subs") or {}).get(c)
    raw = raw if isinstance(raw, list) else ([raw] if raw else [])
    if c != VI_SUBS["chip"]:
        return raw
    if c not in (r.get("chips") or []):
        return []
    ts = [_hm4(x) for x in (r.get("viAt"), r.get("surgeAt")) if _hm4(x)]
    t = min(ts) if ts else None
    head = VI_SUBS["unknown"] if t is None else (VI_SUBS["before"] if t < split else VI_SUBS["after"])   # 화면 VI_SUBS 와 같은 이름(나누는 시각은 판 meta.viSplit)
    return [head] + [x for x in raw if x not in VI_SUBS["drop"]]


def _chip_on(r, c, cf, split):
    """화면 everChip 과 같게 — 끈 칩 · 칸 밖 칩은 안 셈 · 지금 붙은 칩은 하위가 하나라도 켜져 있어야 · 붙었다 빠진 칩은 시각이 있으면 셈."""
    off, sub_off, cols = cf
    if c in off or (cols is not None and c not in cols):
        return False
    if c in (r.get("chips") or []):
        sb = _subs_of(r, c, split)
        return not sb or any("%s|%s" % (c, x) not in sub_off for x in sb)
    return bool((r.get("chipTime") or {}).get(c))


def _turn_at(r, n):
    """여는 시각 + n분까지의 유통 대비 거래 %(rows[].turnMin) · 없으면 None."""
    v = (r.get("turnMin") or {}).get(str(max(1, min(n, TURN_MIN_UPTO))))
    return v.get("turn") if isinstance(v, dict) else None


def buy_order(proxy, b, hm=None, inplace=False):
    """그날 판에 굳힌 셈 칸(meta.buySet)이 있으면 그 값으로 — 아래 _buy_order."""
    with _frozen_set(b):
        return _buy_order(proxy, b, hm, inplace)


def _buy_order(proxy, b, hm=None, inplace=False):
    """→ (줄들 · 기준 시각 분) — 위 「매수 룰」 한 곳. hm(분)을 주면 그때까지 정해진 것만(그날 판 · 고리) · 없으면 그날 끝까지(지난 판 · 읽기).
    줄마다 r["buyRule"] {order, kind 「찬」·「채움」, at 정한 시각, chipAt, turn, rise, px} · 판(b)은 안 바꿈(inplace 면 그 판 줄에 적음 — 읽기 길)."""
    import copy
    bb = b if inplace else copy.deepcopy(b)
    if not inplace:                                    # 읽기 길은 앞에서 이미 둘 다 셈(_pxmin_fill · buy930_fill)
        buy930_fill(proxy, bb)
        _trade_min_fill(proxy, bb)
    day = bb["day"]
    o = _open_min(proxy, day, bb)
    R = o + send_min()                                 # 시각은 「종목 굳히는 시간」(여는 시각 + sendMin) 하나 — 기준 시각(셈 칸 ruleMin)은 없앰 · 룰 문서 칸은 안 읽음(값은 안 지움)
                                                       # (재권님 「1 기준시각 - 이건 없어져야하는」 12-01 16:5x · 칩 개수 날 넣는 범위도 이 시각까지 — 「9시 1분까지 찬종목으로 하면 …」 15:2x)
    now_m = hm if hm is not None else 24 * 60
    need = buy_need()
    on, tmin = turn_rule()
    fn = buy_top()                                     # 채움 목표 = 상위 ( )종목(재권님 「가」 18:2x)
    rows = (bb.get("rows") or []) + ((bb.get("meta") or {}).get("outRows") or [])
    ct_of = lambda r: {k: str(v).replace(":", "") for k, v in (r.get("chipTime") or {}).items()}

    cf, split = chip_filter(), ((bb.get("meta") or {}).get("viSplit") or vi_split(o - OPEN_AT[0] * 60 - OPEN_AT[1])).replace(":", "")
    if _set_val("comboOn") is True:                    # 「조합으로 사기」 — 칩 N개 대신 고른 조합이 된 차례(아래 _buy_combo)
        out = _buy_combo(proxy, bb, o, R, now_m, on, tmin)
        bb.setdefault("meta", {})["_comboFull"] = [dict({"code": r["code"], "name": r.get("name"), "order": i}, **info) for i, (r, info) in enumerate(out, 1)]   # 종목 수로 자르기 전 차례(화면에서 종목 수만 바꿔도 같은 차례 · 재권님 「상위 10이랑 5랑 … 바뀌는데」 → 「응 고쳐」 11-30 15:2x)
        return _buy_cap(out), R

    def nth(r, lim):
        ct = ct_of(r)
        cs = [c for c in chips930(r, ct, lim) if _chip_on(r, c, cf, split)]   # 화면에서 끈 칩은 안 셈(11-24)
        l4 = "%02d%02d" % lim
        return _live_at(r, ct, cs, l4), _nth_live(r, ct, cs, need, l4)   # 칩 N개가 동시에 붙어 있던 첫 순간 · 기준 시각에 붙어 있던 칩(11-25 칩 빠진 시각)

    if buy_when() == "arrive":                         # 「들어온 때 + N분」 — 종목마다 N개 찬 때 + N분에 삼 · 차례는 사는 분 빠른 순 · 같은 분이면 상승률 → 시가총액(재권님 「응 좋아 들어온때 로 해줘」 → 「확정 으로 해서 하면되」(12-01 20:5x~21:0x))
        return _buy_arrive(proxy, bb, rows, o, now_m, need, on, tmin, ct_of, cf, split), _arrive_last(proxy, day) - arrive_min()

    reg = _set_val("buySession") != "pre"              # 매수 단추 「정규장」(기본) · 「프리장」 은 지금대로(칩 개수 날은 프리장에 찬 종목도 삼)
    win = _set_win(proxy, day)                         # 찬 칩 묶음 승률(전날까지 조합 표)
    rise_s = _rise_send(proxy, day, rows, o, now_m)   # 굳히는 시간까지의 상승률 — 이미 쌓인 1분봉으로만(장중 지금 값을 안 씀 · 언제 다시 셈해도 같은 차례)
    if inplace:
        for r in rows:
            r["riseSend"] = rise_s.get(r["code"])          # 화면이 같은 값을 보임(저장 안 함 · 읽는 길만)
    got, seen = [], set()
    for r in rows:
        if r["code"] in seen:
            continue                                   # 판 줄과 빠진 줄에 같은 종목이 함께 있는 날 — 한 번만(11-26 코스맥스 두 번 · 12-01)
        seen.add(r["code"])
        _, T = nth(r, divmod(R, 60))                   # 체크 봉(R 분 · 여는 시각 + sendMin) 끝까지 N번째 칩(룰 탭 「체크하는 분」 — 그 봉이 끝날 때 · 재권님 12-03 「2분 시가」)
        if not T:
            continue
        tm_ = int(T[:2]) * 60 + int(T[2:])
        if reg and tm_ < o:                            # 매수 「정규장」 — 프리장에 다 찬 종목은 여는 시각 뒤 칩 N개가 붙어 있는 첫 분을 찬 때로(프리장 칩도 셈 · 재권님 「나」 12-02)
            T = _reg_fill(r, ct_of(r), [c for c in chips930(r, ct_of(r), divmod(R, 60)) if _chip_on(r, c, cf, split)], need, o, "%02d%02d" % divmod(R, 60))
            if not T:
                continue                               # 여는 시각 뒤 굳히는 시간까지 칩이 N개 아래로 빠짐 — 안 삼
            tm_ = int(T[:2]) * 60 + int(T[2:])
        if reg:                                        # 매수 「정규장」 — 체크하는 순간(확정 분 끝)에도 칩 N개가 붙어 있어야 삼 · 찼다가 체크 전에 빠지면 안 삼(재권님 「체크를 할때 칩조건과 칩합이 맞으면 산다」 12-02 11:1x~11:3x · holdings 룰 「단타 판 매수 차례」 2번)
            l4c = "%02d%02d" % divmod(R, 60)              # 체크 봉 끝 — 「HHMM」 R 에 붙어 있고 그 분 안에 안 빠진 칩(그 분 안에 빠지면 끝 분이 R 이라 안 셈 · 12-03 · 전에는 R − 1)
            if len(_live_names(r, ct_of(r), [c for c in chips930(r, ct_of(r), divmod(R, 60)) if _chip_on(r, c, cf, split)], l4c)) < need:
                continue
        n = tm_ - o                                    # 찬 순간 직전에 끝난 1분 — 여는 시각 + n분 값
        dec = o + max(1, n) + 1                        # 그 값이 적히는 때(그날 판은 1분 늦게 · _trade_min_fill)
        if now_m < dec:
            continue
        tv = _turn_at(r, n)
        if on and tv is None and now_m < dec + BUY_WAIT_MIN:
            continue                                   # 아직 안 적힘 — 다음 바퀴
        if on and (tv is None or tv < tmin):
            continue                                   # 조건 못 넘음 · 못 잼 → 안 삼
        px = None if reg else (r.get("buy930") or {}).get("px")   # 매수 「정규장」 — 산 값은 아래에서 체크한 분(R) 값 한 번(재권님 정의 12-02 11:1x~11:3x · 토론 · 작업우선순위 배분)
        if reg and now_m < R + 2:
            continue                                   # 체크한 다음 분(R + 1) 1분봉이 아직 안 굳음
        if not reg and px is None and r.get("chipPx") is not None and ((bb.get("meta") or {}).get("chipPx") or {}).get("ok") and tm_ > o + 1:
            continue                                   # 칩 찬 분 1분봉이 아직 안 굳음(장중) · 그 분 봉이 없음(지난 판) — 정확한 산 값이 생기면 그때 정하고 알림(재권님 「가인데 1분으로 해줘」 · qa 덧 11-25 — 전에는 값 없이 먼저 보내 tgBuy.px 가 비고 「팔 때」 가 개장 1분 값을 기준으로 봄)
        rs = rise_s.get(r["code"])
        live = _live_names(r, ct_of(r), [c for c in chips930(r, ct_of(r), divmod(R, 60)) if _chip_on(r, c, cf, split)], T)
        ua = win.get(frozenset(live))
        got.append(((-(ua if ua is not None else -1e9), -(rs if rs is not None else -1e9), -(r.get("cap") or 0), r["code"]), r,
                    {"kind": "찬", "at": _hhmm(max(dec - 1, tm_)), "chipAt": _hhmm(tm_), "turn": tv, "rise": rs, "px": px,
                     "upAvg": ua, "upKey": " + ".join(live), "cap": r.get("cap")}))
    if reg and got:                                    # 산 값 = 체크한 다음 분(여는 시각 + sendMin + 1 · R + 1 분) 1분봉 시가 · 거래 없으면 그 뒤 첫 체결 시가(_m1_px · 재권님 12-03 「2분 시가」 · 「넣어놔」) — 조합 날 확정 · 채움 줄과 같은 셈 · 사는 때도 그 분 한 번 · 순위 상승률은 그대로
        codes = [x[1]["code"] for x in got]
        try:
            with proxy.db_conn() as conn:
                pr_r = _m1_px(conn, day, codes, day + _hhmm(R + 1).replace(":", ""), "open")   # 체크한 다음 분(R + 1 분) 1분봉 시가 — 확정 1분이면 9시 2분 봉(재권님 12-03 「2분 시가」 · 전에는 R 분 봉)
            m1_bad = None
        except Exception as e:
            print("  [단타 30] 매수 룰 — 체크한 분 1분봉 못 읽음 · %s" % proxy.safe_message(e, 120), flush=True)
            pr_r, m1_bad = {}, type(e).__name__
        g2 = []
        for k_, r, info in got:
            v = pr_r.get(r["code"])
            if v is None and not m1_bad:
                continue                               # 체크한 분 1분봉 값이 없음 — 안 삼(조합 날 「사는 시각 1분봉 값이 없어 안 삼」 과 같음)
            g2.append((k_, r, dict(info, px=v, at=_hhmm(R + 1), pxSrc="체크한 다음 분 1분봉 시가", pxWhy=None if v else "1분봉 못 읽음(%s)" % m1_bad)))
        got = g2
    got.sort(key=lambda x: x[0])                       # ⓪ 찬 순간 붙어 있던 칩 묶음 승률(upAvg · 전날까지 조합 표 · 12-02 1단계 · 차례 통일) ① 굳히는 시간까지 상승률 높은 순 ② 시가총액 큰 순 ③ 종목 코드 — 찬 때 순은 뺌(굳히는 시간까지 찬 종목은 다 같은 줄 · 12-01 15:2x) · 판 순위(장중 지금 값)를 안 씀
                                                       # (재권님 「내가 시간 지정하면 그걸 바탕으로 정열이 되면 되는데. 만들어봐」 12-01 10:1x — 같은 08:00 에 찬 종목들이 판 순위로 갈려 장중 계속 바뀌었음)
    out = [(x[1], x[2]) for x in got]
    bb.setdefault("meta", {})["_comboFull"] = [dict({"code": r["code"], "name": r.get("name"), "order": i}, **info) for i, (r, info) in enumerate(out, 1)]   # 종목 수로 자르기 전 차례 — 화면이 이 차례를 그대로 씀
    if need > 1 and _set_val("fill") is True and len(out) < fn and now_m >= R + 2:
        have = {r["code"] for r, _ in out}
        cand, wait = [], False
        for r in rows:
            if r["code"] in have:
                continue
            ts, _ = nth(r, divmod(R, 60))
            if len(ts) != need - 1:
                continue
            tv = _turn_at(r, R - o)
            if on and tv is None and now_m < R + 2 + BUY_WAIT_MIN:
                wait = True
                continue
            if on and (tv is None or tv < tmin):
                continue
            cand.append((r, tv, len(ts), ts[-1] if ts else None))
        if not wait and cand:
            codes = [x[0]["code"] for x in cand]
            try:
                with proxy.db_conn() as conn:
                    pr = _m1_px(conn, day, codes, day + _hhmm(R).replace(":", ""), "close")   # 체크 봉(R 분) 끝 값 = 그 봉 종가(12-03 · 전에는 R − 1 봉)
                    op = _m1_px(conn, day, codes, day + _hhmm(o).replace(":", ""), "open")        # 줄에 시가가 없는 지난 판 — 여는 시각 첫 봉 시가
                    pb = _m1_px(conn, day, codes, day + _hhmm(R + 1).replace(":", ""), "open") if reg else pr   # 산 값 = 체크한 다음 분(R + 1) 1분봉 시가(12-03) · 상승률(순위)은 pr 그대로
            except Exception as e:
                print("  [단타 30] 매수 룰 채움 — 기준 시각 1분 값 못 읽음 · %s" % proxy.safe_message(e, 120), flush=True)   # 상승률이 다 빔 → 칩 수 · 판 차례로만(개념정의 덧 11-24)
                pr, op, pb = {}, {}, {}
                pb_bad = True
            else:
                pb_bad = False
            pick = []
            for r, tv, nc, last in cand:
                if reg and not pb_bad and pb.get(r["code"]) is None:
                    continue                           # 체크한 다음 분 1분봉 시가가 없음 — 안 삼(찬 줄과 같음 · 개념정의 봐야 할 자리 12-02)
                p, o0 = pr.get(r["code"]), (r.get("open") if isinstance(r.get("open"), (int, float)) and r.get("open") > 0 else op.get(r["code"]))
                rise = round((p / o0 - 1) * 100, 2) if p and o0 else None
                pick.append((-(rise if rise is not None else -1e9), -nc, (-(r.get("cap") or 0), r["code"]), r,   # 셋째 열쇠 — 시가총액 → 코드(장중 판 순위 rank 뺌 · 12-02 1단계 ⑤)
                             {"kind": "채움", "at": _hhmm(R + 1) if reg else _hhmm(R), "chipAt": "%s:%s" % (last[:2], last[2:]) if last else None,   # 채운 줄은 N−1번째 칩 시각
                              "turn": tv, "rise": rise, "px": pb.get(r["code"])}))
            pick.sort(key=lambda x: x[:3])
            out += [(x[3], x[4]) for x in pick[:fn - len(out)]]
    return _buy_cap(out), R


def _buy_arrive(proxy, bb, rows, o, now_m, need, on, tmin, ct_of, cf, split):
    """칩 N개 날 「들어온 때 + N분」 — [(줄, info)] · 들어옴 = 칩 N개가 동시에 붙은 때(사는 분이 마감 동시호가 앞까지 · 9시 30분 뒤도 · 12-02 · 그 뒤 N분 동안 N개 아래로 안 내려가야 · 내려가면 다시 찬 때부터) ·
    삼 = 그 때(여는 시각 + 1 앞이면 여는 시각 + 1) + N분 · 값 = N 0 이면 찬 때 값(buy930) · 그 밖은 사는 분 0초에 끝난 1분봉 종가 · 유통 대비 거래 조건은 찬 때 그대로."""
    M = arrive_min()
    E = _arrive_last(proxy, bb["day"]) - M + 1           # 들어온 때 끝(이 분 앞) — 사는 분이 마감 동시호가 앞까지 오게(9시 30분 뒤 들어온 종목도 삼 · 재권님 「뒤에 들어온 종목도 산다」 12-02)
    win = _set_win(proxy, bb["day"])
    lim = divmod(E - 1, 60)
    l4 = "%02d%02d" % lim
    day = bb["day"]
    pend, seen = [], set()
    for r in rows:
        if r["code"] in seen:
            continue
        seen.add(r["code"])
        ct = ct_of(r)
        cs = [c for c in chips930(r, ct, lim) if _chip_on(r, c, cf, split)]
        T = _nth_hold(r, ct, cs, need, l4, M, o)
        if not T:
            continue
        tm_ = int(T[:2]) * 60 + int(T[2:])
        if _set_val("buySession") != "pre" and tm_ < o:   # 매수 「정규장」 — 여는 시각 뒤 칩 N개가 N분 이어 붙은 첫 분을 찬 때로(프리장 칩도 셈 · 재권님 「나」 12-02)
            T = _reg_fill(r, ct, cs, need, o, l4, M)
            if not T:
                continue
            tm_ = int(T[:2]) * 60 + int(T[2:])
        n = tm_ - o
        dec = o + max(1, n) + 1
        bm = _arrive_hm(T, o, M)
        if now_m < max(dec, bm + 1 if M else dec):
            continue                                   # 찬 분 값 · 사는 분 봉이 아직 안 굳음
        tv = _turn_at(r, n)
        if on and tv is None and now_m < dec + BUY_WAIT_MIN:
            continue
        if on and (tv is None or tv < tmin):
            continue
        if not M:
            px = (r.get("buy930") or {}).get("px")
            if px is None and r.get("chipPx") is not None and ((bb.get("meta") or {}).get("chipPx") or {}).get("ok") and tm_ > o + 1:
                continue                               # 칩 찬 분 1분봉이 아직 안 굳음 — 칩 N개 확정 날과 같은 셈
        else:
            px = None
        ua = win.get(frozenset(_live_names(r, ct, cs, T)))
        pend.append((r, T, tm_, bm, dec, tv, px, ua))
    codes = [x[0]["code"] for x in pend]
    pxs, op = {}, {}
    try:
        with proxy.db_conn() as conn:
            op = _m1_px(conn, day, codes, day + _hhmm(o).replace(":", ""), "open")
            for bm in sorted({x[3] for x in pend}) if M else []:
                cs_ = [x[0]["code"] for x in pend if x[3] == bm]
                pxs[bm] = _m1_px(conn, day, cs_, day + _hhmm(bm - 1).replace(":", ""), "close")
    except Exception as e:
        print("  [단타 30] 들어온 때 + N분 1분봉 못 읽음 — %s" % proxy.safe_message(e, 120), flush=True)
    got = []
    for r, T, tm_, bm, dec, tv, px, ua in pend:
        if M:
            px = (pxs.get(bm) or {}).get(r["code"])
        o0 = op.get(r["code"]) or (r.get("open") if isinstance(r.get("open"), (int, float)) and r.get("open") > 0 else None)
        rise = round((px / o0 - 1) * 100, 2) if px and o0 else None
        got.append(((bm, -(ua if ua is not None else -1e9), -(rise if rise is not None else -1e9), -(r.get("cap") or 0), r["code"]), r,
                    {"kind": "찬", "at": _hhmm(bm) if M else _hhmm(max(dec - 1, tm_)), "chipAt": _hhmm(tm_), "turn": tv, "rise": rise, "px": px, "upAvg": ua, "cap": r.get("cap"),
                     "wait": M, "pxWhy": None if px else "사는 분 1분봉 없음", "late930": tm_ >= o + COMBO_UNTIL_MIN}))
    got.sort(key=lambda x: x[0])
    out = [(x[1], x[2]) for x in got]
    bb.setdefault("meta", {})["_comboFull"] = [dict({"code": r["code"], "name": r.get("name"), "order": i}, **info) for i, (r, info) in enumerate(out, 1)]
    return _buy_cap(out)


def _rise_send(proxy, day, rows, o, now_m):
    """{code: 여는 시각 시가 → 체크 봉(여는 시각 + sendMin) 끝 1분봉 종가 상승률 %} — 산 값 봉(그 다음 분)이 아직 안 끝났으면 {}.
    값은 쌓인 1분봉(_m1_px · 거래량 0 채움 봉은 건너뜀) · 시가는 여는 분 1분봉 시가 먼저 · 없으면 줄의 open
    (판에서 빠졌다 다시 든 줄은 open 이 다시 든 때 값이라 차례가 흔들렸음 — 두산에너빌리티 12-01 10:09 · 2.96 → −0.41%)."""
    n = send_min()
    if now_m < o + n + 2 or not rows:
        return {}
    codes = [r["code"] for r in rows]
    try:
        with proxy.db_conn() as conn:
            cl = _m1_px(conn, day, codes, day + _hhmm(o + n).replace(":", ""), "close")   # 체크 봉(여는 시각 + sendMin) 끝 종가(12-03 · 전에는 그 앞 봉)
            op = _m1_px(conn, day, codes, day + _hhmm(o).replace(":", ""), "open")
    except Exception as e:
        print("  [단타 30] 굳히는 시간 상승률 못 읽음 — %s" % proxy.safe_message(e, 120), flush=True)
        return {}
    out = {}
    for r in rows:
        c = r["code"]
        o0 = op.get(c) or (r.get("open") if isinstance(r.get("open"), (int, float)) and r.get("open") > 0 else None)
        if cl.get(c) and o0:
            out[c] = round((cl[c] / o0 - 1) * 100, 2)
    return out


def _buy_cap(out):
    """[(줄, info)] → 줄들 — 차례대로 상위 ( )종목까지만(5번) · 줄마다 buyRule(order 붙임).
    info.late930(「들어온 때 + N분」 날 9시 30분 뒤 들어온 종목)은 종목 수와 상관없이 다 삼(재권님 「종목 수와 상관없이 들어올 때」 12-02)."""
    res, n, top = [], 0, buy_top()
    for r, info in out:
        if not info.get("late930"):
            if n >= top:
                continue
            n += 1
        info["order"] = len(res) + 1
        r["buyRule"] = info
        res.append(r)
    return res


def _early_rise(proxy, day, codes, o, se):
    """{code: 여는 시각 첫 1분봉 시가 → 체크 봉(se · 여는 시각 + sendMin) 끝 1분봉 종가 상승률 %} — 재권님 「초반상승은 9시~()분 지정 이 많은순」(11-30 14:3x) · 봉이 없으면 안 냄."""
    if not codes:
        return {}
    t0, t1 = day + _hhmm(o).replace(":", ""), day + _hhmm(se).replace(":", "")   # 체크 봉(se 분) 끝 종가(12-03 · 셈 파일 earlyRise 와 같게 · 전에는 se − 1 봉)
    out, op = {}, {}
    try:
        with proxy._db_lock, proxy.db_conn() as conn:
            for c, ts, o_, cl in conn.execute("SELECT code, ts, open, close FROM candles WHERE period = '1m' AND ts IN (?, ?) AND code IN (%s)" % ",".join("?" * len(codes)), [t0, t1] + list(codes)):
                if ts == t0 and o_:
                    op[c] = o_
                if ts == t1 and cl:
                    out[c] = cl
    except Exception:
        return {}
    return {c: (out[c] / op[c] - 1) * 100 for c in out if op.get(c)}


def _turn_cross(r, tmin):
    """유통 대비 거래(rows[].turnMin)가 문턱을 처음 넘은 분 「HHMM」 | None — 화면 condAt 의 crossAt 과 같은 셈."""
    ser = sorted((str(v.get("at") or "").replace(":", "")[:4], v.get("turn")) for v in (r.get("turnMin") or {}).values()
                 if isinstance(v, dict) and v.get("at") and isinstance(v.get("turn"), (int, float)))
    return next((t for t, v in ser if v >= tmin), None)


def _buy_combo(proxy, bb, o, R, now_m, on, tmin):
    """「조합으로 사기」(셈 칸 comboOn) 날의 매수 차례 — [(줄, info)] · 셈은 meta.buyRule.comboNote 한 곳(재권님 룰 글 「들어옴 · 순위 · 삼」 11-30 14:2x · 「정열을 … 내가 지정한 ()분」).
    사는 분 = 여는 시각 + sendMin · 그 분까지 조합 된 종목만 산다 · 그 뒤 · 값 없는 종목은 bb meta._comboRest(→ buyRule.rest).
    고른 조합은 서버 고르기(meta.comboPick · 전날까지 표 · 문턱) — 표가 없으면 아무것도 안 보냄(화면 comboPending 과 같게)."""
    rows = bb.get("rows") or []                        # 판에 남아 있는 종목만 — 빠진 줄(outRows)은 화면이 안 그려 차례가 갈렸음(재권님 「판에 남아있는 종목만」 11-27 08:4x · qa 덧)
    _cm = combo_at_mode()                              # 셈 칸 한 번만 읽음(줄마다 룰 문서를 다시 읽지 않게 · 개념정의 덧 11-30)
    seen_on = _cm[0] == "seen"
    if _set_val("comboAuto") is False:                 # 손으로 고른 조합은 화면 이름(칩 이름 다리 표가 화면에만)이라 서버가 아직 못 셈 — 안 보내고 까닭만(재권님께 알림 · 11-26)
        bb.setdefault("meta", {})["comboPick"] = {"why": "손으로 고른 조합 — 서버 알림 아직 못 셈"}
        return []
    combo_buy_fill(proxy, bb)
    rows = rows + [r for r in ((bb.get("meta") or {}).get("outRows") or []) if r.get("comboBuy")]
    if _set_val("buySession") == "pre":                # 매수 「프리장」 — 프리장에 조합이 찬 그 순간 그 값에 삼(아래 _buy_combo_pre)
        return _buy_combo_pre(bb, rows, o, now_m)   # 조합이 된 종목은 판에서 빠져도 자리 그대로(재권님 「칩 빠지면 … 종목이름만 파란색」 11-30 15:4x · 판 줄 다시 뽑기와 무관 · 조합 값을 채운 뒤에 고름)
    p1 = o + 1
    arr = buy_when() == "arrive"                       # 「들어온 때 + N분」 — 조합 된 때 + N분에 종목마다 삼 · 사는 분이 마감 동시호가 앞이면 9시 30분 뒤 조합도(12-02)(재권님 「응 좋아 들어온때 로 해줘」 → 「확정 으로 해서 하면되」(12-01 20:5x~21:0x))
    am = arrive_min() if arr else 0
    a_last = _arrive_last(proxy, bb["day"]) if arr else None
    se = o + send_min()                                # 사는 분 — 이 분까지 조합이 된 종목만 산다 · 그 뒤 된 종목은 아래 칸(보기만 · 재권님 룰 11-30 14:2x)
    got, seen, rest, arr_px = [], set(), [], {}
    cand = [r["code"] for r in rows if (r.get("comboBuy") or {}).get("buyAt")]
    er = _early_rise(proxy, bb["day"], cand, o, se)
    # 매수가 = 사는 시각(여는 시각 + sendMin 분 0초)에 끝난 1분봉 종가 · 상승률 = 그 값 ÷ 여는 분 1분봉 시가 — 받은 정보(1분봉)로만 · sendMin 을 바꾸면 따라 바뀜(재권님 「땜빵하지말고 말한대로 지대로 만들라고. 사는시간이 바뀌면 매수가도 거기에 맞춰서 바뀌어야」(11-30 17:3x))
    try:
        with proxy.db_conn() as conn:
            buy_px = _m1_px(conn, bb["day"], cand, bb["day"] + _hhmm(se).replace(":", ""), "close")   # 체크 봉(se 분) 끝 종가 — 확정 차례 상승률(12-03 · 전에는 se − 1 봉)   # 사는 시각(se 분 0초) 값 = 그때 끝난 봉(se − 1 분) 종가 · 9시~사는 분 상승률(_early_rise)과 같은 봉
            open_px = _m1_px(conn, bb["day"], cand, bb["day"] + _hhmm(o).replace(":", ""), "open")
            buy_open = _m1_px(conn, bb["day"], cand, bb["day"] + _hhmm(se + 1).replace(":", ""), "open")   # 산 값 = 체크한 다음 분(se + 1) 1분봉 시가 · 거래 없으면 그 뒤 첫 체결 시가(재권님 12-03 「2분 시가」 · 전에는 se 분 봉)   # 산 값 = 체크한 다음 분(se 분) 1분봉 시가(재권님 「1분봉 시가」 12-02 11:45 · 토론) — 상승률(순위)은 그 앞 봉 종가 그대로
        m1_err = None
    except Exception as e:
        print("  [단타 30] 사는 분 1분봉 못 읽음 — %s" % proxy.safe_message(e, 120), flush=True)
        buy_px, open_px, buy_open, m1_err = {}, {}, {}, type(e).__name__   # 못 읽음 ≠ 봉 없음(개념정의 덧 11-30 — 굳히는 순간 산 것 0 으로 굳지 않게 가름)
        bb.setdefault("meta", {})["buyPxErr"] = "사는 시각 1분봉 못 읽음(%s) — 산 값 못 잼" % m1_err
    import dart
    cap_of = {u["stock_code"]: u["market_cap"] for u in dart.universe_rows_on(bb["day"])}   # 시가총액은 그날 전일 종가 기준 기록(판 줄 값 · 지금 목록 아님)
    cut = buy_cut(proxy, bb, o)                        # 차례가 굳는 순간 — 그 순간 판에 없던 종목은 사지 않음(재권님 「응」 12-02 11:3x)
    blog = board_log_get(proxy, bb["day"])[0] if cut else {}   # 그 순간 판에 있었나는 판 들고 빠짐 기록(받은 정보)으로 — rows[].buyAt 은 빠졌다 다시 들면 다시 든 분으로 덮여 굳기 전에 든 종목이 빠졌음(12-07 올릭스 · 재권님 「응 만들어」 12-08)
    codes_now = {x["code"] for x in bb.get("rows") or []}
    for r in rows:
        if r["code"] in seen:
            continue                                   # 판 줄과 빠진 줄(outRows) 둘 다에 있는 종목 — 판 줄 하나만(두 번 들면 상위 ( )종목 한 자리를 같은 종목이 먹음 · qa 11-26 코스메카코리아 · 코스맥스)
        seen.add(r["code"])
        B = r.get("comboBuy") or {}
        t = str(B.get("buyAt") or "").replace(":", "")
        if len(t) != 4:
            continue                                   # 조합 안 됨 — 화면 맨 아래 보기만
        tm_ = int(t[:2]) * 60 + int(t[2:])
        at = max(tm_, p1)
        if on:
            c = _turn_cross(r, tmin)
            if c and int(c[:2]) * 60 + int(c[2:]) > at:
                at = int(c[:2]) * 60 + int(c[2:])
        bm = at + am if arr else se                     # 사는 분 — 들어온 때 + N분 · 확정은 여는 시각 + sendMin
        buy = (bm <= a_last) if arr else (at <= se)    # 사는 분까지 조합 됨 — 사는 분 1분봉 종가에 삼(들어온 때는 사는 분이 마감 동시호가 앞이면 · 9시 30분 뒤 조합도 · 재권님 「뒤에 들어온 종목도 산다」 12-02)
        on_ = board_on(blog, codes_now, r["code"], cut) if cut else None
        if on_ is not None:
            late_in = not on_                          # 굳는 순간 판에 없었음
        else:                                          # 판 기록이 없는 날(12-03 전) · 기록 시작 전 순간 — 처음 든 분으로(옛 셈 그대로)
            late_in = bool(cut and (str(r.get("buyAt") or "") > cut[:5] or (str(r.get("buyAt") or "") == cut[:5] and len(str(r.get("buyTs") or "")) == 8 and str(r["buyTs"]) > cut)))   # 같은 분이면 든 바퀴의 초(buyTs · 그 바퀴에 값을 받은 때)로(개념정의 덧 12-02)
        if now_m < ((bm + (0 if arr else 1)) if buy else at) + 1:
            continue                                   # 아직 그 분이 안 끝남(확정은 산 값 봉 se + 1 까지)(사는 분 1분봉이 굳은 뒤에 정함)
        op = open_px.get(r["code"])
        if arr and buy:
            if am:
                if bm not in arr_px:
                    try:
                        with proxy.db_conn() as conn:
                            arr_px[bm] = _m1_px(conn, bb["day"], cand, bb["day"] + _hhmm(bm - 1).replace(":", ""), "close")
                    except Exception as e:
                        arr_px[bm], m1_err = {}, type(e).__name__
                px = arr_px[bm].get(r["code"])
            else:
                px = B.get("px")                       # 들어온 그때 — 조합 된 순간 값
                if not px:                             # 그 순간 값이 없는 줄(장 전에 찬 조합의 9시 1분 값 없음 등) — 사는 분에 끝난 1분봉 종가
                    if bm not in arr_px:
                        try:
                            with proxy.db_conn() as conn:
                                arr_px[bm] = _m1_px(conn, bb["day"], cand, bb["day"] + _hhmm(bm - 1).replace(":", ""), "close")
                        except Exception as e:
                            arr_px[bm], m1_err = {}, type(e).__name__
                    px = arr_px[bm].get(r["code"])
        else:
            px = buy_px.get(r["code"]) if buy else B.get("px")   # 사는 분 뒤 된 종목(아래 칸 · 보기만)은 그 조합 된 때 값
        rise = (px / op - 1) * 100 if op and px else None
        if buy and not arr:
            px = buy_open.get(r["code"])               # 확정 — 산 값은 체크한 다음 분 1분봉 시가(12-02) · 위 상승률은 체크한 분 끝 종가로 셈한 그대로(순위 안 바뀜)
        nch = B.get("nCombo") or 1                    # 맞은 고른 조합 묶음 수
        ua = B.get("upAvg")                            # 맞은 조합들 승률 평균(재권님 「칩조합이 묶음이 많으면 칩조합별 승률의 평균이 높은쪽이 상위로」 11-30 17:42)
        e_r = er.get(r["code"])                        # 9시(여는 시각)부터 사는 분 끝까지 상승률
        cap = cap_of.get(r["code"])
        info = {"kind": "조합", "at": _hhmm((bm if arr else bm + 1) if buy else at), "wait": am if arr else None, "chipAt": str(B.get("at") or "")[:5] or _hhmm(tm_), "turn": _turn_at(r, max(1, at - o)),
                "rise": round(rise, 2) if rise is not None else None, "px": px, "pxSrc": ("체크한 다음 분 1분봉 시가" if not arr else "사는 시각 값(그때 끝난 1분봉 종가)") if buy else B.get("src"),
                "combo": B.get("key"), "comboN": nch, "upAvg": ua, "earlyRise": round(e_r, 2) if e_r is not None else None, "cap": cap,
                "pxWhy": None if px else ("1분봉 못 읽음" if m1_err else "사는 시각 1분봉 없음"),
                "out": bool(r.get("out")), "outAt": r.get("outAt"), "outWhy": r.get("outWhy"),   # 판에서 빠진 줄 — 자리 그대로 · 화면은 이름 파랑
                "late930": bool(arr and at >= o + COMBO_UNTIL_MIN)}   # 들어온 때 날 9시 30분 뒤 조합 — 종목 수와 상관없이 삼(12-02)
        # 차례 — 확정: 맞은 조합들 승률 평균 높은 것 → 산 값(사는 분 1분봉 종가)의 시가 대비 상승률 → 시가총액 → 코드(조합 된 분은 안 봄 · 12-02)
        #   들어온 때: ① 사는 분 빠른 순 ② 승률 평균 → 묶음 많은 것 → 산 값 있는 것 → 상승률 ③ 9시~사는 분 상승률 → 시가총액
        #   셈 재료는 받은 정보(칩 기록 · 1분봉 · 그날 시총 기록)뿐 — 판을 다시 짓거나 서버가 다시 떠도 같은 답 · 룰 탭 값을 바꿀 때만 바뀜
        if arr:
            key = (bm, -(ua if ua is not None else -1e9), -nch, 0 if px else 1, -(rise if rise is not None else -1e9), -(e_r if e_r is not None else -1e9), -(cap or 0))
        else:                                          # 확정 — 사는 분(여는 시각 + sendMin) 기점 한 번 · 맞은 조합들 승률 평균 → 상승률(산 값 ÷ 시가) → 시가총액 → 코드
            key = (-(ua if ua is not None else -1e9), -(rise if rise is not None else -1e9), -(cap or 0), r["code"])   # 「조합 된 분 빠른 순」 뺌(재권님 12-02 토론 창 1단계 「응」 · 11-26 「칩조합이 먼저된 종목이 맨위에」 를 바꿈)
        if not buy:
            rest.append((key, r, dict(info, below=True, why=("사는 분이 마감 동시호가(%s) 뒤 — 아래 칸" % _hhmm(a_last)) if arr else ("사는 분(%s) 뒤에 조합 됨 — 아래 칸" % _hhmm(se)))))
        elif late_in:
            rest.append((key, r, dict(info, below=True, why=("차례가 굳는 순간(%s) 판에 없었음 — 아래 칸" if on_ is False else "차례가 굳은 뒤(%s) 판에 듦 — 아래 칸") % cut)))
        elif not px:
            rest.append((key, r, dict(info, below=True, why="1분봉 못 읽어 못 잼" if m1_err else "사는 시각 1분봉 값이 없어 안 삼")))
        else:
            got.append((key, r, info))
    rest.sort(key=lambda x: x[0])
    bb.setdefault("meta", {})["_comboRest"] = [dict({"code": x[1]["code"], "name": x[1].get("name")}, **x[2]) for x in rest]
    tb = (bb.get("meta") or {}).get("tgBuy") or {}
    got = [(x[0], x[1], dict(x[2], sent=x[1]["code"] in tb)) for x in got]   # 보낸 종목은 표시만 — 차례는 고르신 사는 분에 굳은 룰 차례 하나(보낸 순이 아님 · 재권님 「정열을 메세지 나간것 이 아니고 내가 지정한 ()분 이여야해」 11-30 14:2x)
    got.sort(key=lambda x: x[0])
    # 「사는 차례」 단추(ordBy · 초반상승 + 가벼운 시총)는 확정 차례를 다시 세우지 않음 — 단추 값과 상관없이 1단계 열쇠(승률 평균 → 상승률 → 시총 · 재권님 「1단계 열쇠로 해」 12-02 12:23 · 11-30 19:2x 단추 차례 거둠 · 단추 걷기는 아직)
    return [(x[1], x[2]) for x in got]


def blue_sell(proxy, b):
    """「종목 색 변환」(셈 칸 blueSell) 켬 — 서버 차례(meta.buyRule.order · full)로 산 종목이 산 뒤 이름이 파랑이 된 첫 때 — 판에서 빠짐(outRows[].outAt) · 산 조합의 칩이 빠짐(칩 기록) 중 이른 것(화면 파랑과 같은 두 기준) — 를
    파는 타이밍으로 · 값은 그 시각에 끝난 1분봉 종가(사는 값과 같은 셈) → 줄마다 blueSell {at, px, ret %, why}. 셈만 하고 저장하지 않는다(재권님 「9시 1분~6분사이 매수 신호로 잡혀서 매수가 된후에 해당 종목의 색이 파랑으로 바뀌었을때 매도 … 종목색변환 버튼 하나 만들고 그거 누르면 해당룰에 맞는 종목 매도 되는셈 하나 만들어줘」(11-30 16:56) · 「서버가 매도결과를 주는게 아니고 해당 정보를 바탕으로 매도해야 하는타이밍을 잡는거」(17:00))."""
    br = b["meta"]["buyRule"]
    on = _set_val("blueSell") is True
    br["blueSell"] = on
    if not on:
        return 0
    out_at = {r["code"]: r.get("outAt") for r in (b.get("meta") or {}).get("outRows") or [] if r.get("outAt")}
    lst = (br.get("full") or []) + (br.get("order") or [])
    # 파랑 = 판에서 빠짐 또는 산 조합의 칩이 빠짐 — 화면(시황분석1 strategy-dt30.js cbGone · 7954caa)과 같은 두 기준(qa 걸림 11-30 18:0x — 서버가 빠짐만 봐서 파랑인데 안 파는 줄)
    cb = {}
    for r in (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or []):
        B = r.get("comboBuy") or {}
        if r.get("code") and isinstance(B.get("chips"), list) and r["code"] not in cb:
            cb[r["code"]] = list(B["chips"])
    bought = [it["code"] for it in lst if it.get("px") and cb.get(it["code"])]
    spans, sp_why = chip_spans_get(proxy, b["day"], bought) if bought else ({}, None)
    want, why_of = {}, {}
    for it in lst:
        c, at = it["code"], str(it.get("at") or "")[:5]
        if not it.get("px"):
            continue
        ts = []
        oa = out_at.get(c)
        if oa and str(oa)[:5] > at:                    # 산 뒤에 판에서 빠짐 · 사기 전에 빠진 것은 안 팖
            ts.append((str(oa)[:5], "판에서 빠짐"))
        for ch in cb.get(c) or []:                     # 산 뒤에 산 조합의 칩이 빠진 첫 때(칩 기록 · 하루 고정 칩은 굳힌 뒤 안 빠짐)
            for a, z in (spans.get(c) or {}).get(ch) or []:
                if z and z > at and (a is None or a <= at):
                    ts.append((z, "%s 빠짐" % ch))
                    break
        if ts:
            want[c], why_of[c] = min(ts)
    if bought and sp_why:                              # 「그날 기록 없음」 도 못 잼으로 보임(개념정의 봐야 할 자리 18:04)
        br["blueSellErr"] = "칩 빠진 때 못 잼(%s) — 판에서 빠진 때만 봄" % sp_why
    px = {}
    if want:
        with proxy.db_conn() as conn:
            for hm in set(want.values()):
                m = int(hm[:2]) * 60 + int(hm[3:5])
                cs = [c for c, v in want.items() if v == hm]
                px.update(_m1_px(conn, b["day"], cs, b["day"] + _hhmm(m - 1).replace(":", ""), "close"))
    n = 0
    for it in lst:
        c = it["code"]
        if c not in want:
            it["blueSell"] = {"at": None, "px": None, "ret": None, "why": "산 값 없음" if not it.get("px") else "산 뒤 파랑 안 됨(판에 남음 · 산 조합 칩 그대로)" if not out_at.get(c) else "사기 전에 빠짐"}
            continue
        p = px.get(c)
        it["blueSell"] = {"at": want[c], "px": p, "ret": round((p / it["px"] - 1) * 100, 2) if p else None,
                          "why": None if p else "파랑 된 시각 1분봉 없음", "by": why_of[c]}
        n += 1 if p else 0
    return n


def _buy_combo_pre(bb, rows, o, now_m):
    """매수 「프리장」(셈 칸 buySession pre) — 프리장(여는 시각 전)에 고른 조합이 다 찬 종목을 그 순간(초) · 그 값(comboBuy.prePx — 칩 기록에 적힌 넥스트레이드 프리장 체결가)에 삼.
    차례 = 찬 순간 빠른 순 → 맞은 조합들 승률 평균 → 묶음 수 → 시가총액 · 정규장에 찬 종목은 아래 칸(보기만) · 셈 칸 preChk 가 꺼져 있으면 장 전 칩이 여는 시각에 든 것으로 쳐 프리장 매수가 없음."""
    open_s = _hhmm(o) + ":00"
    got, rest, seen = [], [], set()
    for r in rows:
        if r["code"] in seen:
            continue
        seen.add(r["code"])
        B = r.get("comboBuy") or {}
        t = str(B.get("preAt") or B.get("at") or "")   # 프리장에 찬 순간 · 없으면 정규장에 찬 때(아래 칸)
        if len(t) < 5:
            continue
        t = t if len(t) == 8 else t[:5] + ":00"
        if now_m < int(t[:2]) * 60 + int(t[3:5]) + 1:
            continue                                   # 아직 그 분이 안 끝남
        ua, nch = (B.get("preUpAvg"), B.get("preN") or 1) if B.get("preAt") else (B.get("upAvg"), B.get("nCombo") or 1)
        info = {"kind": "조합", "session": "pre", "at": t[:5], "atSec": t, "chipAt": str(B.get("preFill") or t)[:5], "px": B.get("prePx") if t < open_s else None,
                "pxSrc": "프리장 여는 시각 + 확정 N분 그 순간 넥스트레이드 체결가(칩 기록)", "combo": B.get("preKey") or B.get("key"), "comboN": nch, "upAvg": ua,
                "rise": None, "earlyRise": None, "cap": r.get("cap"), "pxWhy": None,
                "out": bool(r.get("out")), "outAt": r.get("outAt"), "outWhy": r.get("outWhy")}
        key = (t, -(ua if ua is not None else -1e9), -nch, -(r.get("cap") or 0))
        if t >= open_s:
            rest.append((key, r, dict(info, below=True, px=None, why="정규장에 조합 됨 — 프리장 매수 아님")))
        elif not info["px"]:
            rest.append((key, r, dict(info, below=True, pxWhy="그 순간 값 기록 없음", why="프리장 찬 순간 값 기록이 없어 안 삼")))
        else:
            got.append((key, r, info))
    rest.sort(key=lambda x: x[0])
    got.sort(key=lambda x: x[0])
    bb.setdefault("meta", {})["_comboRest"] = [dict({"code": x[1]["code"], "name": x[1].get("name")}, **x[2]) for x in rest]
    tb = (bb.get("meta") or {}).get("tgBuy") or {}
    return [(x[1], dict(x[2], sent=x[1]["code"] in tb)) for x in got]


def buy_rule_meta(proxy, b):
    """읽기 길 — 판 meta.buyRule(룰 값 · 기본 · 서버 차례)과 줄마다 rows[].buyRule. 그날 판은 지금까지 정해진 것만 · 굳힌 셈 칸이 있으면 그 값(frozenAt)."""
    _buy_rule_meta(proxy, b)
    try:
        blue_sell(proxy, b)                            # 「종목 색 변환」 켬이면 파랑이 된 때 파는 타이밍(저장 안 함)
    except Exception as e:
        b["meta"]["buyRule"]["blueSellErr"] = "파랑 매도 셈 못 함(%s)" % type(e).__name__
        print("  [단타 30] 파랑 매도 셈 못 함 — %s" % proxy.safe_message(e, 120), flush=True)
    # 읽기는 지금 룰 탭 저장값 — 사는 분(sendMin)을 바꾸면 차례 · 매수가가 따라 바뀜(재권님 11-30 17:3x) · 보내기 창의 굳힌 칸(buySet)은 알림 쪽만
    b["meta"]["buyRule"]["frozenAt"] = None             # 셈 칸을 굳히지 않음(재권님 「나」 11-30 18:2x) — 9시 1분 그때 값 기록은 meta.buySet · buySetAt


def _buy_rule_meta(proxy, b):
    now = _now()
    hm = now.hour * 60 + now.minute if b.get("day") == now.strftime("%Y%m%d") else None
    rows, R = _buy_order(proxy, b, hm, inplace=True)   # 읽기는 굳힌 칸(buySet)을 안 거침 — 사는 분을 바꾸면 매수가도 따라감(qa 걸림 11-30 · buy_order 가 다시 감쌌음)
    on, tmin = turn_rule()
    cf = chip_filter()
    b["meta"]["buyRule"] = {"ruleAt": _hhmm(R), "need": buy_need(), "top": buy_top(), "fill": _set_val("fill") is True,
                            "turnOn": on, "turnMin": tmin, "chipOff": sorted(cf[0]), "subOff": sorted(cf[1]), "chipCols": sorted(cf[2]) if cf[2] is not None else None, "def": {"turnOn": TURN_ON_DEF, "turnMin": TURN_MIN_DEF, "top": TOP_DEF},
                            "order": [{"code": r["code"], "name": r.get("name"), **r["buyRule"]} for r in rows],
                            "rest": b["meta"].pop("_comboRest", None) or [],
                            "full": b["meta"].pop("_comboFull", None) or [],   # 조합으로 사는 날 — 종목 수(top)로 자르기 전 산 종목 전체 차례 · order 는 그 앞 top
                            "sent": (b["meta"].get("tgBuy") or {}), "combo": _set_val("comboOn") is True, "ordBy": "riseCap" if _set_val("ordBy") == "riseCap" else "srv", "sendMin": send_min(), "buySession": "pre" if _set_val("buySession") == "pre" else "reg", "sendMinLo": SEND_MIN_LO, "sendMinHi": SEND_MIN_HI,
                            "buyWhen": buy_when(), "arriveMin": arrive_min(), "arriveMinLo": ARRIVE_MIN_LO, "arriveMinHi": ARRIVE_MIN_HI,
                            "buyWhenNote": "사는 방식(셈 칸 buyWhen) — 「fix」 확정 N분(sendMin · 여는 시각 + N분에 그때까지 찬 종목을 정렬해 위 top) · 「arrive」 들어온 때 + N분(arriveMin · 종목마다 찬 때 + N분에 삼 · 그 N분 동안 조건이 깨지면 다시 찬 때부터 · 사는 분이 마감 동시호가 앞인 종목까지(9시 30분 뒤 찬 종목도 · 12-02) · 차례는 사는 분 빠른 순 · 같은 분이면 정렬)", "sendAt": _hhmm(_open_min(proxy, b["day"], b) + send_min()),
                            "comboNote": "조합으로 사기(combo true) 날 — 들어옴: 고른 조합의 칩이 한 순간에 다 붙어 있을 때(칩이 더 있어도 됨 · 사는 분 전에 찼으면 사는 순간까지 안 빠져야 · 빠졌다 다시 차면 다시 찬 때) · 매수 「정규장」(buySession reg · 기본)이어도 프리장(여는 시각 앞)에 된 조합은 사는 순간까지 안 깨지면 삼(프리장 칩도 셈 · 12-02 재권님 「나」) · 순위(확정): 맞은 고른 조합들 승률 평균(upAvg) → 산 값(사는 시각에 끝난 1분봉 종가)의 시가 대비 상승률(rise) → 시가총액(전일 종가 기록) → 코드 — 조합 된 분은 안 봄(12-02) · 들어온 때는 사는 분 → 승률 평균 → … · 뒤에 칩이 더 붙어도 그대로 · 삼: 사는 분(sendAt = 여는 시각 + sendMin)까지 조합 된 종목 중 위에서 top 종목을 그 분이 끝난 뒤 한 번(그 분 값이 없으면 안 삼) · 그 뒤 된 종목은 rest(아래 칸 · 보기만) · 보낸 종목은 order[].sent 표시만(차례는 룰 차례) · 고른 조합은 meta.comboPick(표가 없으면 안 보냄)",
                            "note": "서버가 보내는 차례(order) — 굳히는 시간(sendAt) 전에 칩 N개 찬 종목(그 분 유통 대비 거래 조건 · 매수 「정규장」 이면 프리장에 다 찬 종목은 여는 시각 뒤 칩 N개가 붙어 있는 첫 분을 찬 때로 · 프리장 칩도 셈 · 12-02 재권님 「나」)을 상승확률(upAvg — 찬 순간 붙은 칩 묶음의 오른 비율 · 전날까지 조합 표 · upKey 그 묶음) → 굳히는 시간까지 상승률(rise) → 시가총액(cap) → 코드 · 모자라면 칩 N−1 종목 상승률 → 칩 수 → 시가총액 순 · 위에서 상위 top 종목까지만 · 끈 칩은 셈 칸 chipOff · subOff · chipCols 대로 · sent 는 실제로 보낸 것"}


def _buy_px_fill(proxy, b):
    """「매수값 미확인」(tgBuy px null)으로 보낸 종목의 값을 그 종목 조합 산 값(comboBuy.px)으로 채움 → 채운 수.
    매수 차례(상위 ( )종목)를 거치지 않고 종목마다 읽는다 — 값이 생겨 상승률이 붙으면 차례 밖으로 밀려 안 채워지던 것(qa 덧 11-26)."""
    import copy
    tb = (b.get("meta") or {}).get("tgBuy") or {}
    want = {c for c, v in tb.items() if v.get("px") is None and v.get("kind") == "조합"}   # 조합으로 보낸 것만(칩 N개 날 항목에 조합 값이 들지 않게 · 개념정의 덧 11-26)
    if not want:
        return 0
    with _frozen_set(b):
        bb = copy.deepcopy(b)
        buy930_fill(proxy, bb)
        combo_buy_fill(proxy, bb)
    got = 0
    for r in (bb.get("rows") or []) + ((bb.get("meta") or {}).get("outRows") or []):
        px = (r.get("comboBuy") or {}).get("px")
        if r["code"] in want and px:
            tb[r["code"]]["px"], tb[r["code"]]["pxAt"] = px, _now().strftime("%H:%M:%S")
            want.discard(r["code"])
            got += 1
    return got


def buy_text(r):
    """「매수」 텔레그램 글 — 「종목명 매수하세요」 한 줄(「팔 때」 글과 같은 꼴 · 재권님 「가로해줘」 11-24)."""
    return "%s 매수하세요" % (r.get("name") or r["code"])


def _arrive_last(proxy, day):
    """「들어온 때 + N분」 날 마지막 사는 분(분) — 그날 정규장 끝 앞 마감 동시호가(CLOSE_AUCTION_MIN) 시작 · 그 분 0초에 끝난 1분봉 종가에 삼.
    9시 30분 뒤에 들어온 종목도 삼(재권님 「뒤에 들어온 종목도 산다」 12-02 · 전에는 여는 시각 + COMBO_UNTIL_MIN 앞 들어온 종목까지)."""
    import datetime as _dt
    import market_hours
    return _close_min(proxy, _dt.datetime.strptime(day + "1200", "%Y%m%d%H%M")) - market_hours.CLOSE_AUCTION_MIN


def send_window(proxy, day, b=None):
    """매수 알림 창 한 곳 → (여는 시각 분, 처음 보내는 분, 받는 끝 분) — buy_send · trade_signal.day_times 가 함께 씀(개념정의 전수검사 ③ · 11-30 · 전에는 슬랙 쪽이 여는 시각 + 1 · 기준 시각 + 늦음으로 따로 셈).
    처음 = 여는 시각 + 셈 칸 sendMin · 끝 = 여는 시각 + sendMin(조합 날은 9시 30분까지) + BUY_SEND_LATE — 기준 시각(ruleMin)은 없앰(12-01 16:5x)."""
    o = _open_min(proxy, day, b)
    if buy_when() == "arrive":                         # 들어온 때 + N분 — 처음 살 수 있는 분(여는 시각 + 1 + N) · 마감 동시호가 앞 사는 분까지(12-02 「뒤에 들어온 종목도 산다」 · 재권님 「응 좋아 들어온때 로 해줘」 → 「확정 으로 해서 하면되」(12-01 20:5x~21:0x))
        m = arrive_min()
        return o, o + m + 1, o + COMBO_UNTIL_MIN + m + BUY_SEND_LATE   # 알림은 그대로(재권님 「알림은 나중에 수정할거니 신경쓰지말고」 12-02) — 9시 30분 뒤 들어온 종목은 차례에만
    late = (max(send_min(), COMBO_UNTIL_MIN) if _set_val("comboOn") is True else send_min()) + BUY_SEND_LATE   # 조합으로 사는 날은 9시 30분까지 채움
    return o, o + send_min(), o + late


def buy_send(proxy, b, hm):
    """여는 시각부터 굳히는 시간(조합 날 9시 30분) + BUY_SEND_LATE 분까지 — 매수 룰(buy_order)로 새로 정해진 종목을 meta.tgTop 에 더하고(meta.tgBuy 에 차례 · 시각 · 찬/채움) 텔레그램 한 통씩 → 더한 수."""
    fz = buy_set_freeze(proxy, b, hm)                         # 9시 1분 그때 셈 칸 기록(meta.buySet) — 셈은 늘 지금 값(재권님 「나」 11-30)
    o, first, end = send_window(proxy, b["day"], b)
    late = end - o
    m = b.setdefault("meta", {})
    if hm > end and m.get("buyWait") and not m.get("buyDoneAt") and not m.get("tgTop") and not m.get("buyWaitTold"):
        # 칩 칸을 바꾼 뒤 조합 표 다시 셈이 보내기 창 끝까지 안 끝나 매수 알림을 하나도 못 보냄 — 재권님께 한 통(재권님 「그래」 11-30 18:3x · 창구 봐야 할 자리)
        m["buyWaitTold"] = _now().strftime("%H:%M:%S")
        if TG_SEND:
            ok, why = dart.telegram_send("오늘 단타 매수 알림 못 보냄 — 칩 칸을 바꾼 뒤 조합 표 다시 셈이 %s 까지 안 끝남" % _hhmm(end))
            print("  [단타 30] 매수 못 보냄 알림 %s" % ("보냄" if ok else "못 보냄 — " + str(why)), flush=True)
        return 1
    if o + late < hm <= o + late + BUY_PX_FILL_MIN and any(v.get("px") is None and v.get("kind") == "조합" for v in (m.get("tgBuy") or {}).values()):
        return _buy_px_fill(proxy, b) or (1 if fz else 0)   # 보내기 창 뒤 — 「매수값 미확인」 으로 보낸 종목 값만 들어오는 대로 채움(새로 보내지는 않음 · 개념정의 덧 11-26)
    if hm < first or hm > o + late:                    # first — 매수 메시지를 처음 보내는 분(여는 시각 + 셈 칸 sendMin · 재권님 11-30 14:1x)
        return 1 if fz else 0                          # 굳힌 것도 저장되게(바뀐 것으로 셈)
    if hm < first + 1:
        return 1 if fz else 0                          # 「종목 굳히는 시간」 분이 끝난 뒤부터 — 칩 개수로 사는 날도(그 분 바퀴엔 굳히는 시간 상승률이 아직 없어 시가총액 순으로 보낼 수 있었음 · 개념정의 검수 12-01 10:4x)
    combo_day = _set_val("comboOn") is True
    arr = buy_when() == "arrive"
    if combo_day:                                      # 확정 — 사는 분에 한 번 · 들어온 때는 종목마다 사는 분이 와서 바퀴마다(조합 표 다시 셈 기다림은 둘 다 — qa 12-02)
        if not arr and (hm < first + 2 or m.get("buyDoneAt")):   # 산 값 봉(체크 다음 분)이 끝난 뒤(12-03)
            return 1 if fz else 0                      # 조합으로 사는 날 — 사는 분(여는 시각 + sendMin)이 끝난 뒤 첫 바퀴에 한 번만 · 그 뒤 된 종목은 아래 칸(안 삼 · 재권님 룰 11-30 14:2x)
        _t, _d, sig = combo_day_get(proxy, b["day"])
        if _t is not None and sig != combo_sig():
            m["buyWait"] = "칩 칸이 바뀌어 조합 표를 다시 셈하는 중 — 끝나면 보냄 %s" % _now().strftime("%H:%M:%S")
            try:
                combo_table(proxy)                     # 표 다시 셈을 뒤에서 시작(열쇠가 다르면 · 이미 세는 중이면 그대로) — 화면이 조합 표를 안 열어도 서게
            except Exception as e:
                print("  [단타 30] 칩 칸 바뀐 뒤 조합 표 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)
            return 1 if fz else 0                      # 칩 칸을 바꾼 직후 표가 아직 옛 칩 칸 것 — 이 바퀴에 보내면 고른 조합 0 으로 굳어 알림 0(개념정의 전수검사 ①) · 다음 바퀴에 다시(보내기 창 끝까지)
        m.pop("buyWait", None)
        if not arr:
            m["buyDoneAt"] = _now().strftime("%H:%M:%S")
    top = m.setdefault("tgTop", [])
    rows, _ = buy_order(proxy, b, hm)
    n = 0
    cap = buy_top()
    if any(v.get("px") is None and v.get("kind") == "조합" for v in (m.get("tgBuy") or {}).values()):
        n += _buy_px_fill(proxy, b)                    # 「매수값 미확인」 으로 보낸 종목 — 값이 들어오는 대로 채움(재권님 「이값은 들어오는대로 넣어줘야해」 11-26 19:23)
    for r in rows:
        if r["code"] in top:
            continue
        if len(top) >= cap:                            # 이미 보낸 것으로 상위 ( )종목이 찼음 — 늦게 정해진(거래 값을 기다린) 종목이 앞 차례여도 더 안 보냄(보낸 것은 못 거둠)
            break
        top.append(r["code"])
        info = r["buyRule"]
        m.setdefault("tgBuy", {})[r["code"]] = {"px": info.get("px"), "at": info.get("at"), "chipAt": info.get("chipAt"), "sentAt": _now().strftime("%H:%M:%S"),
                                                "kind": info["kind"], "order": len(top), "turn": info.get("turn"), "rise": info.get("rise"),
                                                "pxWhy": info.get("pxWhy")}
        m["tgTopAt"] = _now().strftime("%H:%M")
        n += 1
        fz = False
        if TG_SEND:
            ok, why = dart.telegram_send(buy_text(r))
            print("  [단타 30] 매수 %s %s(%s) %s" % (r["code"], info["kind"], info.get("chipAt"), "보냄" if ok else "못 보냄 — " + str(why)), flush=True)
    return n or (1 if fz else 0)                       # 굳히기만 한 바퀴도 저장되게

SELL_SEND = True             # 켜기 — 아침 상위 TG_TOP 이 꺾이면 「팔 때」 한 통씩(종목마다 한 번 · 하루 9~10통 — 11-12~19 엿새 셈) · 재권님 「응 해줘」(11-19 14:4x · 시험 한 통 보신 뒤) · 보내는 서버(8765)만
SELL_DROP_PCT = 2.0          # 고점 대비 이만큼 내려오면 — 재권님 「30분단위로 대비했을때 가격이 하락한상황이거나 고점대비 2% 하락시로 해줘」(11-19 14:3x)
SELL_STEP_MIN = 30           # 「30분 전보다 내림」 을 보는 칸 — 정시 30분마다(09:30 · 10:00 …) 그때 값을 전 칸(첫 칸은 산 값 = 개장 1분 값)과 견줌
SELL_UNTIL_MIN = 10          # 정규장 끝 이 분 전까지만 본다
_sell = {"day": None, "hi": {}, "chk": {}}   # 「팔 때」 고점 · 30분 칸 값 — 고리가 20초마다 판을 새로 읽어서 판에 두면 저장한 때 값만 남는다(개념정의 걸림 11-19) · 메모리에 두고 새로 걸린 때만 판에 적음


SELL_KEEP = ("sell", "sellHi", "sellChk")   # 판 줄에 적는 「팔 때」 칸 — 다시 세기에서 빠졌다 든 줄도 옮김


_SENT_SCHEMA = "CREATE TABLE IF NOT EXISTS dt30_sent (day TEXT, code TEXT, kind TEXT, at TEXT, px REAL, why TEXT, PRIMARY KEY (day, code, kind))"


def sent_get(proxy, day, kind="sell"):
    """보낸 알림 {code: at} — 판과 따로 적은 기록(dt30_sent · 판이 다시 지어져도 남음) · 못 읽으면 {}."""
    try:
        with proxy.db_conn() as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dt30_sent'").fetchone():
                return {}
            return dict(conn.execute("SELECT code, at FROM dt30_sent WHERE day = ? AND kind = ?", (day, kind)).fetchall())
    except Exception:
        return {}


def sent_put(proxy, day, code, kind, at, px, why):
    """보낸 알림 한 줄을 판과 따로 적음 → 이미 있었으면 False(한 종목 한 번)."""
    with proxy._db_lock, proxy.db_conn() as conn:
        conn.execute(_SENT_SCHEMA)
        cur = conn.execute("INSERT OR IGNORE INTO dt30_sent (day, code, kind, at, px, why) VALUES (?,?,?,?,?,?)", (day, code, kind, at, px, why))
        return cur.rowcount == 1


def sell_watch(proxy, cfg, b, now=None):
    """아침 상위(meta.tgTop) 종목을 단타 판 매도 칸(rules.dt30.set — 손절 · 고점 · 꺾임 · 미달 · 횡보 · 매도 봉 · 매도 시각 · 지금 저장값)으로 — 승률 표와 같은 셈(dt30_win.sell_of).
    재권님 「매도 메세지 잘 가고 있나? 단타판에 지정해논 룰대로 메세지 가는지 확인해봐」 → 「응 만들어」(11-30 08:1x) — 그 전에는 서버 고정 룰(고점 대비 SELL_DROP_PCT · 30분 칸 내림)만 봄.
    산 값 · 산 시각 = 보낸 매수(meta.tgBuy) · 봉 = 그날 쌓인 봉(bars_get) 끝에 지금 값 한 봉을 덧붙임(30분 칸이면 지금 시각 칸에 지금 값) ·
    「매도 시각」 은 그 시각이 됐을 때만 · 종목마다 처음 걸린 때 한 번 rows[].sell {at, px, why, hi, ref, buy} · 보낸 것은 dt30_sent 에도(판이 다시 지어져도 한 번만) → 새로 걸린 줄 목록."""
    import dt30_win
    now = now or _now()
    o = _open_min(proxy, b["day"], b)
    close = _close_min(proxy, datetime.strptime(b["day"], "%Y%m%d").replace(hour=12, tzinfo=KST))   # 그날 정규장 끝 — 한 곳(_close_min)
    hm = now.hour * 60 + now.minute
    top = set((b.get("meta") or {}).get("tgTop") or [])
    tb = (b.get("meta") or {}).get("tgBuy") or {}
    bpx = lambda r: (tb.get(r["code"]) or {}).get("px") or ((r.get("pxMin") or {}).get("1") or {}).get("px")   # 보낸 매수 값(찬 때) · 옛 판은 개장 1분 값
    bat = lambda r: (tb.get(r["code"]) or {}).get("at") or _hhmm(o + 1)
    sent = dict((b.get("meta") or {}).get("sellSent") or {})   # 보낸 종목 — 판에 적은 것 + 따로 적은 것(dt30_sent)
    sent.update(sent_get(proxy, b["day"]))
    rows = [r for r in (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or []) if r["code"] in top and not r.get("sell") and r["code"] not in sent and bpx(r)]
    if not rows or hm < o + 2 or hm >= close - SELL_UNTIL_MIN:
        return []
    q, _ = proxy.fetch_quotes_multi(cfg, [r["code"] for r in rows], max_age=proxy.PRICE_CACHE_TTL)
    S = dt30_win.sell_rule()                           # 지금 저장값(재권님 「문턱을 조정하면 다 되도록」 11-27)
    end = S.get("endAt") or dt30_win.SELL_AT
    now4 = now.strftime("%H%M")
    sb = dt30_win.sell_bar()                           # 매도 판정 봉 — 승률 표와 같은 칸
    step = 30 if sb == "30m" else (1 if sb == "1m" else BAR_MIN)
    cut = "%02d%02d" % divmod(hm // step * step, 60)    # 다 끝난 봉 · 칸만 — 지금 봉은 안 씀(승률 표 셈과 같은 값 · qa 11-30 · 지금 값을 끼우면 꺾임을 1분마다 봐 일찍 걸렸다)
    lo = _hhmm(o).replace(":", "")                     # 여는 시각부터 — 승률 표(bars_get 「0900」)와 같은 봉 묶음(5분 묶음 첫 봉이 갈리지 않게)
    got = bars_get(proxy, b["day"], [r["code"] for r in rows], lo, cut) if sb != "30m" else {}
    new = []
    for r in rows:
        p = (q.get(r["code"]) or {}).get("price")
        if not p:
            continue
        buy, at = bpx(r), str(bat(r))
        per, bs = got.get(r["code"]) or (None, [])
        if sb == "30m":                                # 30분 칸 — 지난 칸 값(판 px) · 그 칸 값이 아직 안 적혔으면 지금 값으로(칸이 지난 뒤 처음 본 값)
            pxs = {k: v for k, v in (r.get("px") or {}).items() if str(k).replace(":", "")[:4] <= cut}
            for t in (b.get("times") or []):
                if t.replace(":", "")[:4] <= cut and pxs.get(t) is None:
                    pxs[t] = p
            x = {"buy": buy, "buyAt": at if ":" in at else "%s:%s" % (at[:2], at[2:4]), "px": pxs}
        else:
            x = {"buy": buy, "buyAt": at if ":" in at else "%s:%s" % (at[:2], at[2:4]), "bars": list(bs), "_barPer": per or "1m", "px": {"0000": None}}   # px 칸은 빈 값 한 칸 — 봉으로 못 가르면(산 봉 앞뒤만 있음) 30분 칸 셈으로 새지 않게(값 없음 → 안 보냄)
            if not bs:
                continue                               # 산 뒤 끝난 봉이 아직 없음
        px, why = dt30_win.sell_of(x, "9999" if now4 < end else end, S)   # 매도 시각 전에는 끝을 열어 둠 — 끝까지 안 걸리면 「매도 시각」(아래에서 뺌)
        if why == "매도 시각" and now4 < end:
            continue
        if why in ("옛 줄",) or px is None:
            continue
        hi = max([buy] + [v[2] for v in x.get("bars") or [] if v[0].replace(":", "") > x["buyAt"].replace(":", "")])
        r["sell"] = {"at": now.strftime("%H:%M"), "px": px, "why": why, "hi": hi, "ref": None, "buy": buy, "rule": {k: S.get(k) for k in ("stop", "trail", "turn", "turnBy", "turnPct", "cut", "cutMin", "cutPct", "flat", "flatMin", "flatPct", "sellBar", "endAt")}}
        new.append(r)
    return new


def sell_text(r):
    """「팔 때」 텔레그램 글 — 「종목명 매도하세요」 한 줄(재권님 「가로해줘」 11-24 14:2x). 시각 · 가격 · 까닭은 판 rows[].sell 에 그대로 남는다."""
    return "%s 매도하세요" % (r.get("name") or r["code"])


TRADE_KEYS = ("accVol", "accValue", "prevSameVol", "prevSameSrc", "volPrevPct", "valuePrevPct", "prevDayVol", "prevDayValue")   # 거래 값 칸 — 셈은 turnover._trade 한 곳
TURN_NOTE = ("floatCap 풀린 시총(억원) = 발행주식수 × 유동비율(네이버 기업현황) × 현재가 · turn 거래 비율(%) = 그날 누적 거래대금 ÷ 풀린 시총 × 100 · "
             "turnPrevPct 전날 대비(%) = 거래 비율 ÷ 전날 같은 시각(1분 칸)까지 거래 비율 × 100(굳힌 판은 그날 끝 ÷ 전날 끝) · turnPrevSrc 1m · day(전날 끝) · 5m(전날 칸이 없어 정규장 5분봉 거래량 비로 어림 · 칩 「거래비율급증」 과 같은 셈) · 색 기준 data/metrics.json turn_prev_pct · "
             "accVol 오늘 누적 거래량(주) · accValue 오늘 누적 거래대금(억원) · prevSameVol 전날 같은 시각까지 거래량(주) · "
             "volPrevPct · valuePrevPct 거래량 · 거래대금 전날 같은 시각 대비(%) · 색 기준 data/metrics.json vol_prev_pct · amt_prev_pct · "
             "prevDayVol · prevDayValue 전날 하루 거래량(주) · 거래대금(억원) · 굳힌 판은 「같은 시각」 이 전날 끝 · "
             "그날 판의 prevSameVol · volPrevPct 는 같은 셈(turnover.same_time · 거래비율급증 칩의 5분봉 어림도 이것) — prevSameSrc 1m 전날 같은 1분 칸 · 5m 정규장 5분봉 끝난 봉끼리 · "
             "5m 이면 prevSameVol 은 정규장 5분봉 합이라 accVol(시세 · 한국거래소)과 바로 견주지 않는다 · 굳힌 판은 slot 그날 끝 칸 · "
             "전날 값은 거래 값 표(시세)로만 — 봉으로 채우지 않는다(넥스트레이드 합친 값이라 기준이 다름 · 쌓기 첫날 11-23 은 전날 칸 null) · "
             "그날 판은 지금 값 · 굳힌 판은 그날 쌓인 마지막 값(turnover_day) · 못 잰 칸은 null · 우선주는 유동비율 출처가 없어 null")


QUOTES_UP_TIMEOUT = 8          # 상류 시세 묻기 끝 초(묶음 전체) — 넘으면 이 서버 길(fetch_quotes_multi)로


QUOTES_STALE_X = 6             # 들고 있는 판 시세가 시세 캐시 나이(PRICE_CACHE_TTL)의 몇 배를 넘으면 뒤에서 받지 않고 기다려 받나(뒤 받기가 거듭 실패해 값이 너무 묵는 것을 막음)
_qc = {"data": {}, "at": 0.0, "asked": set(), "busy": False, "day": None}   # 판 읽기 시세 — 마지막으로 받은 값 · 받은 시각(time.time) · 물어본 종목 · 뒤 받기 중 · 들고 있는 날(날이 바뀌면 비움 — qa 덧 12-02)
_qc_lock = threading.Lock()


def _quotes_now(proxy, cfg, codes):
    """판 읽기 시세 ({code: 줄}, 받은 시각 time.time) — 새 시세를 기다리지 않고 들고 있는 마지막 값을 바로 준다.
    값이 시세 캐시 나이(PRICE_CACHE_TTL)보다 묵었으면 뒤에서 새로 받아 다음 읽기에 붙인다 — 단타 판 읽기가 시세 받기(상류 0.01~4.2초 · 8초 넘으면 이 서버 길로 13~20초)를
    기다리느라 4~33초 걸리던 것(개발2 12-01 09:00~09:56 8772 장중 잼 · 재권님 「응」 12-02). 처음 묻는 종목이 있거나 값이 너무 묵었으면(QUOTES_STALE_X) 그때만 기다려 받는다."""
    ttl = proxy.PRICE_CACHE_TTL
    with _qc_lock:
        today = _now().strftime("%Y%m%d")
        if _qc["day"] != today:                    # 날이 바뀜 — 지난 날 종목 · 값을 비움(물어본 종목이 날마다 쌓여 뒤 받기 목록이 커지지 않게 · qa 덧 12-02)
            _qc.update(data={}, at=0.0, asked=set(), day=today)
        miss = [c for c in codes if c not in _qc["asked"]]
        age = time.time() - _qc["at"]
        if not miss and age < ttl * QUOTES_STALE_X:
            if age >= ttl and not _qc["busy"]:
                _qc["busy"] = True
                ask = sorted(set(codes))             # 이번 읽기 종목만 — 물어본 종목 전체를 다시 묻지 않음(qa 덧 12-02)
                threading.Thread(target=_quotes_refill, args=(proxy, cfg, ask), daemon=True, name="dt30-quotes").start()
            d = _qc["data"]
            return {c: d[c] for c in codes if c in d}, _qc["at"]
    q = _quotes_up(proxy, cfg, codes)              # 처음 묻는 종목 · 너무 묵음 — 기다려 받음(전과 같은 길)
    at = time.time()
    with _qc_lock:
        d = _qc["data"]
        if not q:                                  # 못 받음 — 받은 시각을 지금으로 적지 않고(새 값처럼 보임 · 개념정의 12-02) 물어본 종목에도 안 넣어 다음 읽기가 다시 기다려 받음
            return {c: d[c] for c in codes if c in d}, (_qc["at"] or None)
        d.update(q)
        _qc["asked"].update(codes)
        if not miss or _qc["at"] == 0.0:
            _qc["at"] = at                         # 처음 묻는 종목이 섞여 받았으면 이 물음 밖 종목은 옛 값이라 들고 있는 시각을 앞당기지 않음
        return {c: d[c] for c in codes if c in d}, at   # 이 물음의 종목은 방금 받은 값


def _quotes_refill(proxy, cfg, codes):
    """뒤 받기 — 받은 값을 들고 있는 값에 더한다(못 받으면 옛 값 그대로 · 다음 읽기가 다시 시도)."""
    try:
        q = _quotes_up(proxy, cfg, codes)
        if q:
            with _qc_lock:
                _qc["data"].update(q)
                _qc["at"] = time.time()
    except Exception as e:
        print("  [단타 30] 뒤 시세 받기 못 함 — %s" % proxy.safe_message(e, 120), flush=True)
    finally:
        with _qc_lock:
            _qc["busy"] = False


def _quotes_up(proxy, cfg, codes):
    """판 읽기 시세 {code: 줄} — KIS 를 상류(개발 서버 8765)에 맡기는 서버면 상류의 시세 주소(/api/kis/quotes · 상류가 장중 내내 데워 둔 캐시)에서 받는다.
    전에는 메인 8764 가 시세 캐시(25초)가 식으면 판 종목 200개 남짓을 KIS 로 다시 물었고, 그 물음이 상류 KIS 줄(한도 96% · 11-27 10:12)에 서서 쉬었다 연 첫 읽기가 1.5~11.5초였다
    (재권님 「가」 11-27 10:2x). 상류가 없거나 못 받으면 이 서버 길 그대로."""
    up = proxy.upstream_base() if hasattr(proxy, "upstream_base") and not getattr(proxy, "KIS_UPSTREAM_SERVE", False) else None
    if up and codes:
        try:
            got, t_end = {}, time.time() + QUOTES_UP_TIMEOUT   # 끝 시간은 묶음마다가 아니라 전체(개념정의 덧 11-27)
            for i in range(0, len(codes), 120):           # 상류 시세 주소가 한 번에 받는 끝(멀티 4묶음)
                left = t_end - time.time()
                if left <= 0.5:
                    raise TimeoutError("상류 시세 %d초 넘음" % QUOTES_UP_TIMEOUT)
                req = urllib.request.Request(up + "/api/kis/quotes?codes=" + ",".join(codes[i:i + 120]))
                with urllib.request.urlopen(req, timeout=left) as r:
                    got.update((json.loads(r.read().decode("utf-8")) or {}).get("data") or {})
            if got:
                return got
        except Exception as e:
            print("  [단타 30] 상류 시세 못 받음 — 이 서버 길로 · %s" % proxy.safe_message(e, 120), flush=True)
    q, _ = proxy.fetch_quotes_multi(cfg, codes, max_age=proxy.PRICE_CACHE_TTL)
    return q


def board(proxy, day=None, cfg=None):
    """주소 /api/kis/dt30 의 data — 남긴 날만(없으면 None). 안 끝난 그날 판이면 rows[].now · nowAt 을 붙인다(cfg 를 줄 때)."""
    ds = days(proxy)
    day = day or (ds[0] if ds else None)
    got = _load(proxy, day) if day else None
    if not got:
        return None
    b, saved = got
    b["meta"]["savedAt"] = saved
    try:
        live_merge(b)                                  # 다시 지은 라이브 판 — 장중 값을 읽을 때도 되돌림(저장은 장 뒤 되채우기 고리 · 장중에도 화면이 바로 맞게)
    except Exception as e:
        print("  [단타 30] 장중 값 못 되돌림 — %s" % proxy.safe_message(e, 120), flush=True)
    try:                                               # 되살린 장중 줄(liveBefore 에 시총 · 시장 · 업종 칸이 없음)은 감시 목록 · 회사 정보로 채움(qa 덧 11-24)
        miss = [r for r in b.get("rows") or [] if r.get("cap") is None or not r.get("market") or not r.get("sector")]
        if miss:
            import company_profile
            uni = {u["stock_code"]: dict(u) for u in dart.universe_rows_on(b["day"])}   # sqlite3.Row — get 이 없어 dict 로(qa 걸림)
            sec = company_profile.sectors()
            for r in miss:
                u = uni.get(r["code"]) or {}
                r["cap"] = r.get("cap") if r.get("cap") is not None else u.get("market_cap")
                r["market"] = r.get("market") or u.get("market")
                r["sector"] = r.get("sector") or sec.get(r["code"])
    except Exception as e:
        print("  [단타 30] 빈 시총 · 업종 칸 못 채움 — %s" % proxy.safe_message(e, 120), flush=True)
    try:
        drop_small(proxy, b)                           # 그날 판 · 지난 판 모두 읽을 때 문턱 밖은 뺌(저장 안 함 · 지금 감시 목록 시총으로) — 재권님 「3천억 아래종목은 아예 고려대상이 아니야」 → 지난 판도 「응 빼 지금룰에 맞춰서 다 적용해」(11-23 09:3x)
    except Exception as e:
        print("  [단타 30] 문턱 거르기 못 함 — %s" % proxy.safe_message(e, 120), flush=True)
    try:
        _pxmin_fill(proxy, b)                          # 여는 시각 + N분 값 · 09:01 값 — 적힌 것이 없으면 쌓인 1분봉에서(지난 판 · 그날 판 둘 다 · 저장 안 함)
        for r in b.get("rows") or []:
            r.setdefault("px1", None)
            pm = r.setdefault("pxMin", {})
            for n in PX_MIN:
                pm.setdefault(str(n), None)                # 못 잼 — 0 아님
    except Exception as e:
        print("  [단타 30] %s 여는 시각 + N분 값 못 채움 — %s" % (b.get("day"), proxy.safe_message(e, 120)), flush=True)   # 조용히 빠지지 않게(단타 리뷰 ② 11-26)
        b.setdefault("meta", {})["pxMinFail"] = type(e).__name__
    try:
        _out_why_back(proxy, b)                        # 까닭을 적기 전에 빠진 줄 — 칩 기록으로(읽을 때 · 다시 세기가 멈춘 뒤 판 · 지난 판) · 매수 차례(outWhy)보다 먼저
    except Exception as e:
        print("  [단타 30] 빠진 까닭 못 채움 — %s" % proxy.safe_message(e, 120), flush=True)
    try:
        buy930_fill(proxy, b)                          # 사는 셈 한 곳 — 칩 시각 · 09:30 까지 칩 · N번째 칩 찬 때 값(rows[].buy930 · 화면은 받기만) · 아래 봉 줄은 이 값을 씀
        try:
            buy_rule_meta(proxy, b)                    # 매수 룰 — 서버가 보내는 차례(meta.buyRule · rows[].buyRule · 11-24)
        except Exception as e:
            print("  [단타 30] 매수 룰 차례 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)
        import dart as _dart                           # 함수 안 「import dart」 는 이 함수 앞쪽 dart 를 지역 이름으로 만들어 빈 시총 채우기가 깨졌음(11-30)
        miss = _dart.universe_on_miss(b["day"])
        b["meta"]["capList"] = ({"note": "그날 장 열기 전 시가총액 목록 기록 없음 — 지금 목록으로 셈(못 잼 · 11-30 쌓기 전 날)", "at": miss} if miss
                                else {"note": "그날 장 열기 전 시가총액 목록(전일 종가 기준)"})   # 개념정의 짚음 11-30 16:49 — 「못 잼」 이 판에 보이게
    except Exception as e:
        print("  [단타 30] 사는 셈 못 함 — %s" % proxy.safe_message(e, 120), flush=True)
    else:
        if b["meta"].get("outRows"):
            try:
                _out_px(proxy, b, b["meta"]["outRows"])   # 빠진 줄의 빠진 뒤 시각 칸을 5분봉으로(승률 표와 같게 · 30분 칸 매도 셈도 걸리게 · qa 덧 · 읽을 때만)
            except Exception as e:
                print("  [단타 30] 빠진 줄 값 못 채움 — %s" % proxy.safe_message(e, 120), flush=True)   # 봉 줄은 따로 계속(qa 덧)
        try:
            bars_fill(proxy, b)                        # 산 때~판 끝 봉 줄(매도 타점 재료 · 화면 · 승률 표 같은 봉)
        except Exception as e:
            print("  [단타 30] 봉 줄 못 붙임 — %s" % proxy.safe_message(e, 120), flush=True)
        try:
            combo_fill(proxy, b)                       # 칩 조합 셈 값(rows[].combo · meta.comboDef · 11-26 「응 만들어」)
        except Exception as e:
            print("  [단타 30] 칩 조합 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)
        try:
            combo_buy_fill(proxy, b)                   # 고른 조합으로 산 값(rows[].comboBuy · meta.comboPick · 11-26 「응 해」)
        except Exception as e:
            print("  [단타 30] 고른 조합 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)
    b["meta"]["subNames"] = {"매수|" + "①②③④"[k - 1]: v[0] for k, v in proxy.JOINT_TIER_NAME.items()}   # 하위 이름표 — 서버 한 곳(kis_proxy.JOINT_TIER_NAME · 11-20)
    b["meta"]["subTips"] = {"매수|" + "①②③④"[k - 1]: v[1] for k, v in proxy.JOINT_TIER_NAME.items()}
    import dt30_win
    b["meta"]["tax"] = dt30_win.TAX                    # 거래세 · 농특세(%) — 서버 한 곳(dt30_win.TAX) · 화면은 보이기만 · 바꾸는 것은 증권수수료 칸 하나(재권님 11-20 14:09)
    b.setdefault("closed", True)                       # 옛 판(closed 칸 전) · 되채운 날은 끝난 판
    open_today = False
    if b["day"] == _now().strftime("%Y%m%d"):
        try:
            import market_hours
            rc = _close_hhmm(proxy, b["day"])           # 늦게 연 날은 닫는 시각도 그날 값(_close_min 한 곳)
            open_today = _now().strftime("%H%M") < rc        # 판이 2시에 닫혀도 정규장 끝까지는 상승률(지금 값 ÷ 시가)이 바뀐다 — 재권님 (가) 11-24 11:4x
        except Exception:
            open_today = False
    b["meta"]["refreshMs"] = None if b["closed"] and not open_today else proxy.PRICE_CACHE_TTL * 1000
    if not b["closed"] and cfg is not None:
        # 그날 판은 14:00 마지막 칸 전까지 지금 값을 붙인다 — 재권님 「그날은 변동에 맞춰서 실시간으로 적용되야 하고 그날 2시가 지나면 값이 저장되도록」(19:3x)
        # 다시 받을 주기는 서버 값(refreshMs · 시세 캐시와 같은 PRICE_CACHE_TTL) — 화면은 그 값으로 돈다 · 시세는 그 나이 안이면 캐시
        allc = [r["code"] for r in b["rows"]] + [r["code"] for r in (b.get("meta") or {}).get("outRows") or [] if r["code"] not in {x["code"] for x in b["rows"]}]
        q, q_at = _quotes_now(proxy, cfg, allc)       # 들고 있는 마지막 시세를 바로(묵었으면 뒤에서 새로 받음 · 12-02) — 판 줄 · 빠진 줄 한 번에 — 시가 대비 등락률(open_rise_now)이 따로 다시 받던 것을 이 값으로(11-27 판 첫 읽기 느림 · 재권님 「응」)
        b["_q"], b["_qAt"] = q, q_at
        for r in b["rows"]:
            r["now"] = (q.get(r["code"]) or {}).get("price")
        b["nowAt"] = datetime.fromtimestamp(q_at, KST).strftime("%H:%M:%S") if q_at else None   # 시세를 받은 시각(읽은 시각이 아님 — 뒤 받기라 한 주기 늦을 수 있음)
    if b["day"] == _now().strftime("%Y%m%d") and cfg is not None:
        try:
            open_rise_now(proxy, cfg, b)
        except Exception as e:
            print("  [단타 30] 시가 대비 등락률 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)
    b.pop("_q", None)                                  # 판 응답에 안 실음(시세 묶음은 셈 재료)
    try:
        import turnover
        if not b["closed"] and cfg is not None:
            turnover.fill(b["rows"], q, proxy)                 # 그날 판 — 지금 값(실시간)
        else:
            turnover.fill_day(proxy, b["day"], b["rows"])   # 굳힌 판 — 그날 쌓인 마지막 값 · 쌓기 전 날은 None
    except Exception as e:
        print("  [거래 비율] 판 칸 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)
    b["meta"]["turnNote"] = TURN_NOTE
    return b


def _ctd_src(proxy):
    """날마다 조합 표를 셈한 바탕 글자 — 셈 판(COMBO_VER) · 칩 칸(combo_sig) · 칩 룰(rule_sig) · 못 읽으면 None(그때는 고정하지 않고 늘 씀)."""
    rs = rule_sig(proxy)
    if rs is None:
        return None
    return "v%d|%s|%s" % (COMBO_VER, combo_sig(), json.dumps(rs, sort_keys=True, ensure_ascii=False))


# ── 판 들고 있기 · 5분 모습 ─────────────────────────────────────────────
# 재권님 「단타판 날짜 바꾸면 로딩이 엄청 느린데」(11-27) → 「지난날과 지난시간도 들고있어야 하고 칩에 걸리는 것들로 인한 갯수나 보여지는 목록만 달라져야해」 → 「응 만들어」(11-30 07:5x)
#   지난 날   끝난 판은 셈 결과를 들고 있다 그대로 냄(_view) — 열쇠(_view_key)가 같으면 다시 안 셈 · 판 저장 · 셈 칸 · 칩 룰 · 그날 앞 조합 표 · 서버 코드가 바뀌면 저절로 다시 셈
#             같은 날을 동시에 부르면 한 번만 셈(날마다 자물쇠) · 처음 부를 때 최근 판 VIEW_WARM 날을 뒤에서 미리 셈
#   지난 시간 그날 판을 여는 시각 + 1분부터 SNAP_EVERY 분마다 정규장 끝까지 남김(dt30_snap · 쓰는 서버만 · 봉 줄 뺌) — 읽을 때 셈 칸 · 칩 룰이 그때와 다르면
#             남긴 값(가격 · 칩 시각) 위에서 고르기(사는 셈 · 매수 룰 · 고른 조합)만 다시 함
VIEW_KEEP = 20          # 들고 있는 끝난 판 수(메모리 · 판 하나 6MB 남짓 · 서버마다)
VIEW_WARM = 10          # 처음 부를 때 뒤에서 미리 셈할 최근 끝난 판 수
VIEW_PAST_PAR = 1       # 지난 판(오늘 밖)을 동시에 다시 셈하는 수 — 오늘 판은 이 줄 밖(12-03 · 재시작 뒤 지난 판 열넷 한꺼번에 · 한 날 35~80초 · CPU 300%)
_past_sem = threading.Semaphore(VIEW_PAST_PAR)
SNAP_EVERY = 5          # 그날 판을 남기는 간격(분) — 재권님 「9시1분부터 5분간격으로 3시 30분까지」(11-27 12:1x)
SNAP_DAYS = DAYS_KEEP   # 남긴 모습을 들고 있는 거래일 — 단타 판과 같은 1년(market_hours 한 곳) · 재권님 「가로 해줘」(11-30 08:2x · 1년 · 넘치면 용량을 넓힌다)
_SNAP_SCHEMA = "CREATE TABLE IF NOT EXISTS dt30_snap (day TEXT, at TEXT, key TEXT, saved_at TEXT, body BLOB, PRIMARY KEY (day, at))"
_view = {"d": {}, "lock": threading.Lock(), "locks": {}, "warm": False}
_CODE_SIG = None


def _code_sig():
    """서버 셈 코드 지문 — 파일 고친 시각(dt30 · dt30_win · chip_rules) · 코드가 바뀌어 다시 띄우면 들고 있던 판을 다시 셈."""
    global _CODE_SIG
    if _CODE_SIG is None:
        import os
        here = os.path.dirname(os.path.abspath(__file__))
        _CODE_SIG = ",".join("%s@%d" % (f, int(os.path.getmtime(os.path.join(here, f)))) for f in ("dt30.py", "dt30_win.py", "chip_rules.py") if os.path.exists(os.path.join(here, f)))
    return _CODE_SIG


def _view_key(proxy, day):
    """끝난 판 열쇠 — 판 저장 시각 · 룰 문서(셈 칸 · 칩 룰 · 칩 칸) · 그날 앞 조합 표(셈한 때) · 서버 코드 · 못 읽으면 None(들고 있지 않음)."""
    try:
        with proxy.db_conn() as conn:
            sv = conn.execute("SELECT saved_at FROM dt30 WHERE day = ?", (day,)).fetchone()
            ct = conn.execute("SELECT day, at FROM dt30_combo_day WHERE day < ? ORDER BY day DESC LIMIT 1", (day,)).fetchone() \
                if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dt30_combo_day'").fetchone() else None
        d = chip_rules.rules_doc() or {}
        d = d.get("data", d) if isinstance(d, dict) else {}
        if not d:
            return None
        rules = json.loads(json.dumps(d.get("rules") or {}))
        st_ = ((rules.get("dt30") or {}).get("set") or {})
        for k in _view_light_keys():
            st_.pop(k, None)                           # 사는 차례에만 닿는 칸은 열쇠에서 뺌 — 바뀌면 들고 있던 판에서 사는 차례 셈만 다시(_view_relight)
        return "%s|%s|%s|%s|%s" % (sv[0] if sv else None, json.dumps(rules, sort_keys=True, ensure_ascii=False),
                                   json.dumps(list(ct) if ct else None), COMBO_VER, _code_sig())
    except Exception:
        return None


VIEW_NO_KEEP = ("buyPxErr",)   # 이 meta 칸이 있는 판(못 읽음)은 들고 있지 않음 — 「못 읽음」 meta 를 더하면 여기에도


def _today_sig(proxy, day):
    """그날 판 열쇠 덧 — 칩 기록 수 · 마지막 시각 · 장중이면 지금 분(장 끝 + 10분 뒤는 「끝」)."""
    try:
        with proxy.db_conn() as conn:
            cl = conn.execute("SELECT COUNT(*), MAX(at) FROM dt30_chip_log WHERE day = ?", (day,)).fetchone() \
                if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dt30_chip_log'").fetchone() else None
    except Exception:
        cl = None
    now = _now()
    hm = now.hour * 60 + now.minute
    return "%s|%s" % (json.dumps(list(cl) if cl else None), now.strftime("%H%M") if hm < _close_min(proxy, now) + 10 else "끝")


def board_view(proxy, day=None, cfg=None):
    """주소 /api/kis/dt30 이 부르는 길 — 끝난 판(refreshMs 없음)은 들고 있던 셈 결과를 그대로 · 아니면 board 그대로.
    돌려준 판은 여럿이 함께 쓰므로 고치지 않는다(응답으로 내기만).
    다시 셈했거나 0.5초 넘게 걸린 읽기는 서버 기록에 한 줄 — 날 · 초 · 들고 있음/다시 셈(작업우선순위 · 재권님 「되는데 너~~~~~무 느려」 11-30 19:3x — 기록으로 재게)."""
    t0 = time.time()
    st = {"hit": None}
    try:
        return _board_view(proxy, day, cfg, st)
    finally:
        dt = time.time() - t0
        if st["hit"] in (False, "light") or dt > 0.5:
            print("  [단타 30] 판 읽기 %s %.2f초 %s" % (day or "최근", dt, "다시 셈" if st["hit"] is False else "사는 차례만 다시 셈" if st["hit"] == "light" else "들고 있음" if st["hit"] else "-"), flush=True)


def _board_view(proxy, day, cfg, st):
    warm_start(proxy)                                  # 서버가 뜰 때 이미 시작했으면 아무 일 없음
    ds = days(proxy)
    day = day or (ds[0] if ds else None)
    if not day:
        return board(proxy, day, cfg)
    today = day == _now().strftime("%Y%m%d")
    with _view["lock"]:
        lk = _view["locks"].setdefault(day, threading.Lock())
    with lk:                                           # 같은 날을 동시에 부르면 하나만 셈하고 나머지는 그 값(재권님 「단타판 날짜 바꾸면 로딩이 엄청 느린데」)
        key = _view_key(proxy, day)
        base = key                                     # 룰 몫 열쇠 — 룰 탭 값 · 칩 룰이 바뀌면 옛 판을 주지 않고 바로 셈(개념정의 검수 12-03 · 「룰 탭 값이 바뀌면 버린다」)
        if key is not None and today:                  # 그날 판도 들고 있음 — 칩 기록이 늘거나 장중 분이 바뀌면 다시 셈(장중 1분에 한 번 · 장 뒤는 받은 정보가 바뀔 때만 · 재권님 「로딩도 겁나게 쳐 느려」 11-30 17:2x · 오늘 판 읽기 1.6~3.5초 · 다시 뜬 뒤 첫 읽기 51초)
            key += "|" + _today_sig(proxy, day)
        hit = _view["d"].get(day)
        light = _view_light()
        if key is not None and today and hit and hit[0] != key and str(hit[0]).startswith(str(base) + "|"):   # 칩 기록 · 분 몫만 바뀜
            _view_bg(proxy, day, cfg, key)             # 오늘 판 — 들고 있던 판을 바로 주고 다시 셈은 뒤에서 하나만 · VIEW_BG_SEC 에 한 번(재권님 「응」 12-03 14:0x — 메인 판 읽기가 요청마다 60~110초 줄 섬)
            hit = (key,) + tuple(hit[1:])
        if key is not None and hit and hit[0] == key:
            if len(hit) > 2 and hit[2] != light:       # 사는 차례에만 닿는 칸(굳히는 시각 · 종목 수 · 차례 단추 …)만 바뀜 — 판을 처음부터 다시 셈하지 않고 사는 차례 셈만(재권님 「저장을 해도 느린것도 고쳐야지」 11-30 20:3x)
                st["hit"] = "light"
                nb = _view_relight(proxy, hit[1])
                with _view["lock"]:
                    cur = _view["d"].get(day)
                    if cur is None or cur[1] is hit[1]:    # 그 사이 뒤 다시 셈이 새 판을 넣었으면 덮지 않음
                        _view["d"][day] = (key, nb, light)
                return nb
            st["hit"] = True
            return hit[1]
        st["hit"] = False
        if today:
            b = board(proxy, day, cfg)
        else:
            with _past_sem:                            # 지난 판 다시 셈은 VIEW_PAST_PAR 개씩만 — 재시작 뒤 화면이 지난 판 열넷을 한꺼번에 불러 CPU 를 다퉈 오늘 판까지 늦었음(재권님 「응 고쳐」 12-03 15:3x)
                b = board(proxy, day, cfg)
        bad = any((b or {}).get("meta", {}).get(k) for k in VIEW_NO_KEEP)   # 못 읽은 것이 있는 판은 안 들고 있음 — 다음 읽기에 다시 셈(qa 걸림 11-30 · 장 뒤 「못 잼」 이 남지 않게)
        if b is not None and key is not None and not bad and (today or b.get("meta", {}).get("refreshMs") is None):
            b["meta"]["computedAt"] = _now().strftime("%Y-%m-%d %H:%M:%S")
            with _view["lock"]:
                _view["d"][day] = (key, b, light)
                for old in sorted(_view["d"])[:-VIEW_KEEP]:
                    _view["d"].pop(old, None)
        return b


VIEW_BG_SEC = 60        # 오늘 판 뒤 다시 셈 간격(초) — 장중 칩 기록이 몇 초마다 늘어 열쇠가 늘 바뀜 · 다시 셈 한 번이 메인에서 60초 넘게 걸려 요청마다 줄 섰음(12-03 13:5x 8764 기록)


def _view_bg(proxy, day, cfg, key):
    """오늘 판을 뒤에서 다시 셈 — 돌고 있으면 · 지난 시작이 VIEW_BG_SEC 안이면 안 함. 끝나면 들고 있던 판을 바꿈."""
    now_t = time.time()
    with _view["lock"]:
        bg = _view.setdefault("bg", {})
        g = bg.get(day) or {}
        if g.get("busy") or now_t - g.get("at", 0) < VIEW_BG_SEC:
            return
        bg[day] = {"busy": True, "at": now_t}

    def run():
        t0 = time.time()
        try:
            nb = board(proxy, day, cfg)
            bad = any((nb or {}).get("meta", {}).get(k) for k in VIEW_NO_KEEP)
            if nb is not None and not bad:
                nb["meta"]["computedAt"] = _now().strftime("%Y-%m-%d %H:%M:%S")
                k2 = _view_key(proxy, day)
                if k2 is not None:
                    k2 += "|" + _today_sig(proxy, day)
                with _view["lock"]:
                    _view["d"][day] = (k2 or key, nb, _view_light())
            print("  [단타 30] 판 읽기 %s %.2f초 뒤에서 다시 셈%s" % (day, time.time() - t0, "" if nb is not None and not bad else " · 못 읽은 것 있어 안 바꿈"), flush=True)
        except Exception as e:
            print("  [단타 30] 판 읽기 %s 뒤에서 다시 셈 실패 %s" % (day, type(e).__name__), flush=True)
        finally:
            with _view["lock"]:
                _view["bg"][day]["busy"] = False

    threading.Thread(target=run, daemon=True, name="dt30-view-bg").start()


VIEW_LIGHT = ("sendMin", "top", "ordBy", "buySession", "blueSell", "comboYellow", "comboTop", "sellBar", "feePct")   # 판 셈에서 사는 차례 · 고른 조합 칸(buy_rule_meta · combo_buy_fill)에만 닿는 셈 칸 + 판 셈에 안 닿는 매도 칸(dt30_win.SELL_KEYS) — 판 들고 있기 열쇠 밖


def _view_light_keys():
    import dt30_win
    return VIEW_LIGHT + tuple(getattr(dt30_win, "SELL_KEYS", ()))


def _view_light():
    """가벼운 칸 지금 값 글 — 바뀌면 사는 차례 셈만 다시."""
    try:
        import dt30_win
        s_ = dt30_win._set(live=True) or {}
        return json.dumps({k: s_.get(k) for k in _view_light_keys()}, sort_keys=True, ensure_ascii=False, default=str)
    except Exception:
        return None


def _view_relight(proxy, b):
    """들고 있던 판(여럿이 같이 씀 · 안 고침)의 사본에 사는 차례 · 고른 조합만 지금 셈 칸으로 다시 셈 — board() 의 그 두 단계와 같은 차례(buy_rule_meta → combo_buy_fill)."""
    import copy
    bb = copy.deepcopy(b)
    for r in (bb.get("rows") or []) + ((bb.get("meta") or {}).get("outRows") or []):
        r.pop("buyRule", None)
    bb.get("meta", {}).pop("buyRule", None)
    try:
        buy_rule_meta(proxy, bb)
    except Exception as e:
        print("  [단타 30] 매수 룰 차례 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)
    try:
        combo_buy_fill(proxy, bb)
    except Exception as e:
        print("  [단타 30] 고른 조합 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)
    bb["meta"]["computedAt"] = _now().strftime("%Y-%m-%d %H:%M:%S")
    return bb


def _view_warm(proxy):
    """한 번 — 가장 최근 판(화면이 날짜 없이 처음 여는 판 · 보통 오늘)을 먼저, 그 뒤 최근 끝난 판 VIEW_WARM 날을 차례로 미리 셈
    (같은 날 자물쇠를 거쳐 화면 부름과 겹치지 않게). 첫 판을 먼저 하는 까닭 — 지난 날 열 판을 먼저 세면 그동안 화면의 첫 판 셈이
    CPU 를 다퉈 다시 뜬 뒤 첫 읽기가 51~86초 걸렸다(11-30 17:2x · 18:1x 잼 · 재권님 「속도 느린거」 · 개발3)."""
    try:
        t0 = time.time()
        board_view(proxy)
        print("  [단타 30] 첫 판 미리 셈 %.1f초" % (time.time() - t0), flush=True)
        today = _now().strftime("%Y%m%d")
        for d in [d for d in days(proxy) if d != today][:VIEW_WARM]:
            board_view(proxy, d)
    except Exception as e:
        print("  [단타 30] 지난 판 미리 셈 못 함 — %s" % proxy.safe_message(e, 120), flush=True)


def warm_start(proxy):
    """서버가 뜰 때 한 번 — 화면이 처음 부르기 전에 미리 셈을 시작한다(쓰는 서버 · 읽기 전용 서버 다 · 판을 내는 곳이면).
    전에는 첫 부름 때 시작해 그 첫 부름이 다 기다렸다."""
    if not _view["warm"]:
        _view["warm"] = True
        threading.Thread(target=_view_warm, args=(proxy,), daemon=True, name="dt30-view-warm").start()


def _snap_slim(b):
    """남길 모습 — 봉 줄(rows[].bars)만 뺀 판(가격 · 칩 시각 · 고르기 결과 그대로)."""
    import copy
    s = copy.deepcopy(b)
    for r in (s.get("rows") or []) + ((s.get("meta") or {}).get("outRows") or []):
        r.pop("bars", None)
        r.pop("barSrc", None)
    return s


def snap_slots(proxy, day, b=None):
    """그날 남길 시각 「HH:MM」 — 여는 시각 + 1분 · 그 뒤 SNAP_EVERY 분 칸(시계 칸)마다 · 정규장 끝까지(늦게 여는 날은 그만큼 뒤)."""
    o = _open_min(proxy, day, b)
    try:
        c = _close_min(proxy, datetime.strptime(day, "%Y%m%d").replace(tzinfo=KST) if "KST" in globals() else None)
    except Exception:
        c = 15 * 60 + 30
    out, m = [o + 1], (o + 1) // SNAP_EVERY * SNAP_EVERY + SNAP_EVERY
    while m <= c:
        out.append(m)
        m += SNAP_EVERY
    return [_hhmm(x) for x in out]


def snap_tick(proxy, day, hm):
    """쓰는 서버 고리에서 — 지금 분이 남길 칸이고 아직 안 남겼으면 그때 판(읽는 길과 같은 셈)을 남김 → 남겼으면 True."""
    at = _hhmm(hm)
    if at not in snap_slots(proxy, day):
        return False
    with proxy.db_conn() as conn:
        conn.execute(_SNAP_SCHEMA)
        if conn.execute("SELECT 1 FROM dt30_snap WHERE day = ? AND at = ?", (day, at)).fetchone():
            return False
    b = board(proxy, day, proxy.load_secrets())
    if b is None:
        return False
    import zlib
    body = zlib.compress(json.dumps(_snap_slim(b), ensure_ascii=False).encode("utf-8"), 6)
    keep = [d for d in days(proxy)][:SNAP_DAYS]
    with proxy._db_lock, proxy.db_conn() as conn:
        conn.execute(_SNAP_SCHEMA)
        conn.execute("INSERT OR REPLACE INTO dt30_snap (day, at, key, saved_at, body) VALUES (?,?,?,?,?)",
                     (day, at, _view_key(proxy, day) or "", _now().strftime("%H:%M:%S"), body))
        # 지난 5분 모습 지우기 — 보관 정리 끔 — 받은 정보는 더하기만(재권님 「지우는것도 절대 안된다」 · 「이건 고쳐」 11-30 16:1x · CLAUDE.md 「서버는 받은 정보를 더하기만 한다」)
    return True


CALC_M1_TAIL = 10              # 셈 재료 1분봉을 여는 시각 + COMBO_UNTIL_MIN + ARRIVE_MIN_HI 에서 이 분(FAKE_LOOK_MIN 몫)만큼 더 냄


_calc_in = {}   # 재료 주소 들고 있기 {날: ((날, 판 id, 룰 탭 값), 재료, 판)} — 판 읽기(_view)가 판을 바꾸면 id 가 달라져 저절로 새로 셈


def calc_input(proxy, day=None, cfg=None):
    """/api/kis/dt30-calc-input — 단타 셈 한 벌(holdings/js/dt30-calc.js)의 calc(input) 에 넣을 재료 한 벌(받은 정보 · 룰 탭 값 · 서버 상수) | None(판 없음).
    셈 결과는 안 씀 — 판(board)은 읽는 판 그대로 싣되 셈 파일은 기록 칸만 읽는다(재권님 「다」 12-01 15:0x · 구조 2 「응」 12-02 11:3x).
    파이썬 셈과 같은 재료 — 칩 기록(dt30_chip_log) · 전날까지 조합 표(dt30_combo_day) · 초반상승을 정한 봉 끝(open_rise.decided_at) · 여는 시각 둘레 1분봉 · 그날 시총 기록."""
    import copy
    import dt30_win
    import open_rise
    b = board_view(proxy, day, cfg)
    if not b:
        return None
    try:
        st_k = json.dumps(dt30_win._set(live=True) or {}, sort_keys=True, ensure_ascii=False)
    except Exception:
        st_k = None
    ck = (b.get("day"), id(b), st_k)                    # 같은 판(들고 있는 판 그대로) · 같은 룰 탭 값이면 재료도 그대로 — 칩 기록 · 1분봉을 다시 읽지 않음(재권님 「응」 12-03 14:0x · 들고 있는 판도 한 번 1.4초)
    with _view["lock"]:
        got = _calc_in.get(ck[0])
    if st_k is not None and got and got[0] == ck:
        n_ = _now()
        return dict(got[1], now={"day": n_.strftime("%Y%m%d"), "min": n_.hour * 60 + n_.minute})
    b0 = b
    b = copy.deepcopy(b)
    day = b["day"]
    rows = (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or [])
    codes = list(dict.fromkeys(r["code"] for r in rows if r.get("code")))
    o = _open_min(proxy, day, b)
    now = _now()
    log, why = chip_log_get(proxy, day, codes)
    tab, fday, sig = combo_day_get(proxy, day)
    dec, dec_err = {}, None
    rc = "초반상승"                                    # 봉 끝으로 당기는 칩 — 파이썬 combo_buy_fill 과 같은 이름 한 곳(open_rise 가 그 칩의 셈)
    try:
        dec = open_rise.decided_at(proxy, day, [r["code"] for r in rows if rc in (r.get("chips") or []) or rc in str(log.get(r["code"]) or "")], o)
    except Exception as e:
        dec_err = type(e).__name__
    m1, m1_err = {}, None
    a_last = _arrive_last(proxy, day)                 # 「들어온 때 + N분」 날 마지막 사는 분 — 1분봉은 거기까지(9시 30분 뒤 들어온 종목도 삼 · 12-02 개발1)
    hi = max(o + COMBO_UNTIL_MIN + ARRIVE_MIN_HI, a_last) + CALC_M1_TAIL
    try:
        with proxy._db_lock, proxy.db_conn() as conn:
            for i in range(0, len(codes), 400):
                part = codes[i:i + 400]
                q = ("SELECT code, ts, open, close, volume FROM candles WHERE period = '1m' AND ts BETWEEN ? AND ? AND code IN (%s) ORDER BY ts"
                     % ",".join("?" * len(part)))
                for c, ts, op_, cl, v in conn.execute(q, [day + _hhmm(o).replace(":", ""), day + _hhmm(hi).replace(":", "")] + part):
                    m1.setdefault(c, []).append([ts[8:12], op_, cl, v])
    except Exception as e:
        m1_err = type(e).__name__
    cap = {u["stock_code"]: u["market_cap"] for u in dart.universe_rows_on(day)}
    blog, blog_err = board_log_get(proxy, day)
    try:
        st = dt30_win._set(live=True) or {}
    except Exception:
        st = {}
    out = {"day": day, "board": b, "set": st,
            "now": {"day": now.strftime("%Y%m%d"), "min": now.hour * 60 + now.minute},
            "openMin": o, "openBase": OPEN_AT[0] * 60 + OPEN_AT[1],
            "chipLog": log if not why else {}, "chipLogErr": why,
            "boardLog": {c: [list(x) for x in v] for c, v in blog.items()}, "boardLogErr": blog_err,
            "comboDay": {"tab": tab, "from": fday, "sig": sig},
            "decided": {"chip": rc, "at": dec, "err": dec_err},
            "m1": m1, "m1Err": m1_err, "cap": cap,
            "dayChips": list(day_chips()), "ovChips": list(ov_chips()),
            "consts": {"setDef": dt30_win.SET_DEF, "topDef": TOP_DEF, "turnOnDef": TURN_ON_DEF, "turnMinDef": TURN_MIN_DEF,
                       "sendMinLo": SEND_MIN_LO, "sendMinHi": SEND_MIN_HI, "arriveMinLo": ARRIVE_MIN_LO, "arriveMinHi": ARRIVE_MIN_HI,
                       "comboUntilMin": COMBO_UNTIL_MIN, "fakeLookMin": FAKE_LOOK_MIN, "turnMinUpto": TURN_MIN_UPTO, "arriveLast": a_last, "preOpen": market_hours.PRE_OPEN,
                       "pick": {"pre": [market_hours.PRE_OPEN[:2] + ":" + market_hours.PRE_OPEN[2:], market_hours.PRE_CLOSE[:2] + ":" + market_hours.PRE_CLOSE[2:]],
                                "reg": [_hhmm(o + 1), _hhmm(hi - 1)]},   # 고른 분 범위 — 프리장 창 · 정규장은 여는 분 다음 ~ 이 재료 1분봉이 다음 봉 시가까지 덮는 끝(재권님 「고른분이 기준이되게 해줘」 12-03)
                       "openRiseUntil": open_rise_until(),
                       # 칩 개수로 사기 갈래(12-09) — 칩 세는 끝 · 개장 N분 값 칸 · 거래 값 기다림 · 보통 날 여는 시각 · VI 나누는 시각 · VI 하위 이름(셈 파일에 박지 않게)
                       "chipUntil": list(CHIP_UNTIL), "pxMin": list(PX_MIN), "buyWaitMin": BUY_WAIT_MIN, "openAt": list(OPEN_AT),
                       "viSplitAt": list(VI_SPLIT_AT), "viSubs": VI_SUBS},
            "note": "셈 한 벌 재료 — board 는 기록 칸만 셈에 씀(comboBuy · buyRule · buy930 같은 셈 칸은 안 읽음) · m1 {종목: [「HHMM」, 시가, 종가, 거래량]} 여는 시각부터 · "
                    "chipLog {종목: [{at, chip, sub, kind, n, px}]} · boardLog {종목: [[「HH:MM:SS」, in|out]]} 판 들고 빠짐(12-03 부터) · decided.at {종목: 초반상승 정한 봉 끝} · cap 그날 전일 종가 시총 · set 룰 탭 셈 칸 지금 저장값"}
    if st_k is not None and not why and not m1_err and not blog_err and not dec_err:   # 못 읽은 것이 있으면 안 들고 있음 — 다음 부름에 다시 읽음
        with _view["lock"]:
            _calc_in.clear() if len(_calc_in) >= VIEW_KEEP else None
            _calc_in[day] = (ck, out, b0)               # b0 — id 가 다른 판에 다시 쓰이지 않게 들고 있음
    return out


def snap_get(proxy, day, at=None):
    """주소 /api/kis/dt30-snap — at 없으면 그날 남길 시각 목록(남김 · 못 남김) · at 이면 그때 판.
    셈 칸 · 칩 룰이 그때와 다르면 남긴 값 위에서 고르기만 다시(사는 셈 · 매수 룰 · 고른 조합 · meta.snap.reselect) — 가격 · 칩 시각은 그때 값 그대로."""
    try:
        with proxy.db_conn() as conn:
            if not conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'dt30_snap'").fetchone():
                got = {}
            elif at is None:
                got = {a: s for a, s in conn.execute("SELECT at, saved_at FROM dt30_snap WHERE day = ?", (day,)).fetchall()}
            else:
                r = conn.execute("SELECT key, saved_at, body FROM dt30_snap WHERE day = ? AND at = ?", (day, at)).fetchone()
                got = {at: r} if r else {}
    except Exception as e:
        return None, "못 읽음(%s)" % type(e).__name__
    now = _now()
    if at is None:
        slots = snap_slots(proxy, day)
        past = lambda a: day < now.strftime("%Y%m%d") or a <= now.strftime("%H:%M")
        return [dict({"at": a, "savedAt": got.get(a)}, **({} if a in got else {"missing": "아직 안 온 시각" if not past(a) else "그 시각에 못 남김(서버가 꺼졌거나 이 기능 전)"}))
                for a in slots], None
    if at not in got:
        return None, "그 시각 모습 없음"
    import zlib
    key, saved, body = got[at]
    b = json.loads(zlib.decompress(body).decode("utf-8"))
    cur = _view_key(proxy, day)
    re_ = bool(cur is not None and key and cur.split("|", 1)[1] != key.split("|", 1)[1])   # 판 저장 시각은 빼고 견줌(그날 판은 바퀴마다 저장)
    if re_:
        for f in (buy930_fill, buy_rule_meta, combo_buy_fill):
            try:
                f(proxy, b)
            except Exception as e:
                print("  [단타 30] 남긴 모습 다시 고르기 못 함(%s) — %s" % (f.__name__, proxy.safe_message(e, 120)), flush=True)
    b.setdefault("meta", {})["snap"] = {"at": at, "savedAt": saved, "reselect": re_,
                                        "note": "그 시각에 남긴 판(봉 줄 뺌) · reselect 참이면 셈 칸 · 칩 룰이 그때와 달라 남긴 가격 · 칩 시각 위에서 고르기만 다시 함"}
    return b, None


_or_last_lock = threading.Lock()   # 날 바뀜 지우기 · 값 넣기를 물음마다 함께 함(단타 리뷰 ④ 11-26)
_or_last = {}                 # {날: {code: (상승률, 셈한 시각)}} — 정규장 중 마지막으로 센 상승률(장 뒤 · 시세가 통합으로 넘어간 뒤 읽을 때 씀 · 서버 메모리)


def open_rise_now(proxy, cfg, b):
    """그날 판 줄(rows · 빠진 줄 outRows)의 시가 대비 등락률(openRise)을 읽을 때마다 지금 값으로 — 지금 값 ÷ 오늘 시가 · 시세 캐시 나이 안이면 캐시.
    재권님 「시가대비 등락률인데 등락이 바뀔때마다 값이 여기에 적용되어야해」(11-24 11:3x) — 전에는 판 다시 세기가 멈추는 10:30 값에 굳어 있었다.
    시가는 시세의 오늘 시가 · 없거나 지금 값이 없으면 null(못 잼 · 0 아님) · 저장 안 함(읽을 때만)."""
    rows = (b.get("rows") or []) + ((b.get("meta") or {}).get("outRows") or [])
    if not rows:
        return 0
    with _or_last_lock:
        for d in [d for d in _or_last if d != b["day"]]:
            del _or_last[d]                            # 오늘 아닌 날은 지움 — 날마다 늘지 않게(개념정의 덧)
        last = _or_last.setdefault(b["day"], {})
    if proxy.quote_market_div() != "J":            # 정규장 밖 — 시세가 통합(UN)으로 넘어가 시가가 08:00 프리장 첫 값이 됨 → 정규장 중 마지막 셈 값(없으면 저장값)
        for r in rows:
            if r["code"] in last:
                r["openRise"] = last[r["code"]][0]
        at = max((v[1] for v in list(last.values())), default=None)
        b["meta"]["openRiseAt"] = at
        return 0
    q, q_at = b.pop("_q", None), b.pop("_qAt", None)   # 판 읽기가 받은 시세(판 줄 · 빠진 줄)와 그 받은 시각 — 없으면 여기서
    if q is None:
        q, q_at = _quotes_now(proxy, cfg, [r["code"] for r in rows])   # 판 읽기가 넘긴 것이 없을 때만(못 받은 종목은 상승률 null — 다시 묻지 않음)
    n, now_s = 0, (datetime.fromtimestamp(q_at, KST).strftime("%H:%M:%S") if q_at else None)   # 상승률 시각 = 시세를 받은 시각
    for r in rows:
        v = q.get(r["code"]) or {}
        o, p = v.get("open"), v.get("price")             # 시가는 시세의 오늘 정규장(KRX · quote_market_div J) 시가만 — 줄 open 칸은 08:00 프리장 첫 값인 줄이 있어 대신 쓰지 않음(qa 덧 · 33줄)
        r["openRise"] = round((p / o - 1) * 100, 2) if o and p else None
        if r["openRise"] is not None:
            last[r["code"]] = (r["openRise"], now_s)
            n += 1
    b["meta"]["openRiseAt"] = now_s
    b["meta"]["openRiseNote"] = "시가 대비 등락률 = 지금 값 ÷ 오늘 정규장 시가(KRX · 남들이 보는 시세 값) — 그날 판은 정규장 중 읽을 때마다 새로(시세 캐시 나이 안) · 정규장 뒤는 마지막 셈 값 · 지난 판은 저장된 값(09:05 봉 시가 ÷ 09:00 봉 시가) · 차트 1분봉은 통합(UN) 값이라 테스처럼 갈릴 수 있음"
    return n


def status():
    return dict(_status, buyAt="%02d:%02d" % BUY_AT, times=times(), daysKeep=DAYS_KEEP)


def start(proxy):
    """쓰는 서버가 뜰 때 한 번 — 평일 BUY_AT 에 굳히고 TIMES 마다 값을 적는다."""
    if not proxy.marketdb.writable():
        return False
    import market_hours

    def loop():
        time.sleep(30)
        filled = recent = None
        while True:
            try:
                now = _now()
                day = now.strftime("%Y%m%d")
                hm = now.hour * 60 + now.minute
                if recent != day and not (RECENT_SKIP[0][0] * 60 + RECENT_SKIP[0][1] <= hm < RECENT_SKIP[1][0] * 60 + RECENT_SKIP[1][1]):
                    recent = day
                    try:
                        n = backfill(proxy, day, BACKFILL_DAYS, since=(now - timedelta(days=now.weekday())).strftime("%Y%m%d"), today_too=True)
                    except LoadFail:
                        recent = None                # 판 DB 를 잠깐 못 읽음 — 다음 바퀴에 다시(qa 11-26)
                        raise
                    if n:
                        print("  [단타 30] 이번 주 %d일 먼저 다시 세어 남김" % n, flush=True)
                if filled != day and not (QUIET[0][0] * 60 + QUIET[0][1] <= hm < QUIET[1][0] * 60 + QUIET[1][1]):
                    filled = day                 # 멈춰도 그날은 다시 안 돈다(20초마다 무거운 셈을 되풀이하지 않게) — 판 DB 를 잠깐 못 읽은 것(LoadFail)만 아래에서 되돌려 다음 바퀴에 다시
                    try:
                        n = backfill(proxy, day)
                    except LoadFail:
                        filled = None
                        raise
                    if n:
                        print("  [단타 30] 지난 날 %d일 다시 세어 남김" % n, flush=True)
                    n = m1_fill(proxy, proxy.load_secrets())   # 장 끝난 뒤(QUIET 밖) — 지난 판 여는 시각 1분봉 빈 것 되받기
                    if n:
                        print("  [단타 30] 지난 판 1분봉 %d개(종목 · 날) 되받음" % n, flush=True)
                sg = rule_sig(proxy)                 # 칩 룰 값이 바뀌고 RULE_SETTLE_SEC 동안 그대로면 지난 판을 다시 셈(장중 · 넥장은 QUIET 로 미룸 · 재권님 「나」 11-26)
                if sg is not None:
                    k = json.dumps(sg, sort_keys=True, ensure_ascii=False)
                    if _status.get("ruleSeen") != k:
                        _status["ruleSeen"], _status["ruleSeenAt"] = k, time.time()
                        if _status.get("ruleRan") is None:
                            _status["ruleRan"] = k   # 서버가 뜬 때 값 — 그날 되채우기가 이미 이 값으로 셈
                    elif (_status.get("ruleRan") != k and time.time() - _status["ruleSeenAt"] >= RULE_SETTLE_SEC):
                        # 장중 · 넥장에도 바로 — 다시 짓기는 쌓인 정보(1 · 5분봉 · 칩 기록 · 쌓인 VI)로만 셈하고 증권사에는 한 번도 안 물어 둔 종목 VI 만 물음(그 답도 쌓음)
                        #   (재권님 「이미 다 받은 서버데이터를 왜 또 다시 물어봐 · 있는 정보에서 계산만 다시해야지」 · 「이미 그러라고 계속 말했잖아」 11-30 19:0x · 전에는 QUIET(20:10)까지 미룸)
                        _status["ruleRan"] = k
                        n = backfill(proxy, day)
                        print("  [단타 30] 칩 룰 값이 바뀌어 지난 판 %d일 다시 셈" % n, flush=True)
            except Exception as e:
                _status["error"] = type(e).__name__
                print("  [단타 30] 되채우기 멈춤 — %s" % proxy.safe_message(e, 120), flush=True)
            try:
                now = _now()
                day = now.strftime("%Y%m%d")
                hm = now.hour * 60 + now.minute
                if _status.get("volSweep") != (day, hm >= 14 * 60 + 5) and not (RECENT_SKIP[0][0] * 60 + RECENT_SKIP[0][1] <= hm < RECENT_SKIP[1][0] * 60 + RECENT_SKIP[1][1]):
                    _status["volSweep"] = (day, hm >= 14 * 60 + 5)   # 하루 두 번(아침 · 14:05 뒤 오늘 판이 닫힌 뒤) — DB 만 읽는다(KIS 안 씀)라 장중에도 돈다
                    n = vol_past_sweep(proxy, day)   # 지난 판에 「거래비율」 · 「거래비율급증」(11-23 「데이터 받는대로」)
                    if n:
                        print("  [단타 30] 지난 판 %d일에 거래비율 칩 붙임" % n, flush=True)
            except Exception as e:
                _status["error"] = type(e).__name__
                print("  [단타 30] 지난 판 거래비율 칩 멈춤 — %s" % proxy.safe_message(e, 120), flush=True)
            try:
                now = _now()
                day = now.strftime("%Y%m%d")
                hm = now.hour * 60 + now.minute
                if _status.get("nx") != day and now.weekday() < 5 and market_hours.today(proxy, day=day, now=now).get("open") is not False:
                    n = nx_fill(proxy, proxy.load_secrets(), day, hm)
                    if n:
                        _status["nx"] = day
                        print("  [단타 30] 앞 판에 %s %02d:%02d 프리장 값 적음" % (day, NX_AT[0], NX_AT[1]), flush=True)
                    elif n == 0 and hm >= NX_AT[0] * 60 + NX_AT[1]:
                        _status["nx"] = day          # 적을 앞 판이 없거나 이미 적음 — 그날은 다시 안 봄(None 은 다음 바퀴에 다시)
            except Exception as e:
                _status["error"] = type(e).__name__
                print("  [단타 30] 프리장 값 멈춤 — %s" % proxy.safe_message(e, 120), flush=True)
            try:
                now = _now()
                day = now.strftime("%Y%m%d")
                hm = now.hour * 60 + now.minute
                off = late_min(proxy, now)                 # 늦게 여는 날(수능) — 정규장 시각들을 그만큼 뒤로(재권님 「가로 해줘」 11-19)
                if now.weekday() < 5 and market_hours.today(proxy, day=day, now=now).get("open") is not False:
                    got = _load(proxy, day, strict=True)   # 못 읽으면 LoadFail — 이 바퀴는 안 짓고 안 덮음(아래 except)
                    if got is None and BUY_AT[0] * 60 + BUY_AT[1] <= hm < BUY_LATE[0] * 60 + BUY_LATE[1] and _status["frozen"] != day:
                        b = build(proxy, proxy.load_secrets(), day)
                        b.pop("_drop", None)                     # 뺀 까닭은 다시 셀 때(refresh)만 씀 — 판에 안 남김
                        for r in b["rows"]:
                            _sub_keep(r, None, now.strftime("%H:%M:%S"))   # 처음 지은 판 — 하위가 붙은 시각
                        if hm < _buy_wait_cut(proxy, now):
                            for r in b["rows"]:
                                r["buy"], r["buyWait"] = None, True          # 여는 시각 + 1분 전에 지은 판 — 9시 1분 값을 기다린다
                        else:
                            _buy_now(proxy, proxy.load_secrets(), [r for r in b["rows"] if not r.get("buyWait")])   # 장중에 처음 짓는 판(서버가 늦게 뜸) — 든 순간 현재가
                        _store(proxy, b)
                        _status.update(frozen=day, error=None)
                        print("  [단타 30] %s %02d:%02d 판 %d종목 굳힘%s" % (day, BUY_AT[0], BUY_AT[1], len(b["rows"]),
                              " · 못 받은 칩 " + " · ".join(b["meta"]["missing"]) if b["meta"]["missing"] else ""), flush=True)
                    elif got is not None:
                        b = got[0]
                        if not b.get("closed") and lock_fix(b):
                            _store(proxy, b)               # 굳힘 시각 뒤 든 줄이 그 묶음에 있으면 다음 굳힘으로(11-23)
                            print("  [단타 30] %s 판 굳힘 묶음 고침 — 굳힘 시각 뒤 든 줄을 다음 굳힘으로" % day, flush=True)
                        if not b.get("closed") and drop_small(proxy, b):
                            _store(proxy, b)               # 문턱 밖 종목 — 굳힌 줄도 뺀다(그날 판만 · 끝난 판은 안 건드림)
                            print("  [단타 30] %s 판에서 시가총액 문턱 밖 종목 뺌 — %s" % (day, " · ".join(x["name"] or x["code"] for x in b["meta"]["capDrop"][-20:])), flush=True)
                        if b.get("closed") and not b.get("rows") and hm < BUY_LATE[0] * 60 + BUY_LATE[1]:
                            b["closed"] = False            # 줄 0 으로 굳어 버린 판 — 굳히는 때 전이면 다시 연다(11-19 수능 아침 08:00 에 빈 판이 굳어 다시 세기가 멈춤)
                        was = bool(b.get("closed"))
                        due = [t for t in b["times"] if int(t[:2]) * 60 + int(t[2:]) + 1 <= hm
                               and any(t not in r["px"] for r in b["rows"])]
                        filled_late = []
                        if not b.get("closed") and hm < BUY_LATE[0] * 60 + BUY_LATE[1]:
                            if time.time() - _status.get("rescan", 0) >= RESCAN_SEC:
                                _status["rescan"] = time.time()
                                if refresh(proxy, proxy.load_secrets(), b):
                                    filled_late = ["다시 셈"]
                        elif not b.get("closed"):
                            filled_late = patch_late(proxy, proxy.load_secrets(), b)
                            if _lock_due(b, hm):                   # 굳히는 때(10:30)가 지난 뒤 — 남은 차례(마지막 10개)를 굳힌다(다시 셈은 안 함)
                                filled_late = list(filled_late) + ["굳힘"]
                            if _buy_open_fill(proxy, b):           # 굳힌 뒤에도 시가를 기다리는 줄 — 1분봉이 늦게 들어오면 채움(DB 만 읽음)
                                filled_late = list(filled_late) + ["시가"]
                            n_in = intraday_add(proxy, proxy.load_secrets(), b, hm)   # 굳힌 뒤 새로 걸린 종목 — 「장중」 묶음(11-23)
                            if n_in:
                                filled_late = list(filled_late) + ["장중 %d" % n_in]
                        if hm >= BUY_LATE[0] * 60 + BUY_LATE[1] + off and b.get("rows") and time.time() - _status.get("volAt", 0) >= RESCAN_SEC:
                            _status["volAt"] = time.time()      # 굳힌 뒤 · 닫힌 뒤도 그날 안 — 두 칩을 값이 나오는 대로(11-23 16:4x)
                            nv = vol_live_attach(proxy, proxy.load_secrets(), b)
                            if nv:
                                filled_late = list(filled_late) + ["거래비율 칩 %d" % nv]
                        if filled_late and filled_late != ["다시 셈"]:
                            print("  [단타 30] %s 판에 늦게 나온 칩 채움 — %s" % (day, " · ".join(filled_late)), flush=True)
                        if due:
                            for t in due:
                                track(proxy, proxy.load_secrets(), b, t, hm - int(t[:2]) * 60 - int(t[2:]))
                        flow_now = False
                        o_min = _open_min(proxy, day, b)
                        for n in PX_MIN:                   # 여는 시각 + N분 값 — 그 분이 끝난 뒤(+1분) 한 번(새로 든 종목은 다음 바퀴에) · N=1 이 09:01 값
                            if hm >= o_min + n + 1 and any(str(n) not in (r.get("pxMin") or {}) for r in b["rows"]):
                                _pxmin_live(proxy, proxy.load_secrets(), b, n)
                                flow_now = True
                        if hm >= o_min + VOL_DAY_MIN + 1 and any("volDay" not in r or (r["volDay"] is None and hm <= o_min + VOL_DAY_MIN + 1 + VOL_SLOT_LOOK) for r in b["rows"]):   # 전일대비 거래량 — 여는 시각 + 25분이 끝난 뒤 · 못 잰 줄은 VOL_SLOT_LOOK 분 더 다시(11-24)
                            _trade_min_fill(proxy, b)
                            flow_now = True
                        if o_min - CT_PRE_MIN <= hm < o_min and _status.get("ctDay") != day and _set_val("comboOn") is True:
                            _status["ctDay"] = day                 # 「조합으로 사기」 날 — 장 전 한 번 조합 표를 새로 셈(전날 판까지 · dt30_combo_day 에 남음) · 화면이 조합 표를 안 열어도 그날 고르기가 서게(11-26 19:3x — 재시작 뒤 아무도 안 열어 표가 비었었음)
                            try:
                                combo_table(proxy)
                            except Exception as e:
                                print("  [단타 30] 장 전 조합 표 못 셈 — %s" % proxy.safe_message(e, 120), flush=True)
                        try:
                            snap_tick(proxy, day, hm)              # 그날 판 5분 모습(여는 시각 + 1분부터 정규장 끝까지 · 재권님 「응 만들어」 11-30)
                        except Exception as e:
                            print("  [단타 30] 5분 모습 못 남김 — %s" % proxy.safe_message(e, 120), flush=True)
                        if b["rows"] and not b.get("closed") and buy_send(proxy, b, hm):   # 매수 — 칩 N개 찬 시각별로 · 여는 시각 + 3분부터 · 찰 때마다 한 종목씩(11-24) · 「팔 때」 대상도 이것
                            flow_now = True
                            _store(proxy, b)               # 알림을 보낸 기록부터 바로 저장 — 뒤 단계가 터져도 같은 알림이 다음 바퀴에 또 안 나가게(단타 리뷰 ② 11-26)
                        if pre_fill(proxy, proxy.load_secrets(), b, hm):   # 오늘 프리장 끝 값 — 08:50 뒤 · 새로 든 줄은 다음 바퀴에
                            flow_now = True
                        if (b.get("closed") or hm >= BUY_LATE[0] * 60 + BUY_LATE[1]) and b.get("rows") and hm < _close_min(proxy, now) \
                                and sub_track(proxy, proxy.load_secrets(), b):   # 굳힌 뒤(10:30) · 14:00 칸을 적어 판이 닫힌 뒤에도 정규장 끝까지 매수 하위(①~④)를 이어 쌓는다
                            flow_now = True
                        if b["meta"].get("tgTop"):           # 판이 굳은 뒤(14:00)에도 정규장 끝 SELL_UNTIL_MIN 분 전까지 본다(sell_watch 가 시각을 가름 · 개념정의 걸림 11-19)
                            for r in sell_watch(proxy, proxy.load_secrets(), b):
                                flow_now = True
                                b["meta"].setdefault("sellSent", {})[r["code"]] = r["sell"]["at"]   # 다시 세기 · 빠졌다 든 줄에도 안 지워지는 meta 에(refresh 가 meta 칸은 옮김)
                                if not sent_put(proxy, day, r["code"], "sell", r["sell"]["at"], r["sell"]["px"], r["sell"]["why"]):
                                    continue               # 판과 따로 적은 기록에 이미 있음 — 한 종목 한 번(11-26 RFHIC 세 번 · 재권님 「응 만들어」 11-30)
                                if SELL_SEND:
                                    ok, why = dart.telegram_send(sell_text(r))
                                    print("  [단타 30] 팔 때 %s %s" % (r["code"], "보냄" if ok else "못 보냄 — " + str(why)), flush=True)
                                _store(proxy, b)           # 팔 때 기록부터 바로 저장(단타 리뷰 ② 11-26)
                        if PRE_LOG_FROM[0] * 60 + PRE_LOG_FROM[1] <= hm <= PRE_LOG_TO[0] * 60 + PRE_LOG_TO[1] and _status.get("preLogHm") != now.strftime("%Y%m%d%H%M"):
                            try:                                  # 프리장 기록 — 분마다 한 번은 센다(화면이 부를 때만 세면 캐시 60초 + 셈 시간이 겹쳐 한 분씩 빠졌다 · 개념정의 11-25 08:02 빠짐)
                                live(proxy, proxy.load_secrets(), force=True)
                            except Exception as e:
                                print("  [단타 프리장 기록] 분마다 셈 못 함 — %s" % proxy.safe_message(e, 120), flush=True)
                        if OPEN_AT[0] * 60 + OPEN_AT[1] + off <= hm < _close_min(proxy, now) and time.time() - _status.get("cfLive", 0) >= LIVE_TTL:
                            _status["cfLive"] = time.time()       # 정규장 끝까지 단타 목록을 세어 칩 처음 시각을 남긴다 — 09:30 · 굳힘 뒤 붙는 칩도(재권님 「9시 30분 이후에 붙는 칩들도 다 기록되어야해」 11-23 19:0x)
                            try:                                  # 화면이 안 열려 있어도 돈다 · 캐시(LIVE_TTL) 안이면 셈을 다시 안 함
                                live(proxy, proxy.load_secrets())
                            except Exception as e:
                                print("  [단타 30] 칩 시각 쌓기 못 함 — %s" % proxy.safe_message(e, 120), flush=True)
                        if not b.get("closed") and hm >= OPEN_AT[0] * 60 + OPEN_AT[1] + off and time.time() - _status.get("flowNow", 0) >= FLOW_NOW_SEC:
                            _status["flowNow"] = time.time()      # 그날 판 줄의 수급 지금 값 — FLOW_NOW_SEC 마다(묶음 ③ · 09:00 뒤)
                            got = flows(proxy, proxy.load_secrets(), [r["code"] for r in b["rows"]])
                            for r in b["rows"]:
                                r["flowNow"] = got.get(r["code"])
                            b["meta"]["flowNowAt"] = _now().strftime("%H:%M")
                            _cf_flow(proxy, day, b["rows"], _now().strftime("%H:%M:%S"))   # 외국계 · 프로그램 처음 순매수 된 때(11-23 「응」)
                            flow_now = True
                        if not b.get("closed") and b["rows"] and all(t in r["px"] for t in b["times"] for r in b["rows"]):   # 빈 판은 안 굳힌다(all([]) 은 참)
                            b["closed"] = True             # 14:00 마지막 칸까지 적었다 — 그날 판을 굳힌다(그 뒤 now 안 붙음)
                            for r in b["rows"]:
                                r.pop("now", None)
                        if due or filled_late or flow_now or b.get("closed") and not was:
                            _store(proxy, b)
            except Exception as e:
                _status["error"] = type(e).__name__
                print("  [단타 30] 멈춤 — %s" % proxy.safe_message(e, 120), flush=True)
            time.sleep(TICK)

    threading.Thread(target=loop, daemon=True, name="dt30").start()
    return True
