// 투자 전략 「룰」 · 「종목」 탭 정의 글 (2026-12-03 재권님 「단타 창의 룰.장외 쪽을 종목 룰 로 둘로 나누고 룰을 잘 거기에 구축해서 거기를 바탕으로 코딩하게끔」 →
//   「종목 과 룰 로 둘로 나눈다야. 종목은 단타에 관련된 정보들 룰은 1~3번들」 · 「룰 안에다가 넣어줘」 · 「룰텝의 정의 글에다가 내가 수정할수 있게 하고 저장한다」 → 안에 「응」)
//   · 글은 서버 GET /api/board/rule-text 한 곳(저장본 → 없으면 기본 글 파일 data/dt30-rule-text.json · 개념정의 · 개발1) — 화면은 파일을 직접 안 읽는다
//   · 고쳐 저장은 PUT /api/board/rule-text {data:{rule:{id:[줄…]}, stock:{…}}, updatedAt} — 보낸 칸만 · body null 이면 기본 글로 · 409 남이 먼저 씀 · 400 꼴 틀림
//   · 글 안 {set.키} 는 지금 칸 값으로 채워 ( ) 안에 보인다 — 룰 문서 rules.dt30.set → 없으면 서버 chip-rules meta.sellDef(기본) → 그것도 없으면 ( ) 그대로(0 · 빈칸으로 안 바꿈)
//   · 셈 · 문턱 숫자를 이 파일에 박지 않는다 — 글은 서버 · 값은 룰 문서
const API = '/api/board/rule-text';
const DOC = '/api/board/doc/strategy-rules';
const CR = '/api/kis/chip-rules';
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
// 고르기 칸 값 → 화면 단추 이름(단타 판 룰 탭 단추 글과 같은 말 · strategy-dt30.js 의 그 단추) — 모르는 값은 그대로
const VAL = {
  chipSeen: { first: '처음 붙은 때', last: '마지막에 붙은 때', avg: '붙음이 많을 때만' },
  chipSeenAt: { first: '처음', mean: '평균' },
  buySession: { pre: '프리장', reg: '정규장' },
  ordBy: { srv: '지금', riseCap: '초반상승 + 가벼운 시총' },
  buyWhen: { fix: '확정', arrive: '들어온 때' },   // 사는 방식(개발1 rules.dt30.set.buyWhen · 확정 N분 / 들어온 때 + arriveMin) — 단추가 생기면 그 글자로 맞춤
};
const S = { data: null, meta: null, set: {}, def: {}, edit: '', fail: '', draft: null };   // draft — 저장 못 한 고친 글 {key, text, msg} · 다시 그려도 안 잃게(qa 12-03 409)

const valOf = (k) => {
  const v = S.set[k] !== undefined && S.set[k] !== null && S.set[k] !== '' ? S.set[k] : S.def[k];
  if (v === undefined || v === null || v === '') return '( )';
  if (v === true) return '(켬)';
  if (v === false) return '(끔)';
  if (Array.isArray(v)) return `(${v.length ? v.join(' · ') : '없음'})`;
  const m = VAL[k] && VAL[k][String(v)];
  return `(${m || String(v)})`;
};
const fill = (line) => esc(line).replace(/\(?\{set\.([A-Za-z0-9_]+)\}\)?/g, (_, k) => `<b class="rt-v">${esc(valOf(k))}</b>`).replace(/\(?\{[^}]*\}\)?/g, '<b class="rt-v">( )</b>');   // 글이 이미 ( ) 로 감쌌으면 괄호를 한 겹만
const srcTxt = (s) => (s === 'doc' ? '저장본' : s === 'default' ? '기본 글' : '글 없음');

