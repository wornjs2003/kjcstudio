// 단타 셈 한 벌 — 화면(단타 판)과 서버(node)가 같은 파일로 셈한다. 셈 결과는 어디에도 저장하지 않는다.
// 재권님 「다」(12-01 15:0x 토론 창 — 셈 코드는 자바스크립트 한 벌을 화면과 서버가 함께) · 자리 홀딩스 폴더(15:4x 「응 맞아」) · 구조 2 「응」(12-02 11:3x).
// 재료는 서버 /api/kis/dt30-calc-input?day= 한 곳(dt30.calc_input) — 칩 기록 · 전날까지 조합 표 · 1분봉 · 시총 기록 · 룰 탭 셈 칸 · 서버 상수.
// 칩 이름 · 문턱 · 장 시각 글자를 이 파일에 박지 않는다 — 다 입력으로 받는다(CLAUDE.md 「서버는 받은 정보를 더하기만 한다」 4번).
//
// 첫 몫(12-02) — 「조합으로 사기」(comboOn) 날의 매수 차례(파이썬 dt30._buy_combo · combo_buy_fill · _buy_combo_pre 를 옮김):
//   조합 된 때 「seen」(칩 기록) · 정규장 · 프리장 · 확정 N분 · 들어온 때 + N분 · 정렬 단추 둘.
// 둘째 몫(12-09) — 「칩 개수로 사기」(comboOn 끔) 날의 매수 차례(파이썬 buy_order 칩 N개 갈래 · _buy_arrive · buy_point 를 옮김 · chipOrder 아래):
//   정규장 · 프리장 · 확정 N분 · 들어온 때 + N분 · 칩 N−1개 채움 · 들어온 때 값 단추.
//   아직 안 옮긴 갈래(조합 된 때 「chip」 · 칩 기록이 없는 날 · 손으로 고른 조합 · 칩 개수 날 프리장 고른 분)는 out.unsupported 에 까닭을 내고 차례를 안 낸다 —
//   빈 차례(0)로 내지 않는다(「못 쟀으면 0 이 아니라 「못 쟀다」」).
//
// 결과 { order:[종목] 상위 top · full:[종목] 자르기 전 산 차례 · rest:[종목] 아래 칸 ·
//        rows:{종목:{buyPx, buyAt, buyRank, chipAt, comboAt(프리장이면 프리장 찬 때), comboKey, nChipAt, out·outAt(판에서 빠진 줄)}} · pick:{고른 조합} · unsupported:「까닭」|null }

const hhmm = (m) => String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0");
const sec = (t) => { const [h, m, s] = String(t).split(":").map(Number); return h * 3600 + m * 60 + (s || 0); };
const round2 = (x) => Number(x.toFixed(2));   // 파이썬 round(x, 2) 와 같게 — 실제 이진 값으로 반올림(딱 가운데인 값만 파이썬은 짝수 쪽 · 여기는 큰 쪽)
const isNum = (x) => typeof x === "number" && Number.isFinite(x);

// 파이썬 튜플 견주기 — 앞 칸부터
function cmpKey(a, b) {
  for (let i = 0; i < Math.max(a.length, b.length); i++) {
    const x = a[i], y = b[i];
    if (x === y) continue;
    if (x === undefined) return -1;
    if (y === undefined) return 1;
    return x < y ? -1 : 1;
  }
  return 0;
}
const stableSort = (arr, keyOf) => arr.map((v, i) => [keyOf(v), i, v]).sort((p, q) => cmpKey(p[0], q[0]) || p[1] - q[1]).map((x) => x[2]);

function settings(inp) {
  const st = inp.set || {}, C = inp.consts || {}, D = C.setDef || {};
  const val = (k) => st[k];
  const setInt = (k, dflt, lo, hi) => {
    let v = val(k);
    if (v === null || v === undefined || v === "" || typeof v === "boolean") v = null;
    else { v = Number(v); if (!Number.isInteger(v)) v = null; }
    return v !== null && lo <= v && v <= hi ? v : dflt;
  };
  const numOrNone = (k, d, int) => {
    if (!(k in st)) return d;
    const v = st[k];
    if (v === null || v === "") return null;
    const n = Number(v);
    if (!Number.isFinite(n)) return null;
    return int ? Math.trunc(n) : n;
  };
  const turnOnRaw = val("turnOn"), turnMinRaw = val("turnMin");
  let tmin = turnMinRaw === null || turnMinRaw === undefined || turnMinRaw === "" ? C.turnMinDef : Number(turnMinRaw);
  if (!Number.isFinite(tmin)) tmin = C.turnMinDef;
  const ton = turnOnRaw === null || turnOnRaw === undefined ? C.turnOnDef : turnOnRaw === true;
  const atRaw = st.comboAt !== undefined ? st.comboAt : D.comboAt;
  const sm = st.chipSeen !== undefined ? st.chipSeen : D.chipSeen, sa = st.chipSeenAt !== undefined ? st.chipSeenAt : D.chipSeenAt;
  let yel = st.comboYellow !== undefined ? st.comboYellow : D.comboYellow;
  yel = yel === null || yel === "" ? null : Number.isFinite(Number(yel)) ? Number(yel) : null;
  const raw = (k) => (Array.isArray(val(k)) ? val(k) : []);
  const sig = JSON.stringify({ chipOff: raw("chipOff"), subOff: raw("subOff"), chipCols: raw("chipCols"), chipKnown: raw("chipKnown") });   // 파이썬 combo_sig 와 같은 글자
  return {
    comboOn: val("comboOn") === true, comboAuto: val("comboAuto"),
    buySession: val("buySession") === "pre" ? "pre" : "reg",
    buyWhen: val("buyWhen") === "arrive" ? "arrive" : "fix",
    sendMin: setInt("sendMin", D.sendMin, C.sendMinLo, C.sendMinHi),
    arriveMin: setInt("arriveMin", D.arriveMin, C.arriveMinLo, C.arriveMinHi),
    top: setInt("top", C.topDef, 1, 999),
    turnOn: Boolean(ton && tmin > 0), turnMin: tmin,
    comboUp: numOrNone("comboUp", Number(D.comboUp), false), comboN: numOrNone("comboN", Math.trunc(Number(D.comboN)), true),
    comboTop: numOrNone("comboTop", Number(D.comboTop), false), comboLow: numOrNone("comboLow", Number(D.comboLow), false), comboYellow: yel,
    comboAt: atRaw === "seen" || atRaw === "chip" ? atRaw : D.comboAt,
    preChk: Boolean(st.preChk !== undefined ? st.preChk : D.preChk),
    seenMode: [["first", "last", "avg"].includes(sm) ? sm : D.chipSeen, ["first", "mean"].includes(sa) ? sa : D.chipSeenAt],
    sig,
  };
}

