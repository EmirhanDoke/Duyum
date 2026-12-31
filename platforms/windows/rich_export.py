"""Build rich documents in memory. Windows supplies the fonts."""
from html import escape
from io import BytesIO
import os
from pathlib import Path
import struct

from core.ui_messages import source

COLORS = {'Kişi 1': '5C3EC4', 'Kişi 2': '125FAD', 'Kişi 3': 'AE4B10',
          'Kişi 4': 'AF2865', 'Sen': '007568', 'Mikrofon': '007568'}


def _escape_rtf(text):
    units = struct.iter_unpack('<h', text.encode('utf-16le'))
    return ''.join(r'\line ' if n == 10 else chr(n) if 32 <= n < 127 and chr(n) not in '\\{}'
                   else rf'\u{n}?' for n, in units)


def _rtf(entries, language):
    palette = list(dict.fromkeys(COLORS.values()))
    result = [r'{\rtf1\ansi\uc1{\fonttbl{\f0 Arial;}}{\colortbl;']
    for rgb in palette:
        r, g, b = bytes.fromhex(rgb)
        result.append(rf'\red{r}\green{g}\blue{b};')
    result.append(r'}\f0\fs22 ')
    for src, stamp, text in entries:
        if src != 'Dosya':
            index = palette.index(COLORS.get(src, palette[0])) + 1
            result.append(rf'{{\b\cf{index} {_escape_rtf(source(src, language))}}}')
        if stamp or src != 'Dosya':
            result.append(('  ' if stamp and src != 'Dosya' else '') + stamp + r'\line ')
        result.append(rf'{_escape_rtf(text)}\sa240\par ')
    return (''.join(result) + '}').encode('ascii')


def rich_export(entries, fmt, language):
    if fmt == 'rtf':
        return _rtf(entries, language)
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import Paragraph, SimpleDocTemplate
    fonts = Path(os.environ['WINDIR']) / 'Fonts'
    pdfmetrics.registerFont(TTFont('Arial', str(fonts / 'arial.ttf')))
    pdfmetrics.registerFont(TTFont('ArialBold', str(fonts / 'arialbd.ttf')))
    output = BytesIO()
    body = ParagraphStyle('Transcript', fontName='Arial', fontSize=11, leading=15, spaceAfter=12)
    heading = ParagraphStyle('Label', parent=body, spaceAfter=3, keepWithNext=True)
    blocks = []
    for src, stamp, text in entries:
        label = ''
        if src != 'Dosya':
            color = COLORS.get(src, '5C3EC4')
            label = f'<font name="ArialBold" color="#{color}">{escape(source(src, language))}</font>   '
        if label or stamp:
            blocks.append(Paragraph((label + stamp).rstrip(), heading))
        blocks.append(Paragraph(escape(text).replace('\n', '<br/>'), body))
    SimpleDocTemplate(output, pagesize=A4, title='Duyum').build(blocks)
    return output.getvalue()
