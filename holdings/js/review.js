/* ==========================================================================
   주식 회고 (review.html) — 구글 캘린더 모양 · 월 · 주 · 일 (2026-10-07 재권님 「응 이대로 해줘」)

   매매 하나 = 띠 하나(종목 아이콘 + 이름 · 시세차익 + 빨강 / − 파랑 — 2026-10-26). 날짜를 누르면 오른쪽 카드 맨 위에
   쓰는 칸(첫 종목을 불러 둠) · 그 아래 다른 종목을 접어서(이름만) — 2026-10-26 시안 v5 「응 진행해」. **예시 데이터는 없다** — 적은 것만 보인다(holdings/CLAUDE.md 「데이터 규칙」).

   ── 저장 ──
   문서 하나 `/api/board/doc/stock-review` (docstore — 저장마다 직전 것을 남긴다 · 저장소 git 에는 안 올라감).
   주소 · 모아 보내기 · 409 합치기 · 「이 브라우저에만」 은 projects/js/board-store.js 의 createBoardStore 가 한다.
   이 파일은 문서 모양과 합치는 법만 갖는다.

       { v: 1,
         trades: [{ id, d: 'YYYYMMDD', code, name, pnl, pct, why, at, legs }],  pnl 시세차익(원) · pct 퍼센트 — 빈 칸은 null
                                                                            legs [{ buy, sell, qty }] 몇 차 매매 — 있으면 pnl · pct 는 거기서 셈(세금 · 수수료 뺀 값 · 2026-11-03)
                                                                            (2026-10-26 전 기록은 side · qty · price 를 그대로 갖는다)
         days:   { 'YYYYMMDD': '그날 회고 글' } }

   ── 홀딩스 데이터 ──
   종목 고르기 = /api/dart/universe(코스피 200 · 코스닥 150) + 관심종목. (그날 종가를 가격 칸에 미리 넣던 것은 2026-10-26 가격 칸과 함께 뺐다)
   ========================================================================== */

import { iconHtml } from './components/stock-icon.js';
import { brandColor, WATCHLIST } from './data/market.js';
import { apiFetch } from './data/api.js';
import { side as dirOf, signClass } from '../../assets/js/sign.js';
import { legCost, sumCosts } from './data/trade-costs.js';
import { openModal } from './components/modal.js';

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const LS_KEY = 'kh:review:v1';
const DOW = ['일', '월', '화', '수', '목', '금', '토'];
const VIEWS = ['month', 'week', 'day'];

/* 칸이 넘칠 때 보이는 띠 수 — 좁은 폭 2 · 넓은 화면 3 뒤 「+N」(2026-10-26 재권님 「응」 — 정하실 자리 ②). 폰은 칸이 좁아 아이콘만 쓴다 */
const MAX_CHIPS = () => (matchMedia('(min-width: 701px)').matches ? 3 : 2);

/* ── 날짜 ── */
const ymd = (dt) => `${dt.getFullYear()}${String(dt.getMonth() + 1).padStart(2, '0')}${String(dt.getDate()).padStart(2, '0')}`;
const fromYmd = (s) => new Date(Number(s.slice(0, 4)), Number(s.slice(4, 6)) - 1, Number(s.slice(6, 8)));
const addDays = (s, n) => { const d = fromYmd(s); d.setDate(d.getDate() + n); return ymd(d); };
const todayYmd = () => ymd(new Date());
const dayLabel = (s) => { const d = fromYmd(s); return `${d.getMonth() + 1}월 ${d.getDate()}일 (${DOW[d.getDay()]})`; };

/* ── 상태 ── */
let doc = { v: 1, trades: [], days: {} };
let view = 'month';
let pick = todayYmd();          // 고른 날
let stocks = [];                // [{ code, name, market }]
let editId;                     // 쓰는 칸에 불러 둔 매매 id — null 새 기록 · undefined 날짜를 막 골라 아직 안 정함(첫 종목을 불러 둔다)
const openIds = new Set();      // 펼쳐 둔 다른 종목 줄

/* 보는 상태(보기 · 고른 날)는 사람마다 다르다 — 브라우저에만 둔다 */
try {
  const s = JSON.parse(sessionStorage.getItem('kh:review:view') || '{}');
  if (VIEWS.includes(s.view)) view = s.view;
  if (/^\d{8}$/.test(s.pick || '')) pick = s.pick;
} catch { /* 없으면 오늘 · 월 */ }
const keepView = () => { try { sessionStorage.setItem('kh:review:view', JSON.stringify({ view, pick })); } catch { /* 못 남겨도 화면은 돈다 */ } };

/* ── 저장 층 ── */
const clone = (x) => JSON.parse(JSON.stringify(x));
function normalize(d) {
  const o = d && typeof d === 'object' ? d : {};
  return { v: 1, trades: Array.isArray(o.trades) ? o.trades : [], days: o.days && typeof o.days === 'object' ? o.days : {} };
}

/* 셋(그때 · 내 것 · 서버 것)으로 합친다 — 매매는 id 단위, 회고는 날짜 단위.
   한쪽만 바꿨으면 그쪽을 쓰고, 같은 자리를 둘 다 다르게 바꿨으면 충돌로 낸다 */
function merge(base, mine, theirs) {
  base = normalize(base); mine = normalize(mine); theirs = normalize(theirs);
  const conflicts = [];
  const same = (a, b) => JSON.stringify(a ?? null) === JSON.stringify(b ?? null);
  const pick3 = (b, m, t, label) => {
    if (same(m, t)) return m;
    if (same(b, m)) return t;
    if (same(b, t)) return m;
    conflicts.push(label);
    return m;
  };
  const byId = (arr) => Object.fromEntries(arr.map((x) => [x.id, x]));
  const B = byId(base.trades), M = byId(mine.trades), T = byId(theirs.trades);
  const ids = [...new Set([...Object.keys(M), ...Object.keys(T), ...Object.keys(B)])];
  const trades = ids.map((id) => pick3(B[id], M[id], T[id], `매매 ${(M[id] || T[id] || B[id]).name || id}`)).filter(Boolean);
  const keys = [...new Set([...Object.keys(mine.days), ...Object.keys(theirs.days), ...Object.keys(base.days)])];
  const days = {};
  keys.forEach((k) => { const v = pick3(base.days[k], mine.days[k], theirs.days[k], `${dayLabel(k)} 회고`); if (v) days[k] = v; });
  return { doc: { v: 1, trades, days }, conflicts };
}

