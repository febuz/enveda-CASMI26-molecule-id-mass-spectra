"""Optional Colab access. Embedded in the notebook; never contains credentials."""
import importlib.metadata
import re


def normalized_private_token(value):
    """Accept raw tokens, surrounding quotes, or a single shell assignment."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    for prefix in ('export KAGGLE_API_TOKEN=', 'KAGGLE_API_TOKEN='):
        if value.startswith(prefix):
            value = value[len(prefix):].strip()
            break
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        value = value[1:-1].strip()
    return value if re.fullmatch(r'KGAT_[A-Za-z0-9_-]{20,}', value) else None


def find_private_token():
    # Invalid first aliases must not prevent checking a valid second alias.
    try:
        from google.colab import userdata
    except ImportError:
        userdata = None
    if userdata is not None:
        for name in ('KAGGLE_API_TOKEN', 'kaggle'):
            try:
                value = normalized_private_token(userdata.get(name))
            except Exception:
                continue
            if value:
                return value
    return normalized_private_token(os.environ.get('KAGGLE_API_TOKEN'))


class RemoteKaggleControl:
    """Bounded fresh SDK processes; no raw SDK traceback or secret is displayed."""

    def call(self, command, **kwargs):
        if command not in ('kernels_output', 'kernels_status'):
            raise ValueError('Unsupported private control operation')
        script = """
import contextlib, io, json, sys
try:
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        from kaggle.api.kaggle_api_extended import KaggleApi
        api = KaggleApi()
        api.authenticate()
        if api.get_config_value('username') != 'develuse':
            raise RuntimeError('Unexpected account')
        request = json.loads(sys.stdin.read())
        command = request.pop('command')
        result = getattr(api, command)(**request)
        if command == 'kernels_status':
            value = result.get('status') if isinstance(result, dict) else getattr(result, 'status', 'unknown')
            result = {'status': str(getattr(value, 'name', value)).rsplit('.', 1)[-1]}
    print(json.dumps({'ok': True, 'result': result}, default=str))
except (Exception, SystemExit) as exc:
    print(json.dumps({'ok': False, 'error_type': type(exc).__name__}))
    sys.exit(1)
"""
        try:
            proc = subprocess.run(
                [sys.executable, '-c', script], input=json.dumps({'command': command, **kwargs}),
                capture_output=True, text=True, timeout=600 if command == 'kernels_output' else 90,
            )
        except subprocess.TimeoutExpired:
            raise RuntimeError('Private Kaggle operation timed out') from None
        try:
            result = json.loads(proc.stdout)
        except (ValueError, TypeError):
            raise RuntimeError('Private Kaggle process returned no valid receipt') from None
        if proc.returncode or not result.get('ok'):
            raise RuntimeError('Private Kaggle access failed; verify credential and account')
        return result['result']

    def kernels_output(self, ref, **kwargs):
        return self.call('kernels_output', kernel=ref, **kwargs)

    def kernels_status(self, ref):
        return self.call('kernels_status', kernel=ref)


RUN_PRIVATE_TESTS = False
private_access_receipt = {'status': 'NOT RUN', 'reason': 'missing_or_invalid_credential'}
private_token = find_private_token()
if private_token:
    os.environ['KAGGLE_API_TOKEN'] = private_token
    try:
        try:
            sdk_version = importlib.metadata.version('kaggle')
        except importlib.metadata.PackageNotFoundError:
            sdk_version = None
        if sdk_version != '2.2.5':
            subprocess.run(
                [sys.executable, '-m', 'pip', 'install', '--quiet', 'kaggle==2.2.5', 'six'],
                check=True, capture_output=True, timeout=300,
            )
        api = RemoteKaggleControl()
        PRIVATE = WORK/'private_inputs'
        PRIVATE.mkdir(exist_ok=True)
        api.kernels_output(
            'develuse/casmi26-fragment-ablation-and-audit', path=str(PRIVATE),
            file_pattern=r'(^|/)(pairs.parquet|experimental_ranker.txt|frozen_selection.json)$', quiet=True,
        )
        ABLATION = next(PRIVATE.rglob('pairs.parquet')).parent
        for required in ('pairs.parquet', 'experimental_ranker.txt', 'frozen_selection.json'):
            if not (ABLATION/required).is_file():
                raise FileNotFoundError('Required private artifact is missing')
        RUN_PRIVATE_TESTS = True
        private_access_receipt = {'status': 'ready', 'identity': 'develuse', 'sdk_version': '2.2.5'}
    except Exception as exc:
        private_access_receipt = {
            'status': 'NOT RUN', 'reason': 'private_access_failed', 'error_type': type(exc).__name__,
        }
del private_token
(WORK/'private_access_receipt.json').write_text(json.dumps(private_access_receipt, indent=2))
print('Private phases:', private_access_receipt['status'], private_access_receipt.get('reason', ''))
if not RUN_PRIVATE_TESTS:
    print('Public GPU results remain separate. No private-model pass is claimed; no automatic login retry.')
