#!/usr/bin/env python3
# 우리말 이름: 단타 판 검증 도구
"""단타 판 검증 — 투자전략 단타 판의 단추 · 수치 칸을 다 눌러 보고, 누를 때마다 화면 차례가 셈 한 벌 · 서버 판과 맞는지 대 본다.

재권님 말씀 — 「단타수정할때마다 검증이 안되고 올라오는데 시황분석한테 이거 검증하는거 만들라고해. 버튼들 다 눌러보고 값들이 정확히
들어오는지 대조해봐야해」(2026-12-09 15:2x · 작업우선순위 창) → 「에그로 검증도 되나?」 → 「만들어」(18:3x · 시황분석 창).

    python3 company-setup/tools/check-dt30-board.py                 8771(이 폴더 서버) · 화면이 고른 날
    python3 company-setup/tools/check-dt30-board.py --port 8767     중간서버(검수) · --day 20261208 그 날 판
    python3 company-setup/tools/check-dt30-board.py --out <폴더>    결과를 남길 곳(기본 temp/)
    python3 company-setup/tools/check-dt30-board.py --port 8767 --limit-min 180   밤 한 번(재권님 「단타검증은 밤에 한번에」 12-11 12:3x · 「가 로 해」 13:1x)

맥미니 부하 — 단추는 한 번에 하나씩 · 단추 사이 쉼(--pause-ms) · 단추마다 결과를 바로 써서 멈추거나 시간 끝을 넘겨도 간 자리까지 남긴다
(12-11 낮 재생이 8771 처리기 96% 로 31분 넘게 돌고 멈췄을 때 몇 단추까지 갔는지 못 잼 — 결과를 끝에 한 번에 써서).

돌리는 길 — 에고 브라우저(`ego-browser nodejs`)에 화면을 열고 그 안에서 잰다. 쓰기(PUT · POST)는 화면의 fetch · XHR 를 막아 저장하지 않는다
(막은 수를 결과에 적는다 · 저장 안 한 고침은 새로고침하면 사라진다 — 12-08 화면 동작).

재는 것 — 셋
  ① 바탕 대조 — 저장값 그대로일 때 화면 차례(엿보기 `window.__dt30probe`)가 서버 판 `meta.buyRule.order` 와 같은가
  ② 단추마다 — 셈 칸 줄(#dt-pnl)의 단추 · 체크 칸을 하나씩 누르고, 수치 칸은 지금 값 + 1 을 넣어 본다. 누른 뒤
     화면이 쓰는 셈 칸으로 셈 한 벌(holdings/js/dt30-calc.js)을 새로 불러 돌린 차례와 화면 차례가 같은가 · 셈 칸이 정말 바뀌었나
  ③ 화면 줄 — 화면 차례의 종목이 다 판 줄(`td[data-co]`)에 보이는가
  누를 것은 화면에서 센다(목록을 박지 않는다) · 저장 단추(data-setsave)는 안 누른다
  단추는 순서 번호가 아니라 표지(종류 · data 칸 · 글)로 다시 찾는다 — 되돌린 화면에서 번호가 밀려도 같은 단추
  빈 수치 칸은 칸 안내 값(placeholder — 서버 기본) + 1 을 넣고, 안내 값이 없으면 1

판정 — 통과 · 걸림 · 못 잼 셋. 셈 한 벌이 못 하는 갈래(out.unsupported) · 그날 산 것 0 · 화면이 안 뜸은 「못 잼」 이다(0 으로 안 냄).
셈 칸이 안 바뀐 단추도 가른다 — 이미 켜진 단추 · 셈 칸 밖 보기 단추는 차례가 셈 한 벌과 같으면 통과 · 값을 안 받은 칸은 걸림.
꺼진 단추는 「꺼짐」(못 잼과 따로 셈) · 누르면 바로 저장하는 단추는 쓰기를 막으니 「못 잼」.
종료 0 다 통과 · 1 걸림 있음 · 2 못 잼만 있거나 못 엶.

결과 — <out>/시황분석-dt30검증-<시각>.json · .md(표) · .html(결과 보기 — 저장소 안이면 끝 줄에 그 포트 주소). --out 은 폴더만.
"""
import argparse
import html
import urllib.parse
import datetime
import json
import os
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SETTLE_MS = 800          # 화면이 이만큼 안 바뀌면 다 그린 것으로 본다(그리기 박자 · 서버 주기 아님)
STEP_WAIT_MS = 20000     # 한 단추 뒤 기다리는 끝
RUN_LIMIT_MIN = 90       # 다 누르는 데 드는 끝(분 · 되돌릴 때마다 새로고침) — 밤 한 번은 --limit-min 으로 늘림
PAUSE_MS = 1500          # 단추 사이 쉼 — 서버 · 맥미니 처리기를 쉬게(12-11 부하 · 작업우선순위 청)
FIND_WAIT_MS = 8000      # 되돌린 화면에서 그 단추가 다시 그려지기까지(없는 단추면 이만큼 버림)
OPEN_WAIT_MS = 90000     # 처음 판 줄이 그려지기까지(판이 커서 수십 초)
MEASURE_WAIT_MS = 180000  # 한 번 잼(셈 한 벌 · 서버 판 받기)이 끝나기까지 — 오늘 판은 수십 초

