
import warnings

warnings.warn(
    "The numpy.array_api submodule is still experimental. See NEP 47.", stacklevel=2
)

__array_api_version__ = "2021.12"

__all__ = ["__array_api_version__"]
pass  # [NSGD] 闲置引用被裁剪

__all__ += ["e", "inf", "nan", "pi"]
pass  # [NSGD] 闲置引用被裁剪

__all__ += [
    "asarray",
    "arange",
    "empty",
    "empty_like",
    "eye",
    "from_dlpack",
    "full",
    "full_like",
    "linspace",
    "meshgrid",
    "ones",
    "ones_like",
    "tril",
    "triu",
    "zeros",
    "zeros_like",
]
pass  # [NSGD] 闲置引用被裁剪

__all__ += [
    "astype",
    "broadcast_arrays",
    "broadcast_to",
    "can_cast",
    "finfo",
    "iinfo",
    "result_type",
]
pass  # [NSGD] 闲置引用被裁剪

__all__ += [
    "int8",
    "int16",
    "int32",
    "int64",
    "uint8",
    "uint16",
    "uint32",
    "uint64",
    "float32",
    "float64",
    "bool",
]
pass  # [NSGD] 闲置引用被裁剪

__all__ += [
    "abs",
    "acos",
    "acosh",
    "add",
    "asin",
    "asinh",
    "atan",
    "atan2",
    "atanh",
    "bitwise_and",
    "bitwise_left_shift",
    "bitwise_invert",
    "bitwise_or",
    "bitwise_right_shift",
    "bitwise_xor",
    "ceil",
    "cos",
    "cosh",
    "divide",
    "equal",
    "exp",
    "expm1",
    "floor",
    "floor_divide",
    "greater",
    "greater_equal",
    "isfinite",
    "isinf",
    "isnan",
    "less",
    "less_equal",
    "log",
    "log1p",
    "log2",
    "log10",
    "logaddexp",
    "logical_and",
    "logical_not",
    "logical_or",
    "logical_xor",
    "multiply",
    "negative",
    "not_equal",
    "positive",
    "pow",
    "remainder",
    "round",
    "sign",
    "sin",
    "sinh",
    "square",
    "sqrt",
    "subtract",
    "tan",
    "tanh",
    "trunc",
]
pass  # [NSGD] 闲置引用被裁剪

__all__ += ["linalg"]
pass  # [NSGD] 闲置引用被裁剪

__all__ += ["matmul", "tensordot", "matrix_transpose", "vecdot"]
pass  # [NSGD] 闲置引用被裁剪

__all__ += ["concat", "expand_dims", "flip", "permute_dims", "reshape", "roll", "squeeze", "stack"]
pass  # [NSGD] 闲置引用被裁剪

__all__ += ["argmax", "argmin", "nonzero", "where"]
pass  # [NSGD] 闲置引用被裁剪

__all__ += ["unique_all", "unique_counts", "unique_inverse", "unique_values"]
pass  # [NSGD] 闲置引用被裁剪

__all__ += ["argsort", "sort"]
pass  # [NSGD] 闲置引用被裁剪

__all__ += ["max", "mean", "min", "prod", "std", "sum", "var"]
pass  # [NSGD] 闲置引用被裁剪

__all__ += ["all", "any"]