// 1분봉 그 분 값 — 파이썬 _m1_px 와 같은 셈(거래량 0 봉은 건너뛰고 FAKE_LOOK_MIN 안 첫 체결 봉 시가)
function m1Px(inp, codes, m, field) {
  const ts = hhmm(m).replace(":", ""), hi = hhmm(m + inp.consts.fakeLookMin).replace(":", "");
  const out = {};
  for (const c of codes) {
    for (const [t, o, cl, v] of inp.m1[c] || []) {
      if (t < ts || t > hi) continue;
      if (t === ts && v !== 0) { out[c] = field === "close" ? cl : o; break; }
      if (v !== 0 && t > ts) { out[c] = o; break; }
    }
    if (!out[c]) delete out[c];
  }
  return out;
}
const m1At = (inp, c, m, k) => { const t = hhmm(m).replace(":", ""); const b = (inp.m1[c] || []).find((x) => x[0] === t); return b ? b[k] : undefined; };

function chipSeen(log, openS, pre, mode) {
  const ons = {}, offs = {}, preOn = {};
  for (const e of log || []) {
    if (e.sub) continue;
    const c = e.chip, at = e.at, k = e.kind;
    if (!pre && at < openS) { preOn[c] = k === "on"; continue; }
    if (!pre && c in preOn && !(c in ons)) { const v = preOn[c]; delete preOn[c]; if (v) (ons[c] = ons[c] || []).push(openS); }
    if (k === "on") (ons[c] = ons[c] || []).push(at);
    else if (c in ons) offs[c] = (offs[c] || 0) + 1;
  }
  for (const [c, v] of Object.entries(preOn)) if (v && !(c in ons)) ons[c] = [openS];
  const [m, a] = mode, out = {};
  for (const [c, ts] of Object.entries(ons)) {
    if (m === "first") out[c] = ts[0];
    else if (m === "last") out[c] = ts[ts.length - 1];
    else if (ts.length > (offs[c] || 0)) {
      if (a === "mean") { const v = Math.floor(ts.reduce((s, t) => s + sec(t), 0) / ts.length); out[c] = [Math.floor(v / 3600), Math.floor(v / 60) % 60, v % 60].map((x) => String(x).padStart(2, "0")).join(":"); }
      else out[c] = ts[0];
    }
  }
  return out;
}

function p9(r) {
  const v = r.px1Db;
  if (isNum(v) && v > 0) return v;
  for (let x of [(r.pxMin || {})["1"], r.px1]) {
    x = x && typeof x === "object" ? x.px : x;
    if (isNum(x) && x > 0) return x;
  }
  return null;
}

function turnCross(r, tmin) {
  const ser = Object.values(r.turnMin || {}).filter((v) => v && typeof v === "object" && v.at && isNum(v.turn))
    .map((v) => [String(v.at).replace(/:/g, "").slice(0, 4), v.turn]).sort((a, b) => cmpKey(a, b));
  const hit = ser.find(([, v]) => v >= tmin);
  return hit ? hit[0] : null;
}
const turnAt = (inp, r, n) => { const v = (r.turnMin || {})[String(Math.max(1, Math.min(n, inp.consts.turnMinUpto)))]; return v && typeof v === "object" ? (v.turn ?? null) : null; };

// 차례가 굳는 순간 「HH:MM:SS」 | null — 파이썬 buy_cut 과 같은 셈(재권님 「응」 12-02 11:3x · 확정 · 정규장만)
function buyCut(inp, S, b, o) {
  if (!S.comboOn || S.buySession === "pre" || S.buyWhen === "arrive") return null;
  const C = inp.consts, m = b.meta || {};
  const ps = (o + S.sendMin + 1) * 60;
  const bd = m.buyDoneAt;
  let t;
  if (S.pickAt) t = ps;                               // 고른 분 — 그 봉이 끝난 순간 그대로(굳힌 늦음 안 씀)
  else if (bd) {
    let old = (m.buySet || {}).sendMin;
    old = old === null || old === undefined || old === "" || typeof old === "boolean" ? null : Number(old);
    if (!(Number.isInteger(old) && C.sendMinLo <= old && old <= C.sendMinHi)) old = C.setDef.sendMin;
    t = ps + Math.max(0, sec(bd) - (o + old + 1) * 60);
  } else {
    if (b.day === inp.now.day) return null;
    t = ps;
  }
  return [Math.floor(t / 3600), Math.floor(t / 60) % 60, t % 60].map((x) => String(x).padStart(2, "0")).join(":");
}

// T 순간 그 종목이 판에 들어 있었나 — true · false · null(그날 판 기록 없음 · 기록 시작 전 순간) · 파이썬 board_on 과 같은 셈
function boardOnFn(inp, b) {
  const blog = inp.boardLog || {}, hasBl = Object.keys(blog).length > 0;
  const codesIn = new Set((b.rows || []).map((r) => r.code));
  const blStart = hasBl ? Object.values(blog).filter((v) => v.length).map((v) => v[0][0]).sort()[0] : null;
  return (code, T) => {
    if (!hasBl) return null;
    if (blStart && T < blStart) return null;          // 그날 판 기록이 시작되기 전 순간 — 못 가름
    const ev = blog[code] || [];
    const prior = ev.filter(([a]) => a <= T);
    if (prior.length) return prior[prior.length - 1][1] === "in";
    if (ev.length) return ev[0][1] === "out";
    return codesIn.has(code);
  };
}

