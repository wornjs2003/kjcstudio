#!/usr/bin/env python3
# 우리말 이름: 말씀 넣기 훅 — 룰 문서 · 룰 책이 이 이름으로 부른다(이 줄이 대응의 한 곳)
"""재권님 말씀을 그날 보드 말씀 장부 카드에 글 그대로 쌓는다 — 말씀 받는 자리(UserPromptSubmit) · 모든 창.

재권님 「기억에 기대지 말고 기록에 기대는 방향으로 해」 → 「이대로 해」 · 저장 자리 「가 로 해」(2026-12-10 11:5x · 작업우선순위 창).
문안 temp/개념정의-말씀장부.md 2번 — 세션이 고르지 않는다 · 열린 ▶ 에 답하신 짧은 말은 「답」 줄로(짝을 안 묻는다).

장부 쓰기 셈은 카드 도구(tools/board-card.py 의 cmd_say) 한 곳 · 이 훅은 거르기만 한다.
막지 않는다 — 보드를 못 읽으면 한 번 다시 해 보고, 그래도 못 쓰면 대기 파일(개발 폴더 logs/say-pending.jsonl · 모든 작업 폴더가 한 곳)에
남기고 그 세션 문맥에 「장부 못 씀」 한 줄을 낸다 · 다음에 아무 창에서 훅이 돌 때 대기 줄부터 장부에 넣는다(말씀은 막히지 않는다).
`KJC_SAY_HOOK=off` 로 끈다.
"""
import importlib.util
import json
import os
import re
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SHORT_ANSWER = 30          # ▶ 가 열린 뒤 이 글자 수 아래 말은 「답」 줄로 — 짐작 값(qa 재생으로 잰다)
ASK_HEADS = ("▶", "답 기다림(")   # 물음 끝줄 두 꼴 — 새 물음 ▶ · 걸린 물음 「답 기다림(시각 · 카드)」(「재권님이 확인하실 것은 맨 아래에 둔다」 1번 · 작업우선순위 잼 12:00 — 둘째 꼴을 못 봐 「응 그렇게 해」 가 말씀으로)
SKIP_HEAD = ("<", "/", "[자동 깨우기")   # 세션 메시지 · 작업 알림 · 명령(/clear 같은) · 깨우기 도구가 넣는 줄(WAKE_MARK)은 말씀이 아니다(작업우선순위 잼 12:08 — 말씀 11 로 쌓임)
PASTED = re.compile(r"<pasted_content\b[^>]*>(.*?)</pasted_content[^>]*>", re.S)   # 붙여 넣은 글 덩어리 — 재권님이 치신 말이 아니다
PASTED_LINES = 3           # 붙인 글만 있을 때 장부에 넣는 앞 줄 수
HERE = os.path.dirname(os.path.abspath(__file__))
LOG =os.path.join(os.path.dirname(HERE), "logs", "say-ledger.log")


RETRY_S = 1.5              # 보드를 못 읽었을 때 다시 해 보기 전 쉬는 초 — 훅 시간 한도 안


def pending_path():
    """대기 파일 — 모든 작업 폴더가 같은 .git 을 쓰므로 그 첫 작업 폴더(개발 폴더)의 logs 한 곳 · 못 찾으면 이 폴더 logs."""
    import subprocess
    if os.environ.get("KJC_SAY_PENDING"):           # 시험 자리
        return os.environ["KJC_SAY_PENDING"]
    try:
        common = subprocess.run(["git", "-C", HERE, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True, timeout=3).stdout.strip()
        root = os.path.dirname(common) if common.endswith(".git") else ""
    except (OSError, subprocess.SubprocessError):
        root = ""
    return os.path.join(root or os.path.dirname(HERE), "logs", "say-pending.jsonl")


FLUSH_BUDGET_S = 6.0       # 한 번 훅에서 장부에 넣는 데 쓰는 초 전부 — 훅 시간 한도(10초) 안 · 넘으면 남은 줄은 대기에 둔다


LOCK_WAIT_S = 3.0          # 잠금을 기다리는 초 — 넘으면 이번엔 넣지 않고 대기에 둠(쥔 쪽이 멈춰도 훅이 시간 한도에 안 죽게)


def _locked(fn):
    """대기 파일 잠금(옆 .lock 파일 flock) 안에서 fn(대기 경로) — 못 잡으면 OSError."""
    import fcntl
    p = pending_path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".lock", "a") as lk:
        t0 = time.time()
        while True:
            try:
                fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.time() - t0 > LOCK_WAIT_S:
                    raise OSError("잠금 기다림 넘음")
                time.sleep(0.05)
        try:
            return fn(p)
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN)


