#!/usr/bin/env python3
# 우리말 이름: 시안 옮기기 도구
# 어디서: 개발 폴더 판 — 세션이 tools/ 로 불러도 도구 전 훅이 개발 폴더 판으로 부름(tools/tool_main.py)
"""재권님 「응」 받은 그림을 「시안」 자리(저장소 밖 · 서버가 /mockups/ 로 냄)에 카드마다 판 번호로 옮긴다.

    python3 tools/mockup-keep.py "<그림 카드 제목 일부>" <보기 페이지> [<보기 페이지> …]   옮김 · 카드에 시안 주소 줄
    python3 tools/mockup-keep.py "<그림 카드 제목 일부>" … --dry                          무엇을 옮길지만
    python3 tools/mockup-keep.py --backup [--dry]                                          시안 자리 날마다 사본(그날 것 있으면 안 함)

- 보기 페이지는 temp 경로나 http 주소(…/temp/<이름>-보기.html) · 그 페이지가 부르는 그림 원본과 읽기용 작은 사본(<이름>-작게*.jpg)을 함께 옮긴다
- 그림 카드 메모에 「응」 줄이 없으면 안 옮긴다(종료 2) · 같은 판 번호는 안 덮고 다음 번호(v1, v2 …)
- 자리는 서버 상수 한 곳(holdings/server/kis_proxy.py 의 MOCKUPS_DIR · 환경값 KJC_MOCKUPS_DIR 이 덮음)에서 읽는다
- 날마다 사본 자리는 그 옆 「<자리>-backup/<날짜>」 · 같은 디스크라 맥미니가 죽으면 같이 잃는다 · 자동으로 돌리는 등록은 재권님 손
본문 — 룰북 디자인일흐름 「확인한 그림은 「시안」 자리에 둔다 — 저장소 밖 · 메인에서는 안 엶」.
"""
import glob
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from datetime import datetime
from urllib.parse import unquote

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVER = os.path.join(ROOT, "holdings", "server", "kis_proxy.py")
VIEW_URL = "http://localhost:8765"          # 개발 서버 — 시안은 개발 서버 · 세션 포트에서만 열림(메인은 길이 꺼짐)
OK_LINE = re.compile(r"「응[^」]*」")         # 그림 카드의 「응」 줄
IMG_SRC = re.compile(r'<img src="([^"?]+)')


def mockups_dir():
    """시안 자리 — 환경값이 먼저 · 없으면 서버 상수의 기본 경로 · 못 읽으면 None."""
    env = (os.environ.get("KJC_MOCKUPS_DIR") or "").strip()
    if env:
        return env
    try:
        with open(SERVER, encoding="utf-8") as f:
            m = re.search(r'^MOCKUPS_DIR = .*?"(/[^"]+)"\s*$', f.read(), re.M)
    except OSError:
        return None
    return m.group(1) if m else None


def _board():
    spec = importlib.util.spec_from_file_location("board_card_m", os.path.join(ROOT, "tools", "board-card.py"))
    bc = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    spec.loader.exec_module(bc)
    return bc


def find_card(key):
    """(카드, 카드 도구 모듈) — 제목에 key 가 든 카드가 꼭 하나여야 · 아니면 종료."""
    bc = _board()
    doc = bc.read()[0]
    hits = [t for t in bc.tasks(doc) if bc.card_hit(t, key)]
    if len(hits) != 1:
        sys.exit("카드 %d개 걸림 — 더 좁혀서: %s" % (len(hits), key))
    return hits[0], bc


def page_path(arg):
    """보기 페이지 인자 → 디스크 경로 · temp 주소면 이 폴더 temp 에서 찾는다."""
    if arg.startswith("http"):
        m = re.search(r"/temp/(.+)$", unquote(arg.split("?")[0]))
        if not m:
            return ""
        # 세션 포트 주소(8770 등)도 받는다 — 이 폴더 temp 먼저, 없으면 작업 폴더들의 temp 에서 같은 이름 가운데 가장 새것
        mine = os.path.join(ROOT, "temp", m.group(1))
        if os.path.exists(mine):
            return mine
        cands = glob.glob(os.path.join(os.path.dirname(ROOT), "*", "temp", glob.escape(m.group(1))))
        return max(cands, key=os.path.getmtime) if cands else ""
    return os.path.abspath(arg)


