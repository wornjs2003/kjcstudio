#!/usr/bin/env python3
# 우리말 이름: 중간 안내 한국어 훅(도구 호출 전)
"""PreToolUse 훅 — 도구를 부르기 바로 전에 쓴 중간 안내가 한국어가 아니면 그 자리에서 한 번 잡는다 (2026-12-08 · 작업우선순위 배분
「처음부터 제대로 묻고 보고하게」 · 재권님 「처음부터 제대로 질문이나 보고를 하게끔 보완해주면 좋을거같은데 … 검증까지 다하고 알려줘」).

까닭 — 답 끝 훅(hook-korean.py)은 턴이 끝난 뒤 돌아, 그 턴의 영어 중간 안내 여러 줄을 한꺼번에 막고 세션이 그 줄들을 다시 써
재권님 화면에 같은 이야기가 두 번 보였다(12-08 막힌 20번 중 한국어 12 · 거의 다 중간 안내). 글은 이미 화면에 나갔으므로
보이기 전에 막을 수는 없다 — 대신 **첫 영어 줄에서 바로 알려 뒤 안내를 한국어로 쓰게 하고, 잡은 줄은 답 끝 훅이 다시 안 센다.**

    look       알리기만(additionalContext — 세션에 닿는다 · 도구는 그대로 돈다) · 잡은 줄을 logs/korean-early.json 에 적음
    block(기본) 그 도구 호출을 한 번 막고 「다시 쓰지 말고 이 도구를 그대로 다시 부르고 다음 안내부터 한국어」 — 같은 글은 한 번만 막는다

셈은 hook-korean.py 의 judge() 를 가져다 쓴다(두 벌 안 둠). 세는 것은 호출 앞의 세션 글뿐이다 — 도구 입력(세션 간 메시지 본문 · 명령)은 안 센다. 못 읽으면 조용히 지나간다(막지 않는다).
"""
import hashlib
import importlib.util
import json
import os
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook_guard  # noqa: E402 — 엄격 스위치 · 파일 다시 읽기(훅 고장 감싸개)
try:
    import hook_retry as _retry  # noqa: E402 — 막음 기록 한 줄(log_block)
except Exception:
    _retry = None

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MODE = os.environ.get("KJC_KOREAN_EARLY", "block")   # 기본은 한 번 막기 — 알리기만으로는 하루 잡힌 수가 안 줆
HERE = os.path.dirname(os.path.abspath(__file__))
SEEN = os.path.join(os.path.dirname(HERE), "logs", "korean-early.json")
KEEP_SEC = 2 * 24 * 3600          # 잡은 줄 기록을 들고 있는 시간 — 답 끝 훅이 같은 턴 안에서만 대 보면 되므로 넉넉히


def _korean():
    spec = importlib.util.spec_from_file_location("hook_korean", os.path.join(HERE, "hook-korean.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def key(text, path=""):
    """잡은 줄의 열쇠 — 세션 기록 경로 + 앞뒤 공백을 뺀 글의 해시(답 끝 훅이 같은 셈으로 찾는다 · 세션마다 가름 — qa 12-08)."""
    return hashlib.sha1((path + "\n" + text.strip()).encode("utf-8")).hexdigest()[:16]


def load_seen():
    try:
        with open(SEEN, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save_seen(d):
    now = time.time()
    d = {k: v for k, v in d.items() if isinstance(v, (int, float)) and now - v < KEEP_SEC}
    try:
        os.makedirs(os.path.dirname(SEEN), exist_ok=True)
        tmp = SEEN + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f)
        os.replace(tmp, SEEN)                     # 통째로 쓸 때는 임시 파일 + 바꿔 넣기(비우고 죽지 않게)
    except OSError:
        pass


def last_interim(kh, path):
    """이번 턴(마지막 사람 말 뒤)의 세션 글 덩어리들 — 도구가 끝난 뒤에 기록이 적혀, 바로 앞 안내는 다음 호출 때 보인다(12-09)."""
    texts = []
    last_interim.turn = ""
    for line in kh.tail_lines(path):
        r = kh._row(line)
        if not r or r.get("isSidechain"):
            continue
        if r.get("type") == "user":
            c = (r.get("message") or {}).get("content")
            if isinstance(c, list) and any(isinstance(x, dict) and x.get("type") == "tool_result" for x in c):
                continue                          # 도구 결과 줄은 넘김 — 이 훅이 도는 순간 바로 앞 안내는 아직 기록에 안 적혀 있다(도구가 끝난 뒤 한꺼번에 적힘 · 12-09 잼).
                                                  # 그래서 이 턴의 안내를 다 보고, 이미 잡은 줄은 SEEN 으로 건너뛴다 — 한 박자 늦게(다음 도구 호출 때) 잡힌다
            texts = []                            # 사람 말 — 그 앞 글은 앞 턴 것
            last_interim.turn = r.get("timestamp") or ""
            continue
        if r.get("type") != "assistant" or r.get("isApiErrorMessage"):
            continue
        m = r.get("message") or {}
        if m.get("model") == "<synthetic>":
            continue
        for b in m.get("content") or []:
            if isinstance(b, dict) and b.get("type") == "text" and b.get("text", "").strip():
                texts.append(b["text"])
    return texts


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if MODE == "off":
        return 0
    try:
        kh = _korean()
        path = data.get("transcript_path") or ""
        texts = last_interim(kh, path)
    except Exception:
        if hook_guard.STRICT:
            raise
        return 0
    seen = load_seen()
    hits = []
    for t in texts:
        k = key(t, path)
        if k in seen:
            continue
        why = kh.judge(t)
        if why:
            hits.append((k, why, t))
    if not hits:
        return 0
    for k, _, _ in hits:
        seen[k] = time.time()
    turn = "turn:" + key(getattr(last_interim, "turn", "") or "?", path)   # 한 턴에 한 번만 막는다(구멍 22 — 영어 줄 둘이면 도구가 두 번 멈춤) · 둘째부터 알리기만
    again = turn in seen
    seen[turn] = time.time()
    save_seen(seen)
    k, why, t = hits[0]
    msg = ("바로 앞 중간 안내가 한국어가 아닙니다(%s — 「%s…」). 그 줄은 다시 쓰지 않습니다 — 답 끝 훅도 이 줄은 다시 안 셉니다. "
           "다음 안내부터 처음부터 한국어 한 줄로 쓰거나 쓰지 않습니다(「재권님께 여쭙는 글은 읽기 쉽게」 6번)."
           % (why, t.strip().replace("\n", " ")[:40]))
    if MODE == "block" and not again:
        if _retry:
            _retry.log_block(msg)                 # 막음 기록 한 줄 — 매일 점검 「훅 막음 하루」 가 센다(구멍 20)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                 "permissionDecisionReason": msg + " 이 도구는 같은 명령 · 같은 인자 그대로 다시 부르십시오 — 다른 명령으로 돌지 않습니다(반쯤 간 일이 굳지 않게 · 창구 검토)."}},
                         ensure_ascii=False))
    else:
        # 알리기만도 세션에 닿게 additionalContext 로 — systemMessage 는 모델에 안 닿는다(qa 헤드리스 잼 12-08).
        # 안 닿으면 세션은 모르고 답 끝 훅도 이 줄을 건너뛰어 영어가 어디서도 안 걸린다
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": msg}},
                         ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import hook_guard
    sys.exit(hook_guard.run(main, "중간 안내 한국어 훅(도구 호출 전)"))
