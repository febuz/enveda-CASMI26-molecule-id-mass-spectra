# node2 (Claude 29-11): block pandas with a clean ImportError at import time. sys.modules['pandas'] = None (the Kaggle shim) breaks
# pyarrow's pandas shim on hosts where pandas is installed; raising inside find_spec breaks polars' availability probe. A spec whose
# loader raises ImportError lets availability probes pass while every real `import pandas` fails - no pandas is ever executed.
import importlib.abc, importlib.machinery, sys


class _Blocked(importlib.abc.Loader):
    def create_module(self, spec):
        raise ImportError('pandas is blocked in CASMI26 runs')

    def exec_module(self, module):
        raise ImportError('pandas is blocked in CASMI26 runs')


class _NoPandas(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name == 'pandas' or name.startswith('pandas.'):
            return importlib.machinery.ModuleSpec(name, _Blocked())
        return None


sys.meta_path.insert(0, _NoPandas())
