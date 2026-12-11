/* 종목 화면 그리기 — 종목 페이지와 모달이 함께 쓴다.
 *
 * ── 왜 한 곳에 모았나 ──
 *
 * 같은 화면이 두 자리에 나온다.
 *
 *     stock.html            주소로 직접 연 종목 페이지
 *     첫 화면의 모달         목록에서 종목을 눌렀을 때
 *
 * 그리는 코드를 두 벌 두면 한쪽만 고쳐져 갈라진다. 오늘(2026-09-16)
 * 로컬과 배포본의 동작이 갈려 하루를 썼는데 원인이 같은 종류였다.
 *
 * **마크업도 베끼지 않는다.** 모달은 stock.html 을 읽어다 그 안의
 * `.kh-main` 을 떼어 쓴다 (loadStockMain). 그래서 종목 페이지를 고치면
 * 모달도 같이 바뀐다. 원본은 늘 stock.html 하나다.
 *
 * ── id 로 찾지 않고 root 안에서 찾는다 ──
 *
 * 모달이 열리면 문서에 `#kh-price` 같은 것이 생긴다. 지금은 첫 화면에
 * 같은 이름이 없지만, 나중에 생기면 엉뚱한 칸을 칠하게 된다. 그래서
 * 문서 전체가 아니라 건네받은 root 안에서만 찾는다.
 */

import { CHART_PERIODS, initBarsOf } from '../data/market.js';
import { fetchCandles, fetchCandlesSince, watchCandles, createStockChart, maLegend,
  addPrevCloseLine, PREV_CLOSE_NOTE,
  savePeriodId, loadPeriodId,
  chartView, setChartView, chartStockChanged, MINUTE_PERIODS } from '../chart.js';
import { getMemo, setMemo } from '../store/memo.js';
import { fmtNum, fmtWon, fmtMoneyKr, fmtShareCount, fmtDelta, dirClass,
  isUsCode, fmtPriceOf, fmtUsdBig, priceDigitsOf, usSessionLabel, expectTip } from '../utils/format.js';
import { paintIcon } from './stock-icon.js';
import { mountDisclosures } from './disclosures.js';
import { mountStockPanel } from './stock-panel.js';
import { mountDepthTable } from './depth.js';
import { mountStockDetail } from './stock-detail.js';
import { mountIndicatorMenu } from './indicator-menu.js';
import { mountFinanceCards } from './finance-cards.js';
import { createFlowFoot } from './flow-foot.js';
import { apiFetch, viewUrl } from '../data/api.js';
import { everyServerMs } from '../store/timing.js';
import { watch } from '../store/longpoll.js';
import { watchLive, withLive } from '../store/live-tick.js';

/* 서버가 5분마다 공시를 받아 두므로 화면도 그 주기에 맞춘다 */
/* **서버가 정한다** (2026-10-02 · 서버리소스 화면 묶음 ⑥).
   `dart.py` 의 `POLL_INTERVAL` 을 따른다. 아래는 **서버가 없을 때의 대체값**이다. */
const DISCLOSURE_RELOAD_KEY = 'dart.POLL_INTERVAL';
const DISCLOSURE_RELOAD_FALLBACK_MS = 5 * 60 * 1000;

/* 체결은 장중에 계속 쌓인다. **주기를 갖지 않는다 — 바뀌면 서버가 알려 준다**
   (2026-10-02 · 재권님 「주는 대로 받아야」 · `store/longpoll.js`). 서버가 롱폴을
   모르면 `kis_proxy` 의 `TICKS_TTL` 주기로 묻는다. 아래 숫자는 **그마저 없을 때**다. */
const TICKS_RELOAD_KEY = 'kis_proxy.TICKS_TTL';
const TICKS_RELOAD_FALLBACK_MS = 5 * 1000;

/* **서버가 정한다** (2026-09-30). `kis_proxy` 의 `INVESTOR_FLOW_TTL` 을 따른다.
   아래는 서버가 없을 때의 대체값이다 (`store/timing.js` 참고) */
const FLOW_RELOAD_KEY = 'kis_proxy.INVESTOR_FLOW_TTL';
const FLOW_RELOAD_FALLBACK_MS = 10 * 60 * 1000;

/* 체결을 몇 줄까지 보일 것인가. 서버는 30줄을 준다.
   **12줄이면 그 줄이 1행보다 76px 길어진다**(2026-09-21 지적 — "또 세로로
   길어졌는데"). 같은 줄의 「내 메모」·「개인·외국인·기관」이 끌려서 함께
   커지므로, 1행(차트 줄)에 맞춰 줄인다. 나머지는 칸 안에서 굴러간다. */
const TICKS_SHOWN = 9;

/* stock.html 을 한 번만 받아 두고 복제해 쓴다. 종목을 바꿀 때마다
   다시 받으면 같은 파일을 되풀이해 내려받게 된다. */
let mainTemplate = null;

/**
 * stock.html 에서 `.kh-main` 을 떼어 온다. 모달이 쓴다.
 * @param {string} url 첫 화면 기준 상대 주소
 */
