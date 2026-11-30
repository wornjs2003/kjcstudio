/* ==========================================================================
   오른쪽 Claude 줄 · 창 — 공용 (2026-11-12 재권님 「응 해」 — 「어느 화면에서든 오른쪽 Claude 줄이 보이게 · 모양은 지금 그대로 ·
   개념정의는 창 코드를 공용 자리로 옮기는 데까지(각 화면에 거는 것은 그 화면 레인)」). 처음 판은 홀딩스 것이었다
   (2026-11-03 재권님 「화면 오른쪽에 항상 따라다니는 세로로 긴 창 하나도 추가해줘. 그창에 버튼을 누르면 claude 와 연동되도록
   개발 할거야」 → 「세로로 긴줄이 있고 아이콘을 눌렀을때 열리도록」 → 그림 넷 「응 맞아」).

   화면에 거는 법 — 한 줄. 모양 파일(assets/css/claude-rail.css)은 이 코드가 스스로 건다(glossary.js 와 같은 길).
       <script type="module">import { mountClaudeRail } from '/assets/js/claude-rail.js'; mountClaudeRail();</script>
     또는 화면 js 에서 import 해 부른다(홀딩스 home.js 처럼 — 창 맞춤보다 먼저 붙여 그 폭을 빼고 배율을 푼다).
     두 번 불러도 하나만 붙는다. 넓은 폭에서는 body 오른쪽을 줄 폭만큼 비운다(--kh-rail-w) — **처음 거는 화면은 check-layout 전후를 잰다.**

   넓은 창 — 오른쪽 세로 줄(아이콘)이 늘 보이고, 누르면 창이 본문 위를 덮어 열린다(모달처럼 · 본문은 안 움직인다 ·
           재권님 「모달 창처럼 위를 덮는 방향으로」 11-03 — 밀면 폭 1000 에서 순위 칸이 창 밑으로 잘렸다) · Esc 로도 닫힌다.
   폰     — 오른쪽 아래 둥근 단추 · 누르면 창이 화면 전체.
   본문을 미는 폭은 html 의 --kh-rail-w 하나다(세로 줄만) — 홀딩스 home.js 창 맞춤(fitScale) · 메뉴 줄(nav.css)이 그 폭을 쓴다.
   열림 · 닫힘 · 대화는 이 브라우저에만 기억한다(보는 자리 기억 — 「화면이 가져도 되는 것」) — 화면을 옮겨도 이어진다(같은 열쇠).

   연동(2026-11-03 재권님 「가로 해줘」) — 보내면 POST /api/claude/ask · 서버(holdings/server/claude_chat.py)가 맥미니 claude 를 한 번 부른다.
   답은 한 번에 온다(수십 초) · 그동안 「생각 중」. 한 번에 하나 — 돌고 있으면 서버가 429 로 돌려준다.
   보내는 것: 물음 · 보고 있는 것(화면 이름 · 홀딩스면 종목 이름 · 코드 · 시장 지도) · 앞 대화. 시세 숫자는 서버가 붙인다.

   업무지시(2026-11-23 재권님 「응 해줘봐」) — 입력 칸 왼쪽 「업무지시」 단추를 켜고 보낸 글만 POST /api/claude/order 로 간다.
   서버(holdings/server/claude_order.py)가 작업우선순위 창에 「[홈페이지 지시]」 를 붙여 넣고 그 창의 답을 돌려준다.
   답이 몇 분 걸릴 수 있어 번호를 받고 GET 으로 상태를 묻는다 — 묻는 간격은 서버가 낸 pollMs. 단추는 기억하지 않는다(늘 꺼진 채 열린다 ·
   잘못 켜 둔 채 물음이 지시로 가지 않게). 개발 서버 · 메인 화면에서만 보낸다 — 세션 서버는 403.
   ========================================================================== */

const CSS = new URL('../css/claude-rail.css', import.meta.url);
const KEY = 'kh-claude-rail-open';
const WIDE = '(min-width: 768px)';
const ICON = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3l2.2 5.8L20 11l-5.8 2.2L12 19l-2.2-5.8L4 11l5.8-2.2z"/></svg>';
const QUICK = ['이 종목 요약', '오늘 시장 왜 빠졌나', '지금 뜨는 산업 설명'];
const HIST_KEY = 'kh-claude-chat';
const HIST_MAX = 40;
const ASK_URL = '/api/claude/ask';
const ORDER_URL = '/api/claude/order';
const ORDER_POLL_FALLBACK_MS = 3000;   // 응답에 pollMs 가 없을 때만(옛 서버) — 없으면 setTimeout 이 0 이 되어 끝없이 바로 다시 묻는다
const ORDER_STATE = { 'waiting-idle': '작업우선순위 창이 하던 일을 마치길 기다리는 중…', sent: '작업우선순위 창이 답하는 중…' };

