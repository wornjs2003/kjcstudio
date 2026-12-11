# -*- coding: utf-8 -*-
"""market.db 백업 — 날마다 밤 한 번 · 받을 자리를 비우면 꺼짐.

    켜기      BACKUP_DIR 에 받을 자리 경로 한 줄 → 개발 서버(8765) 재시작. 비어 있으면 스레드를 안 띄우고 아무것도 안 쓴다
    언제      BACKUP_AT ~ BACKUP_UNTIL 사이 하루 한 번(장 끝난 밤 — 서버가 DB 에 거의 안 쓰는 때) · 서버가 그 창 밖에 떠도 낮에 돌지 않는다
    어떻게    SQLite 백업 길(tools/backup-local.py copy_db 와 같은 길 — 통째 파일 복사는 쓰는 중이면 찢어진다) ·
              서버 DB 자물쇠(_db_lock)를 쥔 채 떠서 그동안 서버 쓰기는 기다리기만 한다 · 다 뜨면 quick_check 로 열어 본 뒤 이름을 붙인다
    남김      BACKUP_KEEP 벌 — 그보다 오래된 「market-YYYYMMDD.db」 만 지운다(이 파일이 만든 이름만 · 받은 정보가 아니라 사본)
    자리      뜨기 전에 받을 자리 남은 공간이 DB 크기 × BACKUP_ROOM 보다 작으면 안 뜨고 「자리 모자람」 을 남긴다

**같은 디스크면 디스크가 죽는 것은 못 막는다** — 실수로 지운 것 · 덮어쓴 것만 막는다(tools/backup-local.py 머리와 같은 한계).
받을 자리는 바깥 디스크 · 다른 기계를 권한다 — 자리를 고르는 일은 켜는 쪽 몫.
"""

import os
import re
import shutil
import sqlite3
import threading
import time
from datetime import datetime, timedelta, timezone

from secrets_guard import safe_message

KST = timezone(timedelta(hours=9))

#: 받을 자리 — 비어 있으면 꺼짐(켤 때 경로 한 줄)
BACKUP_DIR = ""
#: 남길 벌 수 — 한 벌이 DB 크기 그대로
BACKUP_KEEP = 3
#: 뜨는 창 — 이 시각부터 이 시각 전까지만(서버가 낮에 다시 떠도 낮에는 안 뜬다)
BACKUP_AT = (2, 30)
BACKUP_UNTIL = (6, 0)
#: 뜨기 전 남은 공간 문턱 — DB 크기의 몇 배가 남아야 뜨나(뜨는 중 임시 파일 한 벌 + 여유)
BACKUP_ROOM = 1.2
TICK = 60

NAME_RE = re.compile(r"^market-(\d{8})\.db$")

_status = {"on": False, "dir": None, "lastDay": None, "last": None, "error": None}


def _now():
    return datetime.now(KST)


def _in_window(now):
    hm = (now.hour, now.minute)
    return BACKUP_AT <= hm < BACKUP_UNTIL


def backups(dest):
    """받을 자리의 이 파일이 만든 백업 — [(날, 경로)] 날 차례."""
    try:
        names = os.listdir(dest)
    except OSError:
        return []
    out = [(m.group(1), os.path.join(dest, n)) for n in names for m in [NAME_RE.match(n)] if m]
    return sorted(out)


def backup_once(src, dest, keep, day, lock):
    """src DB 를 dest/market-<day>.db 로 한 벌 뜬다 → 결과 dict. 실패는 ok False 와 까닭."""
    started = time.time()
    if not os.path.isdir(dest):
        return {"ok": False, "why": "받을 자리 없음"}
    need = os.path.getsize(src) * BACKUP_ROOM
    free = shutil.disk_usage(dest).free
    if free < need:
        return {"ok": False, "why": "자리 모자람 — 남은 %.1fGB · 필요 %.1fGB" % (free / 1e9, need / 1e9)}
    final = os.path.join(dest, "market-%s.db" % day)
    part = final + ".part"
    if os.path.exists(part):
        os.remove(part)                                   # 앞 바퀴가 뜨다 멈춘 조각
    with lock:                                            # 서버 쓰기는 다 뜰 때까지 기다림
        src_db = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
        try:
            dst_db = sqlite3.connect(part)
            try:
                src_db.backup(dst_db)
            finally:
                dst_db.close()
        finally:
            src_db.close()
    held = round(time.time() - started, 1)
    chk = sqlite3.connect("file:%s?mode=ro" % part, uri=True)
    try:
        ok = chk.execute("PRAGMA quick_check").fetchone()[0] == "ok"
    finally:
        chk.close()
    if not ok:
        os.remove(part)
        return {"ok": False, "why": "뜬 사본이 quick_check 를 못 지남 — 버림", "heldSec": held}
    os.replace(part, final)
    gone = []
    for d, path in backups(dest)[:-keep] if keep > 0 else []:
        os.remove(path)
        gone.append(d)
    return {"ok": True, "file": final, "bytes": os.path.getsize(final), "heldSec": held,
            "sec": round(time.time() - started, 1), "removed": gone}


def status():
    return dict(_status, keep=BACKUP_KEEP, window="%02d:%02d~%02d:%02d" % (BACKUP_AT + BACKUP_UNTIL))


def start(proxy):
    """BACKUP_DIR 이 비면 아무것도 안 하고 False — 켜져 있으면 하루 한 번 뜨는 스레드."""
    if not BACKUP_DIR:
        return False
    _status.update(on=True, dir=BACKUP_DIR)
    have = backups(BACKUP_DIR)
    _status["lastDay"] = have[-1][0] if have else None   # 재시작해도 그날 것이 있으면 다시 안 뜸

    def loop():
        while True:
            try:
                now = _now()
                day = now.strftime("%Y%m%d")
                if _in_window(now) and _status["lastDay"] != day:
                    r = backup_once(proxy.DB_PATH, BACKUP_DIR, BACKUP_KEEP, day, proxy._db_lock)
                    _status["last"] = dict(r, at=now.isoformat(timespec="seconds"))
                    _status["error"] = None if r["ok"] else r["why"]
                    _status["lastDay"] = day             # 못 떴어도 그날은 다시 안 함(자리 모자람이 밤새 되풀이되지 않게) · 까닭은 error
            except Exception as e:
                _status["error"] = safe_message(e, 160)
                _status["lastDay"] = _now().strftime("%Y%m%d")
            time.sleep(TICK)
    threading.Thread(target=loop, daemon=True, name="db-backup").start()
    return True
