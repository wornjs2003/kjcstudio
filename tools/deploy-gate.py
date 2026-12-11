# -*- coding: utf-8 -*-
"""옮기기 문턱 — 검수를 안 지난 커밋이 메인(8764) · 개발 서버(8765)로 딸려 가지 않게 (2026-10-15 재권님 「응 해줘」).

계기 — 2026-10-15 하루에 두 번(17:54 sign.js · 18:55 개발2 투자자 모달) 창구가 `main` 을 통째로 옮기면서 **검수 전 커밋이
메인까지 갔다.** 「업무 흐름」 5번 「검수 대기 중이면 옮기기를 기다린다」 가 기억에만 있었다 — 한 번은 사고, 두 번은 구조다.
두 세션(`홈페이지_정리` · `작업우선순위`)이 안을 봤다.

    python3 tools/deploy-gate.py                     옮길 범위(service..main)를 본다 — service-deploy.command 가 옮기기 전에 부른다
    python3 tools/deploy-gate.py <A>..<B>            범위를 준다 — 8765 재시작 전에 창구가 「지난 재시작 커밋..main」 으로 손으로 돌린다

종료 — 0 통과 · 1 검수 통과 줄이 없는 커밋이 있다(안 옮긴다) · 2 못 봤다(보드 · git). **2 를 통과로 읽지 않는다** —
옮기기는 되돌릴 수 없는 쪽이라 못 보면 멈춘다(편집 게이트와 거꾸로).

셈 — 범위의 머지 아닌 커밋 중 **서비스에 닿는 파일**을 고친 것마다 보드에 검수 통과 줄이 있나 본다.
  · 닿는 파일 — 아래 `NOT_SERVED`(검수 대상이 아닌 것 · 「업무 흐름」 5번)를 **뺀 나머지 전부**. 닿는 폴더를 적지 않는다 —
    새 구역이 생기면 저절로 든다(「검사 도구에 대상 값을 박지 않는다」)
  · 검수 통과 줄 — 카드 메모의 「검수 통과(qa)」 · 「검수 통과(개념정의)」 줄. 그 줄의 해시는 **다 뽑는다**(`9f61f3d+5b3afa7` · 공백 ·
    가운뎃점). 해시가 머지 커밋(staging 머지)이면 그 머지로 들어온 묶음(첫 부모..그 머지) 전부를 통과로 친다
  · 누구 검수가 필요한가 — qa 는 늘. 개념정의는 **그 커밋의 카드 담당이 개념정의가 아닐 때** — 개념정의 자기 커밋은 qa 하나다
    (「업무 흐름」 5번). 담당은 post-commit 이 「커밋 <해시>」 를 적은 카드의 `who` 로 가른다 — 레인 표를 여기 또 적지 않는다.
    카드를 못 찾으면 둘 다 요구한다(안전한 쪽)
  · `Revert` 커밋과 그것이 되돌린 원본(같은 범위 안)은 뺀다 — 나가지 않은 것을 무른 것이다
  · **못 보는 것** — 그 통과 줄을 정말 그 검수 세션이 적었나(메모 줄에 쓴 세션이 안 남는다 · 「아직 검사가 없는 룰」 표)

넘기기 — 재권님이 그래도 옮기라 하시면 `KJC_DEPLOY_FORCE=1`. 쓴 것은 `logs/deploy-force.log` 에 한 줄 남는다(`KJC_MAIN_OK` 와 같은 모양).
보드를 못 읽어 멈췄으면 넘기기보다 **8765 를 먼저 띄운다** — 보드가 8765 에 있다.
"""
import datetime
import importlib.util
import os
import re
import subprocess
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seat_names  # noqa: E402 — 담당 이름 읽기(자리 → 세션) 한 곳


ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

# 검수 대상이 아닌 것 — 「업무 흐름」 5번(룰 문서 · tools/ · .claude/ · .githooks/ · kjcEngine/) + 서비스가 안 내는 자리
NOT_SERVED_DIRS = ("tools/", ".claude/", ".githooks/", "launchd/", "kjcEngine/", "temp/",
                   "debugging/")   # debugging 은 메인에서 8093 으로 넘겨 외부접속에 안 닿는다(「상단 메뉴 구성」)