function load() { try { return localStorage.getItem(KEY) === '1'; } catch { return false; } }
function save(v) { try { localStorage.setItem(KEY, v ? '1' : '0'); } catch { /* 저장 못 해도 화면은 그대로 */ } }
function loadHist() {
  try { const a = JSON.parse(localStorage.getItem(HIST_KEY) || '[]'); return Array.isArray(a) ? a : []; } catch { return []; }
}
function saveHist(a) { try { localStorage.setItem(HIST_KEY, JSON.stringify(a.slice(-HIST_MAX))); } catch { /* 저장 못 해도 대화는 이 창에 남는다 */ } }

/* 답의 꾸밈 둘만 살린다 — [글](https://…) 링크(새 탭)와 **굵게**. 먼저 전부 이스케이프하고 그 뒤 바꾼다 —
   답 글이 HTML 로 들어가지 않게. 주소는 http · https 만 */
function esc(t) { return String(t).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }
function rich(t) {
  return esc(t)
    .replace(/\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, txt, url) => `<a href="${url}" target="_blank" rel="noopener noreferrer">${txt}</a>`)
    .replace(/\*\*([^*\n]+)\*\*/g, '<b>$1</b>');
}

/* 「보고 있는 것」 — 홀딩스 첫 화면이면 큰 칸(시장 지도 이름 · 아니면 큰 차트)과 고른 종목(머리줄 #kh-idx-name — 종목 풍선이 쓰는 그 칸).
   지도를 보는 중에도 「이 종목 요약」 이 그 아래 고른 종목을 가리키게 종목은 늘 함께 보낸다.
   그 밖 화면은 탭 이름(document.title) — 화면마다의 칸 이름을 이 공용 코드가 들지 않는다 */
function context() {
  const nm = document.getElementById('kh-idx-name');
  if (!nm) return { screen: (document.title || location.pathname).trim(), view: '', name: '', code: '' };
  const hm = document.querySelector('.kh-hm:not([hidden]) .kh-hm-title');
  const code = nm.dataset.co || '';   // 코드가 붙기 전(「불러오는 중」)은 종목이 아니다
  return { screen: '홈', view: hm?.textContent.trim() || '큰 차트', name: code ? nm.textContent.trim() : '', code };
}
function contextLabel(c) {
  return c.screen + (c.view ? ` · ${c.view}` : '') + (c.name ? ` · ${c.name}${c.code ? ` (${c.code})` : ''}` : '');
}

let mounted = false;