// 조합 매수 — 파이썬 combo_buy_fill(조합 된 때 seen)
function comboFill(inp, S, b, rows, o, why) {
  const tab = (inp.comboDay || {}).tab;
  const up = S.comboUp, nn = S.comboN, top = S.comboTop, low = S.comboLow, yel = S.comboYellow;
  const pk = { up, n: nn, from: (inp.comboDay || {}).from, sig: S.sig, top, low, yellow: yel };
  const fill = new Map();
  if (!tab || inp.comboDay.sig !== S.sig || up === null || nn === null) {
    pk.why = !tab ? "전날까지 조합 표 없음" : inp.comboDay.sig !== S.sig ? "셈 칸이 표를 셈한 때와 다름" : "문턱 칸이 빔 — 안 고름";
    return { pk, fill };
  }
  const dc = inp.dayChips || [];
  const now = inp.now;
  const opened = b.day < now.day || now.min >= o + 1;
  const miss = new Set((b.meta || {}).missing || []);
  const dead = dc.filter((c) => miss.has(c) || (opened && rows.length && !rows.some((r) => (r.chips || []).includes(c) || (r.chipTime || {})[c]))).sort();
  const ups = {}; for (const t of tab) ups[t.key] = t.upPct;
  const upk = (t) => t.upPct !== null && t.upPct !== undefined;
  const noDead = (t) => !t.chips.some((c) => dead.includes(c));
  let sel = tab.filter((t) => upk(t) && t.upPct >= up && (t.cnt || 0) >= nn && noDead(t)).map((t) => [t.key, t.chips]);
  sel = stableSort(sel, (x) => [-x[1].length]);
  let lsel = tab.filter((t) => low !== null && upk(t) && low <= t.upPct && t.upPct < up && (t.cnt || 0) >= nn && noDead(t)).map((t) => [t.key, t.chips]);
  lsel = stableSort(lsel, (x) => [-x[1].length, -(ups[x[0]] || 0)]);
  pk.keys = sel.map((x) => x[0]); pk.lowKeys = lsel.map((x) => x[0]);
  if (dead.length) pk.dead = dead;
  if (!sel.length) pk.why = "고를 조합 없음";
  if (S.comboAt !== "seen") { why.push("조합 된 때 「칩이 정한 시각」(comboAt chip) 셈은 아직 안 옮김"); return { pk, fill }; }
  const log = inp.chipLog || {};
  const openS = hhmm(o) + ":00", p1s = hhmm(o + 1) + ":00";
  if (inp.chipLogErr || !Object.keys(log).length) { why.push("그날 칩 기록 없음 · 못 읽음 — 「칩이 정한 시각」 셈은 아직 안 옮김"); return { pk, fill }; }
  let firstLog = null;
  for (const v of Object.values(log)) for (const e of v) if (firstLog === null || e.at < firstLog) firstLog = e.at;
  if (firstLog && firstLog > hhmm(o) + ":59") { why.push("그날 칩 기록이 장 시작을 덮지 않음 — 「칩이 정한 시각」 셈은 아직 안 옮김"); return { pk, fill }; }
  const pre = S.preChk, smode = S.seenMode;
  const blog = inp.boardLog || {}, hasBl = Object.keys(blog).length > 0;   // 프리장 매수 — 조합 찬 그 순간 판에 들어 있던 종목만(재권님 「응」 12-03 12:2x · 파이썬 board_on)
  if (!hasBl) pk.boardLogNote = inp.boardLogErr ? `판 들고 빠짐 기록 못 읽음(${inp.boardLogErr}) — 프리장 매수의 판 확인 못 함` : "그날 판 들고 빠짐 기록 없음 — 프리장 매수의 판 확인 못 함";
  const blStart = hasBl ? Object.values(blog).filter((v) => v.length).map((v) => v[0][0]).sort()[0] : null;
  const boardOn = boardOnFn(inp, b);
  const D = inp.decided || {}, rc = D.chip, oDec = D.at || {};
  const cut = buyCut(inp, S, b, o);                   // 차례가 굳는 순간 — 그 뒤 붙은 칩은 봉 끝으로 앞당기지 않음
  pk.cutAt = cut;
  const arrM = S.buyWhen === "arrive" ? S.arriveMin : null;
  const psend = hhmm(o + S.sendMin + 1) + ":00";
  const pom = /^\d{4}$/.test(String(inp.consts.preOpen || "")) ? Number(inp.consts.preOpen.slice(0, 2)) * 60 + Number(inp.consts.preOpen.slice(2)) : null;
  const preCk = S.pickPre || (pom === null ? null : hhmm(pom + S.sendMin) + ":59");   // 프리장 사는 순간 — 프리장 여는 시각 + 확정 N분에 시작하는 1분봉이 끝날 때(룰 탭 「체크하는 분」 글)(재권님 「나」 12-03 · 늦게 여는 날 프리장은 안 옮김 — 아직 안 정함)
  if (S.buySession === "pre" && pom === null) pk.preWhy = "프리장 여는 시각을 못 읽어 프리장 매수 못 셈";
  if (hasBl && blStart && preCk && preCk < blStart) pk.boardLogNote = `프리장 사는 순간(${preCk.slice(0, 5)})이 그날 판 들고 빠짐 기록 시작(${blStart.slice(0, 8)})보다 앞 — 프리장 매수의 판 확인 못 함`;

  const evAt = (e, rawOn) => {
    let at = pre || e.at >= openS ? e.at : openS;
    if (e.kind === "on" && rawOn[e.chip] && rawOn[e.chip][e.at]) at = rawOn[e.chip][e.at];
    return at;
  };
  function held(ev, ch, t0, rawOn, keep = true) {
    const es = [];
    for (const e of ev || []) { if (e.sub || !ch.includes(e.chip)) continue; es.push([evAt(e, rawOn), e.chip, e.kind === "on"]); }
    es.sort((a, b2) => (a[0] < b2[0] ? -1 : a[0] > b2[0] ? 1 : 0));   // 파이썬 sort(key=시각) — 안정 정렬
    const stt = {}; let i = 0;
    const ts = [...new Set([t0, ...es.filter((x) => x[0] >= t0).map((x) => x[0])])].sort();
    for (const T of ts) {
      while (i < es.length && es[i][0] <= T) { stt[es[i][1]] = es[i][2]; i++; }
      if (!ch.every((c) => stt[c])) continue;
      const pe = arrM === null ? psend : hhmm(Math.max(Number(T.slice(0, 2)) * 60 + Number(T.slice(3, 5)), o + 1) + arrM) + ":00";
      if (keep && T < pe && es.some(([a, , on]) => !on && T < a && a < pe)) continue;
      return T;
    }
    return null;
  }
  function onAt(ev, ch, T, rawOn) {
    const stt = {};
    const es = (ev || []).filter((x) => !x.sub && ch.includes(x.chip));
    const srt = stableSort(es, (x) => [x.at]);
    for (const e of srt) { const at = evAt(e, rawOn); if (at <= T) stt[e.chip] = e.kind === "on"; }
    return ch.every((c) => stt[c]);
  }
  function firstSeen(r, cand) {
    const ev = log[r.code];
    const seen = chipSeen(ev, openS, pre, smode);
    const raw = { ...seen };
    const dt = oDec[r.code];
    if (dt && seen[rc] && dt <= seen[rc] && seen[rc] <= hhmm(o + inp.consts.openRiseUntil) + ":59" && (cut === null || seen[rc] <= cut)) seen[rc] = dt;
    const rawOn = seen[rc] !== raw[rc] ? { [rc]: { [raw[rc]]: dt } } : {};
    let preBest = null;
    const tp = preCk;                                 // 프리장 매수는 한 순간 — 프리장 여는 시각 + 확정 N분(재권님 「나」 12-03) · 그때 조합이 붙어 있고 판에 든 종목만
    if (tp && tp < openS && boardOn(r.code, tp) !== false) for (const [k, ch] of cand) {
      const ts = ch.map((c) => seen[c]);
      if (!ts.length || ts.some((x) => x === undefined || x === null)) continue;
      const t0 = ts.reduce((a, b2) => (b2 > a ? b2 : a));
      if (t0 > tp || !onAt(ev, ch, tp, rawOn)) continue;
      const kk = [t0, -ch.length, -(ups[k] || 0)];
      if (preBest === null || cmpKey(kk, preBest[0]) < 0) preBest = [kk, k, t0];
    }
    let preD = {};
    if (preBest) {
      const [, pk_, tf] = preBest;
      const hk = cand.filter(([, c2]) => c2.every((c) => seen[c]) && onAt(ev, c2, tp, rawOn)).map((x) => x[0]);
      const ua = hk.filter((k) => ups[k] !== null && ups[k] !== undefined).map((k) => ups[k]);
      const lp = [...(ev || [])].reverse().find((e) => !e.sub && e.at <= tp && e.px);   // 사는 순간 값 — 그 앞 마지막 칩 기록 값(서버가 본 프리장 체결가)
      preD = { preAt: tp, preFill: tf, preKey: pk_, preN: Math.max(1, hk.length), preUpAvg: ua.length ? round2(ua.reduce((s, x) => s + x, 0) / ua.length) : null, prePx: lp ? lp.px : null };
    }
    let best = null;
    for (const [k, ch] of cand) {
      const ts = ch.map((c) => seen[c]);
      if (!ts.length || ts.some((x) => x === undefined || x === null)) continue;
      const t = held(ev, ch, ts.reduce((a, b2) => (b2 > a ? b2 : a)), rawOn);
      if (t === null) continue;
      const key = [t, -ch.length, -(ups[k] || 0)];
      if (best === null || cmpKey(key, best[0]) < 0) best = [key, k, ch, t];
    }
    if (best === null) return preD.preAt ? { ...preD, key: preD.preKey, chips: null, at: null, buyAt: null, px: null, nCombo: preD.preN, upAvg: preD.preUpAvg, upPct: ups[preD.preKey] ?? null } : null;
    const [, k, ch, t] = best;
    const hk = cand.filter(([, c2]) => c2.every((c) => seen[c]) && onAt(ev, c2, t, rawOn)).map((x) => x[0]);
    let ua = hk.filter((x) => ups[x] !== null && ups[x] !== undefined).map((x) => ups[x]);
    if (!ua.length && ups[k] !== null && ups[k] !== undefined) ua = [ups[k]];
    let px, src;
    if (t < p1s) { px = p9(r); src = "9시 1분 값"; }
    else {
      const pe = (ev || []).find((e) => !e.sub && e.at === t && e.kind === "on" && ch.includes(e.chip) && e.px);
      px = pe ? pe.px : null; src = "칩 붙인 순간 값(서버가 본 시세)";
      if (!px) { px = (r.seenPx || {})[t] || (r.chipPx || {})[t.slice(0, 5)] || null; src = (r.seenPx || {})[t] ? "그 순간 본 값" : px ? "그 분 1분봉 종가" : "산 값 없음"; }
    }
    const bt = (t > p1s ? t : p1s).slice(0, 5);
    const chipAt = {}; for (const c of ch) chipAt[c] = seen[c];
    return { key: k, chips: ch, at: t, nCombo: Math.max(1, hk.length), ...preD, upAvg: ua.length ? round2(ua.reduce((s, x) => s + x, 0) / ua.length) : null,
             buyAt: bt, px, src, upPct: ups[k] ?? null, chipAt };
  }
  for (const r of rows) {
    if (!sel.length) break;
    const hit = firstSeen(r, sel);
    if (hit) fill.set(r, hit);                         // 줄마다(판 줄 · 빠진 줄 따로 — 파이썬 rows[].comboBuy)
  }
  return { pk, fill };
}