QA, DEF = "검수 통과(qa)", "검수 통과(개념정의)"
# 통과 · 걸림 줄 — **줄 머리**(시각 다음)가 그 글자로 시작할 때만, 그리고 「—」 앞의 해시만 센다. 줄 가운데에 그 글자가 있는
# 설명문(커밋 기록 · 「…에서 멈춤(없는 줄 검수 통과(개념정의))」 · 본문의 다른 해시)을 통과로 셌다(qa 시뮬 · 2026-10-15)
# 시각이 둘인 줄(「15:00 15:00 검수 통과(qa) …」 — 도구가 붙인 시각 앞에 세션이 손으로 시각을 또 적음 · 11-20 창구 찾음)도 줄 머리로 본다 · 둘째 시각이 「12:2x」 꼴이어도(12-11 창구 찾음)
# 걸림은 「검수 걸림(qa · 막음)」 · 「검수 걸림(막음)」 꼴도 센다(「총칙 — 코딩 기본」 ② 막음 꼴 · qa 시뮬 12-10 — 전에는 그 줄을 안 읽어 막음이 있어도 지나갔다)
# 누가 막았나가 없는 「(막음)」 은 두 검수자 다 걸린 것으로 본다(안전한 쪽 — 둘 다 통과 줄이 다시 와야 지나감)
VERDICT = re.compile(r"^\s*(?:(\d{1,2}:\d{2})\s+)?(?:\d{1,2}:\d[\dx]\s+)?검수 (통과|걸림)\((qa|개념정의|막음)(?:\s*·\s*막음)?\)\s*(.*)$")
HEX = re.compile(r"(?<![0-9A-Za-z])[0-9a-f]{7,40}(?![0-9A-Za-z])")



COMMIT_HEAD = re.compile(r"(?m)^[ \t]*\d{1,2}:\d{2}[ \t]+(?:\([^)\n]*\)[ \t]*)?((?:커밋 [0-9a-f]{7,40}[ \t]*)+)")   # 빈칸만 — 줄바꿈을 먹으면 바로 다음 커밋 줄을 놓친다


def commit_line(h, memo):
    """메모에 그 해시의 커밋 줄이 있나 — 시각 · (괄호 토막) 바로 뒤에 이어진 「커밋 <해시>」 들만 센다.
    괄호 토막은 카드 도구가 쓰는 「(추정) 」 · 「(<세션> 의 커밋) 」 · 줄 가운데 해시(대조 · 메모)는 안 셈."""
    short = h[:7]
    return any(short in run for run in COMMIT_HEAD.findall(memo or ""))

def served(path):
    if path.endswith(".md") or path.startswith(NOT_SERVED_DIRS):
        return False
    if "/" not in path:            # 루트 — 점 파일 · 스크립트(.command · .bat · .sh · .py)는 안 닿는다. favicon · CNAME 같은 것은 닿는다(qa 시뮬)
        return not (path.startswith(".") or path.endswith((".command", ".bat", ".sh", ".py")))
    return True


def git(*a):
    # quotepath=off — 한글 이름 파일(tools/현황판.py)이 「"tools/\\355…"」 로 나와 tools/ 로 안 갈렸다(qa 시뮬 · 2026-10-15)
    return subprocess.run(["git", "-c", "core.quotepath=off", "-C", ROOT] + list(a),
                          capture_output=True, text=True, check=True).stdout