function setStatus(text, cls) {
  const el = $('#rv-status');
  if (!el) return;
  el.textContent = text || '';
  el.className = 'rv-status' + (cls ? ' ' + cls : '');
}

const store = window.createBoardStore({
  name: 'stock-review',
  delay: 800,
  snapshot: () => clone(doc),
  apply: (d) => { doc = normalize(d); paint(); },
  hasData: (d) => !!d && ((d.trades && d.trades.length) || (d.days && Object.keys(d.days).length)),
  empty: { v: 1, trades: [], days: {} },
  hasLocal: () => doc.trades.length > 0 || Object.keys(doc.days).length > 0,
  persistLocal: () => { try { localStorage.setItem(LS_KEY, JSON.stringify(doc)); } catch { /* 가득 찼다 */ } },
  merge,
  decide: (conflicts) => Promise.resolve(window.confirm(
    `다른 곳에서 같은 자리를 고쳤습니다 — ${conflicts.join(' · ')}\n\n` +
    '[확인] 서버 것으로 (이 화면에서 고친 것이 사라집니다)\n[취소] 이 화면 것으로 (서버 쪽 고친 것이 사라집니다)')),
  status: setStatus,
});

/* ── 그리기 ── */
const tradesOn = (d) => doc.trades.filter((t) => t.d === d);
const stockOf = (t) => ({ code: t.code, name: t.name, brand: brandColor(t.code, t.name) });
/* 종목을 안 적고 저장한 기록도 있다(2026-10-26) — 이름 자리에 그것을 적는다 */
const nameOf = (t) => t.name || '종목 안 적음';
/* 띠 · 줄 색은 시세차익(없으면 퍼센트)의 부호 — 오름 빨강 · 내림 파랑 · 0 · 빈 칸은 색 없음(assets/js/sign.js 한 셈 ·
   2026-10-26 재권님 「매수 매도 는 필요없고 시세차익금과 퍼센트만」). 옛 기록의 매수 · 매도는 색에 안 쓴다 */
const pnlOf = (t) => (t.pnl != null && t.pnl !== '' ? t.pnl : t.pct);
/* 띠에 차익을 짧게 — 「이름 +12.3만」(2026-10-26 재권님 「응」 — 정하실 자리 ①). 차익이 없으면 퍼센트 · 둘 다 없으면 이름만.
   좁은 폭 월 칸은 아이콘만 보인다(글자 칸을 CSS 가 감춘다) — 색으로 +/− */
const short = (n) => {
  const a = Math.abs(n), f = (x) => x.toLocaleString('ko-KR', { maximumFractionDigits: 1 });
  return plus(n) + (n < 0 ? '−' : '') + (a >= 1e8 ? f(a / 1e8) + '억' : a >= 1e4 ? f(a / 1e4) + '만' : f(a) + '원');
};
const chipAmt = (t) => (Number.isFinite(+t.pnl) && t.pnl !== null && t.pnl !== '' ? short(+t.pnl)
  : Number.isFinite(+t.pct) && t.pct !== null && t.pct !== '' ? pctS(t.pct) : '');
const chip = (t) => `<span class="rv-chip ${dirOf(pnlOf(t)) || 'none'}" data-tip="${esc(nameOf(t))}${t.pnl != null ? ' ' + esc(wonS(t.pnl)) : ''}">${iconHtml(stockOf(t))}<span>${esc(nameOf(t))}${chipAmt(t) ? ` <b class="rv-amt">${chipAmt(t)}</b>` : ''}</span></span>`;
const won = (n) => (Number.isFinite(n) ? n.toLocaleString('ko-KR') + '원' : '—');
const plus = (n) => (n > 0 ? '+' : '');
const wonS = (n) => (n == null || n === '' || !Number.isFinite(+n) ? '—' : plus(+n) + (+n).toLocaleString('ko-KR') + '원');
const pctS = (n) => (n == null || n === '' || !Number.isFinite(+n) ? '—' : plus(+n) + (+n).toLocaleString('ko-KR', { maximumFractionDigits: 2 }) + '%');

function monthCells(anchor) {
  const a = fromYmd(anchor);
  const first = new Date(a.getFullYear(), a.getMonth(), 1);
  const last = new Date(a.getFullYear(), a.getMonth() + 1, 0).getDate();
  const cells = [];
  for (let i = 0; i < first.getDay(); i++) cells.push(null);
  for (let d = 1; d <= last; d++) cells.push(ymd(new Date(a.getFullYear(), a.getMonth(), d)));
  while (cells.length % 7) cells.push(null);
  return cells;
}

function paintMonth() {
  const today = todayYmd(), max = MAX_CHIPS();
  const head = `<div class="rv-dow">${DOW.map((w, i) => `<div class="${i === 0 ? 'sun' : i === 6 ? 'sat' : ''}">${w}</div>`).join('')}</div>`;
  const grid = monthCells(pick).map((d) => {
    if (!d) return '<div class="rv-cell is-out"></div>';
    const list = tradesOn(d);
    return `<div class="rv-cell${d === pick ? ' is-pick' : ''}" data-day="${d}">
      <span class="rv-d${d === today ? ' is-today' : ''}">${Number(d.slice(6))}</span>
      ${list.slice(0, max).map(chip).join('')}
      ${list.length > max ? `<span class="rv-more">+${list.length - max}</span>` : ''}</div>`;
  }).join('');
  return head + `<div class="rv-grid">${grid}</div>`;
}

