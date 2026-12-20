"""Optional offline attribution for HTML and flat OpenDocument outputs."""
from xml.etree import ElementTree as ET

from ..model.errors import ModelError
from ._export_mark import PNG_BASE64


def require_branding(value):
    """Only explicit booleans can enable or suppress the package attribution."""
    if type(value) is not bool:
        raise ModelError('render_branding_boolean_required', pointer='/branding')


def html_credit():
    uri = 'data:image/png;base64,' + PNG_BASE64
    icon = f'<link rel="icon" type="image/png" href="{uri}">'
    credit = ('<footer lang="en" dir="ltr" style="border-top:1px solid #d6dfe4;margin-top:3em;'
              'padding-top:1em;display:flex;align-items:center;justify-content:flex-end;'
              'gap:.5em;break-inside:avoid;color:#465c69;font-size:.8125rem">'
              f'<img src="{uri}" alt="" width="22" height="22">'
              '<span>Generated with <strong>SpecRoad</strong></span></footer>\n')
    return icon, credit


def office_styles(doc, namespace):
    doc.attrib.update({'xmlns:draw': namespace + 'drawing:1.0', 'xmlns:svg': namespace + 'svg-compatible:1.0',
                       'xmlns:style': namespace + 'style:1.0', 'xmlns:fo': namespace + 'xsl-fo-compatible:1.0'})
    styles = ET.SubElement(doc, 'office:automatic-styles')
    label = ET.SubElement(styles, 'style:style', {'style:name': 'Origin', 'style:family': 'paragraph'})
    ET.SubElement(label, 'style:paragraph-properties', {
        'fo:text-align': 'end', 'fo:margin-top': '0.5cm', 'fo:keep-together': 'always'})
    ET.SubElement(label, 'style:text-properties', {'fo:font-size': '8.5pt', 'fo:color': '#465c69'})
    mark = ET.SubElement(styles, 'style:style', {'style:name': 'Mark', 'style:family': 'graphic'})
    ET.SubElement(mark, 'style:graphic-properties', {
        'style:vertical-pos': 'middle', 'style:vertical-rel': 'text'})


def office_credit(body):
    label = ET.SubElement(body, 'text:p', {'text:style-name': 'Origin'})
    frame = ET.SubElement(label, 'draw:frame', {
        'draw:style-name': 'Mark', 'text:anchor-type': 'as-char',
        'svg:width': '0.46cm', 'svg:height': '0.46cm'})
    image = ET.SubElement(frame, 'draw:image')
    ET.SubElement(image, 'office:binary-data').text = PNG_BASE64
    ET.SubElement(label, 'text:s').tail = 'Generated with SpecRoad'
