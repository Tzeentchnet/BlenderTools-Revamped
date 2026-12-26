"""Checks the links, headings and images in the documentation. Only needs Python."""
import re
import unittest
from pathlib import Path
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS = REPO_ROOT / 'docs'
DOCS_URL = 'https://github.com/Tzeentchnet/BlenderTools-Revamped/tree/main/'

PAGES = [REPO_ROOT / 'README.md', *sorted(DOCS.rglob('*.md'))]
LINK = re.compile(r'\]\(([^)\s]+)\)|(?:src|href)="([^"]+)"')
MKDOCS_SYNTAX = re.compile(r'^\s*(!!!|\?\?\?|===) |\{: |\{ \.|<iframe', re.MULTILINE)
NESTED_ALERT = re.compile(r'^[ \t]+> ?\[!', re.MULTILINE)


def read_page(path):
    """Returns the text of a page without its code blocks."""
    text = path.read_text(encoding='utf-8')
    return re.sub(r'^( *)(`{3,}).*?^\1\2 *$', '', text, flags=re.MULTILINE | re.DOTALL)


def get_links(path):
    return [first or second for first, second in LINK.findall(re.sub(r'`[^`\n]+`', '', read_page(path)))]


def get_anchors(path):
    """Returns the anchors that GitHub creates for the headings of a page."""
    anchors = set()
    counts = {}
    for heading in re.findall(r'^ {0,3}#{1,6} +(.+?)[ #]*$', read_page(path), re.MULTILINE):
        heading = re.sub(r'\[([^]]*)\]\([^)]*\)', r'\1', heading)
        anchor = re.sub(r'[^\w\- ]', '', heading.lower()).replace(' ', '-')
        count = counts.get(anchor, 0)
        counts[anchor] = count + 1
        anchors.add(f'{anchor}-{count}' if count else anchor)
    return anchors


class TestDocumentation(unittest.TestCase):
    def test_links(self):
        for page in PAGES:
            for link in get_links(page):
                if re.match(r'[a-z]+:', link):
                    continue
                with self.subTest(page=page.relative_to(REPO_ROOT).as_posix(), link=link):
                    path, _, anchor = unquote(link).partition('#')
                    target = (page.parent / path).resolve() if path else page
                    self.assertTrue(target.exists(), 'The file does not exist.')
                    if anchor:
                        self.assertIn(anchor, get_anchors(target), 'The heading does not exist.')

    def test_images_are_used(self):
        used = {(page.parent / unquote(link)).resolve() for page in PAGES for link in get_links(page) if ':' not in link}
        images = {path.resolve() for path in (DOCS / 'images').rglob('*') if path.is_file()}
        # the header images are made from these
        images -= {path for path in images if path.suffix == '.html' or path.parent.name == 'assets'}
        self.assertEqual([], sorted(path.name for path in images - used))

    def test_pages_can_be_reached(self):
        reached = set()
        pages = [REPO_ROOT / 'README.md']
        while pages:
            page = pages.pop()
            if page in reached:
                continue
            reached.add(page)
            for link in get_links(page):
                target = (page.parent / unquote(link).partition('#')[0]).resolve()
                if ':' not in link and target.suffix == '.md' and target.exists():
                    pages.append(target)
        self.assertEqual([], sorted(str(page) for page in set(PAGES) - reached))

    def test_github_syntax(self):
        for page in PAGES:
            with self.subTest(page=page.relative_to(REPO_ROOT).as_posix()):
                self.assertIsNone(MKDOCS_SYNTAX.search(read_page(page)), 'GitHub does not show MkDocs syntax.')
                self.assertIsNone(NESTED_ALERT.search(read_page(page)), 'GitHub does not show alerts inside of lists.')

    def test_links_from_source_code(self):
        """The add-ons link to the documentation on GitHub, so those files have to exist."""
        for file in [*REPO_ROOT.glob('src/addons/**/*.py'), *REPO_ROOT.glob('src/addons/**/*.toml')]:
            for link in re.findall(re.escape(DOCS_URL) + r'''([^\s'"]+)''', file.read_text(encoding='utf-8')):
                with self.subTest(file=file.relative_to(REPO_ROOT).as_posix(), link=link):
                    path, _, anchor = link.partition('#')
                    target = REPO_ROOT / path
                    self.assertTrue(target.exists(), 'The file does not exist.')
                    if anchor:
                        page = target / 'README.md' if target.is_dir() else target
                        self.assertIn(anchor, get_anchors(page), 'The heading does not exist.')


if __name__ == '__main__':
    unittest.main()
