"""A tapped fixture row opens and closes in place (22 Dec 2026, Douglas: "I
don't want to move anywhere on the page"): only that row's detail is added or
removed, no other open row is closed and no board is redrawn."""
import os, re, shutil, subprocess, unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = open(os.path.join(HERE, "index.html"), encoding="utf-8").read()


class RowsDoNotRedraw(unittest.TestCase):
    def test_every_row_uses_the_toggle(self):
        self.assertEqual(SRC.count("toggleRow(btn, state.open, id, btn.rowDetail)"), 2)   # football, every other sport
        self.assertIn("toggleRow(b, RC_OPEN, id,", SRC)                                   # racing
        self.assertNotRegex(SRC, r"state\.open\s*=[^=]")   # a Set, never one id


@unittest.skipUnless(shutil.which("node"), "node not installed")
class Toggle(unittest.TestCase):
    def test_opening_one_row_leaves_the_others_open(self):
        start = SRC.index("function toggleRow(btn, open, id, html){")
        fn = SRC[start:SRC.index("\n}\n", start) + 3]
        js = fn + """
const assert = require("assert"), page = [];
const node = (cls) => ({classList: {contains: c => c === cls},
  get nextElementSibling(){ return page[page.indexOf(this) + 1] || null; },
  remove(){ page.splice(page.indexOf(this), 1); },
  insertAdjacentHTML(where, h){ assert.equal(where, "afterend"); page.splice(page.indexOf(this) + 1, 0, node("detail")); }});
const row = () => { const line = node("row-line"); page.push(line);
  return {line, attr: "false", closest: () => line, setAttribute(k, v){ this.attr = v; }}; };
const a = row(), b = row(), open = new Set(), shape = () => page.map(n => n.classList.contains("detail") ? "d" : "r").join("");
toggleRow(a, open, "a", () => ""); toggleRow(b, open, "b", () => "");
assert.equal(shape(), "rdrd"); assert.deepEqual([...open], ["a", "b"]); assert.equal(a.attr, "true");
toggleRow(b, open, "b", () => "");
assert.equal(shape(), "rdr"); assert.deepEqual([...open], ["a"]); assert.equal(b.attr, "false");
"""
        subprocess.run(["node", "-e", js], check=True, capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
