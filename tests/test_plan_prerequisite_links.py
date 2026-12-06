"""Follow native HTML fragments through the public plan export."""
from collections import Counter
from html.parser import HTMLParser

from specroad.cli.application import dispatch_result
from support.native_plan_authoring import setup
from support.plan_graph import aid, carrier
from support.plan_readiness import ref


class Navigation(HTMLParser):
    """Read link labels, their enclosing sections, and the headings at named targets."""

    def __init__(self, html):
        super().__init__()
        self.ids = Counter()
        self.headings = {}
        self.links = []
        self.paragraphs = []
        self.sections = []
        self.pending_id = None
        self.capture = {}
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'section':
            self.sections.append(None)
        if 'id' in attrs:
            self.pending_id = attrs['id']
            self.ids[self.pending_id] += 1
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6') and self.pending_id:
            self.sections[-1] = self.pending_id
            self.capture[tag] = (self.pending_id, [])
            self.pending_id = None
        if tag == 'a' and 'href' in attrs:
            self.capture[tag] = (attrs['href'], [])
        if tag == 'p':
            self.capture[tag] = (None, [])

    def handle_data(self, data):
        for _, chunks in self.capture.values():
            chunks.append(data)

    def handle_endtag(self, tag):
        if tag == 'section':
            self.sections.pop()
        if tag in self.capture:
            key, chunks = self.capture.pop(tag)
            value = ''.join(chunks)
            if tag == 'a':
                self.links.append((self.sections[-1], key, value))
            elif tag == 'p':
                self.paragraphs.append((self.sections[-1] if self.sections else None, value))
            else:
                self.headings[key] = value

    def anchor_for(self, label):
        anchor, = [key for key, title in self.headings.items() if '[' + label + ']' in title]
        assert self.ids[anchor] == 1
        return anchor


def render(root, *args):
    result = dispatch_result(['render', '--plan', aid('IPLAN', 10), '--format', 'json', *args], cwd=root)
    assert result.exit_code == 0, result.as_dict()
    return result.as_dict()['result']


def test_local_prerequisite_links_to_a_later_heading_by_entry_identity(tmp_path):
    setup(tmp_path, with_plan=False, bundled=False, artifacts=[])
    target = ref(70, 10, 2)
    carrier(tmp_path, 10, [{'n': 1, 'label': 'BUILD', 'prerequisites': [target]},
                           {'n': 2, 'label': 'SETUP'}])
    result = render(tmp_path)
    nav = Navigation(result['rendered']['utf8'])
    assert nav.links == [(nav.anchor_for('BUILD'), '#' + nav.anchor_for('SETUP'), 'SETUP')]
    assert result['data']['records'][1]['prerequisites'] == [target]
