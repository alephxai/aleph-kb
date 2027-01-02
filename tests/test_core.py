import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from aleph_kb.cli import main
from aleph_kb.core import KnowledgeBase, parse_note, render_note, Note, slugify
from aleph_kb.export import export_html, md_to_html


class TestCore(unittest.TestCase):
    def test_slugify_keeps_chinese(self):
        self.assertEqual(slugify("Hello World!"), "hello-world")
        self.assertEqual(slugify("知识 库"), "知识-库")

    def test_roundtrip(self):
        note = Note(title="T", body="hello **world**", tags=["ai"], created="2026-12-30")
        parsed = parse_note(render_note(note))
        self.assertEqual((parsed.title, parsed.tags, parsed.created),
                         ("T", ["ai"], "2026-12-30"))
        self.assertIn("hello", parsed.body)

    def test_add_search_stats_export(self):
        with tempfile.TemporaryDirectory() as d:
            kb = KnowledgeBase(Path(d))
            kb.add("First note", "about **agents**", ["ai"])
            kb.add("Second", "cooking rice", ["life"])
            kb.add("First note", "duplicate title gets its own file", [])
            self.assertEqual(len(kb.all_notes()), 3)
            self.assertEqual(len(kb.search("agents")), 1)
            self.assertEqual(len(kb.by_tag("life")), 1)
            self.assertEqual(kb.stats()["notes"], 3)
            out = export_html(kb, Path(d) / "site/index.html", "My KB")
            page = out.read_text(encoding="utf-8")
            self.assertIn("First note", page)
            self.assertIn("<strong>agents</strong>", page)

    def test_wikilinks_and_backlinks(self):
        with tempfile.TemporaryDirectory() as d:
            kb = KnowledgeBase(Path(d))
            kb.add("Agents", "see [[Memory]] and [[Memory]] again")
            kb.add("Memory", "files, not magic")
            agents = [n for n in kb.all_notes() if n.title == "Agents"][0]
            self.assertEqual(agents.links, ["Memory"])
            self.assertEqual([n.title for n in kb.backlinks("Memory")], ["Agents"])
            out = export_html(kb, Path(d) / "site/index.html")
            page = out.read_text(encoding="utf-8")
            self.assertIn('<a href="#memory">Memory</a>', page)
            self.assertIn('<article id="memory" data-tags=""', page)

    def test_export_search_box_and_tag_filter(self):
        with tempfile.TemporaryDirectory() as d:
            kb = KnowledgeBase(Path(d))
            kb.add("Agents", "memory files", ["ai", "deep work"])
            kb.add("Rice", "cooking", ["life"])
            kb.add("More agents", "tools", ["ai"])
            page = export_html(kb, Path(d) / "site/index.html").read_text(encoding="utf-8")
            self.assertIn('<input id="search" type="search"', page)
            # Tag cloud with counts; multi-word tags slugify so filtering works.
            self.assertIn('data-tag="ai"', page)
            self.assertIn("#ai (2)", page)
            self.assertIn('data-tag="deep-work"', page)
            self.assertIn('data-tags="ai deep-work"', page)
            # Search index covers title, body and tags, lowercased.
            self.assertIn('data-search="agents memory files ai deep work"', page)
            self.assertIn("addEventListener('input',apply)", page)
            self.assertIn('<p id="empty" hidden>No notes match.</p>', page)

    def test_daily_note_is_idempotent_and_appends(self):
        with tempfile.TemporaryDirectory() as d:
            kb = KnowledgeBase(Path(d))
            note, created = kb.daily("2027-01-02")
            self.assertTrue(created)
            self.assertEqual(note.path.name, "2027-01-02.md")
            self.assertEqual((note.title, note.created), ("2027-01-02", "2027-01-02"))
            self.assertEqual(note.tags, ["daily"])
            self.assertIn("## Notes", note.body)

            # Same day again: no duplicate file, body appended, tags merged.
            again, created = kb.daily("2027-01-02", "shipped the daily command",
                                       ["work", "daily"])
            self.assertFalse(created)
            self.assertEqual(len(kb.all_notes()), 1)
            self.assertEqual(again.tags, ["daily", "work"])
            self.assertIn("## Notes", again.body)
            self.assertIn("shipped the daily command", again.body)
            # Persisted on disk, searchable like any other note.
            self.assertEqual([n.title for n in kb.search("shipped")], ["2027-01-02"])
            self.assertEqual(len(kb.by_tag("daily")), 1)

            # A body on creation replaces the template; bad dates are rejected.
            other, created = kb.daily("2027-01-03", "first line")
            self.assertTrue(created)
            self.assertEqual(other.body.strip(), "first line")
            with self.assertRaises(ValueError):
                kb.daily("02/01/2027")

    def test_cli_today(self):
        with tempfile.TemporaryDirectory() as d:
            out = io.StringIO()
            with contextlib.redirect_stdout(out), mock.patch("sys.stdin", io.StringIO("")):
                self.assertEqual(main(["--root", d, "today", "--date", "2027-01-02"]), 0)
                self.assertEqual(main(["--root", d, "today", "--date", "2027-01-02",
                                       "--body", "hello"]), 0)
                self.assertEqual(main(["--root", d, "today", "--date", "2027-01-02"]), 0)
            lines = out.getvalue().splitlines()
            self.assertTrue(lines[0].startswith("created "))
            self.assertTrue(lines[1].startswith("updated "))
            self.assertTrue(lines[2].startswith("exists "))
            self.assertTrue(all(line.endswith("2027-01-02.md") for line in lines))

    def test_md_subset(self):
        self.assertIn("<h1>Hi</h1>", md_to_html("# Hi"))
        self.assertIn("<li>a</li>", md_to_html("- a\n- b"))
        self.assertNotIn("<script>", md_to_html("<script>alert(1)</script>"))


if __name__ == "__main__":
    unittest.main()