// 파이썬 _buy_combo · _buy_combo_pre — [{code, key, info}] 차례
function comboOrder(inp, S, b, o, nowM, fill) {
  const rows0 = b.rows || [];
  const outRows = (b.meta || {}).outRows || [];
  const rows = rows0.concat(outRows.filter((r) => fill.has(r)));
  const B = (r) => fill.get(r) || {};
  if (S.buySession === "pre") {
    const openS = hhmm(o) + ":00";
    const got = [], rest = [], seen = new Set();
    for (const r of rows) {
      if (seen.has(r.code)) continue;
      seen.add(r.code);
      const bb = B(r);
      let t = String(bb.preAt || bb.at || "");
      if (t.length < 5) continue;
      t = t.length === 8 ? t : t.slice(0, 5) + ":00";
      if (nowM < Number(t.slice(0, 2)) * 60 + Number(t.slice(3, 5)) + 1) continue;
      const [ua, nch] = bb.preAt ? [bb.preUpAvg, bb.preN || 1] : [bb.upAvg, bb.nCombo || 1];
      const px = t < openS ? bb.prePx : null;
      const info = { at: t.slice(0, 5), chipAt: String(bb.preFill || t).slice(0, 5), px: t >= openS ? null : px, combo: bb.preKey || bb.key, comboN: nch, upAvg: ua, cap: r.cap };
      const key = [t, -(ua ?? -1e9), -nch, -(r.cap || 0)];
      if (t >= openS || !px) rest.push({ key, r, info }); else got.push({ key, r, info });
    }
    return { got: stableSort(got, (x) => x.key), rest: stableSort(rest, (x) => x.key) };
  }
  const p1 = o + 1, arr = S.buyWhen === "arrive", am = arr ? S.arriveMin : 0, se = o + S.sendMin;
  const cand = rows.filter((r) => B(r).buyAt).map((r) => r.code);
  const er = {};
  for (const c of cand) {
    const op = m1At(inp, c, o, 1), cl = m1At(inp, c, se, 2);   // 체크 봉(se) 끝 종가(재권님 「응」 12-03 14:1x · 룰 탭 「산 값」)
    if (op && cl) er[c] = (cl / op - 1) * 100;
  }
  const buyPx = m1Px(inp, cand, se, "close"), openPx = m1Px(inp, cand, o, "open");   // 상승률 — 체크 봉(se · 확정 1분이면 9시 1분) 끝 종가
  const buyOpen = m1Px(inp, cand, se + 1, "open");    // 확정 — 산 값은 체크 봉이 끝난 다음 분(se+1 · 9시 2분) 1분봉 시가 · 거래 없으면 그 뒤 첫 체결 시가(m1Px) — 재권님 「응」 12-03 14:1x · 개발1 서버와 같은 셈
  const arrPx = {};
  const cap = inp.cap || {};
  const cut = buyCut(inp, S, b, o);                   // 그 순간 판에 없던 종목은 사지 않음
  const boardOn = boardOnFn(inp, b);                  // 판 들고 빠짐 기록(받은 정보)으로 — rows[].buyAt 은 다시 들면 덮임(12-07 올릭스 · 재권님 「응 만들어」 12-08)
  const got = [], rest = [], seen = new Set();
  for (const r of rows) {
    if (seen.has(r.code)) continue;
    seen.add(r.code);
    const bb = B(r);
    const t = String(bb.buyAt || "").replace(/:/g, "");
    if (t.length !== 4) continue;
    const tm = Number(t.slice(0, 2)) * 60 + Number(t.slice(2));
    let at = Math.max(tm, p1);
    if (S.turnOn) {
      const c = turnCross(r, S.turnMin);
      if (c && Number(c.slice(0, 2)) * 60 + Number(c.slice(2)) > at) at = Number(c.slice(0, 2)) * 60 + Number(c.slice(2));
    }
    const bm = arr ? at + am : se;
    const buy = arr ? bm <= inp.consts.arriveLast : at <= se;   // 들어온 때 — 사는 분이 마감 동시호가 앞이면 9시 30분 뒤 조합도(파이썬 _arrive_last · 12-02 개발1)
    if (nowM < (buy ? (arr ? bm + 1 : bm + 2) : at + 1)) continue;   // 확정 — 산 값 봉(se+1)이 굳은 뒤 정함
    const op = openPx[r.code];
    let px;
    if (arr && buy) {
      if (am) { if (!(bm in arrPx)) arrPx[bm] = m1Px(inp, cand, bm - 1, "close"); px = arrPx[bm][r.code]; }
      else { px = bb.px; if (!px) { if (!(bm in arrPx)) arrPx[bm] = m1Px(inp, cand, bm - 1, "close"); px = arrPx[bm][r.code]; } }
    } else px = buy ? buyPx[r.code] : bb.px;
    px = px || null;
    const rise = op && px ? (px / op - 1) * 100 : null;   // 상승률(순위)은 체크한 분 끝 종가로
    if (buy && !arr) px = buyOpen[r.code] || null;
    const nch = bb.nCombo || 1, ua = bb.upAvg ?? null, eR = er[r.code] ?? null, cp = cap[r.code] ?? null;
    const info = { at: hhmm(buy ? (arr ? bm : bm + 1) : at),   /* 확정 — 산 때는 산 값 봉(se+1 · 9시 2분) · 개발1 서버와 같게 */ chipAt: String(bb.at || "").slice(0, 5) || hhmm(tm), px, combo: bb.key, comboN: nch, upAvg: ua,
                   rise: rise !== null ? round2(rise) : null, earlyRise: eR !== null ? round2(eR) : null, cap: cp, turn: turnAt(inp, r, Math.max(1, at - o)),
                   late930: Boolean(arr && at >= o + inp.consts.comboUntilMin) };   // 들어온 때 날 9시 30분 뒤 조합 — 종목 수와 상관없이 삼
    const key = arr ? [bm, -(ua ?? -1e9), -nch, px ? 0 : 1, -(rise ?? -1e9), -(eR ?? -1e9), -(cp || 0)]
                    : [-(ua ?? -1e9), -(rise ?? -1e9), -(cp || 0), r.code];   // 확정 — 승률 평균 → 상승률 → 시가총액 → 코드(조합 된 분은 안 봄 · 12-02 1단계)
    const ba = String(r.buyAt || ""), bt = String(r.buyTs || "");
    const on = cut ? boardOn(r.code, cut) : null;
    const lateIn = on !== null ? !on   // 굳는 순간 판에 없었음
      : Boolean(cut && (ba > cut.slice(0, 5) || (ba === cut.slice(0, 5) && bt.length === 8 && bt > cut)));   // 판 기록 없는 날 — 처음 든 분(같은 분이면 든 바퀴의 초 buyTs)
    if (!buy || lateIn || !px) rest.push({ key, r, info }); else got.push({ key, r, info });
  }
  // 「사는 차례」 단추(ordBy)는 확정 차례를 다시 세우지 않음 — 1단계 열쇠 그대로(재권님 「1단계 열쇠로 해」 12-02 12:23 · 서버 _buy_combo 와 같음)
  return { got: stableSort(got, (x) => x.key), rest: stableSort(rest, (x) => x.key) };
}