export async function loadStockMain(url = './stock.html') {
  if (!mainTemplate) {
    const res = await fetch(url, { cache: 'default' });
    if (!res.ok) throw new Error('종목 화면을 불러오지 못했습니다 (' + res.status + ')');
    const doc = new DOMParser().parseFromString(await res.text(), 'text/html');
    mainTemplate = doc.querySelector('.kh-main');
    if (!mainTemplate) throw new Error('종목 화면에서 본문을 찾지 못했습니다');
  }
  return mainTemplate.cloneNode(true);
}

/**
 * 종목 화면을 그린다.
 *
 * @param {HTMLElement} root   `.kh-main` 또는 그것을 담은 요소
 * @param {object} stock       market.js 의 종목 (code · name · brand)
 * @param {object} [opts]
 * @param {Function} [opts.onBack]  「← 목록」 을 눌렀을 때. 없으면 링크 그대로 둔다
 * @returns {{ paint: Function, destroy: Function }}
 */
export function mountStockView(root, stock, { onBack, view } = {}) {
  const $ = sel => root.querySelector(sel);

  /* 차트 바닥 줄 — 외국계 창구 · 프로그램 매수세 / 매도세 · 외국인 · 기관 가집계. 홈 큰 차트와 같은 줄 (2026-11-05 재권님
     「차트 모달로 띄우면 거기에도 나와야해」 → 「응 해」). 국내 종목만 — 미국 종목은 받을 값이 없어 칸째 안 보인다(flow-foot.css) */
  const flowFoot = createFlowFoot();
  if (!isUsCode(stock.code)) flowFoot.paint($('.kh-chart-foot'), stock.code);

  /* 차트만 보기 — 모달에서만 (2026-11-07 재권님 「모달창에서 차트만 보기 누르면 … 모달크기가 화면창에 맞춰서 커지고 차트 쪽이 가득
     채워지도록」 → 시안 「응 맞아」). 누르면 모달 · 판에 is-chart-only 를 달아 머리 · 서랍 · 다른 칸을 내리고 모달을 창 크기로 키운다
     (modal.css). 차트는 칸 크기를 스스로 따라간다(chart.js 의 ResizeObserver). 종목 화면(stock.html)에는 단추가 없다 */
  (function mountChartOnly() {
    const modal = root.closest('.kh-modal');
    const title = $('.kh-w[data-p="chart"] .kh-w-title');
    if (!modal || !title) return;
    const stage = modal.closest('.kh-stage');
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'kh-only-btn';
    const paint = () => { btn.textContent = modal.classList.contains('is-chart-only') ? '↙ 원래대로' : '⤢ 차트만 보기'; };
    btn.addEventListener('click', () => {
      const on = modal.classList.toggle('is-chart-only');
      if (stage) stage.classList.toggle('is-chart-only', on);
      paint();
    });
    paint();
    title.after(btn);
  })();

  let chart = null;
  /* **보던 기간을 이어받는다** (2026-09-29 지시). 첫 화면에서 이 화면으로
     올 때 페이지가 새로 뜨므로 `sessionStorage` 를 거친다 */
  let periodId = loadPeriodId(CHART_PERIODS[0] ? CHART_PERIODS[0].id : '1d');

  /* 기간마다 보던 자리는 **`chart.js` 가 들고 있다** (2026-09-29 지시).
     카드에서 보던 자리를 그대로 이어받아야 해서다 — 여기 따로 두면 갈린다.
     종목이 카드와 같으면 그대로 두고, 다르면 버린다. */
  chartStockChanged(stock.code);
  let lastPrev = null;          // 시세의 전일 종가 — 「전일」 점선이 쓴다
  let disclosures = null;
  let reloadTimer = null;
  let dead = false;

  /* ── 헤더 ─────────────────────────────── */
  /* 묶음 시세의 마지막 값 · 아래 차트 머리줄(mountStockDetail). 머리는 그보다 **먼저** 그려지므로 변수로 둔다 —
     `const detail` 을 일찍 읽으면 선언 전이라 터진다 */
  let lastLiveRaw = null;
  let detailApi = null;

  function paintHead(liveRaw) {
    paintIcon($('#kh-ic'), stock);
    setText('#kh-name', stock.name);
    const nm = $('#kh-name');
    if (nm) nm.dataset.co = stock.code;          // 종목 풍선(assets/js/company-tip.js · 공용 메뉴 코드가 건다)
    setText('#kh-code', stock.code);

    const price = $('#kh-price');
    const sub = $('#kh-price-sub');
    if (!price) return;

    if (liveRaw) lastLiveRaw = liveRaw;
    liveRaw = withLive(stock.code, liveRaw);      // 실시간 체결이 더 새것이면 그 값으로(2026-11-05 · store/live-tick.js)
    /* **단건만 와도 그린다** (2026-10-12 · 재권님 「응 가로 해줘」). 묶음 시세(카드 · 보이는 줄)는
       고른 종목 · 관심 · 보이는 줄만 받아, 그 밖 종목을 주소로 연 모달은 머리가 「불러오는 중」 에 남았다 */
    const oneNow = detailApi && detailApi.full ? detailApi.full() : null;
    if (!liveRaw && !oneNow) {
      price.className = 'kh-price kh-num kh-mut';
      /* 서버가 「없는 종목 코드」 라고 했으면 그렇게 적는다 — 0원으로도 「불러오는 중」 으로도 두지 않는다(2026-11-05) */
      price.textContent = detailApi && detailApi.missing && detailApi.missing() ? '없는 종목 코드입니다' : '불러오는 중';
      if (sub) sub.textContent = '';
      return;
    }

    /* ── 차트 머리줄이 이미 받아 둔 단건 값을 합친다 (2026-09-30 지시) ──
     *
     * 재권님 말씀 — 「모달에 있는건 가져와야지 왜 안가져오고있지?」.
     *
     * 이 함수가 받는 것은 **카드에서 오는 멀티 조회** 값이라
     * 시가총액·52주·PER·PBR 이 **아예 없다**(`/api/kis/quotes` 11필드).
     * 그래서 전부 `—` 로 그려졌고, **바로 아래 차트 머리줄에는 같은 값이
     * 나오고 있었다** — 거기는 단건(`/api/kis/price`)을 따로 받는다.
     *
     * **새로 받지 않는다.** 그 값을 `detail.full()` 로 가져다 쓴다 —
     * 증권사 호출이 안 는다.
     *
     * ⚠️ **단건을 뒤에 놓았더니 가격까지 덮었다** (2026-10-01).
     * 재권님이 「모달은 둘다 안되는거같은데」 로 찾으셨다.
     *
     *     멀티(`quotes`)   **2초**마다 온다 — `ROW_REFRESH_MS` × `ROTATE_GROUPS`
     *     단건(`price`)    **30초**마다 — `stock-detail.js` 의 `LIVE_RELOAD_MS`
     *
     * 단건이 통째로 덮으니 **가격·캔들이 30초에 묶였다.** 8765 실측 —
     * 100초에 멀티가 **10단계** 바뀌는데 모달 머리줄은 **4단계**였다
     * (100 ÷ 30 과 맞는다).
     *
     * **순서를 뒤집어도 시가총액은 안 사라진다.** `quotes` 응답은 11필드
     * (`amt high low name open pct prev price source value volume`)이고
     * `marketCap`·`per`·`pbr`·`high52`·`low52`·`eps`·`bps` 는 **키 자체가
     * 없다**(2026-10-01 실측). 없는 키는 덮지 못하므로 단건 값이 그대로 남고,
     * **양쪽에 다 있는 가격·고저는 더 신선한 멀티가 이긴다.**
     *
     * 그래서 2026-09-30 의 「단건을 뒤에」 는 **「단건도 합친다」 가 핵심**이고
     * 순서가 핵심이 아니었다. `stock-detail.js` 의 `paint()` 는 단건만 쓰므로
     * 이 자리와 다르다. */
    if (liveRaw && detailApi) detailApi.update(liveRaw);
    const one = oneNow;
    const live = one ? { ...one, ...(liveRaw || {}) } : liveRaw;
    /* 그 값으로 차트의 맨 오른쪽 막대도 갱신한다 (2026-09-30 지시 — 「4번」).
       봉을 다시 받지 않는다. 자세한 것은 `chart.js` 의 `updateLast` 주석. */
    if (chart) chart.updateLast(live);
    /* 「전일」 점선은 시세의 `prev` 로 긋는다 (2026-10-02). 차트가 먼저
       그려졌으면 봉에서 뽑은 값이라 여기서 맞춘다 — 같으면 `chart.js` 가 건너뛴다. */
    if (Number(live.prev) > 0) lastPrev = Number(live.prev);   // null·0 은 안 덮는다
    if (chart && MINUTE_PERIODS.has(periodId)) addPrevCloseLine(chart, chart.candles, lastPrev);

    const cls = dirClass(live.pct);
    /* 미국 종목(2026-10-07 나스닥100 · S&P500)은 달러 — 가격 소수 둘째 자리 · 큰 금액 「조 · 억 달러」 */
    const us = isUsCode(stock.code);
    const big = (v) => (v == null ? '—' : (us ? fmtUsdBig(v) : fmtMoneyKr(v)));
    /* 동시호가(장 전 · 마감) 동안은 예상 체결가를 「예상」 과 함께(2026-11-10 재권님 「나」 · 「종가도 해줘」) — 서버가 그때만 준다(kis_proxy._preopen_expect) */
    /* 묶음 시세 줄(실시간 순위 · 홈 머리줄과 같은 값)이 있으면 그 줄의 예상가를 쓴다 — 세부사항 칸이 호가와 함께 따로 받은 값은
       받은 시각이 달라 동시호가 동안 몇 초 사이에도 갈렸다(2026-11-13 08:56 재권님 「차트의 예상가격과 실시간순위의 예상가격 안맞는거 안고쳤어?」 ·
       11-12 홈 머리줄은 이미 이렇게 고침). 묶음 시세에 없는 종목(주소로 연 모달 · 처음 불러오는 중)만 세부사항 칸 값 */
    const ex = lastLiveRaw ? (lastLiveRaw.expect || null) : (detailApi && detailApi.expect ? detailApi.expect() : null);
    if (ex) {
      const ec = dirClass(ex.pct);
      price.className = 'kh-price kh-num ' + ec;
      price.textContent = `예상 ${fmtPriceOf(stock.code, ex.price)}`;
      price.dataset.tip = expectTip(ex);
      // 기준가를 못 받았으면(amt null) 「어제보다」 를 안 붙인다 — 개념정의 · qa 덧(11-10)
      if (sub) { sub.className = 'kh-price-sub kh-num ' + ec; sub.textContent = ex.amt == null ? '예상 체결가' : '예상 체결가 · 어제보다 ' + fmtDelta(ex.amt, ex.pct); }
    } else {
    delete price.dataset.tip;
    price.className = 'kh-price kh-num ' + cls;
    price.textContent = fmtPriceOf(stock.code, live.price);
    if (sub) {
      sub.className = 'kh-price-sub kh-num ' + cls;
      /* 미국 장외 봉 값이면 앞에 「프리마켓 · 」 · 「애프터 · 」 — 등락은 그때도 앞 거래일 정규장 종가 대비다(서버 us_quote) */
      const ses = us ? usSessionLabel(live) : '';
      // 애프터 등락은 그날 정규장 종가 대비다(서버 us_universe._quote_row · 10-27)
      const base = us && live.session === 'after' && live.regularPrice != null ? '종가보다 ' : '어제보다 ';
      sub.textContent = (ses ? ses + ' · ' : '') + base + (us ? fmtDelta(live.amt, live.pct, '달러', 2) : fmtDelta(live.amt, live.pct));
    }
    }

    setHtml('#kh-r1',  rangeBar(live.low, live.high, live.price));
    setHtml('#kh-r52', rangeBar(live.low52, live.high52, live.price));
    /* **서버가 준 실제 거래대금을 쓴다** (2026-09-22). 그 전에는 여기도
       `현재가 × 거래량` 으로 어림했는데 **어림이라고 적혀 있지도 않았다** —
       차트 머리줄(`components/stock-detail.js`)은 「어림」 을 붙이고 있어서
       **같은 값이 두 자리에서 다르게 보였다.**

       못 받는 순간에는 여전히 어림하고, 그때만 「어림」 을 붙인다. */
    const amtExact = live.value != null;
    const amtRaw = live.value ?? (live.price != null && live.volume != null
      ? live.price * live.volume : null);
    setText('#kh-amt', amtRaw == null ? '—' : (us ? fmtUsdBig(amtRaw) : fmtMoneyKr(Math.round(amtRaw / 1e8))));
    const amtEl = $('#kh-amt');
    if (amtEl) {
      amtEl.dataset.tip = amtExact ? '서버가 준 실제 거래대금입니다'
                             : '현재가 × 거래량으로 어림한 값입니다';
      amtEl.classList.toggle('kh-approx', !amtExact);
    }
    setText('#kh-vol', fmtShareCount(live.volume));
    setText('#kh-cap', big(live.marketCap));

    /* PER 칸은 아래 loadFlow 가 네이버 추정PER(선행)로 채운다 (2026-10-27 재권님 「응」) — 여기서 지난 실적 PER 로 덮지 않는다 */
    setText('#kh-m-pbr', live.pbr != null ? live.pbr + '배' : '—');
    setText('#kh-m-cap', big(live.marketCap));
    setText('#kh-m-vol', fmtShareCount(live.volume));
    setText('#kh-m-hi',  fmtPriceOf(stock.code, live.high52));
    setText('#kh-m-lo',  fmtPriceOf(stock.code, live.low52));

    const ord = $('#kh-ord-price');
    if (ord) ord.value = fmtNum(live.price, priceDigitsOf(stock.code));
  }

  function setText(sel, v) { const el = $(sel); if (el) el.textContent = v; }
  function setHtml(sel, v) { const el = $(sel); if (el) el.innerHTML = v; }

  /* 현재가가 범위 어디쯤인지 점으로 */
  function rangeBar(lo, hi, cur) {
    if (lo == null || hi == null || cur == null) return '<b class="kh-mut">—</b>';
    /* 미국은 범위가 1달러 안쪽일 수 있다 — 나눗수를 1 로 묶으면 막대가 한쪽에 붙는다 */
    const d = priceDigitsOf(stock.code);
    const p = Math.max(0, Math.min(1, (cur - lo) / Math.max(d ? 1e-9 : 1, hi - lo)));
    return `<b class="kh-num">${fmtNum(lo, d)}</b>
      <span class="kh-rng-bar"><i style="left:calc(${(p * 100).toFixed(1)}% - 4px)"></i></span>
      <b class="kh-num">${fmtNum(hi, d)}</b>`;
  }

  /* ── 차트 ─────────────────────────────── */
  function paintPeriods() {
    const box = $('#kh-per');
    if (!box) return;
    box.innerHTML = CHART_PERIODS.map(p => `
      <button data-period="${p.id}" class="${p.id === periodId ? 'is-active' : ''}">${p.label}</button>
    `).join('') + `<span class="kh-per-tools">⊞ ／ ⇄ ⤢</span>`;

    box.querySelectorAll('button').forEach(b =>
      b.addEventListener('click', () => {
        /* 떠나기 전에 지금 기간의 자리를 적어 둔다 */
        if (chart) { try { setChartView(periodId, chart.getView()); } catch { /* 아직 없다 */ } }
        periodId = b.dataset.period;
        savePeriodId(periodId);
        paintPeriods();
        drawChart();
        chartWatch.refresh();       // 지켜보는 봉 주소가 바뀌었다
      }));
  }

  /* 봉이 바뀌었다는 알림이 왔다 — **차트를 새로 만들지 않고 안 받은 봉만 받아 붙인다** (2026-10-07 재권님 「가로」 —
     첫 화면과 같은 길). 전에는 알림마다 봉 전부(5분봉 137KB)를 다시 받아 `setData` 로 갈아 끼웠다.
     `drawChart` 로 다시 만들면 「불러오는 중」 이 한 번 깜빡이고 보던 자리를 잃는다 */
  let catching = false;
  async function refreshChart() {
    if (!chart) return drawChart();
    if (catching) return;
    catching = true;
    const key = periodId;
    try {
      const cs = chart.candles;
      const since = cs.length ? cs[cs.length - 1].ts : null;
      const add = await fetchCandlesSince(stock.code, periodId, since, { view });
      if (dead || key !== periodId || !chart) return;
      chart.appendBars(add);
      /* 받아 둔 봉 사이가 고쳐지면 appendBars 가 칸을 새로 만들어 선이 사라진다 — 같은 선이면 다시 안 긋는다 */
      if (MINUTE_PERIODS.has(periodId)) addPrevCloseLine(chart, chart.candles, lastPrev);
    } catch { /* 다음 알림 때 다시 받는다 */ }
    finally { catching = false; }
  }

  async function drawChart() {
    const host = $('#kh-chart');
    const legend = $('#kh-chart-legend');
    if (!host) return;
    const key = periodId;
    if (chart) { chart.destroy(); chart = null; }
    try {
      /* **서버가 받아 둔 봉을 먼저 그린다** (2026-10-07 재권님 「1 해줘」 — 첫 화면 큰 차트와 같은 길). 받아 둔 것이
         없을 때만 「불러오는 중」 을 띄우고 통째로 받는다. 받아 둔 것으로 그렸으면 아래 끝에서 빈 칸만 받아 붙인다 */
      let got = null;
      try { got = await fetchCandles(stock.code, periodId, { view, stored: true }); } catch { /* 통째로 간다 */ }
      if (dead || key !== periodId) return;
      const fromStore = !!(got && got.candles && got.candles.length);
      if (!fromStore) {
        host.innerHTML = `<div class="kh-soon"><div class="kh-soon-t">차트 불러오는 중…</div></div>`;
        got = await fetchCandles(stock.code, periodId, { view });
      }
      const { candles, meta, period } = got;
      /* 그 사이 기간을 바꿨거나 모달을 닫았다 */
      if (dead || key !== periodId) return;
      if (!candles.length) throw new Error('빈 응답');
      host.innerHTML = '';
      /* code — 그리기 도구가 종목마다 선을 기억한다 · sessions — 나라별 장 시각 세로선을 홈 큰 차트와 같게
         (2026-11-06 재권님 「차트에 추가된거 차트모달에도 같이 당연히 적용되야 … 외국장 개장이 차트모달에 없네」) */
      chart = createStockChart(host, candles, { period, showVolume: true, priceDigits: priceDigitsOf(stock.code), code: stock.code, sessions: true });

      /* **이 기간에서 보던 자리로.** 처음이면 최신 쪽 `initBars` 개를 본다.
         몇 개인지는 `CHART_PERIODS` 가 정한다 — 여기 적으면 낡는다.
         이 화면은 기간을 바꿀 때 차트를 새로 만들어서 이전 구간이
         물려지지는 않는데, **「기억한다」 는 여기서도 해야 한다.** */
      try { chart.setView(chartView(periodId), initBarsOf(periodId)); }
      catch { /* 칸이 아직 없다 */ }

      /* **전일 종가 점선** — 첫 화면 차트에는 있는데 여기에는 없었다
         (2026-09-23 모달 검수). 「오늘 올랐는지 내렸는지」 의 기준선이라,
         모달이 원본인 룰에서 빠져 있으면 안 된다. 선 긋는 것은
         `chart.js` 한 곳에 있다 — 여기 베끼지 않는다. */
      const drewPrev = MINUTE_PERIODS.has(periodId) && addPrevCloseLine(chart, candles, lastPrev);

      if (legend) {
        /* 출처에 「실시간」 을 붙이는 것은 5분봉일 때만이다 — 첫 화면 발이
           그렇게 갈라 적는다(`home.js`). 일봉 이상은 지난 값이다. */
        legend.innerHTML = maLegend(chart.maSeries) +
          `<span class="kh-mut" style="margin-left:8px;font-size:.74rem">
            ${meta.label || ''}봉 · ${meta.source === 'DB' ? '저장됨' : '갱신됨'
            }${drewPrev ? ` · ${PREV_CLOSE_NOTE}` : ''}</span>`;
      }
      /* 차트 머리의 출처 뱃지 — `stock.html` 은 「한국투자증권」 만 적어 두는데,
         5분봉이면 실시간 값이라 첫 화면과 같이 「실시간」 까지 적는다. */
      const bd = root.querySelector('.kh-w[data-p="chart"] .kh-bd');
      if (bd) bd.textContent = MINUTE_PERIODS.has(periodId) ? '한국투자증권 실시간' : '한국투자증권';
      if (fromStore) refreshChart();          // 받아 둔 뒤에 생긴 봉 · 빈 칸만 받아 붙인다
    } catch {
      if (dead || key !== periodId) return;
      host.innerHTML = `<div class="kh-soon">
        <div class="kh-soon-t">차트를 불러오지 못했습니다</div>
        <div class="kh-soon-s">중계 서버가 꺼져 있거나 응답이 없습니다</div></div>`;
      if (legend) legend.innerHTML = '';
    }
  }

  /* ── 내 메모 ──────────────────────────── */
  function setupMemo() {
    const box = $('#kh-memo');
    if (!box) return;
    box.value = getMemo(stock.code) || '';
    box.addEventListener('input', () => setMemo(stock.code, box.value));
  }

  /* ── 「← 목록」 ───────────────────────────
     모달에서는 페이지를 옮기는 것이 아니라 닫는 자리다. 목록은 이미 뒤에 있다. */
  function setupBack() {
    const btn = root.querySelector('.kh-chip-btn');
    if (!btn || !onBack) return;
    btn.removeAttribute('href');
    btn.addEventListener('click', e => { e.preventDefault(); onBack(); });
  }

  /* ── 시작 ─────────────────────────────── */
  paintHead(null);
  paintPeriods();
  drawChart();
  /* **봉은 서버가 바뀌었다고 알릴 때만 다시 받는다** (2026-10-02 · 「서버가 알려준다」) */
  const chartWatch = watchCandles(() => (dead ? null : stock.code), () => periodId, refreshChart, view,
                                  { keep: true });   // 안 받은 봉만 (2026-10-07)
  setupMemo();
  setupBack();

  /* **「보조지표」 메뉴** (2026-09-23, 모달 검수 ①).
   *
   * `stock.html` 에 틀(`.kh-ind-menu`)은 **처음부터 있었는데** 붙이는 것을
   * 아무도 안 불렀다. `home.js:1628` 과 `stock.js:50` 이 각각
   * `document.querySelector('.kh-ind-menu')` 로 **문서의 첫째**를 붙이는데,
   * 모달 것은 나중에 생기므로 거기에 걸리지 않는다. 그래서 모달 차트에는
   * 매물대·볼린저·이동평균선·거래량·MACD·RSI 를 켜고 끌 자리가 없었다.
   *
   * 켠 목록은 `chart.js` 가 들고 있어 **첫 화면과 같은 상태**를 본다 —
   * 여기서 켜면 카드 차트도 함께 켜진다 (2026-09-18 지시).
   *
   * `root` 안에서 찾는다. 문서 전체에서 찾으면 첫 화면 카드의 것을 다시
   * 붙이게 된다 — 이 파일 머리의 「id 로 찾지 않고 root 안에서」 와 같은 자리다.
   */
  const indMenu = mountIndicatorMenu(root.querySelector('.kh-ind-menu'));

  /* 공시 칸은 2026-09-21 에 패널 셋으로 바뀌었다. 첫 화면 오른쪽에는
     그대로 있으므로, 여기서는 **있을 때만** 그린다. */
  const dcHost = $('#kh-dc');
  if (dcHost) {
    disclosures = mountDisclosures(dcHost, { code: stock.code, limit: 12, showName: false });
    reloadTimer = everyServerMs(DISCLOSURE_RELOAD_KEY, DISCLOSURE_RELOAD_FALLBACK_MS,
                                () => disclosures.reload());
  }

  /* ── 체결 · 일별 매매동향 (2026-09-21 지시 — A 종목 화면) ──

     둘 다 종목 화면에만 있다. 첫 화면 오른쪽 패널의 「투자자 정보」와
     겹쳐 보이지만 **출처와 기간이 다르다** —

         첫 화면    KIS · 30일 · 개인/외국인/기관 순매수
         여기       네이버 · 5일 · 위 셋 + **외인 보유율**

     네이버 쪽은 KIS 예산을 안 쓰고 지표 18개(PER·PBR·52주·배당)가 함께 온다. */

  async function loadTicks() {
    const box = $('#kh-ticks');
    if (!box) return;
    try {
      const r = await apiFetch(viewUrl(`/api/kis/ticks?code=${stock.code}`, view), { cache: 'no-store' });
      if (!r || !r.ok) throw new Error(r && r.status);
      const b = await r.json();
      const rows = Array.isArray(b.data) ? b.data : [];
      const power = b.meta && b.meta.power;

      const p = $('#kh-tick-power');
      if (p) {
        p.textContent = power != null ? power.toFixed(2) : '—';
        /* 100 이 기준이다. 넘으면 산 쪽이 세다 — 상승색으로 읽게 한다 */
        p.className = 'kh-num ' + (power == null ? '' : dirClass(power - 100));
      }
      if (!rows.length) {
        box.innerHTML = '<div class="kh-mut">체결이 아직 없습니다</div>';
        return;
      }
      box.innerHTML = rows.slice(0, TICKS_SHOWN).map((t) => `
        <div class="kh-tick">
          <span class="kh-tick-t">${t.at}</span>
          <b class="kh-num ${dirClass(t.pct)}">${fmtNum(t.price)}</b>
          <span class="kh-num kh-tick-q">${fmtNum(t.volume)}</span>
          <span class="kh-num ${dirClass(t.pct)}">${t.pct > 0 ? '+' : ''}${t.pct.toFixed(2)}%</span>
        </div>`).join('');
    } catch {
      box.innerHTML = '<div class="kh-mut">체결을 불러오지 못했습니다</div>';
    }
  }

  async function loadFlow() {
    const box = $('#kh-flow');
    try {
      const r = await apiFetch(`/api/naver/integration?code=${stock.code}`, { cache: 'no-store' });
      if (!r || !r.ok) throw new Error(r && r.status);
      const b = await r.json();
      const d = b.data || {};
      const flow = Array.isArray(d.flow) ? d.flow : [];

      /* 선행 PER — 증권사 추정 EPS 평균으로 셈한 네이버 「추정PER」 (2026-10-27 재권님 「응」).
         추정치가 없는 종목은 「—」. 셈은 서버(naver.integration 의 consensus) 한 곳이다 */
      const cns = d.consensus || {};
      const perEl = $('#kh-m-per');
      if (perEl) {
        perEl.textContent = cns.per != null ? cns.per + '배' : '—';
        perEl.dataset.tip = cns.per != null
          ? `네이버 · 증권사 추정 평균 EPS ${cns.eps != null ? fmtNum(cns.eps) + '원' : '—'} 기준 · ${cns.date || '날짜 모름'} 집계`
          : '증권사 추정치가 없는 종목입니다';
      }

      /* 머리 통계 — 가장 최근 날짜의 순매수와 시총 순위 */
      const last = flow[0];
      /* 출처 한 줄 — 순매수는 네이버가 준 가장 최근 날짜를 붙인다. 네이버가 늦으면 날짜가 묵은 것이 그대로 보인다
         (2026-10-06 순매수가 나흘 묵은 것을 아무도 몰랐다) · 순위는 아침에 받아 둔 네이버 시총 순위 */
      const srcEl = $('#kh-src');
      if (srcEl) {
        const day = last && last.date ? `${last.date.slice(4, 6)}.${last.date.slice(6, 8)}` : '—';
        srcEl.textContent = '출처 · 한국투자증권 실시간 · 외국인·기관 순매수 네이버 ' + day
          + (d.rank != null ? ' · 시총 순위 네이버 아침' : '');
      }
      if (last) {
        setHtml('#kh-foreign', shares(last.foreign));
        setHtml('#kh-inst', shares(last.inst));
      }
      /* **배포본에서는 늘 「—」다.** 순위는 공시 수집이 아침마다 받아 두는
         표(market.db)에서 오는데 워커에는 그 표가 없다. 로컬에서는 숫자가
         나오므로 그냥 「—」만 두면 **고장으로 읽힌다** (2026-09-21 지적).
         칸이 좁아 문구를 못 넣으니 마우스를 올렸을 때 이유가 보이게 한다. */
      const rankEl = $('#kh-rank');
      if (rankEl) {
        rankEl.textContent = d.rank != null ? `${d.rank}위` : '—';
        rankEl.dataset.tip = d.rank != null
          ? '코스피 시가총액 순위 (매일 아침 갱신)'
          : '코스피 200위 밖이거나, 이 PC 의 서버가 아니어서 순위를 모릅니다';
      }

      /* 칸은 없어졌다(패널 셋이 대신한다). 머리 통계만 채우고 끝낸다 */
      if (!box) return;
      if (!flow.length) {
        box.innerHTML = '<div class="kh-mut">매매동향을 받지 못했습니다</div>';
        return;
      }
      /* 막대는 그 닷새 안에서 가장 큰 값을 기준으로 잡는다 */
      let max = 1;
      flow.forEach((f) => ['person', 'foreign', 'inst'].forEach((k) => {
        max = Math.max(max, Math.abs(f[k] || 0));
      }));
      const line = (label, key) => {
        const v = last[key] || 0;
        const w = Math.abs(v) / max * 100;
        return `<div class="kh-flow"><span class="kh-flow-l">${label}</span>
          <span class="kh-flow-v kh-num ${dirClass(v)}">${shares(v)}</span>
          <span class="kh-flow-bar"><i class="${v >= 0 ? 'up' : 'dn'}"
            style="width:${w.toFixed(1)}%"></i></span></div>`;
      };
      box.innerHTML = line('개인', 'person') + line('외국인', 'foreign') + line('기관', 'inst')
        + `<div class="kh-flow-note">${dateText(last.date)} 하루치 ·
             외국인 보유 ${last.foreignRate != null ? last.foreignRate + '%' : '—'}
             · 최근 ${flow.length}일 중 가장 큰 값을 100% 로 그립니다</div>`;
    } catch {
      if (box) box.innerHTML = '<div class="kh-mut">매매동향을 불러오지 못했습니다</div>';
    }
  }

  /* 주 → 만주. 순매수는 자릿수가 커서 그대로 쓰면 칸을 넘는다 */
  function shares(n) {
    if (n == null || !Number.isFinite(n)) return '—';
    const v = n / 10000;
    return `${v > 0 ? '+' : ''}${v.toFixed(1)}만주`;
  }

  /* 20260918 → 09.18 */
  function dateText(d) {
    const t = String(d || '');
    return t.length === 8 ? `${t.slice(4, 6)}.${t.slice(6)}` : t;
  }

  /* 오른쪽 패널 셋 — 첫 화면과 같은 컴포넌트다 (2026-09-21 지시).
     모달과 종목 페이지가 각자 제 root 안에서 찾으므로 서로 안 겹친다. */
  const panel3 = mountStockPanel($('#kh-panel3'), { code: stock.code });
  /* 「호가」 칸 — 10단 표(2026-11-06 · components/depth.js). 모달에서는 이 칸이 빠져 있다(css/modal.css · 2026-09-17 지시) */
  const askTable = mountDepthTable($('.kh-w[data-p="ask"] .kh-w-body'));
  askTable.setCode(stock.code);
  /* 단건이 오면 머리도 다시 그린다 (2026-10-12). 전에는 머리가 다음 묶음 시세를 기다려 시가총액이
     0.5~2.7초 「—」 였다 — 아래 머리줄은 0.07~0.39초에 이미 같은 값을 들고 있었다(8765 실측) */
  /* 거래량 전날 같은 시각 대비 — 모달은 차트 창 첫 줄 끝(홈 큰 차트의 「자세히 ›」 왼쪽과 같은 첫 줄 · 2026-11-17 재권님 「응」 · 「차트 창도 같게」).
     종목 화면(stock.html)은 빼냄 — 까닭: 그 줄이 꺾여 칸이 커짐 · 재권님 「맞아 커밋해」 11-10(stock-detail.js 가 모달 · 홈만 그린다) */
  const vpHost = (() => {
    const head = root.closest('.kh-modal') && $('.kh-w[data-p="chart"] .kh-w-head');
    if (!head) return null;
    const el = document.createElement('span');
    el.className = 'kh-dt';
    el.style.cssText = 'margin-left:0;display:none;flex-shrink:0;white-space:nowrap;flex-wrap:nowrap;padding:1px 8px;line-height:1.4';   // 한 줄 · 위아래 여백을 줄여 첫 줄 높이 안에 — 꺾이거나 줄을 밀면 칸이 커진다(qa 11-17 · 넘치면 stock-detail 이 숨긴다)
    head.appendChild(el);
    return el;
  })();
  const detail = mountStockDetail($('#kh-dt'), { view, vpHost, onOne: () => { if (!dead) paintHead(lastLiveRaw); },
                                                 onExpect: () => { if (!dead) paintHead(lastLiveRaw); } });
  detailApi = detail;
  /* 재무 카드 다섯 — 모달 「투자 지표」 칸에만 붙는다 (2026-10-02 지시 · finance-cards.js) */
  const finance = mountFinanceCards(root, stock);
  detail.setCode(stock.code);

  loadTicks();
  loadFlow();
  const tickWatch = watch({ url: () => (dead ? null : viewUrl(`/api/kis/ticks?code=${stock.code}`, view)),
                           onChange: () => loadTicks(),
                           key: TICKS_RELOAD_KEY, fallbackMs: TICKS_RELOAD_FALLBACK_MS });
  /* 이 모달 종목의 체결마다 머리 가격 · 끝 봉을 움직인다 (2026-11-05 재권님 「차트모달은 캔들 움직임이 빠르게」) — 서버에 실시간이 없으면 쉰다 */
  const liveWatch = watchLive(() => (dead ? null : stock.code), () => { if (!dead) paintHead(lastLiveRaw); });
  const stopFlow = everyServerMs(FLOW_RELOAD_KEY, FLOW_RELOAD_FALLBACK_MS,
                                 () => { if (!dead) loadFlow(); });

  return {
    /** 새 시세가 왔을 때 */
    paint: paintHead,

    /** 담긴 칸의 폭이 바뀌었을 때 (모달 서랍을 여닫는 자리).
     *
     * 폭 자체는 차트가 스스로 따라간다 — chart.js 가 `autoSize: true` 로
     * 만든다. 여기서는 보는 창을 다시 맞추기만 한다.
     *
     * fitContent() 를 부르면 안 된다. 있는 봉을 전부 채워 넣어서 봉 크기가
     * 종목마다 갈린다 — 그것을 고치려고 chart.js 가 창을 고정해 뒀다. */
    resize() {
      if (chart && chart.resetView) {
        try { chart.resetView(); } catch { /* 이미 정리됨 */ }
      }
    },

    /** 모달을 닫을 때 부른다. 안 부르면 안 보이는 차트가 계속 돈다. */
    destroy() {
      dead = true;
      /* **떠나기 전에 지금 자리를 적어 둔다** (2026-09-29).
         기간을 바꿀 때만 적으면, **끌어 놓고 바로 닫은 것**이 사라진다. */
      if (chart) { try { setChartView(periodId, chart.getView()); } catch { /* 아직 없다 */ } }
      if (chart) { chart.destroy(); chart = null; }
      if (reloadTimer) { reloadTimer(); reloadTimer = null; }   // everyServerMs 가 준 멈추는 함수
      tickWatch.stop();
      liveWatch.stop();
      chartWatch.stop();
      stopFlow();                 // everyServerMs 가 준 멈추는 함수
      panel3.destroy();
      askTable.destroy();
      detail.destroy();
      finance.destroy();
      /* **안 떼면 열 때마다 쌓인다** — 지표 메뉴는 `document` 에 손잡이 셋을
         걸고 `onIndicatorChange` 에 하나를 더 건다 (2026-09-23). */
      if (indMenu) indMenu.destroy();
      flowFoot.destroy();
    },
  };
}
