def getoutput(cmd, successful_status=(0,), stacklevel=1):
    pass

def command_info(successful_status=(0,), stacklevel=1, **kw):
    pass

def command_by_line(cmd, successful_status=(0,), stacklevel=1):
    pass

def key_value_from_command(cmd, sep, successful_status=(0,), stacklevel=1):
    pass

class CPUInfoBase:
    pass

class LinuxCPUInfo(CPUInfoBase):
    pass

class IRIXCPUInfo(CPUInfoBase):
    pass

class DarwinCPUInfo(CPUInfoBase):
    pass

class SunOSCPUInfo(CPUInfoBase):
    pass

class Win32CPUInfo(CPUInfoBase):
    pass