// ── 칩 개수로 사기(조합으로 사기 끔) — 파이썬 dt30.buy_order 의 칩 N개 갈래 · _buy_arrive · buy_point(buy930_fill) 를 옮김(12-09)
// 재권님 「(나) 다 잴 수 있게 된 뒤 올려」 → 「화면이 느려지지 않는게 맞다면 재도록해」(12-09 19:2x~19:3x) · 칩 이름 · 시각 상수는 재료(consts)에서 받는다.
const h4 = (m) => hhmm(m).replace(":", "");
const m4 = (t) => Number(String(t).slice(0, 2)) * 60 + Number(String(t).slice(2, 4));
const hm4 = (t) => { const s = String(t ?? "").replace(/[:~]/g, "").trim(); return s.length >= 4 && /^\d{4}/.test(s) ? s.slice(0, 4) : ""; };
const in4 = (r) => { const t = String(r.buyTs || "").replace(/:/g, ""); return t.length >= 4 && /^\d{4}/.test(t) ? t.slice(0, 4) : hm4(r.buyAt); };
const ctOf = (r) => Object.fromEntries(Object.entries(r.chipTime || {}).map(([k, v]) => [k, String(v).replace(/:/g, "")]));
const noSpans = (r) => r.chipSpans === null || r.chipSpans === undefined;
const setKey = (names) => [...names].sort().join("\u0001");          // 파이썬 frozenset 열쇠

