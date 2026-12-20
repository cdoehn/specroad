"""Rebuild the embedded icon from the repository artwork (developer tool only).

Run with resvg-py==0.5.0 after a change to the 6E symbol. Package builds and
the document emitters consume the generated Python module without an SVG loader.
"""
from base64 import b64encode
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
SVG = '{http://www.w3.org/2000/svg}'


def main():
    from resvg_py import svg_to_bytes

    artwork = ET.parse(ROOT / '.github/branding/specroad.svg').getroot()
    # The mark is centred at x=152 in the 744 x 280 wordmark.
    symbol = artwork.find(SVG + "g[@id='symbol']")
    background = artwork.find(SVG + 'rect')
    icon = ET.Element(SVG + 'svg', {'viewBox': '12 0 280 280', 'width': '80',
        'height': '80', 'fill-rule': artwork.attrib['fill-rule']})
    ET.SubElement(icon, SVG + 'rect', {'x': '12', 'width': '280', 'height': '280',
        'rx': '40', 'fill': background.attrib['fill']})
    icon.append(symbol)
    raw = svg_to_bytes(svg_string=ET.tostring(icon, encoding='unicode'), skip_system_fonts=True)
    data = b64encode(raw).decode('ascii')
    lines = ''.join(f"    '{data[i:i+88]}'\n" for i in range(0, len(data), 88))
    target = ROOT / 'src/specroad/documents/_export_mark.py'
    target.write_text('"""Generated from .github/branding/specroad.svg by tools/build_export_mark.py."""\n'
                      '\nPNG_BASE64 = (\n' + lines + ')\n', encoding='ascii', newline='\n')


if __name__ == '__main__':
    main()
