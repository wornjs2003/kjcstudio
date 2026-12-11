#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 우리말 이름: 「됐다」 훅 — 룰 문서 「총칙」 표 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳 · 2026-12-07)
"""「그대로 · 됨 · 됐습니다」 를 잰 근거 없이 쓰면 잡는 훅 — 두 자리 (2026-12-03 지시).

재권님 말씀 그대로다(개념정의 창 · 12-03) — 「정리해준대로 코딩이 안되는것들이 있는데 왜 됬다고 하지?? 제대로 검증하고 해줘야지」 →
「앞으로 그렇게 한다는것도 못믿겟는데?」 → 「스스로 안그럴 방법을 찾아야 하지 않을까?」 → 「다해놔」.
그날 개념정의가 매수 칸 뜻 문서의 「지금 코드」 칸을 코드 주석만 읽고 「그대로」 로 열 칸 넘게 채웠다 — qa 가 판으로 재 보니 여럿이 달랐다.
룰은 룰 「됨이라고 보고하지 않는다 — 넣은 값을 적는다」 · 「「까닭을 찾았다 · 됐다」 는 재현하고 고친 뒤 다시 잰 것이 있을 때만 올린다」.

두 자리에서 돈다 — 입력 꼴로 가른다.
  ① 답 끝(Stop)          마지막 답에 「그대로입니다 · 됐습니다 · 고쳤습니다 · 확인했습니다 · 표 칸 「됨」」 이 있는데
                         답 어디에도 잰 근거 낱말(잼 · 재 봄 · 재현 · 실측 · 돌려 봄 · 찍음 · 셈 · 「확인 안 됨」 · 「짐작」)이 없다
  ② 문서 쓰기(PreToolUse Write · Edit)  저장소 `temp/` · 세션 임시 폴더의 .html · .md 에서 같은 낱말이 든 **줄(표 줄)** 에
                         그 줄 안 근거 낱말이 없다 — 표는 칸마다 근거가 붙어야 해서 줄로 센다

세지 않는 자리 — 코드블록 · 「 」 인용 · 「그대로 둡니다 · 그대로 두고」(남겨 둔다는 뜻이지 재 봤다는 말이 아니다).
못 본다 — 「잼」 이라고 거짓으로 적은 것(그 줄의 누가 · 무엇으로를 그 세션 기록과 대 봐야 갈린다) · Bash 로 쓴 문서.

`KJC_MEASURED_HOOK=block|look|off` — 처음은 알리기만(look). qa 가 지난 답 · 문서로 재생해 헛걸림을 잰 뒤 막기를 재권님께 여쭌다
(hook-readable · hook-hash 와 같은 길). 같은 턴에 두 번 막지 않는다(`stop_hook_active`). 못 읽으면 조용히 지나간다.
걸린 것은 logs/measured.log 에 한 줄(qa 가 센다).
"""
import json
import os
import re
import sys
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hook_guard  # noqa: E402 — 엄격 스위치 · 파일 다시 읽기(훅 고장 감싸개)

try:
    import hook_retry as _retry
except Exception:
    _retry = None

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

MODE = os.environ.get("KJC_MEASURED_HOOK", "look")
LOG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs", "measured.log")

FENCE = re.compile(r"```.*?(?:```|\Z)", re.S)
QUOTE = re.compile(r"「[^「」\n]*」")
TAGS = re.compile(r"<[^>]+>")
# 「됐다 · 그대로다」 라고 단정하는 꼴
CLAIM = re.compile(
    r"그대로(?:입니다|이다|다(?=[\s.,·|)]|$)|임(?=[\s.,·|)]|$))"
    r"|됐습니다|됐다(?=[\s.,·|)]|$)|되었습니다"
    r"|고쳤습니다|고쳐졌습니다|확인했습니다|확인됐습니다|확인되었습니다"
    r"|(?:^|\|)\s*(?:그대로|됨|됐음)\s*(?=\||$)"
    r"|(?:^|[—:]\s*)(?:그대로|됨)\s*$"
    r"|그대로(?=\s*[.(]|\s*$)",          # 「그대로.」 · 「그대로(…)」 · 줄 끝 — 12-03 사고 꼴(qa 재생 · 처음 판은 못 잡음)
    re.M)
