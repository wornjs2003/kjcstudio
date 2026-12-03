# -*- coding: utf-8 -*-
"""투자전략 「룰」 · 「종목」 탭 정의 글 — 룰 문서에 두고 내주고 받는다 (2026-12-03).

재권님 「룰텝의 정의 글에다가 내가 수정할수 있게 하고 저장한다」(12-03 11:0x 개념정의 창) · 「룰 안에다가 넣어줘」(10:5x) →
안 「룰 문서에 두기 · 비밀번호 없이(지금 룰 칸 저장과 같은 길) · 고친 칸만 저장」 에 「응」(12-03 11:2x 개발1 창).
화면(그리기 · 끼움 자리 {set.…} 채우기)은 시황분석1 · 기본 글 파일은 개념정의 · 이 파일은 내주기 · 받기만.

    기본 글      저장소 data/dt30-rule-text.json — {ver, _읽는법, rule:[{id, no, title, body:[줄…]}], stock:[…]} · 개념정의가 씀 · 서버는 읽기만
    저장본       룰 문서 strategy-rules 의 rules.dt30Text = {"rule": {id: [줄…]}, "stock": {id: [줄…]}} — 칸마다 글(body)만 · 제목 · 차례는 기본 글 것
    GET          /api/board/rule-text → data {rule:[{id, no, title, body, source}], stock:[…]} · source doc(저장본) | default(기본 글) | none(둘 다 없음 · body null)
    PUT          /api/board/rule-text  {"data": {"rule": {id: [줄…] | null}, "stock": {…}}, "updatedAt": <GET 에서 받은 값>}
                 → 보낸 id 만 바꿈(안 보낸 칸 · 칸 값 rules.chips · rules.dt30 은 그대로) · null 이면 그 칸 저장본을 빼 기본 글로 돌림 ·
                 그 사이 남이 문서를 썼으면 409 · 꼴이 틀리면 400

사람이 고치는 글이라 덮어쓰기 되는 자리다 — 루트 「서버는 받은 정보를 더하기만 한다」 1번(룰 문서는 받은 정보가 아님).
옛 판은 문서 저장(docstore)이 저장마다 남긴다(문서 폴더 git · 없으면 history/) — 여기서 따로 남기지 않는다.
세션 서버는 /api/board/ 를 통째로 상류(8765)에 넘기므로(kis_proxy._board_via_upstream) 이 셈은 개발 서버 한 곳에서만 돈다.
수정 비밀번호(edit_key)는 걸지 않는다 — 11-11 재권님 「우선 나중에 하고」 홀딩 · 지금 룰 칸 저장과 같은 문턱. 그 비밀번호가 켜지면 이 PUT 도 같은 문턱에 넣는다.
"""

import copy
import json
import os

import docstore

DOC = "strategy-rules"
TABS = ("rule", "stock")
FILE_REL = "data/dt30-rule-text.json"
FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), *FILE_REL.split("/"))
MAX_LINES = 400          # 칸 하나 줄 수 상한 — 잘못 보낸 큰 몸이 문서를 키우지 않게
MAX_LINE = 2000          # 줄 하나 글자 수 상한


class BadBody(ValueError):
    """몸 꼴이 틀림 — 400. 글은 화면에 보일 한국어."""


def _default():
    """(기본 글 dict | None, 읽었나). 파일이 없거나 깨졌으면 (None, False)."""
    try:
        with open(FILE, encoding="utf-8") as f:
            d = json.load(f)
        return (d if isinstance(d, dict) else None), isinstance(d, dict)
    except Exception:
        return None, False


def _saved(doc):
    """룰 문서의 rules.dt30Text — 없으면 {}."""
    t = ((doc or {}).get("rules") or {}).get("dt30Text") if isinstance(doc, dict) else None
    return t if isinstance(t, dict) else {}