export function mountClaudeRail() {
  if (mounted || document.querySelector('.kh-rail-panel')) return;   // 두 번 불러도 하나만
  mounted = true;
  if (![...document.styleSheets].some((s) => s.href && new URL(s.href).pathname === CSS.pathname)) {
    const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = CSS.pathname; document.head.appendChild(l);
  }
  const wide = matchMedia(WIDE);
  const root = document.documentElement;

  const bar = document.createElement('nav');
  bar.className = 'kh-rail-bar';
  bar.setAttribute('aria-label', 'Claude');
  bar.innerHTML = `<button type="button" class="kh-rail-ic" data-tip="Claude" aria-label="Claude">${ICON}</button>`;

  const fab = document.createElement('button');
  fab.type = 'button';
  fab.className = 'kh-rail-fab';
  fab.dataset.tip = 'Claude';
  fab.setAttribute('aria-label', 'Claude');
  fab.innerHTML = ICON;

  const panel = document.createElement('aside');
  panel.className = 'kh-rail-panel';
  panel.hidden = true;
  panel.innerHTML = `<div class="kh-rail-grab" aria-hidden="true"></div>
    <div class="kh-rail-hd"><button type="button" class="kh-rail-x" data-tip="닫기" aria-label="닫기"><span class="kh-rail-x-n">← 닫기</span><span class="kh-rail-x-w">×</span></button>
      <b>Claude</b><span class="kh-rail-st">준비</span>
      <button type="button" class="kh-rail-clr" data-tip="이 브라우저에 남은 대화를 지웁니다">대화 지우기</button></div>
    <div class="kh-rail-ctx">보고 있는 것 — <b class="kh-rail-now"></b><br>보내면 이 화면과 서버가 받은 시세를 함께 보냅니다</div>
    <div class="kh-rail-body" aria-live="polite"></div>
    <div class="kh-rail-quick">${QUICK.map((q) => `<button type="button">${q}</button>`).join('')}</div>
    <div class="kh-rail-in"><button type="button" class="kh-rail-ord" aria-pressed="false" data-tip="켜고 보낸 글은 작업우선순위 창에 「[홈페이지 지시]」 로 들어가고, 그 창의 답이 여기 옵니다">업무지시</button><textarea rows="1" placeholder="Claude 에게 물어보기…" maxlength="2000" aria-label="물어볼 글 — 엔터는 보내기 · 컨트롤+J 는 줄바꿈"></textarea><button type="button" class="kh-rail-send">보내기</button></div>`;

  /* 좁은 폭 덮개 — 판 위로 보이는 본문을 흐리게 · 누르면 아래 「창 밖 누르면 접힘」 이 닫는다(덮개가 받아 본문은 안 눌린다) ·
     넓은 폭은 CSS 가 숨긴다(2026-11-26 재권님 「응」 — 모바일 AI 창 닫기 시안) */
  const dim = document.createElement('div');
  dim.className = 'kh-rail-dim';
  dim.hidden = true;
  document.body.append(dim, panel, bar, fab);
  document.body.classList.add('has-kh-rail');
  const ic = bar.querySelector('.kh-rail-ic');
  let open = load();

  function apply() {
    panel.hidden = !open;
    dim.hidden = !open;
    fab.hidden = open;
    panel.style.transform = '';
    ic.classList.toggle('is-on', open);
    if (open) panel.querySelector('.kh-rail-now').textContent = contextLabel(context());
    const css = getComputedStyle(root);
    const w = wide.matches ? parseFloat(css.getPropertyValue('--kh-rail-bar')) || 0 : 0;   // 열린 창은 덮으므로 폭에 안 넣는다
    root.style.setProperty('--kh-rail-w', w + 'px');
  }
  /* 좁은 폭은 뒤로 가기(밀기)가 창만 닫는다 — 열 때 주소 기록 한 칸을 쌓고, 뒤로 가면 그 칸만 빠지며 닫힌다.
     다른 길(닫기 단추 · 덮개 · 끌기)로 닫으면 쌓은 칸을 스스로 뺀다 — 안 빼면 다음 뒤로 가기가 헛돈다 */
  const RAIL_STATE = 'khRail';
  function pushBack() {
    if (wide.matches || history.state?.[RAIL_STATE]) return;
    history.pushState({ [RAIL_STATE]: 1 }, '');
  }
  function set(v) {
    if (v === open) return apply();
    open = v; save(v); apply();
    if (v) pushBack();
    else if (history.state?.[RAIL_STATE]) history.back();
  }
  addEventListener('popstate', () => {
    if (open && !wide.matches && !history.state?.[RAIL_STATE]) { open = false; save(false); apply(); }
  });
  if (open) pushBack();

  /* 손잡이를 아래로 끌면 닫힌다 — 놓을 때 DRAG_CLOSE_PX 넘게 내렸으면 닫고 아니면 제자리 */
  const DRAG_CLOSE_PX = 80;
  const grab = panel.querySelector('.kh-rail-grab');
  let dragY = null;
  grab.addEventListener('pointerdown', (e) => {
    dragY = e.clientY;
    try { grab.setPointerCapture(e.pointerId); } catch { /* 못 잡아도 손잡이 위에서 움직이면 그대로 끌린다 */ }
  });
  grab.addEventListener('pointermove', (e) => {
    if (dragY == null) return;
    panel.style.transform = `translateY(${Math.max(0, e.clientY - dragY)}px)`;
  });
  const drop = (e) => {
    if (dragY == null) return;
    const dy = e.clientY - dragY;
    dragY = null;
    if (dy > DRAG_CLOSE_PX) set(false); else panel.style.transform = '';
  };
  grab.addEventListener('pointerup', drop);
  grab.addEventListener('pointercancel', () => { dragY = null; panel.style.transform = ''; });

  /* ── 대화 ── */
  const body = panel.querySelector('.kh-rail-body');
  const st = panel.querySelector('.kh-rail-st');
  const input = panel.querySelector('.kh-rail-in textarea');
  /* 한 줄 높이는 화면마다 옛 한 줄 칸(input)과 같게 — 글꼴 · 글자 크기가 화면마다 달라 숫자로 못 박는다(qa 11-30 — 홀딩스 41.3 → 43.1px).
     처음 보일 때 같은 모양의 숨은 input 을 재어 줄 높이로 삼고, 여섯 줄 넘으면 칸 안 스크롤 · 못 재면 CSS 값(line-height · max-height) 그대로 */
  let lineH = 0;
  const measure = () => {
    if (lineH || !input.offsetHeight) return;
    const probe = document.createElement('input');
    probe.type = 'text'; probe.placeholder = input.placeholder; probe.style.cssText = 'position: absolute; visibility: hidden;';
    input.parentElement.append(probe);
    const h = parseFloat(getComputedStyle(probe).height); probe.remove();   // 소수까지(offsetHeight 는 반올림 · 배율 안 탐)
    const cs = getComputedStyle(input), ex = parseFloat(cs.borderTopWidth) + parseFloat(cs.borderBottomWidth) + parseFloat(cs.paddingTop) + parseFloat(cs.paddingBottom);
    if (h > ex) { lineH = h - ex; input.style.lineHeight = `${lineH}px`; input.style.maxHeight = `${lineH * 6 + ex}px`; }
  };
  /* 글이 늘면 칸도 늘림 */
  const fit = () => { measure(); input.style.height = ''; if (input.scrollHeight > input.clientHeight) input.style.height = `${input.scrollHeight + input.offsetHeight - input.clientHeight}px`; };   // 한 줄이면 높이를 안 줌(옛 칸과 소수까지 같게)
  new ResizeObserver(() => { if (!lineH) fit(); }).observe(input);   // 접힌 창이 처음 열려 보일 때 잼
  const sendBtn = panel.querySelector('.kh-rail-send');
  const ordBtn = panel.querySelector('.kh-rail-ord');
  let ordOn = false;
  const quickBtns = [...panel.querySelectorAll('.kh-rail-quick button')];
  let hist = loadHist();
  let busy = false;

  function bubble(m) {
    const d = document.createElement('div');
    d.className = 'kh-rail-msg is-' + m.who;
    if (m.who === 'ai') d.innerHTML = rich(m.text); else d.textContent = (m.ord ? '[업무지시] ' : '') + m.text;
    if (m.who === 'ai' && m.secs != null) {
      const s = document.createElement('small');
      s.textContent = `${m.secs}초`;
      d.append(s);
    }
    return d;
  }
  function paint(extra) {
    body.replaceChildren(...hist.map(bubble), ...(extra ? [bubble(extra)] : []));
    if (!hist.length && !extra) {
      const e = document.createElement('div');
      e.className = 'kh-rail-empty';
      e.textContent = '물어볼 것을 적거나 아래 단추를 눌러 주십시오. 답은 수십 초쯤 걸립니다.';
      body.append(e);
    }
    body.scrollTop = body.scrollHeight;
  }
  function setBusy(v) {
    busy = v;
    st.textContent = v ? '생각 중…' : '준비';
    st.classList.toggle('is-busy', v);
    [input, sendBtn, ordBtn, ...quickBtns].forEach((el) => { el.disabled = v; });
  }
  async function ask(q) {
    q = (q || '').trim();
    if (!q || busy) return;
    const ctx = context();
    panel.querySelector('.kh-rail-now').textContent = contextLabel(ctx);
    const prior = hist.filter((m) => m.who !== 'err');
    hist.push({ who: 'me', text: q });
    saveHist(hist);
    input.value = '';
    fit();
    setBusy(true);
    paint({ who: 'wait', text: '생각 중… (보고 있는 것: ' + contextLabel(ctx) + ')' });
    try {
      const r = await fetch(ASK_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q, context: ctx, history: prior.map(({ who, text }) => ({ who, text })) }),
      });
      const j = await r.json().catch(() => null);
      if (!r.ok || !j?.ok) throw new Error(j?.error || `서버가 ${r.status} 를 냈습니다`);
      hist.push({ who: 'ai', text: j.data.text, secs: j.data.secs });
    } catch (e) {
      hist.push({ who: 'err', text: '못 받았습니다 — ' + (e?.message || e) });
    }
    saveHist(hist);
    setBusy(false);
    paint();
    input.focus();
  }
  /* 업무지시 — 작업우선순위 창에 넣고 답이 올 때까지 서버가 낸 간격으로 상태를 묻는다 */
  async function order(q) {
    q = (q || '').trim();
    if (!q || busy) return;
    hist.push({ who: 'me', text: q, ord: true });
    saveHist(hist);
    input.value = '';
    fit();
    setBusy(true);
    paint({ who: 'wait', text: '작업우선순위 창에 보내는 중…' });
    try {
      const r = await fetch(ORDER_URL, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: q }) });
      let j = await r.json().catch(() => null);
      if (!r.ok || !j?.ok) throw new Error(j?.error || `서버가 ${r.status} 를 냈습니다`);
      let d = j.data;
      while (d.state !== 'done' && d.state !== 'fail') {
        paint({ who: 'wait', text: ORDER_STATE[d.state] || '작업우선순위 창에 보내는 중…' });
        await new Promise((ok) => setTimeout(ok, d.pollMs || ORDER_POLL_FALLBACK_MS));
        const g = await fetch(`${ORDER_URL}?id=${encodeURIComponent(d.id)}`, { cache: 'no-store' });
        j = await g.json().catch(() => null);
        if (!g.ok || !j?.ok) throw new Error(j?.error || `서버가 ${g.status} 를 냈습니다`);
        d = j.data;
      }
      if (d.state === 'fail') throw new Error(d.error || '못 보냈습니다');
      hist.push({ who: 'ai', text: '작업우선순위 — ' + d.answer + (d.blocked ? '\n\n(그 창이 지금 재권님 확인을 기다립니다)' : ''), secs: d.secs });
    } catch (e) {
      hist.push({ who: 'err', text: '업무지시를 못 마쳤습니다 — ' + (e?.message || e) });
    }
    saveHist(hist);
    setBusy(false);
    paint();
    input.focus();
  }
  function setOrd(v) {
    ordOn = v;
    ordBtn.classList.toggle('is-on', v);
    ordBtn.setAttribute('aria-pressed', String(v));
    input.placeholder = v ? '작업우선순위 창에 보낼 지시…' : 'Claude 에게 물어보기…';
  }
  const send = () => (ordOn ? order(input.value) : ask(input.value));
  ordBtn.addEventListener('click', () => { setOrd(!ordOn); input.focus(); });
  sendBtn.addEventListener('click', send);
  /* 엔터는 보내기 · 컨트롤+J 는 줄바꿈(맥 Claude Code 와 같게 — 재권님 「컨트롤 j 가 줄바꿈 으로 해줘. 맥키보드랑 똑같이」 11-30 15:0x) · 한글 조합 중 엔터는 안 보냄 · 한글 자판이어도 잡히게 자판 자리(KeyJ)로도 봄(qa) */
  input.addEventListener('keydown', (e) => {
    if (e.isComposing) return;
    if (e.ctrlKey && !e.metaKey && !e.altKey && (e.code === 'KeyJ' || e.key === 'j' || e.key === 'J')) { e.preventDefault(); input.setRangeText('\n', input.selectionStart, input.selectionEnd, 'end'); fit(); return; }
    if (e.key === 'Enter') { e.preventDefault(); send(); }
  });
  input.addEventListener('input', fit);
  quickBtns.forEach((b) => b.addEventListener('click', () => ask(b.textContent)));
  panel.querySelector('.kh-rail-clr').addEventListener('click', () => { if (busy) return; hist = []; saveHist(hist); paint(); });
  paint();

  ic.addEventListener('click', () => set(!open));
  fab.addEventListener('click', () => set(true));
  panel.querySelector('.kh-rail-x').addEventListener('click', () => set(false));
  addEventListener('keydown', (e) => { if (e.key === 'Escape' && open && !document.querySelector('.kh-veil')) set(false); });
  /* 창 밖 본문을 누르면 접는다 — 누른 자리의 일(종목 고르기 등)도 그대로 한다(막지 않는다) · 좁은 폭도 같다
     (2026-11-10 재권님 「클로드화면 말고 메인화면 아무데나 클릭하면 클로드 접히게」 → 「둘다 접기해」).
     안 접는 것 — 창 · 세로 줄 아이콘 · 둥근 단추 안 · 모달(가림막 .kh-veil)이 떠 있을 때(그 클릭은 모달 일) · 설명 풍선(.gl-tip) 안 */
  document.addEventListener('click', (e) => {
    if (!open || document.querySelector('.kh-veil')) return;
    const t = e.target;
    if (!(t instanceof Element) || !t.isConnected) return;     // 누른 뒤 그 칸이 다시 그려져 빠졌으면 어디였는지 모른다 — 안 접는다
    if (panel.contains(t) || bar.contains(t) || fab.contains(t) || t.closest('.gl-tip')) return;
    set(false);
  });
  wide.addEventListener('change', apply);
  apply();
}
