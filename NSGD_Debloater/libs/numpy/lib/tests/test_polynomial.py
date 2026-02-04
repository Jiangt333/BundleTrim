import numpy as np
pass  # [NSGD] 闲置引用被裁剪

import pytest

# `poly1d` has some support for `bool_` and `timedelta64`,
# but it is limited and they are therefore excluded here
TYPE_CODES = np.typecodes["AllInteger"] + np.typecodes["AllFloat"] + "O"


class TestPolynomial:
    pass  # [NSGD] 类体被裁剪