def files_of(page):
    """보기 페이지와 함께 옮길 파일 — [페이지, 원본, 작은 사본 …] · 원본을 못 찾으면 빈 목록."""
    try:
        with open(page, encoding="utf-8") as f:
            m = IMG_SRC.search(f.read())
    except OSError:
        return []
    if not m:
        return []
    img = os.path.join(os.path.dirname(page), m.group(1))
    if not os.path.exists(img):
        return []
    # 작은 사본 이름은 한글이 풀어 쓴 꼴(NFD)로 남은 것이 많다 — 글자 꼴을 맞춰 견준다(qa 재생 12-11 · 개발 폴더 temp 61 중 53)
    nfc = lambda x: unicodedata.normalize("NFC", x)
    head = nfc(os.path.basename(os.path.splitext(img)[0]) + "-작게")
    folder = os.path.dirname(img)
    smalls = sorted(os.path.join(folder, n) for n in os.listdir(folder)
                    if nfc(n).startswith(head) and n.lower().endswith(".jpg"))
    return [page, img] + smalls


def next_version(card_dir):
    have = [int(m.group(1)) for n in (os.listdir(card_dir) if os.path.isdir(card_dir) else []) for m in [re.match(r"^v(\d+)$", n)] if m]
    return "v%d" % (max(have) + 1 if have else 1)


def keep(key, pages, dry):
    card, _ = find_card(key)
    if not OK_LINE.search(card.get("memo") or ""):
        print("안 옮김 — 그림 카드 메모에 「응」 줄이 없습니다(「응」 받은 판만 옮김): %s" % card.get("text"))
        return 2
    root = mockups_dir()
    if not root or not os.path.isdir(root):
        print("못 옮김 — 시안 자리가 없습니다: %s(서버 상수 MOCKUPS_DIR · 환경값 KJC_MOCKUPS_DIR)" % root)
        return 2
    groups = []
    for a in pages:
        fs = files_of(page_path(a))
        if not fs:
            print("못 옮김 — 보기 페이지나 그 그림을 못 찾았습니다: %s" % a)
            return 2
        groups.append(fs)
    card_dir = os.path.join(root, card.get("id") or "카드번호없음")
    ver = next_version(card_dir)
    dest = os.path.join(card_dir, ver)
    urls = ["%s/mockups/%s/%s/%s" % (VIEW_URL, os.path.basename(card_dir), ver, os.path.basename(fs[0])) for fs in groups]
    print("%s %s → %s · 파일 %d" % ("(시험)" if dry else "옮김", card.get("text"), dest, sum(len(g) for g in groups)))
    for u in urls:
        print("  " + u)
    if dry:
        return 0
    os.makedirs(dest)
    for fs in groups:
        for f in fs:
            shutil.copy2(f, os.path.join(dest, os.path.basename(f)))
    line = "시안 %s — %s (맥미니 안에서만 열림 · 메인 안 엶)" % (ver, " · ".join(urls))
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "board-card.py"), card.get("id") or card.get("text"), line], check=False)   # 번호로 — 같은 제목 둘이어도 적힘(구멍 26)
    return 0


def backup(dry):
    """시안 자리를 그날 사본 자리로 통째 복사 — 그날 것이 있으면 안 함."""
    root = mockups_dir()
    if not root or not os.path.isdir(root):
        print("못 뜸 — 시안 자리가 없습니다: %s" % root)
        return 2
    dest = os.path.join(root.rstrip("/") + "-backup", datetime.now().strftime("%Y%m%d"))
    if os.path.exists(dest):
        print("이미 있음 — %s" % dest)
        return 0
    if dry:
        print("(시험) %s → %s" % (root, dest))
        return 0
    shutil.copytree(root, dest)
    print("사본 — %s" % dest)
    return 0


def main(argv):
    dry = "--dry" in argv
    argv = [a for a in argv if a != "--dry"]
    if argv[:1] == ["--backup"]:
        return backup(dry)
    if len(argv) < 2 or argv[0].startswith("--"):
        print(__doc__)
        return 2
    return keep(argv[0], argv[1:], dry)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
