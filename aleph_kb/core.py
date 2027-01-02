"""Core note model: markdown files with a tiny YAML-ish frontmatter.

A note is just a ``.md`` file::

    ---
    title: My note
    tags: [ai, workflow]
    created: 2026-12-30
    ---

    Body in markdown...

No database, no lock-in: your notes stay readable by any editor,
and exportable to a static HTML site with one command.
"""
from __future__ import annotations

import datetime as _dt
import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Note:
    title: str
    body: str = ""
    tags: list[str] = field(default_factory=list)
    created: str = ""
    path: Path | None = None

    @property
    def slug(self) -> str:
        return slugify(self.title)

    @property
    def links(self) -> list[str]:
        """Titles referenced with [[wikilinks]] in the body, in order, deduped."""
        seen: list[str] = []
        for m in re.finditer(r"\[\[([^\]]+)\]\]", self.body):
            title = m.group(1).strip()
            if title and title not in seen:
                seen.append(title)
        return seen


def slugify(title: str) -> str:
    s = title.strip().lower()
    s = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", s)
    return s.strip("-") or "note"


def parse_note(text: str, path: Path | None = None) -> Note:
    title = path.stem if path else "Untitled"
    tags: list[str] = []
    created = ""
    body = text
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            header = text[4:end]
            body = text[end + 4 :].lstrip("\n")
            for line in header.splitlines():
                if ":" not in line:
                    continue
                key, _, value = line.partition(":")
                key, value = key.strip(), value.strip()
                if key == "title" and value:
                    title = value
                elif key == "tags":
                    tags = [t.strip() for t in value.strip("[]").split(",") if t.strip()]
                elif key == "created":
                    created = value
    if not created and path is not None:
        created = _dt.date.fromtimestamp(path.stat().st_mtime).isoformat()
    return Note(title=title, body=body, tags=tags, created=created, path=path)


def render_note(note: Note) -> str:
    created = note.created or _dt.date.today().isoformat()
    tags = ", ".join(note.tags)
    return f"---\ntitle: {note.title}\ntags: [{tags}]\ncreated: {created}\n---\n\n{note.body.rstrip()}\n"


class KnowledgeBase:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.notes_dir = self.root / "notes"

    def init(self) -> None:
        self.notes_dir.mkdir(parents=True, exist_ok=True)

    def add(self, title: str, body: str = "", tags: list[str] | None = None) -> Note:
        self.init()
        note = Note(title=title, body=body, tags=tags or [],
                    created=_dt.date.today().isoformat())
        path = self.notes_dir / f"{note.slug}.md"
        n = 2
        while path.exists():
            path = self.notes_dir / f"{note.slug}-{n}.md"
            n += 1
        path.write_text(render_note(note), encoding="utf-8")
        note.path = path
        return note

    def all_notes(self) -> list[Note]:
        if not self.notes_dir.exists():
            return []
        notes = [parse_note(p.read_text(encoding="utf-8"), p)
                 for p in sorted(self.notes_dir.glob("*.md"))]
        return sorted(notes, key=lambda x: x.created, reverse=True)

    def search(self, query: str) -> list[Note]:
        q = query.lower()
        return [n for n in self.all_notes()
                if q in n.title.lower() or q in n.body.lower()
                or any(q in t.lower() for t in n.tags)]

    def by_tag(self, tag: str) -> list[Note]:
        return [n for n in self.all_notes() if tag in n.tags]

    def daily(self, day: _dt.date | str | None = None, body: str = "",
              tags: list[str] | None = None) -> tuple[Note, bool]:
        """Get or create the daily note for ``day`` (default: today).

        The note lives at ``notes/YYYY-MM-DD.md``, titled by its date and
        tagged ``daily``. Calling again for the same day returns the
        existing note instead of creating a duplicate; a non-empty
        ``body`` is appended to it and extra ``tags`` are merged in.
        Returns ``(note, created)``.
        """
        if day is None:
            day = _dt.date.today()
        elif isinstance(day, str):
            day = _dt.date.fromisoformat(day)  # raises ValueError if invalid
        self.init()
        path = self.notes_dir / f"{day.isoformat()}.md"
        extra = [t for t in (tags or []) if t]
        if path.exists():
            note = parse_note(path.read_text(encoding="utf-8"), path)
            changed = False
            for tag in ["daily", *extra]:
                if tag not in note.tags:
                    note.tags.append(tag)
                    changed = True
            if body.strip():
                note.body = note.body.rstrip() + "\n\n" + body.strip() + "\n"
                changed = True
            if changed:
                path.write_text(render_note(note), encoding="utf-8")
            return note, False
        note = Note(
            title=day.isoformat(),
            body=body.strip() or "## Notes\n\n- \n\n## Done\n\n- ",
            tags=list(dict.fromkeys(["daily", *extra])),
            created=day.isoformat(),
            path=path,
        )
        path.write_text(render_note(note), encoding="utf-8")
        return note, True

    def backlinks(self, title: str) -> list[Note]:
        """Notes whose body links to ``title`` via [[wikilinks]]."""
        return [n for n in self.all_notes()
                if title in n.links and n.title != title]

    def stats(self) -> dict:
        notes = self.all_notes()
        tags: dict[str, int] = {}
        for n in notes:
            for t in n.tags:
                tags[t] = tags.get(t, 0) + 1
        return {"notes": len(notes), "tags": tags,
                "chars": sum(len(n.body) for n in notes)}
