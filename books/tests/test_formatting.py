from django.test import SimpleTestCase

from ..templatetags.formatting import markdown


class MarkdownTests(SimpleTestCase):
    def test_bold_italic_and_headings(self):
        html = markdown("***Dune*** by **Frank Herbert**.\n\n### Plot Summary\n\nSand.")
        self.assertIn("<em><strong>Dune</strong></em>", html)
        self.assertIn("<strong>Frank Herbert</strong>", html)
        self.assertIn("<h3>Plot Summary</h3>", html)
        self.assertNotIn("*", html)
        self.assertNotIn("#", html)

    def test_all_headings_have_the_same_level(self):
        self.assertEqual(markdown("# A\n\n##### B").count("<h3>"), 2)

    def test_messy_text(self):
        self.assertIn("<h3>Plot</h3>", markdown("###Plot"))
        self.assertNotIn("*", markdown("**Never closed"))
        self.assertIn("Dune", markdown("[Dune][1]"))
        self.assertNotIn("[1]", markdown("[Dune][1]"))
        self.assertNotIn("&lt;", markdown("One<br/>two <b>three</b>"))
        self.assertNotIn("<code>", markdown("    Indented first line"))

    def test_missing_paragraph_breaks_are_added(self):
        text = (
            "“A delight.” — Larry King”The lost art is back.” — Harvey McKay"
            "”What makes people liked?”It works.The author teaches you:9 ideas."
        )
        html = markdown(text)
        self.assertEqual(html.count("<p>"), 6)
        self.assertEqual(html.count('<blockquote class="praise">'), 2)
        self.assertIn("<p>It works.</p>", html)

    def test_abbreviations_stay_together(self):
        self.assertEqual(markdown("Made in the U.S.A. Read it, e.g.Twice.").count("<p>"), 1)

    def test_plain_text_is_unchanged(self):
        self.assertEqual(markdown("Just words."), "<p>Just words.</p>\n")
        self.assertIn("#1 bestseller", markdown("The #1 bestseller"))

    def test_nothing_dangerous_gets_through(self):
        html = markdown(
            "<script>alert(1)</script> <img src=x onerror=alert(1)> [click](javascript:alert(1))"
        )
        self.assertNotIn("<script", html)
        self.assertNotIn("<img", html)
        self.assertNotIn("href", html)
