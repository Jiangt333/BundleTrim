#!/usr/bin/env python3
__all__ = ['cpu']

import os
import platform
import re
import sys
import types
import warnings
pass  # [NSGD] 闲置引用被裁剪


def getoutput(cmd, successful_status=(0,), stacklevel=1):
    pass  # [NSGD] 函数体被裁剪

def command_info(successful_status=(0,), stacklevel=1, **kw):
    pass  # [NSGD] 函数体被裁剪

def command_by_line(cmd, successful_status=(0,), stacklevel=1):
    pass  # [NSGD] 函数体被裁剪

def key_value_from_command(cmd, sep, successful_status=(0,),
                           stacklevel=1):
    pass  # [NSGD] 函数体被裁剪

class CPUInfoBase:
    pass  # [NSGD] 类体被裁剪

class LinuxCPUInfo(CPUInfoBase):
    pass  # [NSGD] 类体被裁剪

class IRIXCPUInfo(CPUInfoBase):
    pass  # [NSGD] 类体被裁剪


class DarwinCPUInfo(CPUInfoBase):
    pass  # [NSGD] 类体被裁剪


class SunOSCPUInfo(CPUInfoBase):
    pass  # [NSGD] 类体被裁剪

class Win32CPUInfo(CPUInfoBase):
    pass  # [NSGD] 类体被裁剪
pass  # [NSGD] 未执行If逻辑

cpu = cpuinfo()

#if __name__ == "__main__":
#
#    cpu.is_blaa()
#    cpu.is_Intel()
#    cpu.is_Alpha()
#
#    print('CPU information:'),
#    for name in dir(cpuinfo):
#        if name[0]=='_' and name[1]!='_':
#            r = getattr(cpu,name[1:])()
#            if r:
#                if r!=1:
#                    print('%s=%s' %(name[1:],r))
#                else:
#                    print(name[1:]),
#    print()