JS = r"""
const P = __ARGS__;
const task = await taskSpace(P.space);
const page = task.page("p1");
const out = { port: P.port, day: P.day, at: new Date().toISOString(), open: null, writesBlocked: 0, base: null, steps: [], domCheck: null };
// 화면 열기 — 쓰기 막기 · 엿보기 · 판 줄 · (날을 주면) 그 날까지. 셈 칸을 바꾼 단추 뒤에도 이것으로 저장값 화면으로 되돌린다(저장 안 한 고침은 새로고침하면 사라짐)
const fs = await import("node:fs/promises");
// 단추마다 지금까지를 바로 쓴다 — 멈추거나 시간 끝을 넘겨도 간 자리가 남게(done 이 false 면 덜 감)
const save = async () => { try { out.writesBlocked = (typeof blocked === "number" ? blocked : 0) + (await page.evaluate(() => window.__dt30blocked || 0).catch(() => 0)); } catch (e) {} await fs.writeFile(P.resultPath, JSON.stringify(out)); };
out.done = false;
let LS = null;   // 처음 연 때 이 브라우저 저장값(보는 달 · 펼침 등) — 단추가 바꿔 남긴 것을 되돌릴 때 씀
const boot = async () => {
  // 같은 주소(#dt)로 다시 가면 새로고침이 안 된다 — 빈 페이지를 거쳐야 저장 안 한 고침이 사라진다
  if (LS !== null) await page.goto("about:blank");
  await page.goto(`http://localhost:${P.port}/company-setup/strategy.html#dt`, { timeout: 60000 });
  if (LS === null) LS = await page.evaluate(() => JSON.stringify({ ...localStorage }));
  else if (await page.evaluate((ls) => { if (JSON.stringify({ ...localStorage }) === ls) return false; localStorage.clear(); for (const [k, v] of Object.entries(JSON.parse(ls))) localStorage.setItem(k, v); return true; }, LS)) {
    await page.goto("about:blank");
    await page.goto(`http://localhost:${P.port}/company-setup/strategy.html#dt`, { timeout: 60000 }); }
  await page.evaluate(() => {
    window.__dt30blocked = 0;
    const f0 = window.fetch.bind(window);
    window.fetch = (u, o) => { const m = String((o && o.method) || "GET").toUpperCase(); if (m !== "GET" && m !== "HEAD") { window.__dt30blocked++; return Promise.reject(new Error("검증 중 — 쓰기 막음")); } return f0(u, o); };
    const s0 = XMLHttpRequest.prototype.send, o0 = XMLHttpRequest.prototype.open;
    XMLHttpRequest.prototype.open = function (m, ...a) { this.__m = String(m).toUpperCase(); return o0.call(this, m, ...a); };
    XMLHttpRequest.prototype.send = function (...a) { if (this.__m && this.__m !== "GET" && this.__m !== "HEAD") { window.__dt30blocked++; return; } return s0.apply(this, a); };
    navigator.sendBeacon = () => { window.__dt30blocked++; return false; };
  });
  const ok = await page.waitForFunction(() => window.__dt30probe && document.querySelectorAll("#dt-host td[data-co]").length > 0 && !window.__dt30probe.state().busy,
    undefined, { timeout: P.openWait }).then(() => true).catch(() => false);
  if (!ok) return "못 엶 — 엿보기 · 판 줄이 안 뜸(화면 코드가 이 서버에 아직 없거나 판이 비었음)";
  if (P.day) {   // 그 날로 가기 — 날 단추를 누름(화면이 고르는 길 그대로)
    const went = await page.evaluate((day) => { const b = document.querySelector(`#dt-host [data-day="${day}"]`); if (b) { b.click(); return true; } return false; }, P.day);
    if (!went) return `열림 · 날 단추 ${P.day} 못 찾음 — 화면이 고른 날로 잼`;
    const on = await page.waitForFunction((day) => { const S = window.__dt30probe.state(); return S.day === day && !S.busy && document.querySelectorAll("#dt-host td[data-co]").length > 0; },
      P.day, { timeout: P.openWait }).then(() => true).catch(() => false);
    if (!on) return `열림 · 날 단추 ${P.day} 눌렀으나 그 날 판이 안 뜸 — 화면이 고른 날로 잼`;
  }
  await page.waitForSelector("#dt-pnl", { timeout: 20000 }).catch(() => null);
  await page.evaluate(() => { window.__dt30ctl = () => { const box = document.querySelector("#dt-pnl"); if (!box) return [];
    return [...box.querySelectorAll("button, input[type=checkbox], input[data-set]")].filter((e) => !e.closest("[data-setsave]") && !e.closest("[role=tab]")); };   // 보기 탭(날 · 달 고르기)은 셈 칸이 아니라 뺌
    // 표지 — 순서 번호가 아니라 이것으로 다시 찾는다(다시 그려 수가 바뀌어도 같은 단추) · 같은 표지가 여럿이면 몇째인지 덧붙임
    // data 칸이 있으면 그것만 · 없을 때만 글(장 단추처럼 글에 종목 수가 붙어 바뀌는 단추가 있음)
    window.__dt30key = (e) => { const D = [...e.attributes].filter((a) => a.name.startsWith("data-") && a.name !== "data-tip").map((a) => a.name + "=" + a.value).sort();
      return [e.tagName, e.type || "", ...D, D.length ? "" : (e.textContent || "").trim().slice(0, 30)].join("|"); };
    window.__dt30keys = () => { const seen = {}; return window.__dt30ctl().map((e) => { const k = window.__dt30key(e); seen[k] = (seen[k] || 0) + 1; return k + "#" + seen[k]; }); };
    window.__dt30find = (key) => { const L = window.__dt30ctl(), K = window.__dt30keys(), i = K.indexOf(key); return i < 0 ? null : L[i]; };
  });
  return "열림";
};
let blocked = 0, reloads = 0;
try {
  out.open = await boot();
  if (out.open.startsWith("못 엶")) throw new Error("open");
  // 한 번 잰다 — 화면 엿보기 · 그 셈 칸으로 셈 한 벌 · (저장값 그대로면) 서버 판
  // 한 번 잼은 화면 안에서 띄워 두고 끝나기를 기다려 읽는다 — 에고 evaluate 는 15초 한도가 있고 늘릴 수 없음(오늘 판처럼 큰 판은 셈이 그보다 김 · 12-11 qa)
  const measure = async () => {
    await page.evaluate((stamp) => { window.__dt30m = null; window.__dt30mRun(stamp).then((r) => { window.__dt30m = r; }, (e) => { window.__dt30m = { error: String(e.message || e).slice(0, 120) }; }); }, Date.now());
    const ok = await page.waitForFunction(() => window.__dt30m !== null, undefined, { timeout: P.measureWait }).then(() => true).catch(() => false);
    if (!ok) throw new Error("한 번 잼이 " + P.measureWait / 1000 + "초 안에 안 끝남");
    const r = await page.evaluate(() => window.__dt30m);
    if (r && r.error) throw new Error("잼 오류 — " + r.error);
    return r;
  };
  const measureBody = async (stamp) => {
    const S = window.__dt30probe.state();
    const r = { day: S.day, dirty: S.dirty, preview: S.preview, order: S.order, full: S.full, set: S.set, calc: null, server: null, dom: null };
    const codes = [...new Set([...document.querySelectorAll("#dt-host td[data-co]")].map((e) => e.dataset.co).filter(Boolean))];   // 한 종목이 칸 여럿에 나와 서로 다른 종목으로 셈
    r.dom = { rows: codes.length, fullLen: S.full.length, missing: S.full.filter((c) => !codes.includes(c)) };   // 걸림 줄에 차례 길이 · 판 종목 수를 남김(12-12 첫 밤 걸림 넷 가름)
    try {
      const m = await import(`/holdings/js/dt30-calc.js?probe=${stamp}`);
      const j = await (await fetch(`/api/kis/dt30-calc-input?day=${encodeURIComponent(S.day)}`, { cache: "no-store" })).json();
      const inp = j && (j.data || j);
      if (!inp || !inp.board) r.calc = { note: "셈 재료 없음" };
      else { const X = m.calc({ ...inp, set: { ...(inp.set || {}), ...S.set, ...S.chip, ordBy: "srv" } });
        r.calc = X.unsupported ? { note: "셈 한 벌 못 함 — " + X.unsupported } : { order: X.order, full: X.full }; }
    } catch (e) { r.calc = { note: "셈 못 돌림 — " + String(e.message || e).slice(0, 80) }; }
    if (!S.dirty) {
      try { const j = await (await fetch(`/api/kis/dt30?day=${encodeURIComponent(S.day)}`, { cache: "no-store" })).json(); const d = j.data || j, br = (d.meta || {}).buyRule || {};
        r.server = { order: (br.order || []).map((x) => (x && x.code) || x), full: (br.full || []).map((x) => (x && x.code) || x) }; }
      catch (e) { r.server = { note: "서버 판 못 받음" }; }
    }
    return r;
  };
  const installMeasure = () => page.evaluate("window.__dt30mRun = " + measureBody.toString());
  await installMeasure();
  const settle = async () => {
    await page.waitForFunction((ms) => { const w = window; const s = w.__dt30probe.state(); const h = document.querySelector("#dt-host").innerHTML.length;
      if (s.busy || w.__dt30h !== h) { w.__dt30h = h; w.__dt30t = Date.now(); return false; } return Date.now() - (w.__dt30t || 0) > ms; }, P.settle, { timeout: P.stepWait }).catch(() => null);
  };
  await settle();
  out.base = await measure();
  const KEYS = await page.evaluate(() => window.__dt30keys());
  const n = KEYS.length;
  out.controls = n;
  if (!n) out.open = out.open + " · 셈 칸 줄(#dt-pnl)을 못 찾음";
  const baseSet = JSON.stringify(out.base && out.base.set);
  const lim = P.max > 0 ? Math.min(n, P.max) : n;
  await save();
  for (let i = 0; i < lim; i++) {
    if (i) { await save(); await new Promise((r) => setTimeout(r, P.pause)); }   // 한 번에 하나 · 단추 사이 쉼
    // 조합 표 체크 칸처럼 나중에 받아 그리는 칸이 있어, 되돌린 화면에서는 그 표지가 나올 때까지 기다린다
    await page.waitForFunction((key) => !!window.__dt30find(key), KEYS[i], { timeout: P.findWait }).catch(() => null);
    const before = await page.evaluate(() => JSON.stringify(window.__dt30probe.state().set));
    const wb0 = await page.evaluate(() => window.__dt30blocked || 0);
    const did = await page.evaluate((key) => {
      const e = window.__dt30find(key); if (!e) return { what: "사라짐", key };
      const name = (e.getAttribute("aria-label") || e.textContent || e.dataset.set || "").trim().slice(0, 30);
      const attrs = [...e.attributes].filter((a) => a.name.startsWith("data-") && a.name !== "data-tip").map((a) => `${a.name}=${a.value}`).join(" ").slice(0, 60);
      if (e.disabled || e.closest("[disabled]") || e.getAttribute("aria-disabled") === "true") return { what: "꺼짐", name, attrs };   // 이 저장값에서는 눌리지 않는 단추
      if (e.matches("input[data-set]")) {
        const v = String(e.value || "").replace(/,/g, "").trim();
        // 빈 칸은 서버 기본값(칸 안내 값 placeholder)으로 셈하므로 기본값 + 1 을 넣어야 셈이 바뀐다 · 안내 값이 없으면 1
        const ph = String(e.placeholder || "").replace(/,/g, "").trim();
        if (v !== "" && !Number.isFinite(Number(v))) return { what: "칸", name, attrs, skip: "숫자 아닌 칸 — 넣을 값을 못 고름" };
        const phN = Number(ph), hm = /^(\d{1,2}):(\d{2})$/.exec(ph);   // 시각 칸(매도 시각 — 안내 값 「15:20」 꼴)은 30분 앞 시각을 같은 꼴로
        const tAgo = (h, m) => { const t = Math.max(0, h * 60 + m - 30); return `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`; };
        e.value = v === "" ? (hm ? tAgo(+hm[1], +hm[2]) : ph !== "" && Number.isFinite(phN) ? String(phN + 1) : "1") : String(Number(v) + 1); e.dispatchEvent(new Event("change", { bubbles: true })); return { what: "칸", name, attrs, put: e.value };
      }
      const was = e.classList.contains("is-active");   // 누르기 전에 켜져 있었나 — 다시 누르면 그대로가 맞는 단추
      e.click(); return { what: e.matches("input") ? "체크" : "단추", name, attrs, active: was };
    }, KEYS[i]);
    if (did.what === "꺼짐") { out.steps.push({ i, ...did, verdict: "꺼짐", why: "이 저장값에서 꺼진 단추 — 안 눌림(켜지는 저장값에서 따로 잼)" }); continue; }
    if (did.skip || did.what === "사라짐") { out.steps.push({ i, ...did, verdict: "못 잼", why: did.skip || "되돌린 화면에 같은 표지의 단추가 없음 — 저장값에 따라 생기는 단추" }); continue; }
    await settle();
    const m = await measure();
    const changed = before !== JSON.stringify(m.set);
    const wrote = (await page.evaluate(() => window.__dt30blocked || 0)) > wb0;   // 누르면 바로 저장하는 단추 — 쓰기를 막아 결과를 못 봄
    let verdict, why;
    const same = m.calc && !m.calc.note && JSON.stringify(m.calc.full) === JSON.stringify(m.full) && JSON.stringify(m.calc.order) === JSON.stringify(m.order);
    if (!changed && wrote) { verdict = "못 잼"; why = "누르면 바로 저장하는 단추 — 검증은 쓰기를 막아 결과를 못 봄"; }
    else if (!changed && did.what === "칸") { verdict = "걸림"; why = `넣은 값 ${did.put} 을 셈 칸이 안 받음 — 저장 전 셈 칸이 그대로`; }
    else if (!changed && did.active) { verdict = same ? "통과" : "걸림"; why = same ? `이미 켜진 단추 — 셈 칸 그대로가 맞음 · 차례 ${m.full.length} 종목 = 셈 한 벌` : "이미 켜진 단추인데 차례가 셈 한 벌과 다름"; }
    else if (!changed) { verdict = same ? "통과" : "걸림"; why = same ? `셈 칸 밖 단추(보기 · 열기) — 셈 칸 · 차례 그대로 · 차례 ${m.full.length} 종목 = 셈 한 벌` : "셈 칸은 그대로인데 화면 차례가 셈 한 벌과 다름"; }
    else if (!m.calc || m.calc.note) { verdict = "못 잼"; why = (m.calc && m.calc.note) || "셈 없음"; }
    else if (JSON.stringify(m.calc.full) !== JSON.stringify(m.full) || JSON.stringify(m.calc.order) !== JSON.stringify(m.order)) { verdict = "걸림";
      const df = JSON.stringify(m.calc.full) !== JSON.stringify(m.full);
      const [a1, b1, nm] = df ? [m.full, m.calc.full, "산 차례"] : [m.order, m.calc.order, "산 상위"];
      why = `${nm} — 화면 ${a1.length}(${a1.slice(0, 6).join(" ")}) ↔ 셈 한 벌 ${b1.length}(${b1.slice(0, 6).join(" ")})` + (m.preview ? "" : " · 화면이 셈 한 벌 미리 보기를 안 씀"); }
    else if (m.dom.missing.length) { verdict = "걸림"; why = `화면 차례 종목 ${m.dom.missing.length} 개가 판 줄에 없음(${m.dom.missing.slice(0, 5).join(" ")}) · 차례 ${m.dom.fullLen} · 판 종목 ${m.dom.rows}`; }
    else { verdict = "통과"; why = `차례 ${m.full.length} 종목 같음`; }
    out.steps.push({ i, ...did, verdict, why, preview: m.preview });
    if (JSON.stringify(m.set) !== baseSet || m.day !== (out.base && out.base.day)) {   // 셈 칸이 저장값과 달라졌으면 다음 단추 전에 저장값 화면으로 되돌림
      blocked += await page.evaluate(() => window.__dt30blocked || 0);
      const b2 = await boot(); reloads++; await installMeasure();
      if (b2 !== "열림") { out.steps.push({ i, what: "되돌리기", verdict: "못 잼", why: b2 }); break; }
      await settle();
    }
  }
  out.writesBlocked = blocked + await page.evaluate(() => window.__dt30blocked || 0);
  out.reloads = reloads;
  out.done = true;
} catch (e) { const msg = String(e.message || e).slice(0, 200); if (!out.open) out.open = "못 엶 — " + msg; else if (msg !== "open") out.error = msg; }   // 열린 뒤 오류도 남김(12-11 qa — 날 없이 돌리면 「누를 것 None」 로만 남았음)
await fs.writeFile(P.resultPath, JSON.stringify(out));
console.log("RESULT-FILE:" + P.resultPath);
await task.finish({ keep: [] });
"""


