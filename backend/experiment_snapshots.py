"""认知实验屏幕快照：文件名、磁盘路径、历史改名。"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote, unquote

from sqlalchemy.orm import Session

from config import settings
from models.experiment_session import ExperimentSession
from models.user import User
from user_profile import user_display_name

_ILLEGAL_NAME = re.compile(r'[\\/:*?"<>|\x00-\x1f]')


def snapshot_root() -> Path:
    return Path(__file__).resolve().parent / settings.UPLOAD_DIR / "experiment-snapshots"


def sanitize_snapshot_person_name(name: str | None) -> str:
    text = _ILLEGAL_NAME.sub("", (name or "").strip()).strip(" .")
    return text or "匿名"


def snapshot_filename(person_name: str | None, question_index: int, ext: str = ".png") -> str:
    suffix = ext if ext.startswith(".") else f".{ext}"
    suffix = suffix.lower()
    if suffix not in settings.AVATAR_ALLOWED_EXTENSIONS:
        suffix = ".png"
    return f"{sanitize_snapshot_person_name(person_name)}P{int(question_index)}{suffix}"


def snapshot_public_url(flow_id: str, session_id: str, filename: str) -> str:
    return f"/api/{settings.UPLOAD_DIR}/experiment-snapshots/{flow_id}/{session_id}/{quote(filename)}"


def url_to_snapshot_path(url: str) -> Path | None:
    if not url or "experiment-snapshots/" not in url:
        return None
    rel = unquote(url.split("experiment-snapshots/", 1)[1].split("?", 1)[0].strip("/"))
    parts = Path(rel).parts
    if len(parts) < 3 or any(part in ("", ".", "..") for part in parts):
        return None
    root = snapshot_root().resolve()
    path = root.joinpath(*parts)
    try:
        resolved = path.resolve()
    except OSError:
        return None
    if root != resolved and root not in resolved.parents:
        return None
    return path


def _unique_path(path: Path) -> Path:
    if not path.exists():
        return path
    stem, suffix, parent = path.stem, path.suffix, path.parent
    n = 2
    while True:
        candidate = parent / f"{stem}-{n}{suffix}"
        if not candidate.exists():
            return candidate
        n += 1


def _question_snapshot_urls(question: dict[str, Any]) -> list[str]:
    urls: list[str] = []
    direct = question.get("screenSnapshot") or question.get("screen_snapshot")
    if isinstance(direct, str) and direct.strip():
        urls.append(direct.strip())
    events = question.get("events")
    if isinstance(events, list):
        for event in events:
            if not isinstance(event, dict) or event.get("type") != "question_snapshot":
                continue
            data = event.get("data") if isinstance(event.get("data"), dict) else {}
            url = data.get("url")
            if isinstance(url, str) and url.strip() and url.strip() not in urls:
                urls.append(url.strip())
    return urls


def _set_question_snapshot_urls(question: dict[str, Any], urls: list[str], new_url: str) -> bool:
    changed = False
    for key in ("screenSnapshot", "screen_snapshot"):
        if isinstance(question.get(key), str) and question[key].strip() in urls:
            question[key] = new_url
            changed = True
    events = question.get("events")
    if isinstance(events, list):
        for event in events:
            if not isinstance(event, dict) or event.get("type") != "question_snapshot":
                continue
            data = event.get("data")
            if not isinstance(data, dict):
                continue
            url = data.get("url")
            if isinstance(url, str) and url.strip() in urls:
                data["url"] = new_url
                changed = True
    return changed


def snapshot_files_in_payload(payload_raw: str | None) -> list[Path]:
    try:
        payload = json.loads(payload_raw or "{}")
    except json.JSONDecodeError:
        return []
    questions = payload.get("questions")
    if not isinstance(questions, list):
        return []
    files: list[Path] = []
    seen: set[str] = set()
    for question in questions:
        if not isinstance(question, dict):
            continue
        for url in _question_snapshot_urls(question):
            path = url_to_snapshot_path(url)
            if not path or not path.is_file():
                continue
            key = str(path.resolve())
            if key in seen:
                continue
            seen.add(key)
            files.append(path)
    return files


def rename_existing_snapshots(db: Session) -> int:
    """把已有快照改成「姓名P题号」，并写回会话 payload。找不到原文件则跳过。"""
    rows = db.query(ExperimentSession).all()
    user_ids = {row.user_id for row in rows if row.user_id}
    users = {
        user.id: user
        for user in db.query(User).filter(User.id.in_(user_ids)).all()
    } if user_ids else {}
    renamed = 0
    dirty = False
    for row in rows:
        try:
            payload = json.loads(row.payload or "{}")
        except json.JSONDecodeError:
            continue
        questions = payload.get("questions")
        if not isinstance(questions, list):
            continue
        person = user_display_name(users.get(row.user_id)) if row.user_id else None
        session_changed = False
        for index, question in enumerate(questions, start=1):
            if not isinstance(question, dict):
                continue
            urls = _question_snapshot_urls(question)
            if not urls:
                continue
            target_name = snapshot_filename(person, index, Path(urls[0].split("?", 1)[0]).suffix or ".png")
            source: Path | None = None
            for url in urls:
                path = url_to_snapshot_path(url)
                if path and path.is_file():
                    source = path
                    break
                if path:
                    already = path.parent / target_name
                    if already.is_file():
                        source = already
                        break
            if source is None:
                continue
            target_name = snapshot_filename(person, index, source.suffix or ".png")
            target = source.parent / target_name
            if source.resolve() != target.resolve():
                if target.exists():
                    target = _unique_path(target)
                source.rename(target)
                renamed += 1
            rel = target.parent.resolve().relative_to(snapshot_root().resolve())
            new_url = snapshot_public_url(rel.parts[0], rel.parts[1], target.name)
            if _set_question_snapshot_urls(question, urls, new_url):
                session_changed = True
        if session_changed:
            row.payload = json.dumps(payload, ensure_ascii=False)
            dirty = True
    if dirty:
        db.commit()
    return renamed
