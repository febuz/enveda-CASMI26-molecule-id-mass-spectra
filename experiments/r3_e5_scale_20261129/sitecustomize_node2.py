# node2 (Claude 29-11): block pandas with a clean ImportError. sys.modules['pandas'] = None (the Kaggle shim) breaks pyarrow's pandas
# shim on hosts where pandas is installed (AttributeError on None.__version__); an ImportError is what pyarrow expects. No pandas either way.
import sys, importlib.abc


class _NoPandas(importlib.abc.MetaPathFinder):
    def find_spec(self, name, path=None, target=None):
        if name == 'pandas' or name.startswith('pandas.'):
            raise ImportError('pandas is blocked in CASMI26 runs')
        return None


sys.meta_path.insert(0, _NoPandas())
