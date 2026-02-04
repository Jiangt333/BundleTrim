__all__ = ['fft', 'ifft', 'rfft', 'irfft', 'hfft', 'ihfft', 'rfftn',
           'irfftn', 'rfft2', 'irfft2', 'fft2', 'ifft2', 'fftn', 'ifftn']

import functools
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪


array_function_dispatch = functools.partial(
    overrides.array_function_dispatch, module='numpy.fft')


# `inv_norm` is a float by which the result of the transform needs to be
# divided. This replaces the original, more intuitive 'fct` parameter to avoid
# divisions by zero (or alternatively additional checks) in the case of
# zero-length axes during its computation.
def _raw_fft(a, n, axis, is_real, is_forward, inv_norm):
    pass  # [NSGD] 函数体被裁剪


def _get_forward_norm(n, norm):
    pass  # [NSGD] 函数体被裁剪


def _get_backward_norm(n, norm):
    pass  # [NSGD] 函数体被裁剪


_SWAP_DIRECTION_MAP = {"backward": "forward", None: "forward",
                       "ortho": "ortho", "forward": "backward"}


def _swap_direction(norm):
    pass  # [NSGD] 函数体被裁剪


def _fft_dispatcher(a, n=None, axis=None, norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fft_dispatcher)
def fft(a, n=None, axis=-1, norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fft_dispatcher)
def ifft(a, n=None, axis=-1, norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fft_dispatcher)
def rfft(a, n=None, axis=-1, norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fft_dispatcher)
def irfft(a, n=None, axis=-1, norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fft_dispatcher)
def hfft(a, n=None, axis=-1, norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fft_dispatcher)
def ihfft(a, n=None, axis=-1, norm=None):
    pass  # [NSGD] 函数体被裁剪


def _cook_nd_args(a, s=None, axes=None, invreal=0):
    pass  # [NSGD] 函数体被裁剪


def _raw_fftnd(a, s=None, axes=None, function=fft, norm=None):
    pass  # [NSGD] 函数体被裁剪


def _fftn_dispatcher(a, s=None, axes=None, norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fftn_dispatcher)
def fftn(a, s=None, axes=None, norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fftn_dispatcher)
def ifftn(a, s=None, axes=None, norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fftn_dispatcher)
def fft2(a, s=None, axes=(-2, -1), norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fftn_dispatcher)
def ifft2(a, s=None, axes=(-2, -1), norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fftn_dispatcher)
def rfftn(a, s=None, axes=None, norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fftn_dispatcher)
def rfft2(a, s=None, axes=(-2, -1), norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fftn_dispatcher)
def irfftn(a, s=None, axes=None, norm=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_fftn_dispatcher)
def irfft2(a, s=None, axes=(-2, -1), norm=None):
    pass  # [NSGD] 函数体被裁剪
