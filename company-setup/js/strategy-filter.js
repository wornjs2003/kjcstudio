// 투자 전략 하위 탭 · 필터 — 등락 상위 종목에 어느 필터가 걸렸나를 필터별 합계 · 날짜별로 그린다
//   · 값은 서버 한 곳 — GET /api/kis/day-top/filters (server/day_top.py) · 셈(배 · 적중 · 다음 날)은 서버가 하고 화면은 그린다
//     data { filters[{name,top,all,topRate,allRate,lift,hit,nextAvg,nextUp,days}], days[{day,universe,filters{이름:{top,all,next}}}] } · meta { saveAt, minCapEok, topN }
//   · 탭을 처음 열 때 한 번 받는다 — 쌓기는 평일 하루 한 번(meta.saveAt)이라 다시 묻는 주기는 없다
//   · 탭 넘기기 · 주소 꼬리(#filter)는 strategy-log.js 한 곳이 한다 — 여기는 그리기만
import { signClass, NUM } from '/assets/js/sign.js';   // 오르내림 글씨 색 — 셈은 sign.js 한 곳

const API = '/api/kis/day-top/filters';
const $ = (id) => document.getElementById(id);
const esc = (t) => String(t ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const num = (v, k = 1) => (v == null || !Number.isFinite(Number(v)) ? '—' : Number(v).toFixed(k));
const pct = (v) => {
  if (v == null || !Number.isFinite(Number(v))) return '—';
  const x = Number(v);
  const t = `${x > 0 ? '+' : ''}${x.toFixed(2)}%`;
  const c = signClass(x, NUM);
  return c ? `<span class="${c}">${t}</span>` : t;
};
const WK = ['일', '월', '화', '수', '목', '금', '토'];
const dayTxt = (d) => { const m = String(d || '').match(/^(\d{4})(\d{2})(\d{2})$/); return m ? `${m[2]}-${m[3]}(${WK[new Date(+m[1], +m[2] - 1, +m[3]).getDay()]})` : '—'; };

// 필터별 합계 표 — 쌓인 날 전부를 합친 서버 셈 그대로
function sumTable(F) {
  const rows = F.map((f) => `<tr><td>${esc(f.name)}</td><td>${f.top ?? '—'}</td><td>${f.all ?? '—'}</td><td>${num(f.topRate)}%</td><td>${num(f.allRate)}%</td><td><b>${num(f.lift, 2)}배</b></td><td>${num(f.hit)}%</td><td>${pct(f.nextAvg)}</td><td>${num(f.nextUp)}%</td><td>${f.days ?? '—'}</td></tr>`).join('');
  return `<table class="kh-table fl-tb"><thead><tr><th>필터</th><th>상위 걸림</th><th>전체 걸림</th><th>상위 중</th><th>전체 중</th><th>배</th><th>적중</th><th>다음 날 평균</th><th>다음 날 오른 몫</th><th>날 수</th></tr></thead><tbody>${rows || '<tr><td colspan="10">— 쌓인 날 없음</td></tr>'}</tbody></table>`;
}

// 날짜별 표 — 칸마다 「상위 걸림/전체 걸림」 · 아래 줄은 다음 날 평균 · 그날 안 걸린 필터는 —
function dayTable(F, D) {
  const names = F.map((f) => f.name);
  const rows = D.map((x) => `<tr><td>${dayTxt(x.day)}</td><td>${x.universe ?? '—'}</td>${names.map((nm) => {
    const c = (x.filters || {})[nm];
    return c ? `<td>${c.top ?? '—'}/${c.all ?? '—'}<br><small>${pct(c.next)}</small></td>` : '<td>—</td>';
  }).join('')}</tr>`).join('');
  return `<table class="kh-table fl-tb"><thead><tr><th>날</th><th>대상</th>${names.map((x) => `<th>${esc(x)}</th>`).join('')}</tr></thead><tbody>${rows || `<tr><td colspan="${names.length + 2}">— 쌓인 날 없음</td></tr>`}</tbody></table>`;
}

let loaded = false;
async function load() {
  if (loaded) return;
  loaded = true;
  let j;
  try {
    const res = await fetch(API, { cache: 'no-store' });
    j = await res.json();
    if (!res.ok || !j.ok || !j.data) throw new Error(j.error || `서버 ${res.status}`);
  } catch (e) {
    loaded = false;   // 못 받았으면 탭을 다시 열 때 또 받는다
    $('fl-meta').textContent = `— 필터 기록을 못 받음: ${e.message}`;
    return;
  }
  const d = j.data, m = j.meta || {};
  const F = Array.isArray(d.filters) ? d.filters : [], D = Array.isArray(d.days) ? d.days : [];
  $('fl-meta').textContent = `${D.length}거래일 쌓임 · 평일 ${m.saveAt || '(시각 못 받음)'} 에 쌓음 · 대상 시가총액 ${m.minCapEok ?? '(서버 값 못 받음)'}억 이상 · 상위 = 그날 등락률 상위 ${m.topN ?? '(서버 값 못 받음)'}`;
  $('fl-sum').innerHTML = sumTable(F);
  $('fl-days').innerHTML = dayTable(F, D);
}

document.querySelector('.st-sub-b[data-tab="filter"]')?.addEventListener('click', load);
if (location.hash === '#filter') load();