def _append(path, recs):
    with open(path, "a", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in recs)


def _read(path):
    """줄마다 읽음 — 깨진 줄은 건너뛰고 기록 · 없으면 빈 목록."""
    out = []
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError:
        return out
    for l in lines:
        if l.strip():
            try:
                out.append(json.loads(l))
            except ValueError:
                log("대기 줄 깨짐 — 건너뜀 · %s" % l[:60])
    return out


def _alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except OSError:
        return True


def keep_pending(rec):
    """말씀 한 줄을 대기 파일 끝에 — 잠금 안에서 · 못 하면 False."""
    try:
        return _locked(lambda p: (_append(p, [rec]), True)[1])
    except OSError:
        return False


def _take():
    """잠금 안에서 ① 죽은 훅이 가져갔다 남긴 「.taking.<pid>」 를 대기로 되살리고 ② 대기 줄을 내 「.taking.<pid>」 로 옮긴다 · (가져간 줄, 그 파일)."""
    import glob as _glob

    def take(p):
        for f in _glob.glob(p + ".taking.*"):
            try:
                pid = int(f.rsplit(".", 1)[1])
            except ValueError:
                continue
            if not _alive(pid):
                _append(p, _read(f))
                os.remove(f)
                log("죽은 훅이 가져간 줄을 되살림 · %s" % os.path.basename(f))
        mine = "%s.taking.%d" % (p, os.getpid())
        if os.path.exists(p):
            os.replace(p, mine)                    # 옮겨 둠 — 넣는 도중 죽어도 다음 훅이 되살린다
        return _read(mine), mine
    try:
        return _locked(take)
    except OSError:
        return [], None


def flush_pending(bc, budget=FLUSH_BUDGET_S):
    """대기 줄을 가져가 장부에 차례로 넣는다 — 넣은 줄은 내 가져간 파일에서 지우고 · 끝에 남은 줄은 대기로 되돌린다 · (넣은 줄 목록, 마지막 까닭)."""
    t0, put, why = time.time(), [], None
    recs, mine = _take()
    left = list(recs)
    for r in recs:
        if time.time() - t0 > budget:
            why = why or "시간 한도"
            break
        try:
            late = r.get("at") != time.strftime("%m-%d %H:%M")      # 다른 분에 받은 말씀만 「늦게 넣음」 꼬리
            text = "%s (%s 못 쓴 말씀 — 늦게 넣음)" % (r["text"], r["at"]) if late else r["text"]
            got = bc.cmd_say(text, r.get("window") or "?", kind=r.get("kind") or "말씀", note=r.get("note") or "", endq=r.get("endq") or "")
            log("%s%s %d · %s" % ("늦게 넣음 " if late else "", r.get("kind"), got.get("n", 0), r["text"][:40]))
            put.append(r)
            left.remove(r)
            if mine:
                with open(mine + ".tmp", "w", encoding="utf-8") as f:
                    f.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in left)
                os.replace(mine + ".tmp", mine)
        except (Exception, SystemExit) as e:
            why = "보드 못 읽음 — %s" % e if type(e).__name__ == "Unseen" else (str(e) if isinstance(e, SystemExit) else type(e).__name__)
            break
    if mine:
        try:
            _locked(lambda p: (_append(p, left), os.path.exists(mine) and os.remove(mine)))
        except OSError:
            pass                                   # 잠금을 못 잡으면 가져간 파일이 남는다 — 다음 훅이 되살린다(우리 pid 가 죽은 뒤)
    return put, why


