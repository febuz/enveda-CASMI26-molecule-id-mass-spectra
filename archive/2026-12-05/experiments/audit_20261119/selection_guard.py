"""Selection safety for the legacy, domain-mismatched v3 panels.

These panels are development evidence only. They cannot authorize promotion.
Real-data checks run on remote compute; no model selection uses public LB.
"""

def require_development_only(dev_only):
    if not dev_only:
        raise ValueError('Legacy v3 panels mix Enveda-180 into NP validation. '
                         'CONFIRM and production export are disabled; use --dev-only. '
                         'A new NP protocol with an unused holdout is required.')


def check_split_keys(train_keys, development_keys):
    train_keys, development_keys = set(train_keys), set(development_keys)
    if not train_keys or not development_keys:
        raise ValueError('Empty train or development identity set')
    if None in train_keys or None in development_keys or '' in train_keys or '' in development_keys:
        raise ValueError('Missing metric identity')
    overlap = train_keys & development_keys
    if overlap:
        raise ValueError(f'Train/development identity overlap: {len(overlap)}')
    return {'identity_overlap': 0, 'train_identities': len(train_keys),
            'development_identities': len(development_keys)}


def development_scope():
    return {'promotion_allowed': False, 'validation_scope': 'legacy_domain_mismatched_development',
            'confirm': 'not scored', 'public_leaderboard_used_for_selection': False}
