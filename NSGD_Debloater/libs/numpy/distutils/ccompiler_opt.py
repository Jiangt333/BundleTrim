class _Config:
    pass

class _Distutils:
    pass

class _Cache:
    pass

class _CCompiler:
    pass

class _Feature:
    pass

class _Parse:
    pass

class CCompilerOpt(_Config, _Distutils, _Cache, _CCompiler, _Feature, _Parse):
    pass

def new_ccompiler_opt(compiler, dispatch_hpath, **kwargs):
    pass