def still_waiting(rid):
    """그 말씀이 아직 대기나 가져간 파일에 있나 — 다른 창이 대신 넣었으면 False."""
    import glob as _glob
    p = pending_path()
    return any(r.get("id") == rid for f in [p] + _glob.glob(p + ".taking.*") for r in _read(f))


def log(msg):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s %s\n" % (time.strftime("%m-%d %H:%M:%S"), msg))
    except OSError:
        pass


def split_pasted(raw):
    """(치신 말, 붙인 글) — 붙인 글 덩어리를 떼어 낸 나머지와 덩어리 안 글을 돌려준다 · 덩어리가 없으면 (raw, "")."""
    inner = [m.strip() for m in PASTED.findall(raw)]
    typed = re.sub(r"\s+", " ", PASTED.sub(" ", raw)).strip()
    return typed, "\n".join(x for x in inner if x)


def last_answer_has_box(path):
    """기록의 마지막 답 글 끝 열두 줄 안에 물음 끝줄(▶ · 답 기다림)이 있나 — 못 읽으면 False(「말씀」 으로 쌓는 쪽이 안전 — 짝을 물을 뿐)."""
    return bool(last_ask_line(path))


def last_ask_line(path):
    """기록의 마지막 답 글 끝 열두 줄 안 마지막 물음 끝줄(▶ · 답 기다림) 글 — 없거나 못 읽으면 빈 글.
    짧은 답의 짝은 이 물음 하나에만 단다(구멍 15 — 「응 해」 하나가 열린 물음 둘에 붙음)."""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.readlines()[-400:]
    except (OSError, TypeError):
        return ""
    for l in reversed(lines):
        try:
            d = json.loads(l)
        except ValueError:
            continue
        if d.get("type") != "assistant":
            continue
        texts = [c.get("text", "") for c in (d.get("message") or {}).get("content") or [] if isinstance(c, dict) and c.get("type") == "text"]
        if not texts:
            continue
        asks = [x.strip() for x in "\n".join(texts).splitlines()[-12:] if x.lstrip().startswith(ASK_HEADS)]
        return asks[-1] if asks else ""
    return ""


CARD_LINES = 5             # 말씀 받을 때 넣는 카드 줄 상한 — 문맥을 덜 먹게


def board_lines(bc):
    """말씀 받을 때 그 세션의 지금 할 일을 카드에서 읽어 넣는다 — 기억이 아니라 카드가 근거
    (재권님 「업무 총칙에 룰과 오늘 할일은 기억에 기대지 않고 룰문서와 카드를 참조하는 방향으로 정해줘. 훅도 만들어주고」 12-10 12:01)."""
    try:
        doc, _ = bc.read()
        ts = bc.tasks(doc)
        label = bc.label_of(bc.session_name())
    except Exception as e:
        log("카드 못 읽음 — %s" % type(e).__name__)
        return
    out = []
    today = bc.today_of(ts)
    if today is not None:
        subs = today.get("subs") or []
        out.append("오늘 우선 — %s · 하위 %d 중 끝 %d" % (today.get("text", "")[:50], len(subs), sum(1 for x in subs if x.get("done"))))
    mine = [t for t in ts if bc.who_of(t) == label and t.get("column") in ("doing", "review") and not bc.is_ledger(t)]
    mine.sort(key=lambda t: t.get("column") != "doing")          # 하는 일(doing) 먼저 · 검수 대기는 뒤
    room = CARD_LINES - len(out) - 1
    for t in mine[:room]:
        out.append("%s · %s" % (t.get("column"), (t.get("text") or "")[:60]))
    if len(mine) > room:
        out[-1] += " (외 %d장 — `python3 tools/board-card.py --mine`)" % (len(mine) - room)   # 다 안 보인다는 표시(qa 시뮬)
    if label == bc.LEDGER_OWNER:
        op, unf = bc.ledger_status(ts)
        if op or unf:
            out.append("말씀 장부 — 짝 없는 말씀 %d · 안 끝난 할 일 %d" % (len(op), len(unf)))
    if out:
        print("[지금 할 일 · 카드에서 읽음 — 기억이 아니라 이것이 근거] " + " / ".join(out[:CARD_LINES]))


