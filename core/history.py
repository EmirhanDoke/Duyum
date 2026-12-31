import json
import re


class History:
    def __init__(self, folder):
        self._folder = folder

    def save(self, meta, rows, seconds):
        self._folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        target = self._path(meta['id'])
        tmp = target.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(meta, rows=rows, seconds=seconds), ensure_ascii=False), encoding='utf-8')
        tmp.replace(target)

    def _path(self, key):
        if not re.fullmatch('[0-9a-f]{32}',key):
            raise ValueError('Geçersiz kayıt.')
        return self._folder / (key+'.json')

    def history(self):
        items = []
        for p in self._folder.glob('*.json'):
            try:
                doc = self.read(p.stem)
                items.append({k:doc[k] for k in ('title','date','id','kind','seconds','lang')})
            except (OSError,ValueError,KeyError):
                continue
        return sorted(items,key=lambda d:d['date'],reverse=True)

    def read(self, key):
        return json.loads(self._path(key).read_text(encoding='utf-8'))

    def remove(self,key):
        self._path(key).unlink(missing_ok=True)
