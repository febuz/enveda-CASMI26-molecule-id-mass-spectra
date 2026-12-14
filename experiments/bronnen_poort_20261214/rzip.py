"""List a remote zip via HTTP range requests (central directory only)."""
import io, sys, zipfile, urllib.request
class R(io.RawIOBase):
    def __init__(s, u):
        s.u, s.p = u, 0; q = urllib.request.Request(u, method='HEAD'); s.n = int(urllib.request.urlopen(q, timeout=60).headers['Content-Length'])
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = o if w == 0 else (s.p + o if w == 1 else s.n + o); return s.p
    def readinto(s, b):
        if s.p >= s.n: return 0
        e = min(s.p + len(b), s.n) - 1; q = urllib.request.Request(s.u, headers={'Range': f'bytes={s.p}-{e}'}); d = urllib.request.urlopen(q, timeout=120).read(); b[:len(d)] = d; s.p += len(d); return len(d)
z = zipfile.ZipFile(io.BufferedReader(R(sys.argv[1]), buffer_size=1 << 20)); L = z.infolist(); print(len(L), 'files')
from collections import Counter
ext = Counter(i.filename.rsplit('.', 1)[-1].lower() for i in L if not i.is_dir()); print(ext.most_common(15))
for i in sorted(L, key=lambda i: -i.file_size)[:12]: print(round(i.file_size / 1e6, 1), 'MB', i.filename)
for i in L:
    if any(k in i.filename.lower() for k in ('readme', 'annot', 'library', 'mgf', 'msp', 'csv', 'tsv', 'json')) and not i.is_dir(): print('  *', round(i.file_size / 1e6, 2), 'MB', i.filename)
