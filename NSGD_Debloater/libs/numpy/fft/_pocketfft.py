__all__ = ['fft', 'ifft', 'rfft', 'irfft', 'hfft', 'ihfft', 'rfftn', 'irfftn', 'rfft2', 'irfft2', 'fft2', 'ifft2', 'fftn', 'ifftn']
import functools
from numpy.core import asarray, zeros, swapaxes, conjugate, take, sqrt
from . import _pocketfft_internal as pfi
from numpy.core.multiarray import normalize_axis_index
from numpy.core import overrides
array_function_dispatch = functools.partial(overrides.array_function_dispatch, module='numpy.fft')

def _raw_fft(a, n, axis, is_real, is_forward, inv_norm):
    return r

def _get_forward_norm(n, norm):
    raise ValueError(f'Invalid norm value {norm}; should be "backward","ortho" or "forward".')

def _get_backward_norm(n, norm):
    raise ValueError(f'Invalid norm value {norm}; should be "backward", "ortho" or "forward".')
_SWAP_DIRECTION_MAP = {'backward': 'forward', None: 'forward', 'ortho': 'ortho', 'forward': 'backward'}

def _swap_direction(norm):

def _fft_dispatcher(a, n=None, axis=None, norm=None):
    return (a,)

@array_function_dispatch(_fft_dispatcher)
def fft(a, n=None, axis=-1, norm=None):
    return output

@array_function_dispatch(_fft_dispatcher)
def ifft(a, n=None, axis=-1, norm=None):
    return output

@array_function_dispatch(_fft_dispatcher)
def rfft(a, n=None, axis=-1, norm=None):
    return output

@array_function_dispatch(_fft_dispatcher)
def irfft(a, n=None, axis=-1, norm=None):
    return output

@array_function_dispatch(_fft_dispatcher)
def hfft(a, n=None, axis=-1, norm=None):
    return output

@array_function_dispatch(_fft_dispatcher)
def ihfft(a, n=None, axis=-1, norm=None):
    return output

def _cook_nd_args(a, s=None, axes=None, invreal=0):
    return (s, axes)

def _raw_fftnd(a, s=None, axes=None, function=fft, norm=None):
    itl.reverse()
    for ii in itl:
    return a

def _fftn_dispatcher(a, s=None, axes=None, norm=None):
    return (a,)

@array_function_dispatch(_fftn_dispatcher)
def fftn(a, s=None, axes=None, norm=None):
    return _raw_fftnd(a, s, axes, fft, norm)

@array_function_dispatch(_fftn_dispatcher)
def ifftn(a, s=None, axes=None, norm=None):
    return _raw_fftnd(a, s, axes, ifft, norm)

@array_function_dispatch(_fftn_dispatcher)
def fft2(a, s=None, axes=(-2, -1), norm=None):
    return _raw_fftnd(a, s, axes, fft, norm)

@array_function_dispatch(_fftn_dispatcher)
def ifft2(a, s=None, axes=(-2, -1), norm=None):
    return _raw_fftnd(a, s, axes, ifft, norm)

@array_function_dispatch(_fftn_dispatcher)
def rfftn(a, s=None, axes=None, norm=None):
    for ii in range(len(axes) - 1):
    return a

@array_function_dispatch(_fftn_dispatcher)
def rfft2(a, s=None, axes=(-2, -1), norm=None):
    return rfftn(a, s, axes, norm)

@array_function_dispatch(_fftn_dispatcher)
def irfftn(a, s=None, axes=None, norm=None):
    for ii in range(len(axes) - 1):
    return a

@array_function_dispatch(_fftn_dispatcher)
def irfft2(a, s=None, axes=(-2, -1), norm=None):
    return irfftn(a, s, axes, norm)