def full(h):
    r = subprocess.run(["git", "-C", ROOT, "rev-parse", "--verify", "--quiet", h + "^{commit}"],
                       capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def board_cards():
    spec = importlib.util.spec_from_file_location("board_card", os.path.join(ROOT, "tools", "board-card.py"))
    bc = importlib.util.module_from_spec(spec)
    src = open(spec.origin, encoding="utf-8").read().replace('\nif __name__ == "__main__":', "\nif False:")
    exec(compile(src, spec.origin, "exec"), bc.__dict__)
    doc, _ = bc.read()
    return bc.tasks(doc)


# 지시 대조 줄 — 「업무 흐름」 3-1번 · 줄 머리(시각 다음)가 「확인(작업우선순위)」 인 줄만 센다(줄 가운데 인용은 안 셈).
# 급한 고침은 「대조 줄 없이 — 재권님 「…」」 줄이 대신한다. 지금은 알리기만 — 종료코드를 안 바꾼다
CHECK_LINE = re.compile(r"^\s*(?:\d{1,2}:\d{2}\s+){0,2}(?:확인\(작업우선순위\)|대조 줄 없이 — 재권님)")
RULE_NAMES = ("CLAUDE.md", "SKILL.md")          # 룰 문서 셈은 tools/hook-rule-sync.py 의 NAMES · RULE_DIRS 와 같게
RULE_DIRS = (".claude/rules/", ".claude/work/", ".claude/playbook/", "docs/플레이북.md")   # 플레이북 한 장도 룰 문서


def is_rule_doc(path):
    return os.path.basename(path) in RULE_NAMES or (path.startswith(RULE_DIRS) and path.endswith(".md"))


def check_notes(commits, need, cards, orig):
    """서비스에 닿는 커밋 · 룰 문서 커밋 중 그 카드에 지시 대조 줄이 없는 것을 알린다 — 막지 않음(KJC_GATE_CHECK=block 이면 막을 자리)."""
    def card_of(c):
        for h in (c, orig.get(c)):
            if not h:
                continue
            for t in cards:
                memo = t.get("memo") or ""
                if commit_line(h, memo):
                    return t
        return None

    def has_check(t):
        return any(CHECK_LINE.match(ln) for ln in (t.get("memo") or "").splitlines())

    miss, nocard = {}, []
    served_set = {c for c, _ in need}
    rule_commits = []
    for c in commits:
        if c not in served_set:
            files = [f for f in git("diff-tree", "--no-commit-id", "--name-only", "-r", c).split("\n") if f]
            if not any(is_rule_doc(f) for f in files):
                continue
            rule_commits.append(c)
        t = card_of(c)
        if t is None:
            nocard.append(c)
        elif not has_check(t):
            miss.setdefault(t.get("title") or t.get("text") or "?", []).append(c)
    if not miss and not nocard:
        return
    n_rule = sum(1 for cs in miss.values() for c in cs if c in rule_commits) + sum(1 for c in nocard if c in rule_commits)
    print("알림 — 지시 대조 줄 없음(「업무 흐름」 3-1 · 막지 않음): 카드 %d · 카드 못 찾은 커밋 %d · 그중 룰 문서 커밋 %d"
          % (len(miss), len(nocard), n_rule))
    for title, cs in miss.items():
        print("  %s — %s" % (str(title)[:60], " · ".join(c[:7] for c in cs)))
    if nocard:
        print("  카드 못 찾음 — %s" % " · ".join(c[:7] for c in nocard[:8]))


LOOP_PART = re.compile(r"끝의 정의\s*(전체\s*)?(\d+)\s*중\s*(\d+)(\s*채움)?")   # 「전체 … 채움」 은 우리말 차례 · 없으면 옛 꼴(채운 중 전체)


def loop_notes(need, cards, orig):
    """옮길 커밋이 든 카드마다 가장 늦은 검수 통과 줄의 「끝의 정의 N 중 M」 을 본다 — 덜 참 · 토막 없음을 알리기만
    (「지시받은 일은 끝의 정의를 다 채우고 다 잰 뒤에 끝난다」 3번 · 처음 하루 알리기만 — 막기는 걸린 수를 본 뒤)."""
    short = {c[:7] for c, _ in need} | {orig[c][:7] for c, _ in need if orig.get(c)}
    part, none = [], []
    for t in cards:
        memo = t.get("memo") or ""
        if not any(("커밋 %s" % h) in memo for h in short):
            continue
        lines = [ln for ln in memo.splitlines() if QA in ln or DEF in ln]
        if not lines:
            continue
        m = LOOP_PART.search(lines[-1])
        title = str(t.get("title") or t.get("text") or "?")[:60]
        if not m:
            none.append(title)
        else:
            a, b = int(m.group(2)), int(m.group(3))
            got, total = (b, a) if (m.group(1) or m.group(4)) else (a, b)
            if got < total:
                part.append("%s(전체 %d 중 %d 채움)" % (title, total, got))
    if part or none:
        print("알림 — 끝의 정의(막지 않음 · 처음 하루): 덜 참 %d · 토막 없음(못 셈) %d" % (len(part), len(none)))
        for x in part:
            print("  덜 참 — " + x)
        for x in none[:8]:
            print("  못 셈 — " + x)


def picture_note():
    """룰을 그린 그림 글 · 그린 그림이 낡았나 — main 판(이 폴더)으로 셈 · 알리기만(재권님 「룰 문서를 수정하면 그림도 같이 수정한다」 12-10 · 문안 temp/개념정의-그림룰짝.md)."""
    try:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "rule-picture.py"), "--stale"], capture_output=True, text=True, timeout=20)
    except Exception as e:
        print("알림 — 그림 글 낡음 못 잼(%s)" % type(e).__name__)
        return
    if r.returncode == 1:
        print("알림 — " + r.stdout.strip() + "(막지 않음)")
    elif r.returncode == 2:
        print("알림 — 그림 낡음 못 잼 — " + (r.stdout.strip() or "도구가 글을 안 냄") + "(막지 않음 · 「같음」 아님)")