// 한눈에 보이게(재권님 「좀더 정리해서 한눈에 보이게」 12-03) — 줄 머리 「무엇:」 은 굵게 · 말씀 출처 · 「지금 코드는 아직 …」 같은 덧말 괄호는 작고 흐리게(글은 그대로 · 모양만)
const NOTE = /재권님|^지금 (코드|표|화면)|qa |카드|못 찾음/;   // 덧말 — 말씀 출처 · 「지금 코드 · 표 · 화면은 아직 …」 · 어느 카드 몫 · 못 찾음(qa 12-03 「지금 화면」 덧)
function fmt(line) {
  const t = String(line ?? ''); let out = '', buf = '', depth = 0, grp = '';
  const flush = () => { if (buf) { out += fill(buf); buf = ''; } };
  for (const ch of t) {
    if (depth === 0 && ch === '(') { flush(); depth = 1; grp = '('; continue; }
    if (depth > 0) { grp += ch; if (ch === '(') depth += 1; else if (ch === ')') { depth -= 1; if (!depth) { const inner = grp.slice(1, -1); out += NOTE.test(inner) ? `<span class="rt-note">${fill(grp)}</span>` : fill(grp); grp = ''; } } continue; }
    buf += ch;
  }
  flush(); if (grp) out += fill(grp);
  return out.replace(/^([^:<(]{1,16}):\s/, '<b class="rt-k">$1</b> ');
}
function card(side, x) {
  const id = String(x.id || ''), on = S.edit === `${side}:${id}`;
  const body = Array.isArray(x.body) ? x.body : null;
  const [t1, ...t2] = String(x.title || id).split(' — ');
  const btn = S.fail === 'api' ? '' : `<button type="button" class="rt-ed" data-side="${side}" data-id="${esc(id)}">${on ? '그만' : '고치기'}</button>`;
  const head = `<div class="rt-l"><span class="rt-no">${x.no != null ? esc(x.no) : '·'}</span><div class="rt-t"><b>${esc(t1)}</b>${t2.length ? `<small>${esc(t2.join(' — '))}</small>` : ''}<span class="rt-src">${srcTxt(x.source)} ${btn}</span></div></div>`;
  if (on) return `<div class="st-card rt-card">${head}<div class="rt-r"><textarea class="rt-ta" rows="${Math.max(4, (body || []).length + 2)}" aria-label="${esc(x.title || id)} 글 — 한 줄이 한 문장">${esc(S.draft && S.draft.key === `${side}:${id}` ? S.draft.text : (body || []).join('\n'))}</textarea>
    <div class="rt-bar"><button type="button" class="rl-go rt-sv" data-side="${side}" data-id="${esc(id)}">저장</button>${x.source === 'doc' ? `<button type="button" class="rl-go rt-df" data-side="${side}" data-id="${esc(id)}">기본 글로 되돌리기</button>` : ''}<span class="st-cap rt-msg">${S.draft && S.draft.key === `${side}:${id}` ? esc(S.draft.msg) : ''}</span></div>
    <div class="st-cap">{set.키} 는 지금 칸 값으로 채워 보이는 자리 — 그대로 두십시오</div></div></div>`;
  return `<div class="st-card rt-card">${head}<div class="rt-r">${body ? `<ul class="rt-ul">${body.map((l) => `<li>${fmt(l)}</li>`).join('')}</ul>` : '<div class="st-err">글 없음</div>'}</div></div>`;
}
const stack = (side, xs) => xs.map((x) => card(side, x)).join('<div class="rt-up" aria-hidden="true">↑ 아래를 바탕으로</div>');

function paint() {
  const R = document.getElementById('rt-rule'), K = document.getElementById('rt-stock'), M = document.getElementById('rt-meta');
  if (!R || !K) return;
  if (!S.data) {
    const t = S.fail === 'api' ? '글 없음 — 정의 글 서버 길이 아직 이 서버에 없음(개발1 카드 · 개발 서버에 오면 저절로 보임)' : S.fail ? `글 없음 — 못 받음(${S.fail})` : '받는 중…';
    R.innerHTML = `<div class="st-card"><div class="st-err">${esc(t)}</div></div>`; K.innerHTML = '';
    if (M) M.textContent = ''; return;
  }
  // 아래에서 위로 쌓는다 — 바탕(1 쌓이는 정보 · 서버)이 맨 아래 · 그 위에 그것을 바탕으로 한 칩 · 조건 · 사고팔기(재권님 「서버가 기본이니 밑에 있어야 하고 그다음이 그걸 바탕으로 한 칩 이렇게 순서를 해줘」 12-03) — 서버가 내준 차례를 뒤집기만
  const rule = (Array.isArray(S.data.rule) ? S.data.rule : []).slice().reverse(), stock = (Array.isArray(S.data.stock) ? S.data.stock : []).slice().reverse();
  R.innerHTML = rule.length ? stack('rule', rule) : '<div class="st-card"><div class="st-err">글 없음</div></div>';
  K.innerHTML = stock.length ? `<details class="rt-fold"><summary>이 탭의 정의 글 — ${stock.map((x) => esc(x.title || x.id)).join(' · ')}</summary><div class="rt-grid">${stack('stock', stock)}</div></details>` : '';
  const mt = S.meta || {};
  if (M) M.textContent = `정의 글 — 서버가 내준 글(저장본이 없으면 기본 글${mt.ver ? ` ${mt.ver}` : ''})${mt.updatedAt ? ` · 룰 문서 ${mt.updatedAt}` : ''} · 괄호 안 값은 지금 칸 값`;
}

async function getJ(u) { const r = await fetch(u, { cache: 'no-store' }); return { r, j: r.ok ? await r.json() : null }; }
async function load() {
  try {
    const [a, b, c] = await Promise.all([getJ(API), getJ(DOC).catch(() => ({})), getJ(CR).catch(() => ({}))]);
    const set = b.j && b.j.data && b.j.data.rules && b.j.data.rules.dt30 && b.j.data.rules.dt30.set; S.set = set && typeof set === 'object' ? set : {};
    const sd = c.j && c.j.meta && c.j.meta.sellDef; S.def = sd && typeof sd === 'object' ? sd : {};
    if (a.r.status === 404) { S.data = null; S.fail = 'api'; }
    else if (a.j && a.j.ok && a.j.data) { S.data = a.j.data; S.meta = a.j.meta || {}; S.fail = ''; }
    else { S.data = null; S.fail = a.j && a.j.ok ? '' : `응답 ${a.r.status}`; }
  } catch (e) { S.data = null; S.fail = '연결 안 됨'; }
  paint();
}

async function save(side, id, lines, btn) {
  const msg = btn.closest('.rt-card').querySelector('.rt-msg');
  msg.textContent = '저장 중…';
  try {
    const r = await fetch(API, { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ data: { [side]: { [id]: lines } }, updatedAt: (S.meta || {}).updatedAt ?? null }) });
    if (r.status === 409) { const ta = btn.closest('.rt-card').querySelector('.rt-ta'); S.draft = { key: `${side}:${id}`, text: ta ? ta.value : '', msg: '저장 못 함 — 그 사이 다른 곳에서 먼저 저장했습니다. 고치시던 글은 그대로 두었습니다 — 다시 「저장」 하면 지금 글로 덮습니다' }; await load(); return; }
    if (!r.ok) { msg.textContent = `저장 못 함 — 응답 ${r.status}${r.status === 400 ? '(글 꼴이 틀림)' : ''}`; return; }
    S.edit = ''; S.draft = null; await load();
  } catch (e) { msg.textContent = '저장 못 함 — 연결 안 됨'; }
}

document.addEventListener('click', (e) => {
  const ed = e.target.closest('.rt-ed'); if (ed) { const k = `${ed.dataset.side}:${ed.dataset.id}`; S.edit = S.edit === k ? '' : k; S.draft = null; paint(); return; }
  const sv = e.target.closest('.rt-sv');
  if (sv) { const ta = sv.closest('.rt-card').querySelector('.rt-ta'); const lines = ta.value.split('\n').map((l) => l.trim()).filter(Boolean); save(sv.dataset.side, sv.dataset.id, lines, sv); return; }
  const df = e.target.closest('.rt-df'); if (df) save(df.dataset.side, df.dataset.id, null, df);
});

load();