function weekDays() {
  const d = fromYmd(pick);
  const start = addDays(pick, -d.getDay());
  return Array.from({ length: 7 }, (_, i) => addDays(start, i));
}

function paintWeek() {
  const today = todayYmd();
  return `<div class="rv-week">${weekDays().map((d, i) => {
    const list = tradesOn(d);
    return `<div class="rv-wd${d === pick ? ' is-pick' : ''}" data-day="${d}">
      <div class="rv-wd-h"><span class="${i === 0 ? 'sun' : i === 6 ? 'sat' : ''}">${DOW[i]}</span><b class="rv-d${d === today ? ' is-today' : ''}">${Number(d.slice(6))}</b></div>
      <div class="rv-wd-b">${list.map(chip).join('') || '<span class="rv-none">매매 없음</span>'}</div></div>`;
  }).join('')}</div>`;
}

/* 종목 이름은 홈 모달 주소(`./?code=`)로 간다 — 회고 화면에는 종목 모달이 없어 홈으로 넘어가 그 종목 모달이 열린다
   (2026-10-16 · `components/news-list.js` moveRowHtml 과 같은 까닭). 코드가 없는 기록(목록 밖 이름 · 안 적음)은 글자만.
   **줄을 누르면 그 기록을 아래 칸에 다시 불러 이어 쓴다**(2026-10-26 — 빈 칸을 남기고 저장하게 됐으니 나중에 채울 길) */
function paintDay() {
  const list = tradesOn(pick);
  /* 날짜를 누르면 쓰는 칸이 맨 위 — 그날 기록이 있으면 첫 종목을 불러 둔다(「작성하기」 를 누른 뒤만 빈 칸) */
  if (editId === undefined && list[0]) editId = list[0].id;   // 기록이 아직 안 왔으면 undefined 로 두어 온 뒤에 정한다
  const ed = editId ? doc.trades.find((x) => x.id === editId && x.d === pick) : null;
  if (!ed && editId) editId = null;
  const val = (k) => esc(ed && ed[k] != null ? ed[k] : '');
  /* 다른 종목 — 쓰는 칸 아래에 접어 둔다 · 접으면 이름만 · ▸ 를 누르면 차익 · % · 회고 · 수정 · 지우기 */
  const others = list.filter((t) => t.id !== editId);
  const rows = others.map((t) => {
    const open = openIds.has(t.id);
    return `<div class="rv-fold${open ? ' is-open' : ''}">
      <button type="button" class="rv-fold-h" data-fold="${esc(t.id)}" aria-expanded="${open}">
        <span class="rv-chev" aria-hidden="true">${open ? '▾' : '▸'}</span>${iconHtml(stockOf(t))}<span class="rv-nm" data-co="${esc(t.code || '')}">${esc(nameOf(t))}</span>
      </button>
      ${open ? `<div class="rv-fold-b">
        <div class="rv-fold-n"><span class="rv-p ${signClass(t.pnl)}">${wonS(t.pnl)}</span> <span class="rv-q ${signClass(t.pct)}">${pctS(t.pct)}</span>
          <span class="rv-acts">${t.code ? `<a class="rv-act" href="./?code=${esc(t.code)}">종목 보기</a>` : ''}
          <button type="button" class="rv-act" data-edit="${esc(t.id)}">수정</button>
          <button type="button" class="rv-act" data-del="${esc(t.id)}">지우기</button></span></div>
        ${t.why ? `<div class="rv-why">${esc(t.why)}</div>` : ''}
        ${t.qty != null || t.price != null ? `<div class="rv-why">옛 기록 — ${t.side === 'sell' ? '매도' : '매수'}${t.qty != null ? ' · ' + Number(t.qty).toLocaleString('ko-KR') + '주' : ''}${t.price != null ? ' · ' + won(Number(t.price)) : ''}</div>` : ''}
      </div>` : ''}</div>`;
  }).join('');

  /* 날짜 줄 오른쪽 — 작성 · 수정 · 저장 · 삭제(2026-10-26 재권님 「저장하기 왼쪽에 작성하기 버튼 · 수정하기 버튼」 · 2026-11-03 「작성 수정 저장 삭제」 — 이름을 줄여 넷이 한 줄에).
     「그날 회고」 칸은 뺐다 — 회고는 종목마다 쓴다(같은 날 「그날 회고는 필요없을듯 · 종목에 작성된게 있어서」). 적어 둔 글(doc.days)은 지우지 않는다 */
  return `<div class="rv-day-h"><b>${dayLabel(pick)}</b>
      <span class="rv-btns">
        <button class="rv-btn" type="button" id="rv-write">작성</button>
        <button class="rv-btn" type="button" id="rv-edit"${list.length ? '' : ' disabled'}>수정</button>
        <button class="rv-save" type="submit" form="rv-form">저장</button>
        <button class="rv-btn" type="button" id="rv-del"${ed ? '' : ' disabled'}>삭제</button>
      </span></div>
    <form class="rv-form" id="rv-form" autocomplete="off">
      <span class="rv-form-h">${ed ? `쓰는 중 — ${esc(nameOf(ed))}` : '새로 쓰기'}</span>
      <input class="full" id="rv-stock" list="rv-stocks" placeholder="종목 이름 또는 코드" value="${ed ? esc(ed.name || ed.code || '') : ''}" />
      <div class="full rv-legs" id="rv-legs"><div class="rv-leg rv-leg-hd" aria-hidden="true"><span>매수가(원)</span><span>매도가(원)</span><span>수량(주)</span><span></span></div>${(ed && Array.isArray(ed.legs) && ed.legs.length ? ed.legs : [{}]).map(legRow).join('')}
        <button type="button" class="rv-addleg" id="rv-addleg">+ 매매 더하기</button>
        <div class="rv-sum" id="rv-sum"></div></div>
      <div class="rv-unit"><button type="button" class="rv-clr" data-clr data-tip="수익금 · 수익률 · 매매 줄 지우기" aria-label="수익금 지우기">×</button><input id="rv-pnl" data-fmt="int" type="text" inputmode="numeric" placeholder="수익금 · 손해는 −" value="${val('pnl')}" /><span>원</span></div>
      <div class="rv-unit"><button type="button" class="rv-clr" data-clr data-tip="수익금 · 수익률 · 매매 줄 지우기" aria-label="수익률 지우기">×</button><input id="rv-pct" data-fmt="dec" type="text" inputmode="decimal" placeholder="수익률" value="${val('pct')}" /><span>%</span></div>
      <textarea class="full rv-why-in" id="rv-why" placeholder="이 종목 회고 — 잘한 것 · 아쉬운 것 · 다음엔 어떻게">${val('why')}</textarea>
      <span class="rv-hint" id="rv-hint"></span>
    </form>
    ${others.length ? `<div class="rv-others"><div class="rv-others-h">이날 다른 종목 ${others.length}</div>${rows}</div>` : '<div class="rv-others"></div>'}`;
}

