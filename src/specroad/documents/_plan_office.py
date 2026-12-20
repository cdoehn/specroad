"""Optional offline office export. Only project text, outline levels and a fixed PNG enter the converter."""
from io import BytesIO
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
from zipfile import BadZipFile, ZipFile

from ..cli.results import FailureKind, OperationFailure
from .._plan_formats import OFFICE_FILTERS, plan_heading
from ._export_mark import PNG_BASE64
from ._render_text import _value

OFFICE_BINARY = Path('/usr/bin/libreoffice')
NS = 'urn:oasis:names:tc:opendocument:xmlns:'
OFFICE = 'office:'
TEXT = 'text:'


def _text(parent, tag, value, attrs=None):
    line = ET.SubElement(parent, TEXT + tag, attrs or {})
    last = None
    for part in re.split(r'(\n|\t| +)', value):
        if not part:
            continue
        if part == '\n' or part == '\t':
            last = ET.SubElement(line, TEXT + ('line-break' if part == '\n' else 'tab'))
        elif part.startswith(' '):
            last = ET.SubElement(line, TEXT + 's', {TEXT + 'c': str(len(part))})
        else:
            # XML 1.0 cannot represent these characters even as numeric references.
            part = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]', lambda m: ascii(m[0])[1:-1], part)
            if last is None:
                line.text = part
            else:
                last.tail = part


def _mark_style(doc):
    doc.attrib.update({'xmlns:draw': NS + 'drawing:1.0', 'xmlns:svg': NS + 'svg-compatible:1.0',
                       'xmlns:style': NS + 'style:1.0', 'xmlns:fo': NS + 'xsl-fo-compatible:1.0'})
    styles = ET.SubElement(doc, 'office:automatic-styles')
    label = ET.SubElement(styles, 'style:style', {'style:name': 'Origin', 'style:family': 'paragraph'})
    ET.SubElement(label, 'style:paragraph-properties', {
        'fo:text-align': 'end', 'fo:margin-top': '0.5cm', 'fo:keep-together': 'always'})
    ET.SubElement(label, 'style:text-properties', {'fo:font-size': '8.5pt', 'fo:color': '#465c69'})
    mark = ET.SubElement(styles, 'style:style', {'style:name': 'Mark', 'style:family': 'graphic'})
    ET.SubElement(mark, 'style:graphic-properties', {
        'style:vertical-pos': 'middle', 'style:vertical-rel': 'text'})


def _mark(body):
    label = ET.SubElement(body, 'text:p', {'text:style-name': 'Origin'})
    frame = ET.SubElement(label, 'draw:frame', {
        'draw:style-name': 'Mark', 'text:anchor-type': 'as-char',
        'svg:width': '0.46cm', 'svg:height': '0.46cm'})
    image = ET.SubElement(frame, 'draw:image')
    ET.SubElement(image, 'office:binary-data').text = PNG_BASE64
    ET.SubElement(label, 'text:s').tail = 'Generated with SpecRoad'


def _flat_document(data, *, branding=True):
    doc = ET.Element(OFFICE + 'document', {'xmlns:office': NS + 'office:1.0', 'xmlns:text': NS + 'text:1.0',
        OFFICE + 'version': '1.2',
        OFFICE + 'mimetype': 'application/vnd.oasis.opendocument.text'})
    if branding:
        _mark_style(doc)
    body = ET.SubElement(ET.SubElement(doc, OFFICE + 'body'), OFFICE + 'text')
    depths = {}
    for item in data['records']:
        level = 1 + depths.get(item.get('parent_id'), 0)
        depths[item['id']] = level
        _text(body, 'h', plan_heading(item, '[x]', '[ ]'), {TEXT + 'outline-level': str(min(level, 10))})
        if item.get('description'):
            _text(body, 'p', item['description'])
        for key in sorted(item.keys() - {'title', 'description', 'display_id'}):
            _text(body, 'p', key + ': ' + _value(item[key]))
    _text(body, 'p', 'Source: ' + data['source'] + ' — SHA-256: ' + data['source_sha256'])
    if branding:
        _mark(body)
    return ET.tostring(doc, encoding='utf-8', xml_declaration=True)


def office_bytes(data, output_format, project_root, *, branding=True):
    if not OFFICE_BINARY.is_file() or not os.access(OFFICE_BINARY, os.X_OK):
        raise OperationFailure(FailureKind.ENVIRONMENT, 'LibreOffice Writer is required for PDF and DOCX export.')
    parent = next((p for p in (Path('/tmp'), Path('/var/tmp')) if p.is_dir()
                   and not p.resolve().is_relative_to(project_root)), None)
    if parent is None:
        raise OperationFailure(FailureKind.ENVIRONMENT, 'Private office conversion requires an external temporary directory.')
    with TemporaryDirectory(prefix='specroad-plan-', dir=parent) as temporary:
        work = Path(temporary)
        source = work / 'plan.fodt'
        source.write_bytes(_flat_document(data, branding=branding))
        command = [str(OFFICE_BINARY), '-env:UserInstallation=' + (work/'profile').as_uri(),
                   '--headless', '--nologo', '--nodefault', '--norestore', '--convert-to',
                   OFFICE_FILTERS[output_format], '--outdir', temporary, str(source)]
        env = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'TMPDIR': temporary,
               'XDG_CACHE_HOME': str(work/'cache'), 'XDG_CONFIG_HOME': str(work/'config'),
               'SAL_USE_VCLPLUGIN': 'svp'}
        result = subprocess.run(command, cwd=work, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        dest = work/('plan.' + output_format)
        if result.returncode or not dest.is_file():
            raise OperationFailure(FailureKind.ENVIRONMENT, 'LibreOffice could not export this plan.')
        raw = dest.read_bytes()
    if output_format == 'pdf':
        valid = raw.startswith(b'%PDF-') and raw.rstrip().endswith(b'%%EOF')
    else:
        try:
            with ZipFile(BytesIO(raw)) as archive:
                valid = {'[Content_Types].xml', 'word/document.xml'} <= set(archive.namelist()) and archive.testzip() is None
        except BadZipFile:
            valid = False
    if not valid:
        raise OperationFailure(FailureKind.ENVIRONMENT, 'LibreOffice produced an incomplete export.')
    return raw
