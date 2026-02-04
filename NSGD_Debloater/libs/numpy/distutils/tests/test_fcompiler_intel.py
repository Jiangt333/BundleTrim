import numpy.distutils.fcompiler
pass  # [NSGD] 闲置引用被裁剪


intel_32bit_version_strings = [
    ("Intel(R) Fortran Intel(R) 32-bit Compiler Professional for applications"
     "running on Intel(R) 32, Version 11.1", '11.1'),
]

intel_64bit_version_strings = [
    ("Intel(R) Fortran IA-64 Compiler Professional for applications"
     "running on IA-64, Version 11.0", '11.0'),
    ("Intel(R) Fortran Intel(R) 64 Compiler Professional for applications"
     "running on Intel(R) 64, Version 11.1", '11.1')
]

class TestIntelFCompilerVersions:
    pass  # [NSGD] 类体被裁剪


class TestIntelEM64TFCompilerVersions:
    pass  # [NSGD] 类体被裁剪
