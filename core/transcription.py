from core.paths import WINDOWS
from core.ui_messages import message, source

if WINDOWS:
    from platforms.windows.rich_export import rich_export
else:
    from platforms.macos.rich_export import rich_export


def stamp(seconds, subtitle=False):
    t, ms = divmod(max(0,round(seconds * 1000)),1000)
    h,t = divmod(t,3600)
    return f'{h:02}:{t//60:02}:{t%60:02}' + (f',{ms:03}' if subtitle else '')

def subtitle(row, language='tr'):
    label = row['src']
    return (source(label, language) + ' · ' if label == 'Sen' or label.startswith('Kişi ') else '') + row['text']

def render(rows, fmt, language='tr', *, omit_timestamps=False):
    if fmt == 'srt' and omit_timestamps:
        raise ValueError(message('SRT için zaman damgaları gerekir.', language))
    if fmt in ('pdf', 'rtf'):
        entries = ((r['src'], '' if omit_timestamps else stamp(r['start']), r['text']) for r in rows)
        return rich_export(entries, fmt, language)
    if fmt == 'srt':
        return '\n\n'.join(f"{i}\n{stamp(r['start'],True)} --> {stamp(r['end'],True)}\n{subtitle(r, language)}" for i,r in enumerate(rows,1))+'\n'
    def line(row):
        prefix = '' if omit_timestamps else f"[{stamp(row['start'])}] "
        return f"{prefix}{source(row['src'], language)} · {row['text']}"
    return '\n'.join(map(line, rows))