# 무엇에 대한 단정인가 — 코드 · 화면 · 값에 대한 것만 센다(「폴더를 만들었습니다」 · 「차례는 그대로」 같은 한 일 보고를 빼려고 · qa 재생 12-03 답 끝 20% 걸림)
SUBJ = re.compile(r"코드|화면|셈|동작|칸|값|판(?:이|은|에|을|의|\b)|되는지|맞게|맞는지")
# 룰이 시키는 짧은 꼴 확인란 — 단정이 아니다(qa 재생 359 턴 헛걸림)
SHORT = re.compile(r"여쭌 것 그대로입니다")
# 남겨 둔다는 뜻 — 단정이 아니다
KEEP = re.compile(r"그대로\s*(?:둡|두고|둠|두었|뒀|남|따릅|씁|옮)|(?:\S+|[\d%]\s)(?:이|가)\s+(?:됐|되었)(?:습니다|다)"   # 「0 이 됐습니다」 — 숫자 뒤 띄어 쓴 조사(qa 표본 12-11)
                  r"|(?:정하신|두신|미뤄\s*두신|말씀하신|시키신)\s*그대로")
# 답 끝은 「그대로입니다 · 이다」 처럼 끝맺은 단정만 — 홀로 선 「그대로.」 · 표 칸 「그대로」 는 「바뀌지 않음」 설명이 대부분(qa 셋째 재생 12-03)
ANSWER_CLAIM = re.compile(
    r"그대로(?:입니다|이다|다(?=[\s.,·|)]|$))"
    r"|됐습니다|됐다(?=[\s.,·|)]|$)|되었습니다"
    r"|고쳤습니다|고쳐졌습니다|확인했습니다|확인됐습니다|확인되었습니다", re.M)
# 부정 — 「아직 안 고쳤습니다」 는 단정이 아니다
NEG = re.compile(r"(?:안|못|않)\s*$")   # 말씀 옮김(qa 12-03)   # 「두 곳이 됐다」 는 「무엇이 되었다」(qa 12-03)
# 잰 근거 · 못 쟀다는 표시
EVID = re.compile(
    r"잼|잰\b|잰 |쟀|재 ?봤|재 ?봄|재 ?보니|재현|다시 ?잼|실측|돌려 ?봤|돌려 ?봄|돌려 ?보니|찍었|찍어 ?봤|찍어 ?보니"
    r"|셈했|세었|세 ?봤|세 ?보니|확인 ?안 ?됨|못 ?잼|못 ?쟀|못 ?가름|짐작|curl|check-|shot\.py|py_compile|종료 ?[0-2]\b|통과 ?\d"
    r"|qa ?(?:가|이|의)"                  # 남이 잰 것을 옮김 — 누가 쟀는지 적혀 있으면 근거로 본다
    r"|견줘|견줌|견주니|점검|통과했|확인됐|받았|떴|\(\s*[\d,.]+(?:\s*[·/]\s*[\d,.]+)*\s*\)"   # 동작 결과 · 괄호 안 잰 숫자(qa 재생 12-03 둘째 판)
    r"|그림으로|일으켜|\d[\d,.]*\s*(?:→|->)\s*[\d,.]*\d")   # 그림 · 다시 일으킴 · 전후 숫자(qa 셋째 재생)


def last_text(path):
    hook_guard.need_file(path)
    try:
        with open(path, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - (1 << 20)))
            lines = f.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return ""
    for line in reversed(lines):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("type") != "assistant" or r.get("isSidechain") or r.get("isApiErrorMessage") \
                or (r.get("message") or {}).get("model") == "<synthetic>":
            continue
        t = [b.get("text", "") for b in (r.get("message") or {}).get("content") or []
             if isinstance(b, dict) and b.get("type") == "text"]
        if any(x.strip() for x in t):
            return "\n".join(t)
    return ""


def clean(text):
    return QUOTE.sub("「」", FENCE.sub("\n", text or ""))


def claims(line, pat=CLAIM):
    s = KEEP.sub("", SHORT.sub("", line))
    return [m.group(0).strip(" |—:") for m in pat.finditer(s) if not NEG.search(s[:m.start()])]


def scan(lines, width, pat=CLAIM, ev=None, skip=()):
    """단정 줄마다 — 그 줄과 앞 width 줄에 무엇(코드 · 화면 · 값)이 있고, 그 줄 · 앞뒤 width 줄에 근거가 없으면 낸다.
    ev — 근거를 찾을 줄(「 」 안을 지우기 전) · skip — 세지 않을 줄(Edit 의 고치기 전 글에 이미 있던 줄)."""
    ev = ev or lines
    out = []
    for i, line in enumerate(lines):
        if line in skip:
            continue
        c = claims(line, pat)
        if not c:
            continue
        near = "\n".join(lines[max(0, i - width):i + 1])
        around = "\n".join(ev[max(0, i - width):i + width + 1])
        if SUBJ.search(near) and not EVID.search(around):
            out.append("「%s」 — %s" % (c[0], re.sub(r"\s+", " ", line).strip()[-60:]))
    return out


