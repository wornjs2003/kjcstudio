# -*- coding: utf-8 -*-
"""원천 목록 — market.db 의 표마다 받은 원천인가 · 셈한 파생인가를 한 곳에 적는다.

서버는 받은 정보를 더하기만 하고 셈 결과는 저장하지 않는다(룰북 개발폴더 「서버는 받은 정보를 더하기만 한다」).
어느 표가 받은 정보인지 가르는 자리가 이 목록이다 — 저장을 멈추거나 쌓기로 바꿀 표를 고를 때 여기를 읽는다.
서버는 이 파일을 가져오지 않는다(동작에 안 닿음). 쌓기 장치에 든 표는 row_hist.TABLES · list_batch 가 따로 든다.

    갈래      원천 — 바깥에서 받은 값 · 그 순간 본 것(다시 못 받는 것이 많다)
              파생 — 원천으로 셈한 것(원천만으로 다시 셀 수 있어야 한다)
              섞임 — 한 줄에 받은 값과 셈한 값이 함께 — 칸마다 가르는 일이 먼저
              지은 글 — 바깥 모델이 지은 글 · 옮긴 글(다시 지으면 다른 글)
              장치 — 서버가 한 일의 기록(보낸 알림 · 받기 표시 · 물어 둔 표시)
              못 가름 — 읽은 것으로 못 갈랐다(까닭을 한 줄에)
    다시 받기  True 다시 받을 수 있음 · False 다시 못 받음 · None 모름 / 원천이 아님

    python3 source_kinds.py <market.db>     DB 의 표 이름과 목록을 대 본다(읽기 전용) — 빠진 표 · 목록에만 있는 표 · 갈래별 수
"""

import re
import sqlite3
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SOURCE, DERIVED, MIXED, WRITTEN, DEVICE, UNKNOWN = "원천", "파생", "섞임", "지은 글", "장치", "못 가름"
KINDS_ALL = (SOURCE, DERIVED, MIXED, WRITTEN, DEVICE, UNKNOWN)

#: 쌓기 장치가 붙이는 뒷이름 — 이 이름은 바탕 표의 한 벌이라 따로 안 적는다
SUFFIX = re.compile(r"_(hist|old|now)$")