function chips930(inp, r, ct, lim) {                   // 파이썬 chips930 — lim 「HHMM」 까지 붙은 단타 셈 칩
  const e = in4(r), ov = new Set(inp.ovChips || []);
  const cs = [...new Set([...(r.chips || []), ...Object.keys(ct)])];
  return cs.filter((c) => ov.has(c) && !((ct[c] || e || "") > lim));
}
function spans4(r, ct, cs) {                           // 파이썬 _spans4
  const e = in4(r), sp = r.chipSpans || {}, iv = [];
  for (const c of cs) {
    const s = sp[c];
    if (s && s.length) { for (const [a, b] of s) if (a) iv.push([String(a).replace(/:/g, ""), b ? String(b).replace(/:/g, "") : null]); }
    else if ((r.chips || []).includes(c) || (r.spanChips && ct[c])) iv.push([ct[c] || e || "0000", null]);
  }
  return iv;
}
const isLive = ([a, b], t) => a <= t && (b === null || b > t);
function liveNames(r, ct, cs, t) {                     // 파이썬 _live_names
  if (noSpans(r)) return cs.filter((c) => (ct[c] || in4(r) || "0000") <= t);
  return cs.filter((c) => spans4(r, ct, [c]).some((x) => isLive(x, t)));
}
function liveAt(r, ct, cs, t) {                        // 파이썬 _live_at
  if (noSpans(r)) return cs.map((c) => ct[c] || in4(r) || "0000").filter((x) => x <= t).sort();
  return spans4(r, ct, cs).filter((x) => isLive(x, t)).map((x) => x[0]).sort();
}
function nthLive(r, ct, cs, need, lim) {               // 파이썬 _nth_live
  if (noSpans(r)) { const ts = cs.map((c) => ct[c] || in4(r) || "0000").sort(); return ts.length >= need ? ts[need - 1] : null; }
  const iv = spans4(r, ct, cs);
  for (const t of [...new Set(iv.map((x) => x[0]))].sort()) {
    if (lim && t > lim) break;
    if (iv.filter((x) => isLive(x, t)).length >= need) return t;
  }
  return null;
}
const arriveHm = (t, o, m) => Math.max(m4(String(t).replace(/:/g, "")), o + 1) + m;   // 파이썬 _arrive_hm
function nthHold(r, ct, cs, need, lim, hold, o) {     // 파이썬 _nth_hold
  if (!hold || noSpans(r)) return nthLive(r, ct, cs, need, lim);
  const iv = spans4(r, ct, cs), live = (t) => iv.filter((x) => isLive(x, t)).length;
  for (const t of [...new Set(iv.map((x) => x[0]))].sort()) {
    if (lim && t > lim) break;
    if (live(t) < need) continue;
    const e4 = h4(arriveHm(t, o, hold));
    if (iv.filter(([, z]) => z && t < z && z < e4).every(([, z]) => live(z) >= need)) return t;
  }
  return null;
}
function regFill(r, ct, cs, need, o, l4, hold = 0) {   // 파이썬 _reg_fill
  for (let m = o; m <= m4(l4); m++) {
    let ok = true;
    for (let k = 0; k <= hold; k++) if (liveNames(r, ct, cs, h4(m + k)).length < need) { ok = false; break; }
    if (ok) return h4(m);
  }
  return null;
}
function chipFilter(inp) {                             // 파이썬 chip_filter — 화면에서 끈 칩 · 칩 칸
  const st = inp.set || {}, lst = (k) => (Array.isArray(st[k]) ? st[k].map(String) : null);
  let cols = lst("chipCols") && lst("chipCols").length ? new Set(lst("chipCols")) : null;
  const known = lst("chipKnown");
  if (cols && known && known.length) for (const c of inp.ovChips || []) if (!known.includes(c)) cols.add(c);
  return { off: new Set(lst("chipOff") || []), subOff: new Set(lst("subOff") || []), cols };
}
function subsOf(inp, r, c, split) {                    // 파이썬 _subs_of
  const V = inp.consts.viSubs;
  let raw = (r.subs || {})[c];
  raw = Array.isArray(raw) ? raw : raw ? [raw] : [];
  if (c !== V.chip) return raw;
  if (!(r.chips || []).includes(c)) return [];
  const ts = [hm4(r.viAt), hm4(r.surgeAt)].filter(Boolean).sort();
  const t = ts.length ? ts[0] : null;
  return [t === null ? V.unknown : t < split ? V.before : V.after, ...raw.filter((x) => !V.drop.includes(x))];
}
function chipOn(inp, r, c, cf, split) {                // 파이썬 _chip_on
  if (cf.off.has(c) || (cf.cols && !cf.cols.has(c))) return false;
  if ((r.chips || []).includes(c)) { const sb = subsOf(inp, r, c, split); return !sb.length || sb.some((x) => !cf.subOff.has(`${c}|${x}`)); }
  return Boolean((r.chipTime || {})[c]);
}
function setWin(inp) {                                 // 파이썬 _set_win — 전날까지 조합 표의 칩 묶음 오른 비율
  const m = new Map();
  for (const t of (inp.comboDay || {}).tab || []) if (t.upPct !== null && t.upPct !== undefined) m.set(setKey(t.chips || []), t.upPct);
  return m;
}
function starts(r, ct, c) {                            // 파이썬 _starts
  const s = (r.chipSpans || {})[c];
  if (s && s.length) return new Set(s.filter((x) => x[0]).map((x) => String(x[0]).replace(/:/g, "").slice(0, 4)));
  return ct[c] ? new Set([ct[c]]) : new Set();
}
function momentPx(r, ct, cs, T, need) {                // 파이썬 _moment_px — 값만
  const hm = `${T.slice(0, 2)}:${T.slice(2)}`;
  const done = cs.filter((c) => starts(r, ct, c).has(T));
  const secs = done.map((c) => ((r.chipSec || {})[c] || {})[hm]).filter(Boolean).sort();
  const k = Math.max(1, need - (cs.length - done.length));
  const last = secs.length >= k ? secs[k - 1] : null, cpx = r.chipPx || {};
  if (last && (r.seenPx || {})[last]) return r.seenPx[last];
  if (last && last.endsWith(":00") && secs.length >= Math.min(k, done.length)) return cpx[hhmm(m4(T) - 1)] ?? null;
  return cpx[hm] ?? null;
}
function buyPointPx(inp, b, r, ct, need, o, lim, mode) {   // 파이썬 buy_point 의 값(px)만 — 칩 N개 찬 때 산 값
  const e = in4(r), meta = b.meta || {};
  const cs = chips930(inp, r, ct, lim);
  const T = nthLive(r, ct, cs, need, lim);
  if (!T) return null;
  const at = meta.pxMinAt || {};
  const p1_ = hm4(at["1"]) || h4(o + 1);
  const lv = noSpans(r) ? cs : cs.filter((c) => spans4(r, ct, [c]).some((x) => isLive(x, T)));
  const cpx = r.chipPx !== null && r.chipPx !== undefined && T >= p1_ ? momentPx(r, ct, lv, T, need) : null;
  if (r.chipPx !== null && r.chipPx !== undefined && !cpx && T > p1_ && (meta.chipPx || {}).ok) return null;
  if (cpx) return cpx;
  const mh = (k) => hm4(at[String(k)]) || h4(o + k);
  const mv = (k) => { if (k === 1) return p9(r); let v = (r.pxMin || {})[String(k)]; v = v && typeof v === "object" ? v.px : v; return isNum(v) && v > 0 ? v : null; };
  if (mode === "open" && !(T <= mh(1) && mv(1))) return e && isNum(r.buy) && r.buy > 0 ? r.buy : null;
  const p1 = mh(1), v1 = T <= p1 ? mv(1) : null;
  if (v1) return v1;
  for (const k of inp.consts.pxMin) {
    if (k === 1 && T <= p1) break;
    if (T <= mh(k)) { const v = mv(k); if (v) return v; break; }
  }
  if (e && e >= T && isNum(r.buy) && r.buy > 0) return r.buy;
  for (const t of b.times || []) { const v = (r.px || {})[t]; if (t >= T && isNum(v) && v > 0) return v; }
  return null;
}
function buyCap(out, top) {                            // 파이썬 _buy_cap
  const res = []; let n = 0;
  for (const x of out) { if (!x.info.late930) { if (n >= top) continue; n++; } res.push(x); }
  return res;
}
const minChip = (st) => { const v = st.minChip; if (v === true) return 1; if (!v) return 1; const n = typeof v === "number" ? Math.trunc(v) : /^\s*[-+]?\d+\s*$/.test(String(v)) ? parseInt(v, 10) : NaN; return Number.isFinite(n) ? Math.max(1, n) : 1; };