def _body_ok(v):
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def read():
    """GET 응답 몸(ok 빼고) — {"data": {...}, "meta": {...}}."""
    doc = docstore.read_doc(DOC) or {}
    dfl, file_read = _default()
    saved = _saved(doc)
    out = {}
    for tab in TABS:
        sv = saved.get(tab) if isinstance(saved.get(tab), dict) else {}
        rows, seen = [], set()
        for x in ((dfl or {}).get(tab) or []):
            if not isinstance(x, dict) or not x.get("id"):
                continue
            i = x["id"]
            seen.add(i)
            if _body_ok(sv.get(i)):
                body, src = sv[i], "doc"
            elif _body_ok(x.get("body")):
                body, src = x["body"], "default"
            else:
                body, src = None, "none"
            rows.append({"id": i, "no": x.get("no"), "title": x.get("title"), "body": body, "source": src})
        for i, v in sv.items():                       # 저장본에만 있는 칸 — 기본 글에서 빠진 id · 제목 없이 뒤에
            if i not in seen and _body_ok(v):
                rows.append({"id": i, "no": None, "title": None, "body": v, "source": "doc"})
        out[tab] = rows
    return {"data": out,
            "meta": {"updatedAt": docstore.doc_updated_at(DOC), "ver": (dfl or {}).get("ver"), "file": FILE_REL, "fileRead": file_read,
                     "note": "source doc 저장본(룰 문서 rules.dt30Text) · default 기본 글 파일 · none 둘 다 없음(body null) · "
                             "저장은 PUT 같은 주소 {data:{rule:{id:[줄…]|null}, stock:{…}}, updatedAt} — 보낸 칸만 · null 은 기본 글로 돌림 · 끼움 자리 {set.…} 는 화면이 채움"}}


def _patch(body):
    """PUT 몸 검사 → {tab: {id: [줄…] | None}}."""
    if not isinstance(body, dict) or not isinstance(body.get("data"), dict):
        raise BadBody("저장할 내용(data)이 없습니다.")
    p = {}
    for tab, m in body["data"].items():
        if tab not in TABS or not isinstance(m, dict):
            raise BadBody("탭은 rule · stock 만 됩니다.")
        for i, v in m.items():
            if not isinstance(i, str) or not i or len(i) > 40:
                raise BadBody("칸 id 가 틀렸습니다.")
            if v is not None and not _body_ok(v):
                raise BadBody("글은 줄(문자열) 목록이어야 합니다 — 칸 %s" % i)
            if v is not None and (len(v) > MAX_LINES or any(len(x) > MAX_LINE for x in v)):
                raise BadBody("글이 너무 깁니다 — 칸 %s" % i)
        p[tab] = m
    if not p:
        raise BadBody("바꿀 칸이 없습니다.")
    return p


def write(body):
    """PUT — 보낸 칸만 바꿔 룰 문서에 쓴다. 돌려줌 updatedAt. 남이 먼저 썼으면 docstore.DocConflict."""
    p = _patch(body)
    want = body.get("updatedAt")
    cur = docstore.doc_updated_at(DOC)
    if want != cur:
        raise docstore.DocConflict(cur)                 # 읽은 판과 지금 판이 다름(그 사이 바뀜 · 안 보냄) — 다시 읽고 쓰게 · 문서가 아직 없으면 둘 다 None
    doc = copy.deepcopy(docstore.read_doc(DOC) or {})
    rules = doc.setdefault("rules", {})
    if not isinstance(rules, dict):
        raise BadBody("룰 문서 꼴이 틀려 쓰지 않았습니다.")
    t = rules.get("dt30Text") if isinstance(rules.get("dt30Text"), dict) else {}
    for tab, m in p.items():
        cur_tab = t.get(tab) if isinstance(t.get(tab), dict) else {}
        for i, v in m.items():
            if v is None:
                cur_tab.pop(i, None)
            else:
                cur_tab[i] = v
        t[tab] = cur_tab
    rules["dt30Text"] = t
    docstore.write_doc(DOC, doc, history=True, if_updated_at=cur)
    return docstore.doc_updated_at(DOC)
