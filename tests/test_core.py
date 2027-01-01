import tempfile
import unittest
from pathlib import Path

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

    def test_md_subset(self):
        self.assertIn("<h1>Hi</h1>", md_to_html("# Hi"))
        self.assertIn("<li>a</li>", md_to_html("- a\n- b"))
        self.assertNotIn("<script>", md_to_html("<script>alert(1)</script>"))


if __name__ == "__main__":
    unittest.main()
