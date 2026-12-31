"""Native macOS transcript export. No audio or temporary HTML files are needed."""

import AppKit as A
import Quartz as Q
import objc

from core.ui_messages import source

# Print-friendly equivalents of the live speaker colors, independent of window theme.
COLORS = {
    'Kişi 1': '5C3EC4', 'Kişi 2': '125FAD', 'Kişi 3': 'AE4B10', 'Kişi 4': 'AF2865',
    'Sen': '007568', 'Mikrofon': '007568', 'Sistem': '5C3EC4',
}
INK, MUTED = '242737', '62697B'
WIDTH, HEIGHT = 595.28, 841.89  # A4 in points
MARGIN, TOP = 48, 78
GAP = 12


def _color(rgb):
    return A.NSColor.colorWithSRGBRed_green_blue_alpha_(
        *(value / 255 for value in bytes.fromhex(rgb)), 1.0)


def _span(text, color, bold=False, spacing=0):
    style = A.NSMutableParagraphStyle.alloc().init()
    style.setLineSpacing_(2)
    style.setParagraphSpacing_(spacing)
    return A.NSAttributedString.alloc().initWithString_attributes_(text, {
        A.NSFontAttributeName: A.NSFont.fontWithName_size_('Helvetica-Bold' if bold else 'Helvetica', 11),
        A.NSForegroundColorAttributeName: _color(color),
        A.NSParagraphStyleAttributeName: style,
    })


def _block(src, timestamp, text, language):
    block = A.NSMutableAttributedString.alloc().init()
    if src != 'Dosya':
        block.appendAttributedString_(_span(source(src, language) + ('    ' if timestamp else '\n'), COLORS.get(src, '5C3EC4'), True, 3))
    if timestamp:
        block.appendAttributedString_(_span(timestamp + '\n', MUTED, spacing=3))
    block.appendAttributedString_(_span(text, INK, spacing=GAP))
    return block


def _rtf(blocks):
    document = A.NSMutableAttributedString.alloc().init()
    for block in blocks:
        if document.length():
            document.appendAttributedString_(_span('\n', INK, spacing=GAP))
        document.appendAttributedString_(block)
    return bytes(document.RTFFromRange_documentAttributes_((0, document.length()), {}))


def _begin_page(ctx, page, language):
    Q.CGPDFContextBeginPage(ctx, None)
    Q.CGContextTranslateCTM(ctx, 0, HEIGHT)
    Q.CGContextScaleCTM(ctx, 1, -1)
    A.NSGraphicsContext.setCurrentContext_(
        A.NSGraphicsContext.graphicsContextWithCGContext_flipped_(ctx, True))
    heading = 'Transcript' if language == 'en' else 'Transkript'
    _span('Duyum', COLORS['Kişi 1'], True).drawAtPoint_((MARGIN, 36))
    _span('·  ' + heading, MUTED).drawAtPoint_((MARGIN + 45, 36))
    number = _span(str(page), MUTED)
    number.drawAtPoint_((WIDTH - MARGIN - number.size().width, 36))
    Q.CGContextSetRGBFillColor(ctx, .84, .85, .90, 1)
    Q.CGContextFillRect(ctx, ((MARGIN, 58), (WIDTH - 2 * MARGIN, .6)))


def _layout(block):
    storage = A.NSTextStorage.alloc().initWithAttributedString_(block)
    layout = A.NSLayoutManager.alloc().init()
    container = A.NSTextContainer.alloc().initWithContainerSize_((WIDTH - 2 * MARGIN, 1e7))
    container.setLineFragmentPadding_(0)
    layout.addTextContainer_(container)
    storage.addLayoutManager_(layout)
    layout.ensureLayoutForTextContainer_(container)
    return storage, layout, layout.usedRectForTextContainer_(container).size.height


def _pdf(blocks, language):
    data = A.NSMutableData.data()
    consumer = Q.CGDataConsumerCreateWithCFData(data)
    ctx = Q.CGPDFContextCreate(consumer, ((0, 0), (WIDTH, HEIGHT)), {Q.kCGPDFContextCreator: 'Duyum'})
    page, y = 1, TOP
    bottom = HEIGHT - MARGIN
    A.NSGraphicsContext.saveGraphicsState()
    try:
        _begin_page(ctx, page, language)
        for block in blocks:
            # Keep a normal turn together. Split oversized turns only between lines.
            with objc.autorelease_pool():
                storage, layout, height = _layout(block)
                # A turn longer than a page needs room for its label and first lines.
                needed = height if height <= bottom - TOP else 60
                if y + needed > bottom:
                    Q.CGPDFContextEndPage(ctx)
                    page += 1
                    _begin_page(ctx, page, language)
                    y = TOP
                index, origin = 0, y
                while index < layout.numberOfGlyphs():
                    rect, glyphs = layout.lineFragmentRectForGlyphAtIndex_effectiveRange_(index, None)
                    if origin + A.NSMaxY(rect) > bottom:
                        Q.CGPDFContextEndPage(ctx)
                        page += 1
                        _begin_page(ctx, page, language)
                        origin = TOP - rect.origin.y
                    layout.drawGlyphsForGlyphRange_atPoint_(glyphs, (MARGIN, origin))
                    index = A.NSMaxRange(glyphs)
                y = origin + height + GAP
        Q.CGPDFContextEndPage(ctx)
    finally:
        A.NSGraphicsContext.restoreGraphicsState()
        Q.CGPDFContextClose(ctx)
    return bytes(data)


def rich_export(rows, fmt, language):
    with objc.autorelease_pool():
        blocks = (_block(src, timestamp, text, language) for src, timestamp, text in rows)
        return _pdf(blocks, language) if fmt == 'pdf' else _rtf(blocks)