def main(argv):
    rng = argv[0] if argv else "service..main"
    if ".." not in rng:
        print("쓰는 법: python3 tools/deploy-gate.py [<A>..<B>]")
        return 2
    try:
        commits = git("rev-list", "--no-merges", rng).split()
    except subprocess.CalledProcessError as e:
        print("✗ 못 봤다 — git 범위를 못 읽었다(%s): %s" % (rng, (e.stderr or "").strip()[:120]))
        return 2
    if not commits:
        print("옮길 커밋이 없다(%s)" % rng)
        return 0

    # Revert 와 그 원본을 뺀다 — **되돌림 사슬을 「옮기기 전 · 뒤 상태」 로 센다** (2026-11-03 재권님 「응」 · 창구가 찾음 · qa 시뮬로 고침).
    # X · Revert X · Reapply X(= Revert 「Revert X」) · Revert 「Reapply X」 … 는 뿌리(원본) 하나에 매달린 사슬이다. 고리 하나가 변경을 한 번 뒤집는다.
    # 옮기기 전(A) 상태 = 뿌리 · 고리 중 A 에 이미 든 것의 수가 홀이면 「변경 있음」. 뒤 상태 = 거기에 범위 안 고리 수를 더해 홀이면 「있음」.
    # **없던 변경이 생길 때만** 범위 안 가장 새 고리 하나가 통과 줄을 받는다 — 나머지(그대로 · 무르기)는 전부 뺀다.
    # 처음 판(1d2140d)은 범위 안 개수만 세어, 이미 무른 것을 다시 살리는 Reapply 하나를 「뿌리 범위 밖」 이라 뺐다(qa F · F2 · M5).
    # staging 은 걸린 것을 **머지째** 되돌린다 — 뿌리가 머지면 그 머지로 들어온 묶음도 뺀다(변경은 남긴 고리가 들고 나간다).
    A, B = rng.split("..", 1)
    A, B = A or "HEAD", B or "HEAD"

    def anc(x, y):
        return subprocess.run(["git", "-C", ROOT, "merge-base", "--is-ancestor", x, y]).returncode == 0

    inr = set(commits)
    rev_of = {}
    for c in commits:
        m = re.search(r"This reverts commit ([0-9a-f]{7,40})", git("log", "-1", "--format=%B", c))
        if m:
            rev_of[c] = full(m.group(1))

    def parent_of(h):                       # 범위 밖 되돌림 고리도 따라간다(뿌리를 찾으려고)
        if h in rev_of:
            return rev_of[h]
        m = re.search(r"This reverts commit ([0-9a-f]{7,40})", git("log", "-1", "--format=%B", h))
        return full(m.group(1)) if m else None

    chains = {}                             # 뿌리 → [범위 안 고리(새것부터 · rev-list 차례), 뿌리 포함 고리 전부]
    for c in commits:
        if c not in rev_of:
            continue
        root, seen = c, {c}
        while True:
            up = parent_of(root)
            if not up or up in seen:
                break
            seen.add(up)
            root = up
        ch = chains.setdefault(root, [[], set()])
        ch[0].append(c)
        ch[1].update(seen)

    drop = set()
    for root, (revs, links) in chains.items():
        before = sum(1 for x in links if anc(x, A))
        inside = sum(1 for x in links if not anc(x, A) and anc(x, B))
        keep = revs[0] if before % 2 == 0 and (before + inside) % 2 == 1 else None
        drop.update(x for x in links if x in inr and x != keep)
        ps = git("rev-list", "--parents", "-n", "1", root).split()[1:]
        if len(ps) > 1:                     # 뿌리가 머지 — 딸려 온 묶음도 뺀다
            # 어느 쪽이 「딸려 온」 쪽인지는 되돌림이 기준으로 삼은 부모(revert -m N)가 정한다 — 본문 「reversing changes made to <부모>」.
            # 첫 부모로만 셈하면, 세션 가지가 만든 머지(첫 부모 = 세션 가지)를 staging 이 ff 로 받아 -m 2 로 되돌렸을 때
            # 반대쪽(staging 쪽)을 빼고 세션 커밋이 남았다(11-03 창구 · 5c5ec36 · 024facf). 그 줄이 없으면 첫 부모.
            base = ps[0]
            for x in sorted(links):
                if parent_of(x) != root:
                    continue
                m = re.search(r"reversing\s+changes\s+made\s+to\s+([0-9a-f]{7,40})", git("log", "-1", "--format=%B", x))
                if m and full(m.group(1)) in ps:
                    base = full(m.group(1))
                    break
            drop.update(x for x in git("rev-list", "%s..%s" % (base, root)).split() if x in inr)

    need = []
    for c in commits:
        if c in drop:
            continue
        files = [f for f in git("diff-tree", "--no-commit-id", "--name-only", "-r", c).split("\n") if f]
        hit = [f for f in files if served(f)]
        if hit:
            need.append((c, hit))
    if not need:
        print("통과 — 서비스에 닿는 커밋이 없다(%s · 커밋 %d)" % (rng, len(commits)))
        try:                                    # 룰 문서 커밋의 대조 줄 알림만 — 보드를 못 읽으면 알림만 못 함(통과는 그대로)
            check_notes(commits, need, board_cards(), {})
        except Exception as e:
            print("  대조 줄 알림 못 셈 — 보드를 못 읽었다(%s)" % type(e).__name__)
        return 0

    try:
        cards = board_cards()
    except Exception as e:                      # 보드를 못 읽었다 — 「없다」 가 아니라 「못 봤다」
        print("✗ 못 봤다 — 보드를 못 읽었다(%s). 옮기지 않는다." % type(e).__name__)
        print("  보드는 8765 에 있다 — 8765 를 먼저 띄운다(KJC_DEPLOY_FORCE 가 아니라)")
        return 2

    # 통과 줄 → 통과로 칠 커밋 묶음
    tip = full(rng.split("..", 1)[1] or "HEAD")

    def is_anc(x, y):
        return y is not None and subprocess.run(["git", "-C", ROOT, "merge-base", "--is-ancestor", x, y]).returncode == 0

    try:
        staging_fp = set(git("rev-list", "--first-parent", "staging").split())
    except subprocess.CalledProcessError:
        staging_fp = set()
    def origin(c):
        """옮겨 심은 커밋(cherry-pick -x)의 원래 해시 — 바뀐 줄이 같을 때만(patch-id) · 아니면 None.
        짝 해시에 통과 줄을 또 받던 것(12-03 하루 짝 줄 여덟 번 · 창구)을 없앤다 — 재권님 「응 해」(12-03 룰 기초 바닥 셋)."""
        def pid(x):
            p = subprocess.run(["git", "-C", ROOT, "show", x], capture_output=True, text=True)
            q = subprocess.run(["git", "-C", ROOT, "patch-id", "--stable"], input=p.stdout, capture_output=True, text=True)
            return (q.stdout.split() or [None])[0]
        # 「cherry picked from」 줄이 둘 이상일 수 있다(짝을 또 옮겨 심은 것 — 창구 12-10 c00d0ba) — 뒤 줄부터 patch-id 가 맞는 것
        mine = None
        for h in reversed(re.findall(r"\(cherry picked from commit ([0-9a-f]{7,40})\)", git("log", "-1", "--format=%B", c))):
            o = full(h)
            if o:
                mine = mine or pid(c)
                if mine and pid(o) == mine:
                    return o
        return None

    # 범위에 옮겨 심긴 원래 해시 — 원래 해시는 세션 가지에만 있어 옮길 끝(tip)의 조상이 아니다. 그 통과 줄을
    # 「묶음이 아직 안 왔다」 로 버리지 않게, 짝이 범위에 있으면 온 것으로 친다(12-03 시험 — 버려져 셋 다 막혔다)
    orig = {c: origin(c) for c, _ in need}
    # 「온 것」 은 범위 커밋 전부의 원래 해시 — 서비스에 닿는 커밋만 세면 같은 통과 줄에 함께 적힌 문서 커밋의 짝이 범위에 있어도
    # 「묶음이 아직 안 왔다」 로 줄 전체를 버렸다(12-11 창구 — 2954316 9f387f2 65d8365 줄 · 65d8365 는 562483e 로 와 있었음)
    picked = {o for o in orig.values() if o}
    for m in re.finditer(r"\(cherry picked from commit ([0-9a-f]{7,40})\)", git("log", "--format=%B", rng)):
        picked.add(full(m.group(1)) or m.group(1))      # 꼬리만 한 번에 읽음 — 커밋마다 원래 해시를 셈하면 문턱이 크게 느려짐
    passed = {QA: set(), DEF: set()}
    # 「검수 걸림(누구)」 도 센다 (2026-10-15 창구 짚음) — main 직행은 qa 하나면 되지만, 개념정의가 **걸었으면** 그 검수자의
    # 통과 줄이 다시 오기 전까지 막는다. 329b42a 가 qa 통과 · 개념정의 걸림인 채로 문턱을 지나갔다
    failed = {QA: set(), DEF: set()}
    # **차례대로 센다**(qa 시뮬 · 2026-10-15) — 같은 커밋에 통과 뒤 걸림이 오면 걸림이 이긴다(통과 뒤 빈자리를 찾아 다시 거는 때).
    # 차례는 줄 머리 시각(HH:MM) · 같은 분이면 걸림이 뒤. **날을 넘긴 차례는 못 가른다**(시각만 있다) — 23:5x 통과 · 00:0x 걸림이면
    # 00:0x 가 앞으로 셈되어 통과가 이긴다(지나가는 쪽). 그런 밤에는 손으로 본다
    events = []
    seq = 0
    for t in cards:
        for ln in (t.get("memo") or "").splitlines():
            m = VERDICT.match(ln)
            if not m:
                continue
            if m.group(3) == "막음" and m.group(2) != "걸림":
                continue                       # 「검수 통과(막음)」 은 없는 꼴
            seq += 1
            kinds = (QA, DEF) if m.group(3) == "막음" else ((QA,) if m.group(3) == "qa" else (DEF,))
            head = m.group(4).split("—")[0]
            fulls = [x for x in (full(h) for h in HEX.findall(head)) if x]
            # 한 통과 줄의 해시는 **한 묶음**이다(「329b42a+f7502a6」 — 걸린 것 + 고친 것). 고친 것이 옮길 끝(tip)에 아직 없으면
            # 걸린 것만 혼자 나간다 — 그 줄은 통과로 안 친다(2026-10-15 · f7502a6 이 staging 에만 있을 때 329b42a 가 지나감)
            if m.group(2) == "통과" and not all(is_anc(x, tip) or x in picked for x in fulls):
                continue
            got = set()
            for f in fulls:
                parents = git("rev-list", "--parents", "-n", "1", f).split()[1:]
                # 머지 — **창구가 staging 에 합친 머지일 때만** 그 머지로 들어온 묶음 전부. 세션 가지의 「staging 받음」 머지
                # (5f3c0b7 처럼)를 펼치면 staging 에 있던 남의 커밋까지 통과로 셌다(329b42a 가 그렇게 지나감 · 2026-10-15 시험)
                if m.group(2) == "통과" and len(parents) > 1 and f in staging_fp:
                    got.update(git("rev-list", "%s..%s" % (parents[0], f)).split())
                else:
                    got.add(f)
            # 같은 분(HH:MM)이면 걸림이 이긴다 — 안전한 쪽(qa 물음 · 그날 같은 분에 걸림 · 정정이 붙은 적이 있다)
            for kind in kinds:
                events.append(((m.group(1) or "").zfill(5), 0 if m.group(2) == "통과" else 1, seq, kind, m.group(2), got))
    for _, _, _, kind, verdict, got in sorted(events):
        for f in got:
            if verdict == "통과":
                passed[kind].add(f); failed[kind].discard(f)
            else:
                failed[kind].add(f); passed[kind].discard(f)

    def owner(c):
        """post-commit 이 「커밋 <해시>」 를 적은 카드의 담당 — 없으면 None."""
        short = c[:7]
        for t in cards:
            memo = t.get("memo") or ""
            if commit_line(short, memo):
                return t.get("who")
        # 잇기 줄이 없으면 커밋 메시지의 「카드: <제목 일부>」 줄 — 직행 도구 커밋은 카드에 줄을 못 남긴다(창구 12-10)
        for ln in git("log", "-1", "--format=%B", c).splitlines():
            k = ln.strip()[3:].strip() if ln.strip().startswith("카드:") else ""
            hits = [t for t in cards if k and k in (t.get("text") or "")] if k else []
            if len(hits) == 1:
                return hits[0].get("who")
        return None

    bad = []
    for c, hit in need:
        o = orig.get(c)
        who = owner(c) or (owner(o) if o else None)
        want = [QA] if who == seat_names.seat_who("총관리 직속 · 룰팀", ("개념정의",)).replace("주식페이지_", "") else [QA, DEF]   # 담당 파일 못 읽으면 옛 이름 · 카드 담당은 라벨
        want += [k for k in (QA, DEF) if (c in failed[k] or (o and o in failed[k])) and k not in want]   # 걸었던 검수자는 통과 줄이 다시 와야 한다
        # 짝 c 에 걸림이 있으면 원래 해시 통과로 덮지 않는다(qa 12-03 시뮬 — 원래 통과 뒤 짝에 걸림을 적어도 지나갔다)
        miss = [k for k in want if c not in passed[k] and not (o and o in passed[k] and o not in failed[k] and c not in failed[k])]
        if miss:
            bad.append((c, hit, who, miss))

    check_notes(commits, need, cards, orig)
    loop_notes(need, cards, orig)
    picture_note()
    if not bad:
        print("통과 — 서비스에 닿는 커밋 %d 개 모두 검수 통과 줄이 있다(%s)" % (len(need), rng))
        return 0

    print("✗ 검수 통과 줄이 없는 커밋이 있다 — 옮기지 않는다(%s)" % rng)
    for c, hit, who, miss in bad:
        subj = git("log", "-1", "--format=%s", c).strip()[:60]
        print("  %s  %s" % (c[:7], subj))
        print("      담당 %s · 없는 줄: %s · 닿는 파일: %s%s" % (who or "카드 못 찾음", " · ".join(miss),
              " · ".join(hit[:4]), " 외 %d" % (len(hit) - 4) if len(hit) > 4 else ""))
    if os.environ.get("KJC_DEPLOY_FORCE") == "1":
        os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
        with open(os.path.join(ROOT, "logs", "deploy-force.log"), "a", encoding="utf-8") as f:
            f.write("%s · %s · %s\n" % (datetime.datetime.now().isoformat(timespec="seconds"), rng,
                                        " ".join(c[:7] for c, *_ in bad)))
        print("  KJC_DEPLOY_FORCE=1 — 재권님 지시로 넘긴다(logs/deploy-force.log 에 남김)")
        return 0
    print("  검수가 끝나면 다시. 재권님이 그래도 옮기라 하시면 KJC_DEPLOY_FORCE=1")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
