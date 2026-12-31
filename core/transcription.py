from core.paths import WINDOWS
from core.ui_messages import source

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

def render(rows, fmt, language='tr'):
    if fmt in ('pdf', 'rtf'):
        entries = ((r['src'], stamp(r['start']), r['text']) for r in rows)
        return rich_export(entries, fmt, language)
    if fmt == 'srt':
        return '\n\n'.join(f"{i}\n{stamp(r['start'],True)} --> {stamp(r['end'],True)}\n{subtitle(r, language)}" for i,r in enumerate(rows,1))+'\n'
    return '\n'.join(f"[{stamp(r['start'])}] {source(r['src'], language)} · {r['text']}" for r in rows)