/* 매매 한 줄 — 매수가 · 매도가 · 수량(2026-11-03 재권님 「매수가격 매도가격 수량 넣으면 차익과 수익률은 자동으로」).
   1차 · 2차처럼 여러 번이면 줄을 더한다. 셈은 holdings/js/data/trade-costs.js 한 곳 — 세율 · 수수료율도 거기 */
const legRow = (l) => {
  const v = (k) => (l && l[k] != null ? esc(l[k]) : '');
  return `<div class="rv-leg"><input data-k="buy" data-fmt="pos" type="text" inputmode="numeric" placeholder="매수가(원)" value="${v('buy')}" />
    <input data-k="sell" data-fmt="pos" type="text" inputmode="numeric" placeholder="매도가(원)" value="${v('sell')}" />
    <input data-k="qty" data-fmt="pos" type="text" inputmode="numeric" placeholder="수량(주)" value="${v('qty')}" />
    <button type="button" class="rv-rmleg" data-rmleg aria-label="이 매매 줄 지우기">×</button></div>`;
};
/* 숫자 칸은 글 칸이다 — 세 자리마다 쉼표를 찍으려고(2026-11-03 재권님 「소수점 및 금액에 , 있는것도 필요해」). 읽을 때 쉼표를 뗀다 */
const plainNum = (v) => String(v ?? '').replace(/[^\d.\-]/g, '');
const numOf = (v) => { const p = plainNum(v); return p === '' || p === '-' || !Number.isFinite(Number(p)) ? null : Number(p); };
/* 칸 종류 — pos 0 이상 정수(매수가 · 매도가 · 수량) · int 정수(시세차익 · 손해는 −) · dec 소수 둘째 자리까지(퍼센트) */
const fmtNum = (raw, kind) => {
  let p = plainNum(raw);
  const neg = kind !== 'pos' && p.startsWith('-');
  p = p.replace(/-/g, '');
  let [i, f] = p.split('.');
  i = (i || '').replace(/^0+(?=\d)/, '');
  const g = i.replace(/\B(?=(\d{3})+(?!\d))/g, ',');
  return (neg ? '-' : '') + g + (kind === 'dec' && f !== undefined ? '.' + f.slice(0, 2) : '');
};
/* 적는 동안 쉼표를 다시 찍는다 — 커서는 뒤에서 센 자리 그대로 */
const fmtField = (el) => {
  const back = el.value.length - (el.selectionStart ?? el.value.length);
  el.value = fmtNum(el.value, el.dataset.fmt);
  if (document.activeElement === el) { const at = Math.max(0, el.value.length - back); el.setSelectionRange(at, at); }
};
const legsIn = () => [...document.querySelectorAll('#rv-legs .rv-leg:not(.rv-leg-hd)')].map((r) => {
  const g = (k) => numOf(r.querySelector(`[data-k="${k}"]`).value);
  return { el: r, buy: g('buy'), sell: g('sell'), qty: g('qty') };
});
const feeS = (f) => (f == null ? '— (율 미정)' : f.toLocaleString('ko-KR') + '원');
/* 세금 — 코스피는 거래세 · 농특세 둘, 코스닥은 거래세 하나(시장마다 다름 · trade-costs.js). 시장을 모르면 — */
const taxS = (c) => (c.taxes ? c.taxes.map(([n, v]) => `${n} ${v.toLocaleString('ko-KR')}원`).join(' · ') : '세금 — (시장 모름)');
const costLine = (c) => `<span>시세차익 ${wonS(c.gross)} · ${taxS(c)} · 수수료 ${feeS(c.fee)}</span>`;

/* ── 수익금 모아 보기 — 「수익금」 단추가 여는 모달 (2026-11-03 재권님 「창의 비율이 달라지지 않는 상태에서 봐야해 ·
   1일 5일 한달 은 내가 기간 정하면 그 기간안에 수익금과 수익률이 나와야 하고 종목을 소팅할수 있도록」).
   달력 · 쓰는 칸 배치는 건드리지 않는다. 기간 끝은 고른 날(pick) — 1일 · 5일(평일 다섯) · 1달 · 직접(시작 · 끝).
   수익금은 기록의 시세차익(pnl · 매매 줄이 있으면 세금 · 수수료 뺀 값) · 차익이 빈 기록은 빼고 몇 건인지 적는다(없음을 0 으로 세지 않는다).
   수익률은 매수 금액을 아는 기록(매매 줄)만으로 — 수익금 합 ÷ 매수 금액 합. 그런 기록이 없으면 — */
const STAT_PERIODS = [['1d', '1일'], ['5d', '5일'], ['1m', '1달'], ['custom', '직접']];
let stat = { p: '1m', from: '', to: '', sort: 'pnl', dir: -1 };
const isoOf = (y) => `${y.slice(0, 4)}-${y.slice(4, 6)}-${y.slice(6, 8)}`;
const ymdOfIso = (s) => String(s || '').replace(/-/g, '');
function statRange() {
  if (stat.p === 'custom') return [ymdOfIso(stat.from), ymdOfIso(stat.to)];
  const end = pick;
  if (stat.p === '1d') return [end, end];
  if (stat.p === '5d') {
    let d = end, n = fromYmd(d).getDay() % 6 ? 1 : 0;
    while (n < 5) { d = addDays(d, -1); if (fromYmd(d).getDay() % 6) n += 1; }
    return [d, end];
  }
  const e = fromYmd(end), s = new Date(e.getFullYear(), e.getMonth() - 1, e.getDate() + 1);
  return [ymd(s), end];
}
const buyAmtOf = (t) => (Array.isArray(t.legs) ? t.legs.reduce((a, l) => {
  const c = legCost(numOf(l.buy), numOf(l.sell), numOf(l.qty), 'KOSPI');   // 시장은 매수 금액에 안 든다
  return c ? a + c.buyAmt : a; }, 0) : 0);
function tally(list) {
  const p = list.filter((t) => numOf(t.pnl) != null);
  const v = p.map((t) => numOf(t.pnl));
  const known = p.filter((t) => buyAmtOf(t) > 0);
  const kSum = known.reduce((a, t) => a + numOf(t.pnl), 0), kBuy = known.reduce((a, t) => a + buyAmtOf(t), 0);
  return { n: list.length, blank: list.length - p.length, sum: v.length ? v.reduce((a, x) => a + x, 0) : null,
    win: v.filter((x) => x > 0).length, loss: v.filter((x) => x < 0).length,
    pct: kBuy > 0 ? (kSum / kBuy) * 100 : null, pctN: known.length };
}
const pnlB = (v) => `<b class="${v == null ? 'kh-mut' : signClass(v)}">${v == null ? '—' : wonS(v)}</b>`;
const pctB = (v) => `<b class="${v == null ? 'kh-mut' : signClass(v)}">${v == null ? '—' : pctS(+v.toFixed(2))}</b>`;
function statsHtml() {
  const [a, b] = statRange();
  const okRange = /^\d{8}$/.test(a) && /^\d{8}$/.test(b) && a <= b;
  const list = okRange ? doc.trades.filter((t) => t.d >= a && t.d <= b) : [];
  const all = tally(list);
  const by = new Map();
  list.forEach((t) => { const k = t.code || t.name || ''; if (!by.has(k)) by.set(k, []); by.get(k).push(t); });
  const key = { name: (r) => nameOf(r.t), pnl: (r) => r.s.sum, pct: (r) => r.s.pct, n: (r) => r.s.n }[stat.sort];
  const rows = [...by.values()].map((ts) => ({ t: ts[0], s: tally(ts) })).sort((x, y) => {
    const u = key(x), w = key(y);
    if (u == null && w == null) return 0;
    if (u == null) return 1;                       // 빈 값은 늘 아래
    if (w == null) return -1;
    return (typeof u === 'string' ? u.localeCompare(w, 'ko') : u - w) * stat.dir;
  });
  const th = (k, label) => `<button type="button" class="rv-sm-th${stat.sort === k ? ' is-on' : ''}" data-sort="${k}">${label}${stat.sort === k ? (stat.dir < 0 ? ' ▼' : ' ▲') : ''}</button>`;
  return `<div class="rv-sm-per">${STAT_PERIODS.map(([k, l]) => `<button type="button" class="rv-sm-p${stat.p === k ? ' is-on' : ''}" data-per="${k}">${l}</button>`).join('')}
      <span class="rv-sm-range"><input type="date" id="rv-sm-from" value="${okRange || stat.p === 'custom' ? isoOf(a || pick) : ''}" />
      <span>–</span><input type="date" id="rv-sm-to" value="${okRange || stat.p === 'custom' ? isoOf(b || pick) : ''}" /></span></div>
    ${okRange ? '' : '<div class="rv-sm-note">시작일이 끝일보다 뒤입니다 — 기간을 다시 골라 주십시오</div>'}
    <div class="rv-sm-sum">
      <div><span>수익금</span>${pnlB(all.sum)}</div>
      <div><span>수익률</span>${pctB(all.pct)}</div>
      <div><span>기록</span><b>${all.n}</b></div>
      <div><span>이익 · 손해</span><b>${all.win} · ${all.loss}</b></div>
    </div>
    <div class="rv-sm-note rv-sm-act"><span>${all.blank ? `차익 빈 기록 ${all.blank}건은 수익금에서 뺌 · ` : ''}수익률은 매수가 · 수량을 적은 기록 ${all.pctN}건으로 셈</span>
      <button type="button" class="rv-sm-xl" data-export${okRange && list.length ? '' : ' disabled'}>⤓ 엑셀로 내보내기</button></div>
    <div class="rv-sm-tb">
      <div class="rv-sm-row rv-sm-hd">${th('name', '종목')}${th('pnl', '수익금')}${th('pct', '수익률')}${th('n', '건수')}</div>
      ${rows.map(({ t, s }) => `<div class="rv-sm-row"><span class="rv-sm-nm">${iconHtml(stockOf(t))}<span data-co="${esc(t.code || '')}">${esc(nameOf(t))}</span></span>${pnlB(s.sum)}${pctB(s.pct)}<span class="rv-sm-n">${s.n}</span></div>`).join('')
        || '<div class="rv-sm-empty">이 기간에 적은 기록이 없습니다</div>'}
    </div>`;
}
const statSub = () => { const [a, b] = statRange(); return /^\d{8}$/.test(a) && /^\d{8}$/.test(b) ? (a === b ? dayLabel(a) : `${dayLabel(a)} – ${dayLabel(b)}`) : ''; };
/* 엑셀로 내보내기 — 모달에서 고른 기간을 CSV 로(2026-11-03 재권님 「엑셀로 내보내기」 → 그림 「응 그렇게 만들어」).
   매매 줄 하나 = 한 줄 · 매매 줄 없는 기록은 수익금 · 수익률 · 회고만 한 줄. 셈은 trade-costs.js 그대로 · 못 셈은 빈 칸.
   엑셀이 한글을 깨지 않게 맨 앞에 BOM · 칸은 큰따옴표로 감싼다. 글자 색은 CSV 가 못 담는다 */
const MARKET_KO = { KOSPI: '코스피', KOSDAQ: '코스닥' };
function exportCsv() {
  const [a, b] = statRange();
  if (!(/^\d{8}$/.test(a) && /^\d{8}$/.test(b) && a <= b)) return;
  const head = ['날짜', '종목', '시장', '매수가', '매도가', '수량', '시세차익', '거래세', '농특세', '수수료', '수익금', '수익률(%)', '회고'];
  const out = [head];
  const cell = (v) => (v == null ? '' : v);
  doc.trades.filter((t) => t.d >= a && t.d <= b).sort((x, y) => (x.d < y.d ? -1 : x.d > y.d ? 1 : 0)).forEach((t) => {
    const mk = (findStock(t.code) || findStock(t.name) || {}).market;
    const base = [isoOf(t.d), nameOf(t), MARKET_KO[mk] || ''];
    const legs = (Array.isArray(t.legs) ? t.legs : []).filter((l) => l && (l.buy != null || l.sell != null || l.qty != null));
    if (!legs.length) { out.push([...base, '', '', '', '', '', '', '', cell(numOf(t.pnl)), cell(numOf(t.pct)), t.why || '']); return; }
    legs.forEach((l) => {
      const c = legCost(numOf(l.buy), numOf(l.sell), numOf(l.qty), mk);
      const tx = c && c.taxes ? Object.fromEntries(c.taxes) : null;
      out.push([...base, cell(numOf(l.buy)), cell(numOf(l.sell)), cell(numOf(l.qty)), c ? c.gross : '',
        tx ? tx['거래세'] ?? 0 : '', tx ? tx['농특세'] ?? 0 : '', c ? cell(c.fee) : '', c ? cell(c.net) : '',
        c && c.pct != null ? +c.pct.toFixed(2) : '', t.why || '']);
    });
  });
  const csv = '\ufeff' + out.map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(',')).join('\r\n');
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }));
  const el = document.createElement('a');
  el.href = url; el.download = `주식회고_${isoOf(a)}_${isoOf(b)}.csv`;
  document.body.appendChild(el); el.click(); el.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function openStats() {
  const m = openModal({ label: '수익금 모아 보기', width: 720, fade: false, head: { name: '수익금 모아 보기', sub: statSub() } });
  const draw = () => { m.body.innerHTML = `<div class="rv-sm">${statsHtml()}</div>`; m.head?.setSub?.(statSub()); };
  m.body.addEventListener('click', (e) => {
    const per = e.target.closest('[data-per]'), so = e.target.closest('[data-sort]');
    if (e.target.closest('[data-export]')) { exportCsv(); return; }
    if (per) {
      if (per.dataset.per === 'custom') { const [a, b] = statRange(); stat.from = stat.from || isoOf(a); stat.to = stat.to || isoOf(b); }
      stat.p = per.dataset.per; draw();
    } else if (so) {
      const k = so.dataset.sort;
      stat.dir = stat.sort === k ? -stat.dir : (k === 'name' ? 1 : -1); stat.sort = k; draw();
    }
  });
  m.body.addEventListener('change', (e) => {
    if (e.target.id === 'rv-sm-from' || e.target.id === 'rv-sm-to') {
      stat.p = 'custom'; stat.from = $('#rv-sm-from', m.body).value; stat.to = $('#rv-sm-to', m.body).value; draw();
    }
  });
  draw();
}

function paintTitle() {
  const d = fromYmd(pick);
  let t;
  if (view === 'month') t = `${d.getFullYear()}년 ${d.getMonth() + 1}월`;
  else if (view === 'week') { const w = weekDays(); const a = fromYmd(w[0]), b = fromYmd(w[6]); t = `${a.getMonth() + 1}월 ${a.getDate()}일 – ${b.getMonth() + 1 === a.getMonth() + 1 ? '' : (b.getMonth() + 1) + '월 '}${b.getDate()}일`; }
  else t = dayLabel(pick);
  $('#rv-title').textContent = t;
  document.querySelectorAll('#rv-seg [data-view]').forEach((b) => b.classList.toggle('is-on', b.dataset.view === view));
}

function paint() {
  paintTitle();
  $('#rv-cal').innerHTML = view === 'month' ? paintMonth() : view === 'week' ? paintWeek() : '';
  $('#rv-day').innerHTML = paintDay();
  bindDay();
}

/* ── 그날 칸 손잡이 ── */
function findStock(text) {
  const q = String(text || '').trim();
  if (!q) return null;
  return stocks.find((s) => s.code === q) || stocks.find((s) => s.name === q)
    || stocks.find((s) => `${s.name} (${s.code})` === q) || null;
}

function bindDay() {
  const form = $('#rv-form');
  if (!form) return;
  const stockIn = $('#rv-stock'), hint = $('#rv-hint');
  /* 저장 — 날짜 줄의 「저장하기」(form="rv-form"). **빈 칸이 있어도 남긴다**(2026-10-26 재권님 「다 작성하지 않아도 저장되도록」).
     안 남기는 것은 기록 칸 넷(종목 · 차익 · 퍼센트 · 회고)이 다 빈 새 기록 하나다.
     목록에 없는 이름은 코드 없이 이름 그대로 둔다 · 빈 차익 · 퍼센트는 null(화면에 —).
     옛 기록의 매수 · 매도 · 수량 · 가격 칸은 지우지 않는다 — 펼친 줄 아래 「옛 기록」 으로 보인다 */
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const raw = stockIn.value.trim();
    const pnlRaw = $('#rv-pnl').value, pctRaw = $('#rv-pct').value, why = $('#rv-why').value.trim();
    if (!raw && pnlRaw === '' && pctRaw === '' && !why && !editId && !legsIn().some((l) => l.buy != null || l.sell != null || l.qty != null)) {
      hint.textContent = '적은 것이 없어 저장할 것이 없습니다';
      return;
    }
    const s = findStock(raw) || (/^\d{6}$/.test(raw) ? { code: raw, name: raw } : { code: '', name: raw });
    const num = numOf;
    const legs = legsIn().filter((l) => l.buy != null || l.sell != null || l.qty != null).map(({ buy, sell, qty }) => ({ buy, sell, qty }));
    const rec = { code: s.code, name: s.name, pnl: num(pnlRaw), pct: num(pctRaw), why, legs };
    const old = editId && doc.trades.find((x) => x.id === editId);
    if (old) Object.assign(old, rec, { at: new Date().toISOString() });
    else {
      const id = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
      doc.trades.push({ id, d: pick, ...rec, at: new Date().toISOString() });
      editId = id;                       // 저장한 것을 쓰는 칸에 그대로 둔다
    }
    store.save();
    paint();
  });
  form.querySelectorAll('[data-fmt]').forEach((el) => { el.value = fmtNum(el.value, el.dataset.fmt); });
  form.addEventListener('input', (e) => { if (e.target.dataset && e.target.dataset.fmt) fmtField(e.target); }, true);
  /* 시세차익 · 퍼센트 칸 글씨 색 — 적는 대로 오름 빨강 · 내림 파랑 · 0 · 빈 칸은 색 없음(2026-10-26 재권님 「마이너스일때와 플러스일때 컬러도 자동」).
     셈은 sign.js 한 곳(「오르내림 숫자의 글씨 색은 한 셈이다」) */
  ['#rv-pnl', '#rv-pct'].forEach((sel) => {
    const el = $(sel);
    const tint = () => { el.classList.remove('kh-up', 'kh-down', 'kh-flat', 'kh-mut'); if (numOf(el.value) != null) el.classList.add(signClass(numOf(el.value))); };
    el.addEventListener('input', tint);
    el.addEventListener('rv-calc', tint);
    tint();
  });
  /* 매매 줄 → 줄마다 순차익 · 수익률, 합계는 시세차익 · 퍼센트 칸에 넣고 잠근다(손으로 고치면 셈과 갈려서).
     세 칸이 다 찬 줄이 없으면 두 칸은 전처럼 손으로 적는다 — 옛 기록 · 매매 줄 없이 적는 날 */
  const recalc = () => {
    const rows = legsIn();
    const market = findStock($('#rv-stock').value)?.market;
    /* 셈은 줄마다 하고 보이는 것은 맨 아래 한 줄뿐(2026-11-03 재권님 「사이에 글은 필요없고 밑에만」) */
    const costs = rows.map((r) => legCost(r.buy, r.sell, r.qty, market));
    const t = sumCosts(costs), pnl = $('#rv-pnl'), pct = $('#rv-pct'), sum = $('#rv-sum');
    /* 시장을 몰라 세금을 못 셌으면 수익금 · 수익률을 내지 않고 두 칸도 잠그지 않는다 — 세금 빠진 값이 확정값처럼 저장되지 않게 */
    const ok = t && t.net != null;
    sum.innerHTML = !t ? '' : ok ? `${costs.filter(Boolean).length > 1 ? '합계 ' : ''}<b class="${signClass(t.net)}">${wonS(t.net)}</b> <b class="${signClass(t.pct)}">${pctS(+t.pct.toFixed(2))}</b>
      ${costLine(t)}` : `<b class="kh-mut">수익금 · 수익률 셈 못 함 — 종목의 시장을 몰라 세금을 못 셈</b> ${costLine(t)}`;
    pnl.readOnly = pct.readOnly = !!ok;
    for (const el of [pnl, pct]) { if (ok) el.dataset.tip = '매매 줄에서 셈한 값(세금 · 수수료 뺀 것)'; else delete el.dataset.tip; }
    /* 셈으로 채운 값은 표시를 달아 두고, 셈이 없어지면(줄을 비움 · 시장 모름) 지운다 — 남겨 두면 손으로 적은 값처럼 저장된다(2026-11-03 qa 검수) */
    if (ok) { pnl.value = fmtNum(String(t.net), 'int'); pct.value = fmtNum(t.pct.toFixed(2), 'dec'); pnl.dataset.auto = pct.dataset.auto = '1'; }
    else if (pnl.dataset.auto) { pnl.value = pct.value = ''; delete pnl.dataset.auto; delete pct.dataset.auto; }
    [pnl, pct].forEach((el) => el.dispatchEvent(new Event('rv-calc')));
    rows.forEach((r, i) => { r.el.querySelector('[data-rmleg]').hidden = rows.length < 2 && i === 0; });
  };
  const legsBox = $('#rv-legs');
  legsBox.addEventListener('input', recalc);
  $('#rv-stock').addEventListener('input', recalc);
  legsBox.addEventListener('click', (e) => {
    if (e.target.closest('#rv-addleg')) { $('#rv-addleg').insertAdjacentHTML('beforebegin', legRow({})); recalc(); [...legsBox.querySelectorAll('.rv-leg:not(.rv-leg-hd)')].pop()?.querySelector('[data-k="buy"]').focus(); }
    const rm = e.target.closest('[data-rmleg]');
    if (rm) { rm.closest('.rv-leg').remove(); if (!legsBox.querySelector('.rv-leg:not(.rv-leg-hd)')) $('#rv-addleg').insertAdjacentHTML('beforebegin', legRow({})); recalc(); }
  });
  recalc();
  /* × — 수익금 · 수익률 · 매매 줄을 한 번에 비운다(2026-11-03 재권님 「수익금에 작성한거 지우는것도 필요해」).
     셈으로 채운 값은 매매 줄이 남아 있으면 다시 차므로 줄까지 비운다 · 저장은 「저장하기」 를 눌러야 된다 */
  form.querySelectorAll('[data-clr]').forEach((b) => b.addEventListener('click', (e) => {
    e.preventDefault();
    legsBox.querySelectorAll('.rv-leg:not(.rv-leg-hd)').forEach((r) => r.remove());
    $('#rv-addleg').insertAdjacentHTML('beforebegin', legRow({}));
    const pnl = $('#rv-pnl'), pct = $('#rv-pct');
    pnl.value = pct.value = ''; delete pnl.dataset.auto; delete pct.dataset.auto;
    recalc();
    hint.textContent = '수익금 · 수익률 · 매매 줄을 비웠습니다 — 「저장」 을 누르면 저장됩니다';
  }));
  /* 작성하기 — 빈 칸으로 새 종목 · 수정하기 — 쓰는 칸이 비어 있으면 그날 첫 종목을 불러 온다 */
  $('#rv-write').addEventListener('click', () => { editId = null; paint(); $('#rv-stock').focus(); });
  $('#rv-edit').addEventListener('click', () => {
    if (!editId) { const t = tradesOn(pick)[0]; if (!t) return; editId = t.id; paint(); }
    $('#rv-why').focus();
  });
  $('#rv-day').querySelectorAll('[data-fold]').forEach((b) => b.addEventListener('click', () => {
    const id = b.dataset.fold;
    if (openIds.has(id)) openIds.delete(id); else openIds.add(id);
    paint();
  }));
  $('#rv-day').querySelectorAll('[data-edit]').forEach((b) => b.addEventListener('click', () => {
    editId = b.dataset.edit; openIds.delete(editId); paint(); $('#rv-why').focus();
  }));
  /* 삭제 — 쓰는 칸에 불러 둔 기록을 지운다(2026-11-03 재권님 「작성 수정 저장 삭제 요렇게 버튼이 있어야해」) ·
     새로 쓰는 중이면 지울 것이 없어 흐리다 · 묻고 지운다(아래 줄의 「지우기」 와 같은 길) */
  $('#rv-del').addEventListener('click', () => {
    const t = editId && doc.trades.find((x) => x.id === editId);
    if (!t || !window.confirm(`${nameOf(t)} 기록을 지울까요?`)) return;
    doc.trades = doc.trades.filter((x) => x.id !== t.id);
    openIds.delete(t.id);
    editId = undefined;                // 남은 기록이 있으면 그 첫 종목을 불러 둔다
    store.save();
    paint();
  });
  $('#rv-day').querySelectorAll('[data-del]').forEach((b) => b.addEventListener('click', () => {
    const t = doc.trades.find((x) => x.id === b.dataset.del);
    if (!t || !window.confirm(`${nameOf(t)} 기록을 지울까요?`)) return;
    doc.trades = doc.trades.filter((x) => x.id !== t.id);
    openIds.delete(t.id);
    store.save();
    paint();
  }));
}

