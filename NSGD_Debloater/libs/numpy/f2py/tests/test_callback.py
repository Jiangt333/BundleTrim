import math
import textwrap
import sys
import pytest
import threading
import traceback
import time

import numpy as np
pass  # [NSGD] 闲置引用被裁剪
from . import util


class TestF77Callback(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestF77CallbackPythonTLS(TestF77Callback):
    pass  # [NSGD] 类体被裁剪


class TestF90Callback(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪


class TestGH18335(util.F2PyTest):
    pass  # [NSGD] 类体被裁剪