// 칩 N개 날 차례 — { got:[{r, info, key}] 자르기 전 · order:[줄] 자른 뒤 · sendAt }
function chipOrder(inp, S, b, o, nowM, why) {
  const st = inp.set || {}, C = inp.consts, meta = b.meta || {};
  const rows = (b.rows || []).concat(meta.outRows || []);
  const R = o + S.sendMin, l4 = h4(R);
  const need = minChip(st), on = S.turnOn, tmin = S.turnMin, fn = S.top, wait = C.buyWaitMin;
  const cf = chipFilter(inp);
  const off = o - (C.openAt[0] * 60 + C.openAt[1]);
  const split = String(meta.viSplit || hhmm(C.viSplitAt[0] * 60 + C.viSplitAt[1] + off)).replace(":", "");
  const csOf = (r, ct, lim) => chips930(inp, r, ct, lim).filter((c) => chipOn(inp, r, c, cf, split));
  const win = setWin(inp);
  const mode = st.buy === "open" ? "open" : "p1";
  let until = st.buyLate930 === true ? 23 * 60 + 59 : C.chipUntil[0] * 60 + C.chipUntil[1];   // 파이썬 buy930_fill 의 칩 세는 끝(늦게 연 날은 그만큼 뒤)
  if (st.buyLate930 !== true && off > 0) until += off;
  const bpx = (r) => buyPointPx(inp, b, r, ctOf(r), need, o, h4(until), mode);
  if (S.buyWhen === "arrive") return chipArrive(inp, S, b, rows, o, nowM, need, on, tmin, csOf, win, bpx);
  const reg = S.buySession !== "pre";
  const riseS = {};
  if (!(nowM < R + 2 || !rows.length)) {               // 파이썬 _rise_send — 체크 봉 끝 종가 ÷ 여는 분 시가
    const codes = rows.map((r) => r.code), cl = m1Px(inp, codes, R, "close"), op = m1Px(inp, codes, o, "open");
    for (const r of rows) { const o0 = op[r.code] || (isNum(r.open) && r.open > 0 ? r.open : null); if (cl[r.code] && o0) riseS[r.code] = round2((cl[r.code] / o0 - 1) * 100); }
  }
  let got = [];
  const seen = new Set();
  for (const r of rows) {
    if (seen.has(r.code)) continue;
    seen.add(r.code);
    const ct = ctOf(r), cs = csOf(r, ct, l4);
    let T = nthLive(r, ct, cs, need, l4);
    if (!T) continue;
    let tm = m4(T);
    if (reg && tm < o) { T = regFill(r, ct, cs, need, o, l4); if (!T) continue; tm = m4(T); }
    if (reg && liveNames(r, ct, cs, l4).length < need) continue;
    const n = tm - o, dec = o + Math.max(1, n) + 1;
    if (nowM < dec) continue;
    const tv = turnAt(inp, r, n);
    if (on && tv === null && nowM < dec + wait) continue;
    if (on && (tv === null || tv < tmin)) continue;
    const px = reg ? null : bpx(r);
    if (reg && nowM < R + 2) continue;
    if (!reg && px === null && r.chipPx !== null && r.chipPx !== undefined && (meta.chipPx || {}).ok && tm > o + 1) continue;
    const rs = riseS[r.code] ?? null, ua = win.get(setKey(liveNames(r, ct, cs, T))) ?? null;
    got.push({ key: [-(ua !== null ? ua : -1e9), -(rs !== null ? rs : -1e9), -(r.cap || 0), r.code], r,
               info: { kind: "찬", px, at: hhmm(Math.max(dec - 1, tm)), chipAt: hhmm(tm), turn: tv, rise: rs, upAvg: ua } });
  }
  if (reg && got.length) {                             // 산 값 = 체크한 다음 분 1분봉 시가 · 없으면 안 삼
    const pr = m1Px(inp, got.map((x) => x.r.code), R + 1, "open");
    got = got.filter((x) => pr[x.r.code] !== undefined).map((x) => ({ ...x, info: { ...x.info, px: pr[x.r.code], at: hhmm(R + 1) } }));
  }
  got = stableSort(got, (x) => x.key);
  const full = got.slice();                            // 파이썬 meta._comboFull — 채움 전 · 종목 수로 자르기 전
  let out = got.slice();
  if (need > 1 && st.fill === true && out.length < fn && nowM >= R + 2) {   // 칩 N−1개 줄로 채움(파이썬 같은 자리)
    const have = new Set(out.map((x) => x.r.code));
    const cand = []; let waitF = false;
    for (const r of rows) {
      if (have.has(r.code)) continue;
      const ct = ctOf(r), ts = liveAt(r, ct, csOf(r, ct, l4), l4);
      if (ts.length !== need - 1) continue;
      const tv = turnAt(inp, r, R - o);
      if (on && tv === null && nowM < R + 2 + wait) { waitF = true; continue; }
      if (on && (tv === null || tv < tmin)) continue;
      cand.push([r, tv, ts.length, ts.length ? ts[ts.length - 1] : null]);
    }
    if (!waitF && cand.length) {
      const codes = cand.map((x) => x[0].code);
      const pr = m1Px(inp, codes, R, "close"), op = m1Px(inp, codes, o, "open"), pb = reg ? m1Px(inp, codes, R + 1, "open") : pr;
      const pick = [];
      for (const [r, tv, nc, last] of cand) {
        if (reg && pb[r.code] === undefined) continue;
        const p = pr[r.code], o0 = isNum(r.open) && r.open > 0 ? r.open : op[r.code];
        const rise = p && o0 ? round2((p / o0 - 1) * 100) : null;
        pick.push({ key: [-(rise !== null ? rise : -1e9), -nc, -(r.cap || 0), r.code], r,
                    info: { kind: "채움", px: pb[r.code] ?? null, at: reg ? hhmm(R + 1) : hhmm(R), chipAt: last ? `${last.slice(0, 2)}:${last.slice(2)}` : null, turn: tv, rise } });
      }
      out = out.concat(stableSort(pick, (x) => x.key).slice(0, fn - out.length));
    }
  }
  return { full, order: buyCap(out, fn), sendAt: hhmm(R) };
}

// 칩 N개 날 「들어온 때 + N분」 — 파이썬 _buy_arrive
function chipArrive(inp, S, b, rows, o, nowM, need, on, tmin, csOf, win, bpx) {
  const C = inp.consts, meta = b.meta || {}, M = S.arriveMin, wait = C.buyWaitMin;
  const E = C.arriveLast - M + 1, l4 = h4(E - 1);
  const pend = [], seen = new Set();
  for (const r of rows) {
    if (seen.has(r.code)) continue;
    seen.add(r.code);
    const ct = ctOf(r), cs = csOf(r, ct, l4);
    let T = nthHold(r, ct, cs, need, l4, M, o);
    if (!T) continue;
    let tm = m4(T);
    if (S.buySession !== "pre" && tm < o) { T = regFill(r, ct, cs, need, o, l4, M); if (!T) continue; tm = m4(T); }
    const n = tm - o, dec = o + Math.max(1, n) + 1, bm = arriveHm(T, o, M);
    if (nowM < Math.max(dec, M ? bm + 1 : dec)) continue;
    const tv = turnAt(inp, r, n);
    if (on && tv === null && nowM < dec + wait) continue;
    if (on && (tv === null || tv < tmin)) continue;
    let px = null;
    if (!M) {
      px = bpx(r);
      if (px === null && r.chipPx !== null && r.chipPx !== undefined && (meta.chipPx || {}).ok && tm > o + 1) continue;
    }
    const ua = win.get(setKey(liveNames(r, ct, cs, T))) ?? null;
    pend.push({ r, T, tm, bm, dec, tv, px, ua });
  }
  const codes = pend.map((x) => x.r.code), op = m1Px(inp, codes, o, "open"), pxs = {};
  if (M) for (const bm of [...new Set(pend.map((x) => x.bm))]) pxs[bm] = m1Px(inp, pend.filter((x) => x.bm === bm).map((x) => x.r.code), bm - 1, "close");
  const got = pend.map(({ r, tm, bm, dec, tv, px, ua }) => {
    if (M) px = (pxs[bm] || {})[r.code] ?? null;
    const o0 = op[r.code] || (isNum(r.open) && r.open > 0 ? r.open : null);
    const rise = px && o0 ? round2((px / o0 - 1) * 100) : null;
    return { key: [bm, -(ua !== null ? ua : -1e9), -(rise !== null ? rise : -1e9), -(r.cap || 0), r.code], r,
             info: { kind: "찬", px, at: M ? hhmm(bm) : hhmm(Math.max(dec - 1, tm)), chipAt: hhmm(tm), turn: tv, rise, upAvg: ua, late930: tm >= o + C.comboUntilMin } };
  });
  const full = stableSort(got, (x) => x.key);
  return { full, order: buyCap(full, S.top), sendAt: hhmm(C.arriveLast - M) };
}

