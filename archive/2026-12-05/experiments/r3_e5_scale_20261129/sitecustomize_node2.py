# node2 (Claude 29-11): make pandas unfindable. The Kaggle shim sys.modules['pandas'] = None breaks pyarrow 17's pandas shim on hosts with
# pandas installed, and a raising finder breaks polars' availability probe. Wrapping the standard PathFinder so that it never finds
# pandas gives exactly the Kaggle-image semantics: importlib.util.find_spec('pandas') is None (harness asserts this), `import pandas`
# raises ModuleNotFoundError, and 'pandas' never enters sys.modules.
import sys
from importlib.machinery import PathFinder


class _NoPandasPathFinder(PathFinder):
    @classmethod
    def find_spec(cls, fullname, path=None, target=None):
        if fullname == 'pandas' or fullname.startswith('pandas.'):
            return None
        return PathFinder.find_spec(fullname, path, target)


sys.meta_path[:] = [(_NoPandasPathFinder if f is PathFinder else f) for f in sys.meta_path]