def check_answer(text):
    """마지막 답 — 코드 · 화면 · 값에 대한 끝맺은 단정 줄에 가까운 근거가 없으면 낸다(근거는 「 」 안도 본다)."""
    raw = FENCE.sub("\n", text or "").splitlines()
    return scan([QUOTE.sub("「」", x) for x in raw], 1, ANSWER_CLAIM, raw)


def doc_lines(text):
    t = FENCE.sub("\n", text or "")
    t = re.sub(r"</t[dh]>\s*<t[dh][^>]*>", " | ", t, flags=re.I)   # html 표 한 줄을 한 줄로
    t = re.sub(r"</(?:tr|p|li|div|h\d)>|<br\s*/?>", "\n", t, flags=re.I)
    lines = [re.sub(r"\s+", " ", QUOTE.sub("「」", TAGS.sub(" ", x))).strip() for x in t.splitlines()]
    return [x for x in lines if x]


def check_doc(text, old=""):
    """문서 — html 은 태그를 걷어 글 줄로 · 「지금 코드」 와 「그대로.」 가 다른 줄이어도 앞 줄을 함께 본다.
    Edit 는 고치기 전 글에 이미 있던 줄을 세지 않는다 — 옛 줄을 잡아 다른 줄만 고쳐도 막히지 않게(qa 12-03)."""
    return scan(doc_lines(text), 2, skip=set(doc_lines(old)))


def in_scope(path):
    p = os.path.realpath(path or "").replace("\\", "/")
    return p.endswith((".html", ".htm", ".md")) and ("/temp/" in p or "/scratchpad/" in p)


def log(sid, where, hits):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s\t%s\t%s\t%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), sid, where, " / ".join(hits[:5])))
    except OSError:
        pass


REASON = ("잰 근거 없이 「그대로 · 됐다」 를 썼습니다 — %s. 그 자리는 「잼(누가 · 무엇으로 · 시각)」 을 붙이거나, "
          "재지 않았으면 「확인 안 됨(코드 설명글만 읽음)」 · 「짐작」 으로 바꾸십시오. 재는 것은 qa 에 먼저 청합니다"
          "(룰 「됨이라고 보고하지 않는다 — 넣은 값을 적는다」 · 「「까닭을 찾았다 · 됐다」 는 재현하고 고친 뒤 다시 잰 것이 있을 때만 올린다」).")


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    if MODE == "off":
        return 0
    sid = data.get("session_id", "")
    try:
        if data.get("tool_name") in ("Write", "Edit", "MultiEdit"):
            ti = data.get("tool_input") or {}
            if not in_scope(ti.get("file_path")):
                return 0
            eds = [e for e in ti.get("edits") or [] if isinstance(e, dict)]
            text = ti.get("content") or ti.get("new_string") or "\n".join(e.get("new_string", "") for e in eds)
            old = "" if ti.get("content") else (ti.get("old_string") or "\n".join(e.get("old_string", "") for e in eds))
            hits = check_doc(text, old)
            if not hits:
                return 0
            log(sid, "문서", hits)
            reason = REASON % " / ".join(hits[:3])
            if MODE == "block":
                out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                              "permissionDecisionReason": reason}}
            else:
                out = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": reason},
                       "systemMessage": reason}
            print(json.dumps(out, ensure_ascii=False))
            return 0
        if data.get("stop_hook_active"):
            return 0
        text = data.get("last_assistant_message") or last_text(data.get("transcript_path") or "")
        hits = check_answer(text)
    except Exception:
        if hook_guard.STRICT:
            raise
        return 0
    if not hits:
        return 0
    log(sid, "답", hits)
    reason = REASON % " / ".join(hits[:3])
    if MODE == "block":
        print(json.dumps({"decision": "block", "reason": _retry.add(reason) if _retry else reason}, ensure_ascii=False))
    else:
        print(json.dumps({"systemMessage": reason}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import hook_guard
    sys.exit(hook_guard.run(main, "「됐다」 훅"))
