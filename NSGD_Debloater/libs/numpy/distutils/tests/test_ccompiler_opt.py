class FakeCCompilerOpt(CCompilerOpt):
    pass

class _Test_CCompilerOpt:
    pass

def new_test(arch, cc):
    pass
'\nif 1 and is_standalone:\n    FakeCCompilerOpt.fake_info = "x86_icc"\n    cco = FakeCCompilerOpt(None, cpu_baseline="avx2")\n    print(\' \'.join(cco.cpu_baseline_names()))\n    print(cco.cpu_baseline_flags())\n    unittest.main()\n    sys.exit()\n'
for (arch, compilers) in arch_compilers.items():
    for cc in compilers:
        exec(new_test(arch, cc))