#: 표 → (갈래, 다시 받기, 한 줄)
KINDS = {
    # 시세 · 봉
    "candles": (SOURCE, None, "받은 봉 · 같은 시각이면 덮어씀(계획 차례 바) · 지난 날 5분봉 · 1분봉도 받는 길이 있음(연 종목 10일 · 지수 구성 덜 찬 날) — 얼마나 먼 날까지인지 못 잼"),
    "daily_store": (SOURCE, True, "끝난 날 일봉 · 다시 받을 수 있으나 증권사 호출이 듦"),
    "expect_log": (SOURCE, False, "장 전 · 끝 예상 체결가 분마다"),
    "expect_actual": (SOURCE, True, "예상가와 맞대는 실제 시가 · 종가 — 일봉으로 다시 받힘"),
    "turnover_day": (SOURCE, False, "그날 종목 거래 값"),
    "turnover_slot": (SOURCE, False, "그날 시각 칸마다 거래 값"),
    "vol_snap": (SOURCE, False, "장 구간 경계 거래량"),
    "pre_minute": (SOURCE, False, "프리장 분마다 누적 거래량"),
    "pre_vol_min": (SOURCE, False, "프리장 분마다 거래량"),
    "nx_slot": (MIXED, False, "넥스트레이드 시각 칸 — 누적 거래(받은 것) + 칸 거래량(앞 경계와 뺀 셈)"),
    "nxt_board": (SOURCE, False, "넥스트레이드 종목 줄"),
    "nxt_fut": (SOURCE, False, "야간 선물 값"),
    "nxt_pre": (SOURCE, False, "넥스트레이드 프리장 체결"),
    "sector_snap": (SOURCE, False, "섹터 판 재료 — 종목 값 사진"),
    "flow_snap": (SOURCE, False, "장중 수급 사진"),
    "inv_est": (SOURCE, False, "장중 외국인 · 기관 가집계"),
    "investor_daily": (SOURCE, True, "투자자별 일별 매매"),
    "short_daily": (SOURCE, True, "공매도 일별"),
    "fin_quarter": (SOURCE, True, "분기 재무"),
    "float_shares": (MIXED, True, "유통 주식 수(셈) + 대주주(지배구조 표에서 옮김)"),
    "vi_day": (SOURCE, True, "그날 VI 발동 목록"),
    "vi_day_meta": (DEVICE, None, "VI 목록 받은 표시"),
    "market_day": (SOURCE, True, "장 여는 날 · 시각"),
    "market_event": (MIXED, False, "서킷 · 사이드카 · 거래 멈춤 — 서버가 지수 · 선물 % 로 판정한 사건이 대부분"),
    "market_event_log": (SOURCE, False, "사건 동안 받은 값 사진 · 읽는 코드 없음"),
    # 공시 · 목록
    "dart_disclosures": (SOURCE, True, "공시 목록"),
    "dart_corps": (SOURCE, True, "기업 대응표"),
    "dart_gov": (SOURCE, True, "지배구조 공시 값"),
    "dart_ir": (SOURCE, True, "IR 공시"),
    "dart_universe": (SOURCE, False, "시가총액 순위 목록 — 받은 목록은 dart_universe_hist 에 쌓이고 이 표는 지금 사본"),
    "index_members": (SOURCE, True, "지수 구성 종목"),
    "earnings_beat_doc": (SOURCE, True, "실적 공시 본문 값"),
    "earnings_beat_naver": (MIXED, False, "실적 예상치(그때 본 값) + 앞 줄 합침 · 실패 때 시각 당김"),
    "good_news_detail": (SOURCE, True, "호재 공시 본문 값"),
    "naver_period_group": (SOURCE, False, "기간 묶음 목록"),
    "naver_period_member": (SOURCE, False, "기간 묶음 종목"),
    "naver_period_stock": (MIXED, False, "기간 묶음 종목 — 주간 · 월간 등락과 거래대금은 서버 셈"),
    "theme_member": (SOURCE, False, "테마 구성 종목"),
    "us_symbols": (SOURCE, True, "미국 종목 목록"),
    "news_items": (SOURCE, False, "받은 기사 — 제목을 한국어로 고쳐 씀(옛 제목은 title_orig · 쌓기 표에 앞 줄 남음) · 알림 · 묶음 칸은 서버 셈"),
    "trade_journal": (DERIVED, None, "매매일지 — 서버가 단타 판에서 지은 줄(받은 메시지 아님)"),
    "trade_result": (SOURCE, False, "매매 결과"),
    # 단타
    "dt30_chip_log": (MIXED, False, "칩이 붙고 빠진 순간과 그 값(받은 것) + 되채움 줄(다시 센 것)"),
    "dt30_board_log": (SOURCE, False, "판에 들고 빠진 순간"),
    "chip_first": (MIXED, False, "그날 칩 첫 시각 — 장중에 본 시각과 다시 센 시각 · 처음 쌓던 날들은 이 표가 유일한 장중 기록 · 룰이 바뀐 칩 줄을 지우는 코드가 있음(지우지 않는다 룰과 부딪힘 · 지난 판 굳힘으로 지금 안 도는 것으로 읽힘 · 더 이른 시각으로 덮음)"),
    "dt30_pre_log": (SOURCE, False, "프리장 칩 정보 분마다"),
    "dt30": (MIXED, None, "단타 판 — 기록 칸(매수 · 장외 칩)과 셈 칸이 한 줄"),
    "dt30_day_chip": (MIXED, None, "그날 굳힌 칩 · 종목 — 굳힐 때 받은 값으로 정함"),
    "dt30_combo_day": (DERIVED, None, "날마다 조합 승률 · 그날 쓴 조합"),
    "dt30_combo": (DERIVED, None, "조합 승률 표"),
    "dt30_win": (DERIVED, None, "칩별 승률"),
    "dt30_snap": (MIXED, False, "지난 판 몇 분마다 사진 — 그때 판이라 다시 못 셀 수 있음(재는 도구로 가름)"),
    "dt30_sent": (DEVICE, None, "단타 알림 보낸 기록"),
    "dt30_vi_asked": (DEVICE, None, "VI 를 물어 둔 종목 표시"),
    "vi_events": (SOURCE, False, "그날 VI · 급등 첫 발동 시각과 값(증권사 VI · 서버가 본 급등)"),
    # 판 · 고름
    "day_top": (MIXED, None, "등락 차례는 쌓인 종가로 다시 셀 수 있음(셈) · 매수 판 처음 잡힌 시각 같은 필터 몇은 다시 못 셈(받은 것)"),
    "flow_rank": (MIXED, False, "외국인 · 기관 순위 = 증권사 장중 가집계(받은 것 · 다시 못 받음) + 특이 매수 셈 · 저장 멈춤 대상 아님 · 단타 판이 읽음"),
    "closing_bet": (MIXED, None, "종가배팅 판 — 칸 고쳐 씀"),
    "closing_mkt": (MIXED, None, "지수 종가(받은 값) + 20일선 · 120일 고가(셈)"),
    "pre_surge_board": (MIXED, False, "프리장 거래량 급증 판 — 그때 받은 시세로 지은 판 · 저장 멈춤 대상 아님"),
    "pre_flow_board": (MIXED, False, "프리장 판 — 거래대금 · 등락률로 고른 판 · 프로그램 체결(받은 값)은 칸 하나 · 저장 멈춤 대상 아님"),
    "sector_flow_day": (DERIVED, None, "그날 섹터 판"),
    "sector_flow_fill": (DERIVED, None, "섹터 판 나중 채움"),
    "auto_watch_pick": (DERIVED, None, "자동 관심 고름 — 그날 지우고 다시 씀"),
    "auto_watch_day": (MIXED, None, "그날 자동 관심 종목과 그때 값"),
    "auto_watch_pre": (MIXED, None, "장 전 자동 관심 종목과 그때 값"),
    "auto_watch_add": (DEVICE, None, "그날 관심에 넣었다는 표시"),
    "auto_watch_off": (DEVICE, None, "끈 종목과 끈 날 — 통째로 지우고 다시 씀"),
    "auto_watch_yearfill": (DEVICE, None, "1년 봉 채운 표시"),
    "watch_log": (MIXED, None, "그날 관심 · 자동 · VI · 급등 · 매수 종목 줄과 그때 값"),
    # 글
    "news_brief": (WRITTEN, None, "아침 정리 글 — 저장 멈춤 대상 아님"),
    "news_slot_brief": (WRITTEN, None, "시각 칸 정리 글"),
    "news_flash": (WRITTEN, None, "속보 정리 글"),
    "news_analysis": (WRITTEN, None, "이슈 분석 글"),
    "news_tr": (WRITTEN, None, "해외 제목 옮긴 글"),
    # 장치
    "sync_meta": (MIXED, None, "받기 · 채움 표시 · 호출 수(장치) + 미국 시가총액 uscap(받은 값)"),
    "list_batch": (DEVICE, None, "목록 쌓기 벌 기록"),
    "row_hist_blocked": (DEVICE, None, "막은 지우기 셈"),
    "tg_log": (DEVICE, None, "보낸 텔레그램"),
    "signal_sent": (DERIVED, None, "신호 판정 기록 — 보내기가 꺼져도 판정을 다 적고 판 재료로 읽힘"),
    "fear_greed_alert": (DEVICE, None, "공포 · 탐욕 알림 보낸 기록"),
    "theme_member_meta": (DEVICE, None, "테마 구성 받은 표시"),
    "trade_journal_state": (DEVICE, None, "매매 기록 읽은 자리"),
}


