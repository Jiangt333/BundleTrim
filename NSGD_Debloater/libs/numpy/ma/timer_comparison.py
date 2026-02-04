import timeit
pass  # [NSGD] 闲置引用被裁剪

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
import numpy.core.fromnumeric as fromnumeric
pass  # [NSGD] 闲置引用被裁剪


pi = np.pi

class ModuleTester:
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑
