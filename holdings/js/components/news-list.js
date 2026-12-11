/* ==========================================================================
   뉴스 목록 그리기

   첫 화면 사이드 칸과 뉴스 모달이 같은 것을 쓴다. 전에는 `home.js` 안에
   인라인으로, `news.js` 에 또 따로 있어서 **같은 데이터를 두 벌 그리고
   있었다.** 한 곳에 모은다 (CLAUDE.md 「같은 값은 한 곳에만 둔다」).

   ── 모달이 원본이고 사이드 칸은 덜어낸 일부다 ──

   받아오는 것은 같고 **보이는 밀도만 다르다.**

       full     주제 · 매체 · 시각 · 제목        모달
       compact  주제 · 제목                      사이드 칸

   그래서 `rowHtml` 하나에 `compact` 를 넘긴다. 마크업을 둘로 두면
   새 항목이 생길 때 한쪽만 고치게 된다.

   ── 무엇을 받나 ──

       /api/news/issues   시장 이슈만          가볍다. 사이드 칸이 쓴다
       /api/news/feed     이슈 + 종목 움직임    모달이 쓴다

   **받는 것은 부르는 쪽이 정한다.** 모달이 닫혀 있을 때까지 무거운 쪽을
   받으면 KIS 를 겹쳐 부르게 된다 (CLAUDE.md 모달 룰 ④ — 멈추지 말고 늦춘다).
   서버가 `issues` · `moves` 를 따로 캐시하므로(server/news.py 의 `_cached`)
   둘을 다 불러도 외부를 두 번 치지는 않는다.
   ========================================================================== */

import { apiFetch } from '../data/api.js';
import { patchRows } from '../utils/reconcile.js';

function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"]/g,
    c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
}

/* 2026-09-21T14:58:04+09:00 → 14:58 */
function hhmm(iso) {
  if (!iso) return '';
  const m = /T(\d{2}):(\d{2})/.exec(iso);
  return m ? `${m[1]}:${m[2]}` : '';
}

/* 주제어마다 색을 달리한다. 이름은 news.css 의 `.kh-nw-topic.is-*` 에 있다. */
const TOPIC_CLASS = {
  rate: 'rate', fx: 'rate', price: 'price', policy: 'policy',
  corp: 'corp', global: 'global',
};
function topicClass(id) {
  return TOPIC_CLASS[id] || 'etc';
}

/**
 * 뉴스 한 줄.
 * @param {object}  x          서버가 준 항목
 * @param {boolean} compact    사이드 칸이면 true — 매체·시각을 뺀다
 */
export function rowHtml(x, compact = false) {
  const topic = `<i class="kh-nw-topic is-${esc(topicClass(x.topic))}">${esc(x.topicLabel || '')}</i>`;
  if (compact) {
    return `<a class="kh-side-news-i" href="${esc(x.link)}" target="_blank" rel="noopener">
      ${topic}<span>${esc(x.title)}</span>
    </a>`;
  }
  return `<a class="kh-nw-i" href="${esc(x.link)}" target="_blank" rel="noopener">
    <span class="kh-nw-i-top">
      ${topic}
      <i class="kh-nw-src">${esc(x.source || '')}</i>
      <i class="kh-nw-at kh-num">${esc(hhmm(x.at))}</i>
    </span>
    <span class="kh-nw-i-t">${esc(x.title)}</span>
  </a>`;
}

/* 종목이 붙은 뉴스. 누르면 그 종목으로 간다 — 링크가 없는 자료라 그렇다.
   주소는 **홈 모달**(`./?code=`)이다 — 옛 종목 화면(stock.html)으로 페이지째 넘어가 「이창은 뭐지」 가 됐다
   (2026-10-16 재권님 「그렇게 해」). 홈은 `data-code` 를 가로채 페이지를 안 넘기고 모달을 연다(home.js). */
export function moveRowHtml(x, watch = null) {
  const s = x.stocks || [];
  const first = s[0] || {};
  const more = s.length > 1 ? `<i class="kh-nw-more">외 ${s.length - 1}</i>` : '';
  const mine = watch && s.some(v => watch.has(v.code));
  return `<a class="kh-nw-i ${mine ? 'is-mine' : ''}" data-code="${esc(first.code)}" href="./?code=${esc(first.code)}">
    <span class="kh-nw-i-top">
      <i class="kh-nw-topic">${esc(x.market || '')}</i>
      <i class="kh-nw-stock" data-co="${esc(first.code)}">${esc(first.name)}</i>${more}
      <i class="kh-nw-at kh-num">${esc(hhmm(x.at))}</i>
    </span>
    <span class="kh-nw-i-t">${esc(x.title)}</span>
  </a>`;
}

/* 못 받았을 때와 받았는데 없을 때를 가른다 (CLAUDE.md 데이터 규칙).
   그래야 연결이 안 된 건지 뉴스가 없는 건지 알 수 있다. */
function emptyHtml(kind, compact) {
  const t = kind === 'fail' ? '뉴스를 불러오지 못했습니다' : '받은 뉴스가 없습니다';
  const s = kind === 'fail' ? '중계 서버가 꺼져 있거나 인증키가 없습니다'
                            : '경제지에 새 기사가 올라오면 채워집니다';
  if (compact) return `<div class="kh-sched-i kh-mut">${t}</div>`;
  return `<div class="kh-soon"><div class="kh-soon-t">${t}</div>
    <div class="kh-soon-s">${s}</div></div>`;
}

/** 시장 이슈만 받는다. 사이드 칸이 쓴다. 못 받으면 null. */
export async function fetchIssues() {
  try {
    const r = await apiFetch('/api/news/issues', { cache: 'no-store' });
    if (!r) return null;                 // 로그인이 풀렸다
    const j = await r.json();
    if (j && j.ok && Array.isArray(j.data)) return j.data;
  } catch { /* 아래에서 못 받았다고 적는다 */ }
  return null;
}

/** 서버가 쌓아 둔 기사(같은 사건 묶음) — 홈 오른쪽 뉴스 칸이 쓴다. 못 받으면 null.
 *  (2026-11-07 홈 8 · 재권님 「응」 — 뉴스 네 곳 중 이 칸은 서버 저장본 하나만 읽는다. 모양은 issues 와 같고 group · more · others 가 더 있다) */
export async function fetchStored() {
  try {
    const r = await apiFetch('/api/news/stored', { cache: 'no-store' });
    if (!r) return null;
    const j = await r.json();
    if (j && j.ok && Array.isArray(j.data)) return j.data;
  } catch { /* 아래에서 못 받았다고 적는다 */ }
  return null;
}

/* 마지막으로 받아 둔 feed. **모달이 열릴 때 즉시 꺼내 쓴다.**
 *
 * 왜 들고 있나 — `moves`(종목 뉴스)는 서버가 KIS 를 두 시장에 나눠 물어야
 * 해서 캐시가 식으면 0.2~1초가 걸린다 (2026-10-01 실측). 모달이 그때 열리면
 * **그 시간 내내 빈 칸**이다. 사이드 칸이 이미 주기마다 받고 있으므로
 * 그것을 쥐고 있으면 **KIS 를 한 번도 더 부르지 않고** 즉시 그릴 수 있다.
 *
 * 묵은 값을 보여주고 끝내지 않는다 — 모달은 이것으로 먼저 그린 **뒤**
 * 새로 받아 다시 그린다. 그래서 「미리 받아 둔다」 와 「최신을 본다」 가
 * 둘 다 된다.
 *
 * ⚠️ **이것은 캐시가 아니라 손에 든 것이다.** 유효기간을 두지 않는다 —
 * 두면 그 숫자가 화면에 박힌 주기가 되고, 서버가 정하는 것과 갈린다
 * (CLAUDE.md 「캐시·주기·한도 값을 화면에 박지 않는다」). 묵었는지는
 * 받은 시각으로 부르는 쪽이 본다. */
let _lastFeed = null;
let _lastFeedAt = 0;

/** 받아 둔 feed. 한 번도 못 받았으면 `null`.
 *  @returns {{data: object, at: number}|null} `at` 은 받은 시각(ms) */
export function lastFeed() {
  return _lastFeed ? { data: _lastFeed, at: _lastFeedAt } : null;
}

/** 이슈 + 종목 움직임. 모달이 쓴다. 못 받으면 null. */
export async function fetchFeed() {
  try {
    const r = await apiFetch('/api/news/feed', { cache: 'no-store' });
    if (!r) return null;
    const j = await r.json();
    if (j && j.ok && j.data) {
      /* 받은 것은 쥐고 있는다. **실패했을 때 덮지 않는다** — 옛것이라도
         손에 있는 편이 빈 칸보다 낫다 */
      _lastFeed = j.data;
      _lastFeedAt = Date.now();
      return j.data;
    }
  } catch { /* 위와 같다 */ }
  return null;
}

/** 기다리는 중이라고 적는다.
 *
 * 공시 칸은 `mountDisclosures` 가 이것을 하는데 뉴스 칸에는 없어서
 * **0.2~1초 동안 아무 말 없이 비어 있었다** (2026-10-01 실측). 같은 1초라도
 * 적혀 있으면 멈춘 것으로 안 보인다.
 *
 * 받아 둔 것이 있을 때는 부르지 않는다 — 갱신마다 깜빡이게 된다. */
export function paintLoading(host, { compact = false } = {}) {
  if (!host) return;
  if (compact) { host.innerHTML = `<div class="kh-sched-i kh-mut">불러오는 중</div>`; return; }
  host.innerHTML = `<div class="kh-soon"><div class="kh-soon-t">불러오는 중</div></div>`;
}

/**
 * 받아둔 줄을 host 에 그린다.
 *   rows    null 이면 「못 받았다」, 빈 배열이면 「없다」
 *   limit   0 이면 전부 — 모달이 그렇게 부른다
 */
export function paintIssues(host, rows, { compact = false, limit = 0 } = {}) {
  if (!host) return;
  if (rows === null) { host.innerHTML = emptyHtml('fail', compact); return; }
  if (!rows.length)  { host.innerHTML = emptyHtml('none', compact); return; }
  const show = limit > 0 ? rows.slice(0, limit) : rows;
  /* **끼워 넣는다** — 기사 한 건이 들어와도 있던 줄은 그대로 둔다 (2026-10-02).
     통째로 다시 그리면 굴려 둔 자리가 맨 위로 돌아간다 */
  patchRows(host, show, { key: (x) => x.link, html: (x) => rowHtml(x, compact) });
}