export function calc(inp) {
  if (!inp || !inp.board) return { order: [], full: [], rest: [], rows: {}, pick: null, unsupported: "재료 없음(그날 판 없음)" };
  const S = settings(inp);
  const b = inp.board || {};
  const o = inp.openMin;
  const nowM = b.day === inp.now.day ? inp.now.min : 24 * 60;
  const pa = String((inp.set || {}).pickAt || "");    // 고른 분 「HH:MM」 — 있으면 그 분이 기준(재권님 「고른분이 기준이되게 해줘」 12-03 15:0x) · 없으면 지금 셈 그대로
  let pm = null;
  if (pa) {
    const P = (inp.consts || {}).pick || {};
    const tm = (x) => { const d = String(x || "").replace(":", ""); return /^\d{4}$/.test(d) ? Number(d.slice(0, 2)) * 60 + Number(d.slice(2)) : null; };
    const inR = (r) => Array.isArray(r) && tm(r[0]) !== null && tm(r[1]) !== null && tm(r[0]) <= pm && pm <= tm(r[1]);
    pm = /^\d{2}:\d{2}$/.test(pa) ? tm(pa) : null;
    const bad = (w) => ({ day: b.day, order: [], full: [], rest: [], rows: {}, pick: null, unsupported: w, sendAt: null, pickAt: pa });
    if (pm === null) return bad("고른 분 꼴이 「HH:MM」 이 아님");
    if (inR(P.reg)) { S.buySession = "reg"; S.buyWhen = "fix"; S.sendMin = pm - o; }        // 정규장 — 고른 분 봉이 체크 봉 · 산 값 다음 봉 시가
    else if (inR(P.pre)) { S.buySession = "pre"; S.pickPre = hhmm(pm) + ":59"; }           // 프리장 — 고른 분 봉이 끝날 때 그 순간 체결가
    else return bad(`고른 분이 고를 수 있는 범위 밖(프리장 ${(P.pre || []).join("~") || "못 읽음"} · 정규장 ${(P.reg || []).join("~") || "못 읽음"})`);
    S.pickAt = pa;
  }
  const rows = (b.rows || []).concat((b.meta || {}).outRows || []);
  const out = { day: b.day, order: [], full: [], rest: [], rows: {}, pick: null, unsupported: null, sendAt: S.pickPre ? pa : hhmm(o + S.sendMin) };
  if (pa) { out.pickAt = pa; out.pickWait = nowM < pm + (S.pickPre ? 1 : 2); }   // 오늘 판 — 고른 분(프리장) · 산 값 봉(정규장)이 아직 안 굳음 · 그 줄은 아직 안 나옴(0 으로 안 냄)
  const why = [];
  if (!S.comboOn) {                                    // 칩 개수로 사기 — 파이썬 buy_order 칩 N개 갈래(12-09)
    if (inp.m1Err) why.push(`그날 1분봉 못 읽음(${inp.m1Err})`);
    else if (S.pickPre) why.push("칩 개수로 사기 · 프리장 고른 분 — 서버에 그 셈이 없음");
    if (why.length) { out.unsupported = why.join(" · "); return out; }
    const res = chipOrder(inp, S, b, o, nowM, why);
    out.full = res.full.map((x) => x.r.code);
    out.order = res.order.map((x) => x.r.code);
    if (!pa) out.sendAt = res.sendAt;
    const outSet = new Set(((b.meta || {}).outRows || []).map((r) => r.code));
    res.order.concat(res.full).forEach((x) => {
      if (out.rows[x.r.code]) return;
      const i = res.order.indexOf(x);
      out.rows[x.r.code] = { buyPx: x.info.px, buyAt: x.info.at, buyRank: i >= 0 ? i + 1 : null, chipAt: {}, nChipAt: x.info.chipAt, kind: x.info.kind, upAvg: x.info.upAvg, rise: x.info.rise, turn: x.info.turn,
                             ...(outSet.has(x.r.code) ? { out: true, outAt: x.r.outAt || null } : {}) };
    });
    return out;
  }
  if (S.comboAuto === false) why.push("손으로 고른 조합 — 서버도 아직 못 셈");
  if (why.length) { out.unsupported = why.join(" · "); return out; }
  const { pk, fill } = comboFill(inp, S, b, rows, o, why);
  out.pick = pk;
  if (why.length) { out.unsupported = why.join(" · "); return out; }
  const { got, rest } = comboOrder(inp, S, b, o, nowM, fill);
  out.full = got.map((x) => x.r.code);
  let nTop = 0;                                       // 파이썬 _buy_cap — 9시 30분 뒤 들어온 종목(late930)은 종목 수와 상관없이 삼
  out.order = got.filter((x) => { if (x.info.late930) return true; if (nTop >= S.top) return false; nTop++; return true; }).map((x) => x.r.code);
  out.rest = rest.map((x) => x.r.code);
  const outSet = new Set(((b.meta || {}).outRows || []).map((r) => r.code));
  const preM = S.buySession === "pre";                // 프리장 — 조합 된 때는 프리장에 찬 때(기록) · 산 때는 프리장 여는 시각 + 확정 N분(12-03 재권님 「나」)
  const cAt = (bb) => (preM ? bb.preFill || bb.preAt || bb.at : bb.at) || null;
  const outF = (r) => (outSet.has(r.code) ? { out: true, outAt: r.outAt || null } : {});   // 판에서 빠진 줄 — 화면이 그 줄을 그리게(12-03 위메이드맥스)
  got.forEach((x, i) => {
    const bb = fill.get(x.r) || {};
    out.rows[x.r.code] = { buyPx: x.info.px, buyAt: x.info.at, buyRank: i + 1, chipAt: bb.chipAt || {}, comboAt: cAt(bb), comboKey: x.info.combo, upAvg: x.info.upAvg, comboN: x.info.comboN, ...outF(x.r) };
  });
  for (const x of rest) {
    const bb = fill.get(x.r) || {};
    out.rows[x.r.code] = { buyPx: null, buyAt: null, buyRank: null, chipAt: bb.chipAt || {}, comboAt: cAt(bb), comboKey: x.info.combo, below: true, ...outF(x.r) };
  }
  return out;
}