def kind(table):
    """표 이름(쌓기 뒷이름 포함) → 갈래 · 목록에 없으면 None."""
    row = KINDS.get(SUFFIX.sub("", table))
    return row[0] if row else None


def compare(conn):
    """DB 표 · 보기 이름과 목록을 대 봄 → {missing: 목록에 없는 DB 표, extra: DB 에 없는 목록 표, counts: 갈래별 수}."""
    names = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%'")}
    base = {SUFFIX.sub("", n) for n in names}
    counts = {k: sum(1 for v in KINDS.values() if v[0] == k) for k in KINDS_ALL}
    return {"missing": sorted(base - set(KINDS)), "extra": sorted(set(KINDS) - base), "counts": counts, "tables": len(base)}


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    conn = sqlite3.connect("file:%s?mode=ro" % argv[1], uri=True)
    try:
        r = compare(conn)
    finally:
        conn.close()
    print("DB 바탕 표 %d · 목록 %d" % (r["tables"], len(KINDS)))
    print("갈래별 — " + " · ".join("%s %d" % (k, n) for k, n in r["counts"].items()))
    print("목록에 없는 DB 표 %d %s" % (len(r["missing"]), " ".join(r["missing"])))
    print("DB 에 없는 목록 표 %d %s" % (len(r["extra"]), " ".join(r["extra"])))
    return 1 if r["missing"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