/* 그날 회고 칸은 2026-10-26 에 뺐다 — 적어 둔 글(doc.days)은 문서에 그대로 둔다(지우지 않는다) */

/* ── 머리줄 · 달력 손잡이(한 번만) ── */
function dayChanged() { editId = undefined; openIds.clear(); }
function move(dir) {
  dayChanged();
  if (view === 'month') { const d = fromYmd(pick); pick = ymd(new Date(d.getFullYear(), d.getMonth() + dir, 1)); }
  else pick = addDays(pick, view === 'week' ? 7 * dir : dir);
  keepView(); paint();
}
document.querySelectorAll('[data-move]').forEach((b) => b.addEventListener('click', () => move(Number(b.dataset.move))));
$('#rv-stats-open').addEventListener('click', openStats);
$('#rv-seg').addEventListener('click', (e) => {
  const b = e.target.closest('[data-view]');
  if (!b || b.dataset.view === view) return;
  view = b.dataset.view; keepView(); paint();
});
$('#rv-cal').addEventListener('click', (e) => {
  const c = e.target.closest('[data-day]');
  if (!c) return;
  if (c.dataset.day !== pick) dayChanged();
  pick = c.dataset.day; keepView(); paint();
  /* 폰은 그날 칸이 달력 아래라 눌러도 안 보일 수 있다 — 그 칸으로 내린다 */
  if (!matchMedia('(min-width: 701px)').matches) $('#rv-day').scrollIntoView({ behavior: 'smooth', block: 'start' });
});
addEventListener('resize', () => { if (view === 'month') $('#rv-cal').innerHTML = paintMonth(); });

/* ── 시작 ── */
try { const kept = JSON.parse(localStorage.getItem(LS_KEY) || 'null'); if (kept) doc = normalize(kept); } catch { /* 처음 */ }
paint();
store.load();

(async () => {
  const seen = new Set();
  /* market — 세금이 시장마다 달라서 함께 든다(코스피 · 코스닥 · 2026-11-03) */
  /* 관심종목 줄에는 market 이 없는 것이 있다 — 뒤 출처(universe)가 같은 코드의 시장을 알면 채운다(2026-11-03 개념정의 검수) */
  const add = (code, name, market) => {
    if (!code || !name) return;
    if (seen.has(code)) { const o = stocks.find((x) => x.code === code); if (o && !o.market && market) o.market = market; return; }
    seen.add(code); stocks.push({ code, name, market });
  };
  WATCHLIST.forEach((s) => add(s.code, s.name, s.market));
  try {
    const r = await apiFetch('/api/dart/universe', { cache: 'no-store' });
    const j = r ? await r.json() : null;
    ((j && j.data) || []).forEach((x) => add(x.code, x.name, x.market));
  } catch { /* 관심종목만으로 간다 */ }
  $('#rv-stocks').innerHTML = stocks.map((s) => `<option value="${esc(s.name)}">${esc(s.code)}</option>`).join('');
  $('#rv-legs')?.dispatchEvent(new Event('input'));   // 목록이 늦게 오면 시장을 알고 다시 셈한다
})();
