pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

import numpy as np

FILE = StringIO()
AR = np.arange(10, dtype=np.float64)

def func(a: int) -> bool:
    pass  # [NSGD] 函数体被裁剪

np.deprecate(func)
np.deprecate()

np.deprecate_with_doc("test")
np.deprecate_with_doc(None)

np.byte_bounds(AR)
np.byte_bounds(np.float64())

np.info(1, output=FILE)

np.source(np.interp, output=FILE)

np.lookfor("binary representation", output=FILE)