def main():
    if os.environ.get("KJC_SAY_HOOK") == "off":
        return 0
    try:
        d = json.load(sys.stdin)
    except ValueError:
        return 0
    raw = (d.get("prompt") or "").strip()
    if "<cross-session-message" in raw:
        return 0
    text, pasted = split_pasted(raw)
    if not text and pasted:
        text = "(붙인 글만) " + " / ".join(pasted.splitlines()[:PASTED_LINES])   # 제 말 없이 붙인 글만이면 앞 몇 줄(문안 2번 「긴 글은 앞 몇 줄」)
    elif pasted:
        text = "%s (붙인 글 %d자 뺌)" % (text, len(pasted))
    if not text or text.startswith(SKIP_HEAD):
        return 0
    try:
        spec = importlib.util.spec_from_file_location("board_card", os.path.join(HERE, "board-card.py"))
        bc = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bc)
        typed = text.split(" (붙인 글 ")[0] if pasted else text   # 「답」 가름은 재권님이 치신 토막 길이로
        endq = last_ask_line(d.get("transcript_path"))
        kind = "답" if typed and not typed.startswith("(붙인 글만)") and len(typed) <= SHORT_ANSWER and endq else "말씀"
        rec = {"at": time.strftime("%m-%d %H:%M"), "text": text, "window": bc.session_name() or "?", "kind": kind, "endq": endq if kind == "답" else "",
               "note": d.get("transcript_path") or "", "id": "%s-%d" % (time.strftime("%H%M%S"), os.getpid())}
        if not keep_pending(rec):                  # 지금 말씀을 먼저 대기에 — 훅이 시간 한도에 죽어도 잃지 않게
            log("못 씀 — 대기 파일도 못 씀")
            print("[말씀 장부 못 씀 — 대기 파일도 못 씀] 이 말씀을 보드 장부에 못 적었습니다. 작업우선순위에 이 말씀을 알리십시오(룰북 일하는 방식 「말씀 장부」)")
            return 0
        t0 = time.time()
        put, why = flush_pending(bc)
        if not any(r.get("id") == rec["id"] for r in put) and why != "시간 한도" and time.time() - t0 < FLUSH_BUDGET_S / 2:
            time.sleep(RETRY_S)                    # 한 번 다시 — 남은 시간 안에서만
            more, why = flush_pending(bc, budget=max(0.0, FLUSH_BUDGET_S - RETRY_S - 1.0))
            put += more
        if not any(r.get("id") == rec["id"] for r in put) and still_waiting(rec["id"]):   # 다른 창이 대신 넣었으면 알리지 않음
            log("못 씀 — %s · 대기 파일에 남김" % (why or "?"))
            print("[말씀 장부 못 씀 — %s] 이 말씀을 보드 장부에 못 적었습니다. 대기 파일에 남겨 다음 훅이 장부에 넣습니다. 카드에 적는 일은 그대로 하십시오(룰북 일하는 방식 「말씀 장부」)" % (why or "?"))
            return 0
        board_lines(bc)
    except SystemExit as e:
        log("못 씀 — %s" % e)
    except Exception as e:
        log("못 씀 — %s" % type(e).__name__)
    return 0


if __name__ == "__main__":
    try:                                    # 세션 폴더 판이 낡아도 개발 폴더 판으로 돈다(구멍 13 — 감싸개 밖 훅) · 못 하면 이 판 그대로
        import importlib.util as _ilu
        _spec = _ilu.spec_from_file_location("hook_main_copy", os.path.join(os.path.dirname(os.path.abspath(__file__)), "hook_main_copy.py"))
        _hm = _ilu.module_from_spec(_spec)
        _spec.loader.exec_module(_hm)
        _hm.run_main_copy(__file__)
    except Exception:
        pass
    sys.exit(main())
