#!/usr/bin/env python3
# 우리말 이름: 말하기 전 초안 검사
"""재권님께 드리는 답 초안을 내기 전에 답 끝 훅 여섯과 같은 셈으로 잰다.

답 끝 훅은 글이 화면에 나간 뒤에 돌아, 막히면 막힌 글과 고친 글이 둘 다 보인다.
그래서 초안을 먼저 이 도구로 재고 걸린 줄을 고친 뒤 낸다(재권님 「가」 12-08 11:5x · 카드 「재권님께 말하기 전에 정리」).

    python3 tools/answer-check.py <<'끝'
    (초안 글)
    끝
    python3 tools/answer-check.py <초안.txt>

셈은 각 훅 파일의 함수를 가져다 쓴다 — 두 벌 두지 않는다.
  한국어(hook-korean.judge) · 커밋 번호(hook-hash.candidates · commits) · 확인란(hook-confirm-box.judge)
  주소 꼴(hook-link-path.find · glued) · 읽기 쉬움(hook-readable.check) · 「됐다」(hook-measured.check_answer)
못 보는 것 — 되풀이 갈래(기록이 있어야 셈) · 도구 사이 중간 안내(초안 밖 · 처음부터 한국어 한 줄로 쓴다).

종료 0 걸린 것 없음 · 1 걸림 · 2 못 잼(초안이 비었거나 훅을 못 불러옴).
돌린 것은 logs/answer-check.log 에 한 줄(시각 · 세션 폴더 · 걸린 수) — 안 돌린 답을 셀 때 쓴다.
"""
import importlib.util
import os
import sys
import time

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOG = os.path.join(ROOT, "logs", "answer-check.log")


def load(name):
    """훅 파일(이름에 - 가 있어 import 로 못 부름)을 모듈로 읽는다."""
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def checks(text):
    """(갈래, 걸린 것 목록) 들 — 못 부른 갈래는 「못 잼」 으로."""
    out = []

    def run(label, fn):
        try:
            out.append((label, fn() or []))
        except Exception as e:
            out.append((label, ["못 잼 — " + type(e).__name__]))

    def korean():
        k = load("hook-korean")
        why = k.judge(text)
        return [why] if why else []

    def hashes():
        h = load("hook-hash")
        return ["커밋 번호 「%s」 — 일 이름으로" % w for w in h.commits(ROOT, h.candidates(text))]

    def confirm():
        return load("hook-confirm-box").judge(text)

    def links():
        lp = load("hook-link-path")
        box, body, long_ = lp.glued(text)
        r = ["확인란에 파일 경로 — http 주소로: " + p for p in lp.find(text)]
        r += ["주소 뒤에 글자가 붙음: " + u for u in box + body]
        r += ["한글이 긴 주소 — 파일 이름을 짧게: " + u for u in long_]
        r += ["백틱 없는 주소 — 백틱으로 감싸기(안 감싸면 파랗게 안 보임): " + u for u in lp.bare(text)]
        r += ["그림 주소에 「물음 · 답 칸 · 보이나」 세 줄 없음(물음에 그림으로 답했으면 · 화면 고친 그림이면 무시): " + u for u in lp.no_answer_cell(text)[:2]]
        return r

    def readable():
        return load("hook-readable").check(text)

    def measured():
        return ["잰 근거 없는 단정 " + x for x in load("hook-measured").check_answer(text)]

    run("한국어", korean)
    run("커밋 번호", hashes)
    run("확인란", confirm)
    run("주소 꼴", links)
    run("읽기 쉬움", readable)
    run("「됐다」", measured)
    return out


def log(n):
    try:
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write("%s\t%s\t%s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.getcwd(), n))
    except OSError:
        pass


def main():
    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            text = f.read()
    else:
        text = sys.stdin.read()
    if not text.strip():
        print("못 잼 — 초안이 비었습니다")
        return 2
    res = checks(text)
    hits = [(lab, x) for lab, xs in res for x in xs]
    broken = [x for _, x in hits if x.startswith("못 잼")]
    log(len(hits))
    if not hits:
        print("걸린 것 없음 — 여섯 갈래(%s)" % " · ".join(lab for lab, _ in res))
        return 0
    for lab, x in hits:
        print("· %s — %s" % (lab, x))
    print("걸린 줄만 고쳐 다시 재고 내십시오.")
    return 2 if broken and len(broken) == len(hits) else 1


if __name__ == "__main__":
    sys.exit(main())
