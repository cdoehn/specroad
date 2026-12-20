"""Compose fixed output adapters; source strings never become templates."""
from html import escape
import re

from ._export_mark import PNG_BASE64
from ._render_text import _anchor, _attribute, _value
from ._render_prose import ProseEmitter
from ._render_tables import TableEmitter


class Emitter(ProseEmitter, TableEmitter):
    """Only constant markup is executable syntax; source strings stay data."""

    def __init__(self, output_format, *, branding=False):
        self.branding = branding
        self.html = output_format == 'html'
        self.anchors = set()

    def text(self, value):
        value = escape(value, quote=True).replace('\r', '&#13;')
        if self.html:
            return value
        value = re.sub(r'([\\`*_{}\[\]()#+.!|>~\-])', r'\\\1', value)
        return value.replace('\r', '&#13;').replace('\n', '&#10;')

    def anchor(self, identifier):
        if identifier in self.anchors:
            return ''
        self.anchors.add(identifier)
        return '<a id="' + _anchor(identifier) + '"></a>'

    def paragraph(self, value):
        text = self.text(value)
        return '<p>' + text + '</p>\n' if self.html else text + '\n\n'

    def heading(self, title, level, identifier=None):
        marker = self.anchor(identifier) if identifier is not None else ''
        level = min(max(level, 1), 6)
        text = self.text(title)
        if self.html:
            tag = 'h' + str(level)
            return marker + '<' + tag + '>' + text + '</' + tag + '>\n'
        return (marker + '\n\n' if marker else '') + '#' * level + ' ' + text + '\n\n'

    def reference(self, identifier, label):
        target = '#' + _anchor(identifier)
        text = self.text(label)
        if self.html:
            return f'<p><a href="{target}">{text}</a></p>\n'
        return f'[{text}]({target})\n\n'

    def record(self, record, mode, level=3, presentation=None):
        identifier = record['id']
        title = identifier + ' — ' + record['title']
        if mode == 'link':
            return self.reference(identifier, title)
        result = self.heading(title, level, identifier)
        separate = set()
        if presentation is not None:
            result += self.paragraph('normative_force: ' + presentation['force_label'])
            result += self.paragraph(presentation['statement'])
            separate = {'normative_force', 'statement', 'language', 'text_direction'}
        fields = (sorted(record) if mode == 'full' else
                  [key for key in ('artifact_type', 'revision', 'normative_force', 'statement', 'description') if key in record])
        for key in fields:
            if key not in ('id', 'title') and key not in separate:
                result += self.paragraph(key + ': ' + _value(record[key]))
        return result

    def language_block(self, text, content_language):
        if self.html:
            attributes = ' dir="' + _attribute(content_language['text_direction']) + '"'
            if content_language['language'] is not None:
                attributes += ' lang="' + _attribute(content_language['language']) + '"'
            return '<div' + attributes + '>' + text + '</div>\n'
        prefix = ''
        if content_language['language'] is not None:
            prefix = self.paragraph('language: ' + content_language['language'])
        return prefix + self.paragraph('text_direction: ' + content_language['text_direction']) + text

    def output(self, metadata, title, nodes):
        body = [self.paragraph('GENERATED — DO NOT EDIT')]
        body.extend(self.paragraph(key + ': ' + _value(value)) for key, value in metadata.items())
        for node in nodes:
            kind = node['type']
            if kind == 'heading':
                part = self.heading(node['title'], node['level'], node['id'])
            elif kind == 'prose':
                part = self.anchor(node['id']) + '\n\n' + self.prose(node['content'])
            elif kind == 'table':
                part = self.anchor(node['id']) + '\n\n' + self.table(node['data'], node.get('presentation'))
            elif kind == 'record':
                part = self.record(node['record'], node['mode'], node['level'], node.get('presentation'))
            elif kind == 'anchor':
                part = self.anchor(node['id']) + '\n\n'
            elif kind == 'page_break':
                part = (self.anchor(node['id']) + '\n\n<div class="specroad-page-break" '
                        'style="break-after:page;page-break-after:always"></div>\n\n')
            else:
                raise ValueError('Unsupported internal render node: ' + kind)
            if 'content_language' in node:
                part = self.language_block(part, node['content_language'])
            body.append(part)
        return self.finish(title, ''.join(body))

    def finish(self, title, text, *, plan=False):
        if self.html:
            icon = credit = ''
            if self.branding:
                uri = 'data:image/png;base64,' + PNG_BASE64
                icon = f'<link rel="icon" type="image/png" href="{uri}">'
                credit = ('<footer lang="en" dir="ltr" style="border-top:1px solid #d6dfe4;margin-top:3em;'
                         'padding-top:1em;display:flex;align-items:center;justify-content:flex-end;'
                         'gap:.5em;break-inside:avoid;color:#465c69;font-size:.8125rem">'
                         f'<img src="{uri}" alt="" width="22" height="22">'
                         '<span>Generated with <strong>SpecRoad</strong></span></footer>\n')
            mobile = '<meta name="viewport" content="width=device-width, initial-scale=1">' if plan else ''
            plan_style = ('body{max-width:70rem;line-height:1.55;overflow-wrap:anywhere}'
                          'section>section{padding-inline-start:min(2vw,1.15rem);border-inline-start:1px solid #aaa}'
                          'details{font-size:.9em}summary{cursor:pointer}'
                          '@media print{section>section{padding-inline-start:.5em}h1,h2,h3{break-after:avoid}}'
                          if plan else '')
            text = ('<!doctype html>\n<html><head><meta charset="utf-8">'
                    '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
                    + mobile + icon + '<title>' + _attribute(title) + '</title>'
                    '<style>body{font-family:sans-serif;max-width:80em;margin:2em auto;padding:0 1em}'
                    'table{border-collapse:collapse}td,th{border:1px solid;padding:.4em;vertical-align:top}'
                    'pre,p,td{white-space:pre-wrap}img{max-width:100%}aside{border-left:.3em solid;padding:1em}'
                    '.specroad-page-break{break-after:page;page-break-after:always}' + plan_style + '</style>'
                    '</head><body>\n' + text + credit + '</body></html>\n')
        return text.encode('utf-8')