def verdict_base(b):
    if not b:
        return "못 잼", "바탕 못 잼"
    if b.get("dirty"):
        return "못 잼", "저장값과 다른 셈 칸으로 떴음"
    s = b.get("server") or {}
    if s.get("note"):
        return "못 잼", s["note"]
    if not s.get("full") and not b.get("full"):
        return "못 잼", "그 날 산 종목 0 — 견줄 차례가 없음"
    if s.get("full") == b.get("full") and s.get("order") == b.get("order"):
        return "통과", "화면 차례 = 서버 판 차례 %d 종목" % len(b.get("full") or [])
    return "걸림", "화면 %d(%s) ↔ 서버 %d(%s)" % (len(b.get("full") or []), " ".join((b.get("full") or [])[:5]),
                                              len(s.get("full") or []), " ".join((s.get("full") or [])[:5]))


def close_space(name):
    """끊긴 재생의 에고 공간을 닫는다 — 안 닫으면 그 탭이 서버를 계속 부른다(12-11 시험: 끊은 뒤 8771 처리기 85% · 닫자 0%)."""
    js = ("const s = (await listTaskSpaces()).filter((x) => x.ownership === 'agent' && (x.name || x.title || '') === %s);"
          "for (const x of s) { const t = await taskSpace(x.id); await t.finish({ keep: [] }); } console.log('닫음 ' + s.length);") % json.dumps(name)
    try:
        subprocess.run(["ego-browser", "nodejs"], input=js, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        pass


def summary_line(R, count, bv, bw):
    """끝 한 줄 — 밤 한 번 감싸개가 카드에 그대로 옮긴다(통과 · 걸림 · 못 잼 · 꺼짐 · 덜 감)."""
    if R is None:
        return "단타 판 검증 한 줄 — 못 잼 · %s" % bw
    head = "통과 %d · 걸림 %d · 못 잼 %d · 꺼짐 %d" % tuple(count.get(k, 0) for k in ("통과", "걸림", "못 잼", "꺼짐"))
    return "단타 판 검증 한 줄 — 포트 %s · 날 %s · 바탕 %s · 단추 %s 중 %d 잼 · %s%s" % (
        R.get("port"), (R.get("base") or {}).get("day") or "화면이 고른 날", bv, R.get("controls"),
        len(R.get("steps") or []), head, " · " + R["stopped"] if R.get("stopped") else "")


def main():
    ap = argparse.ArgumentParser(description="단타 판 검증 — 단추를 다 눌러 화면 차례를 셈 한 벌 · 서버 판과 대 본다")
    ap.add_argument("--port", type=int, default=8771)
    ap.add_argument("--day", default="")
    ap.add_argument("--out", default=os.path.join(ROOT, "temp"))
    ap.add_argument("--max", type=int, default=0, help="앞에서 몇 개만 누름(시험용 · 0 = 다)")
    ap.add_argument("--pause-ms", type=int, default=PAUSE_MS, help="단추 사이 쉼(밀리초)")
    ap.add_argument("--limit-min", type=int, default=RUN_LIMIT_MIN, help="다 누르는 데 드는 끝(분) — 넘으면 간 자리까지 결과로 냄")
    a = ap.parse_args()
    if os.path.splitext(a.out)[1]:   # qa 덧 — 파일 이름을 주면 폴더로 만들던 것
        print("못 잼 — --out 은 폴더입니다(받은 것: %s)" % a.out)
        return 2
    gate = os.path.join(ROOT, "tools", "load_gate.py")   # 무거운 일 머리의 부하 셈(룰북 자리와서버 「맥미니 부하 기준」 6번)
    if os.path.exists(gate):
        g = subprocess.run([sys.executable, gate], capture_output=True, text=True)
        if g.returncode == 2:
            print("부하 넘음 — 기다림 · 안 돌림: " + g.stdout.strip()[:200])
            print(summary_line(None, {}, "못 잼", "부하 넘음 — 안 돌림"))
            return 2
        if g.returncode == 1:
            print("부하 주의 — 알리기만: " + g.stdout.strip()[:200])
    os.makedirs(a.out, exist_ok=True)
    rpath = os.path.abspath(os.path.join(a.out, ".dt30검증-%d.raw.json" % os.getpid()))
    args = {"port": a.port, "day": a.day, "settle": SETTLE_MS, "stepWait": STEP_WAIT_MS, "openWait": OPEN_WAIT_MS, "findWait": FIND_WAIT_MS, "measureWait": MEASURE_WAIT_MS, "resultPath": rpath, "max": a.max, "pause": a.pause_ms,
            "space": "단타 판 검증 %s · %d" % (datetime.datetime.now().strftime("%H:%M:%S"), os.getpid())}
    script = JS.replace("__ARGS__", json.dumps(args))
    tail = ""
    try:
        p = subprocess.run(["ego-browser", "nodejs"], input=script, capture_output=True, text=True, timeout=a.limit_min * 60)
        tail = (p.stdout + p.stderr)[-800:]
    except OSError as e:
        print("못 잼 — 에고 브라우저를 못 돌림: %s" % type(e).__name__)
        print(summary_line(None, {}, "못 잼", "에고 브라우저를 못 돌림"))
        return 2
    except subprocess.TimeoutExpired:
        tail = "시간 끝 %d분을 넘김 — 간 자리까지 냄" % a.limit_min   # 단추마다 쓴 결과가 남아 있음
        close_space(args["space"])
    try:
        with open(rpath, encoding="utf-8") as f:
            R = json.load(f)
        os.remove(rpath)
    except (OSError, ValueError):
        print("못 잼 — 결과 파일 없음 · 에고 출력 끝:\n" + tail)
        print(summary_line(None, {}, "못 잼", "결과 파일 없음(에고가 안 떠 있거나 화면을 못 엶)"))
        return 2
    if not R.get("done"):
        R["stopped"] = "덜 감 — 누를 것 %s 개 가운데 %d 개까지 · %s" % (R.get("controls"), len(R.get("steps") or []), tail[-120:] or "에고가 중간에 멈춤")
    bv, bw = verdict_base(R.get("base"))
    R["baseVerdict"] = {"verdict": bv, "why": bw}
    steps = R.get("steps") or []
    count = {}
    for s in steps:
        count[s["verdict"]] = count.get(s["verdict"], 0) + 1
    stamp = datetime.datetime.now().strftime("%m%d-%H%M")
    os.makedirs(a.out, exist_ok=True)
    jp = os.path.join(a.out, "시황분석-dt30검증-%s.json" % stamp)
    mp = os.path.join(a.out, "시황분석-dt30검증-%s.md" % stamp)
    with open(jp + ".tmp", "w", encoding="utf-8") as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    os.replace(jp + ".tmp", jp)
    lines = ["# 단타 판 검증 — %s · 포트 %s · 날 %s" % (R.get("at", "")[:16], R.get("port"), (R.get("base") or {}).get("day") or a.day or "화면이 고른 날"), "",
             "화면 — %s · 쓰기 막음 %s 번 · 누를 것 %s 개 · 되돌린 번 %s" % (R.get("open"), R.get("writesBlocked"), R.get("controls"), R.get("reloads"))
             + (" · **%s**" % R["stopped"] if R.get("stopped") else ""), "",
             "**바탕(저장값) — %s** · %s" % (bv, bw), "",
             "**단추마다** — " + " · ".join("%s %d" % (k, v) for k, v in sorted(count.items())), "",
             "| 차례 | 무엇 | 이름 · 표지 | 판정 | 까닭 |", "|---|---|---|---|---|"]
    for s in steps:
        lines.append("| %s | %s | %s %s | %s | %s |" % (s["i"], s.get("what", ""), (s.get("name") or "").replace("|", "/"),
                                                  (s.get("attrs") or "").replace("|", "/"), s["verdict"], (s.get("why") or "").replace("|", "/")))
    with open(mp + ".tmp", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    os.replace(mp + ".tmp", mp)
    # 결과 보기 페이지 — 결론 한 줄 먼저 · 판정별로 접음 · 같은 포트가 temp/ 를 낸다 · 색 · 글꼴은 theme.css(선 없음)
    hp = os.path.join(a.out, "시황분석-dt30검증-%s.html" % stamp)
    esc = lambda x: html.escape(str(x if x is not None else ""))
    head = "바탕 %s · " % bv + " · ".join("%s %d" % (k, v) for k, v in sorted(count.items()))
    parts = ["<!DOCTYPE html><html lang=ko><head><meta charset=utf-8><title>단타 판 검증 %s</title>" % esc(stamp),
             "<link rel=stylesheet href=/assets/css/theme.css><style>body{margin:24px;max-width:1100px}"
             "table{border-collapse:collapse;width:100%}td,th{padding:4px 8px;text-align:left;vertical-align:top}"
             "summary{cursor:pointer;font-weight:600;margin:12px 0}</style></head><body>",
             "<h1>단타 판 검증 — %s</h1>" % esc(head),
             "<p>포트 %s · 날 %s · 누를 것 %s 개</p><p>되돌린 번 %s · 쓰기 막음 %s 번</p>" % (esc(R.get("port")), esc((R.get("base") or {}).get("day") or a.day),
                                                                       esc(R.get("controls")), esc(R.get("reloads")), esc(R.get("writesBlocked"))),
             "<p>바탕(저장값) — %s · %s</p>" % (esc(bv), esc(bw))]
    for k in ["걸림", "못 잼", "꺼짐", "통과", "바뀜 없음"]:
        rows = [x for x in steps if x["verdict"] == k]
        if not rows:
            continue
        parts.append("<details%s><summary>%s %d</summary><table><tr><th>차례<th>무엇<th>이름 · 표지<th>까닭</tr>" % (" open" if k == "걸림" else "", esc(k), len(rows)))
        parts += ["<tr><td>%s<td>%s<td>%s %s<td>%s</tr>" % (esc(x["i"]), esc(x.get("what")), esc(x.get("name")), esc(x.get("attrs")), esc(x.get("why"))) for x in rows]
        parts.append("</table></details>")
    with open(hp + ".tmp", "w", encoding="utf-8") as f:
        f.write("\n".join(parts) + "</body></html>\n")
    os.replace(hp + ".tmp", hp)
    print("\n".join(lines[:7]))
    print(summary_line(R, count, bv, bw))
    print("결과 — %s" % mp)
    rel = os.path.relpath(os.path.abspath(hp), ROOT)
    if not rel.startswith(".."):
        print("결과 보기 — http://localhost:%d/%s" % (a.port, urllib.parse.quote(rel)))
    if not R.get("open", "").startswith("열림"):
        return 2
    if bv == "걸림" or count.get("걸림"):
        return 1
    if R.get("stopped"):   # 덜 감 — 다 통과로 읽지 않는다
        return 2
    if bv == "걸림" or count.get("걸림"):
        return 1
    if count.get("통과") or bv == "통과":
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
