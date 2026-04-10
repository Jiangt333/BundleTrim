pass
import os
import warnings
pass
_hard_dependencies = ('numpy', 'pytz', 'dateutil')
_missing_dependencies = []
for _dependency in _hard_dependencies:
    try:
        __import__(_dependency)
    except ImportError as _e:
        _missing_dependencies.append(f'{_dependency}: {_e}')
if _missing_dependencies:
    raise ImportError('Unable to import required dependencies:\n' + '\n'.join(_missing_dependencies))
del _hard_dependencies, _dependency, _missing_dependencies
try:
    pass
except ImportError as _err:
    _module = _err.name
    raise ImportError(f"C extension: {_module} not built. If you want to import pandas from the source directory, you may need to run 'python setup.py build_ext' to build the C extensions first.") from _err
from pandas._config import get_option, option_context
import pandas.core.config_init
from pandas.core.api import Index, MultiIndex, Series, DataFrame
pass
pass
pass
pass
pass
pass
pass
pass
pass
pass
pass
pass
try:
    from pandas._version_meson import __version__
    pass
except ImportError:
    from pandas._version import get_versions
    v = get_versions()
    __version__ = v.get('closest-tag', v['version'])
    pass
    del get_versions, v
if 'PANDAS_DATA_MANAGER' in os.environ:
    warnings.warn('The env variable PANDAS_DATA_MANAGER is set. The data_manager option is deprecated and will be removed in a future version. Only the BlockManager will be available. Unset this environment variable to silence this warning.', FutureWarning, stacklevel=2)
del warnings, os
__doc__ = '\npandas - a powerful data analysis and manipulation library for Python\n=====================================================================\n\n**pandas** is a Python package providing fast, flexible, and expressive data\nstructures designed to make working with "relational" or "labeled" data both\neasy and intuitive. It aims to be the fundamental high-level building block for\ndoing practical, **real world** data analysis in Python. Additionally, it has\nthe broader goal of becoming **the most powerful and flexible open source data\nanalysis / manipulation tool available in any language**. It is already well on\nits way toward this goal.\n\nMain Features\n-------------\nHere are just a few of the things that pandas does well:\n\n  - Easy handling of missing data in floating point as well as non-floating\n    point data.\n  - Size mutability: columns can be inserted and deleted from DataFrame and\n    higher dimensional objects\n  - Automatic and explicit data alignment: objects can be explicitly aligned\n    to a set of labels, or the user can simply ignore the labels and let\n    `Series`, `DataFrame`, etc. automatically align the data for you in\n    computations.\n  - Powerful, flexible group by functionality to perform split-apply-combine\n    operations on data sets, for both aggregating and transforming data.\n  - Make it easy to convert ragged, differently-indexed data in other Python\n    and NumPy data structures into DataFrame objects.\n  - Intelligent label-based slicing, fancy indexing, and subsetting of large\n    data sets.\n  - Intuitive merging and joining data sets.\n  - Flexible reshaping and pivoting of data sets.\n  - Hierarchical labeling of axes (possible to have multiple labels per tick).\n  - Robust IO tools for loading data from flat files (CSV and delimited),\n    Excel files, databases, and saving/loading data from the ultrafast HDF5\n    format.\n  - Time series-specific functionality: date range generation and frequency\n    conversion, moving window statistics, date shifting and lagging.\n'
__all__ = ['DataFrame', 'Index', 'MultiIndex', 'Series', 'get_option', 'option_context']
# Debloated
