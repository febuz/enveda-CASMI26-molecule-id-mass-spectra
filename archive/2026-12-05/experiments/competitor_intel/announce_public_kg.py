"""Announce the PUBLIC CASMI26 method graph on the 5mart.ml Knitweb relay (owner 22-11: P2P public, separate public key).
Registers the public fabric key as a node (onboard challenge -> signed register) and broadcasts one signed
'fabric/announce' message with the manifest (name, Merkle root, counts, URLs). The private competitor fabric is never
announced. Usage: python announce_public_kg.py --summary <repo>/ms-identification/casmi26/summary.json
Attribution: Claude (Opus 5.5), 22-11.
"""
from pathlib import Path
import argparse, hashlib, json, ssl, sys, urllib.request
from knitweb.core import crypto

API = 'https://5mart.ml/molgang/api'; PRIV = Path.home()/'.casmi26_private'


def ctx():
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def call(path, body=None):
    req = urllib.request.Request(API+path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Content-Type': 'application/json', 'User-Agent': 'knitweb-node'})
    with urllib.request.urlopen(req, timeout=30, context=ctx()) as r:
        return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--summary', type=Path, required=True); a = ap.parse_args()
    priv = (PRIV/'kg_public_key').read_text().strip(); pub = crypto.public_from_private(priv); s = json.loads(a.summary.read_text())
    assert s['fabric_pub'] == pub and s['name'] == 'casmi26-public-method-kg', 'summary is not the public fabric'
    ch = call('/onboard/challenge')['challenge']
    reg = call('/onboard/register', {'pubkey': pub, 'sig': crypto.sign(priv, ch.encode()), 'challenge': ch,
                                      'device_fp': hashlib.sha256(b'casmi26-public-method-kg').hexdigest()[:32],
                                      'endpoint': 'https://github.com/Knitweb/chemfield/tree/main/ms-identification/casmi26'})
    body = json.dumps({'kind': 'fabric/announce', 'name': s['name'], 'field': 'chemfield/ms-identification', 'snapshot': s['snapshot'],
                       'records': s['records'], 'edges': s['edges'], 'records_merkle_root': s['records_merkle_root'], 'fabric_author': s['fabric_author'],
                       'data': 'https://github.com/Knitweb/chemfield/tree/main/ms-identification/casmi26',
                       'viewer': 'https://www.knitweb.art/chemfield/casmi26/'}, sort_keys=True, separators=(',', ':'))
    topic = 'fabric/announce'; pre = f'knitweb-relay:v1\n\n{topic}\n{body}'.encode()
    sent = call('/relay/send', {'from': pub, 'topic': topic, 'body': body, 'sig': crypto.sign(priv, pre)})
    print(json.dumps({'register': reg, 'send': sent, 'node': crypto.address(pub)}))


if __name__ == '__main__':
    sys.exit(main())
