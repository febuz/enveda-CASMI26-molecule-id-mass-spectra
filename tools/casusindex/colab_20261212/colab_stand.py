import glob, json, subprocess, os
r = [json.load(open(f)) for f in glob.glob('/content/pak/uit/*/*.json')]
print(len(r), 'klaar', [(x['name'], x['molecules'], x['seconds'], {k: float('%.1e' % v) for k, v in x['diff'].items()}) for x in r][-6:])
print(open('/content/pak/run.log').read()[-600:]); print(subprocess.run('uptime; free -m | sed -n 2p; ps aux | grep "blokken_node2" | grep -v grep | wc -l', shell=True, capture_output=True, text=True).stdout)
