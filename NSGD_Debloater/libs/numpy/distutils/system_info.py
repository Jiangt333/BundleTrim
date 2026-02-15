def customized_ccompiler():
    pass

def _c_string_literal(s):
    pass

def libpaths(paths, bits):
    pass

def get_standard_file(fname):
    pass

def _parse_env_order(base_order, env):
    pass

def get_info(name, notfound_action=0):
    pass

class NotFoundError(DistutilsError):
    pass

class AliasedOptionError(DistutilsError):
    pass

class AtlasNotFoundError(NotFoundError):
    pass

class FlameNotFoundError(NotFoundError):
    pass

class LapackNotFoundError(NotFoundError):
    pass

class LapackSrcNotFoundError(LapackNotFoundError):
    pass

class LapackILP64NotFoundError(NotFoundError):
    pass

class BlasOptNotFoundError(NotFoundError):
    pass

class BlasNotFoundError(NotFoundError):
    pass

class BlasILP64NotFoundError(NotFoundError):
    pass

class BlasSrcNotFoundError(BlasNotFoundError):
    pass

class FFTWNotFoundError(NotFoundError):
    pass

class DJBFFTNotFoundError(NotFoundError):
    pass

class NumericNotFoundError(NotFoundError):
    pass

class X11NotFoundError(NotFoundError):
    pass

class UmfpackNotFoundError(NotFoundError):
    pass

class system_info:
    pass

class fft_opt_info(system_info):
    pass

class fftw_info(system_info):
    pass

class fftw2_info(fftw_info):
    pass

class fftw3_info(fftw_info):
    pass

class fftw3_armpl_info(fftw_info):
    pass

class dfftw_info(fftw_info):
    pass

class sfftw_info(fftw_info):
    pass

class fftw_threads_info(fftw_info):
    pass

class dfftw_threads_info(fftw_info):
    pass

class sfftw_threads_info(fftw_info):
    pass

class djbfft_info(system_info):
    pass

class mkl_info(system_info):
    pass

class lapack_mkl_info(mkl_info):
    pass

class blas_mkl_info(mkl_info):
    pass

class armpl_info(system_info):
    pass

class lapack_armpl_info(armpl_info):
    pass

class blas_armpl_info(armpl_info):
    pass

class atlas_info(system_info):
    pass

class atlas_blas_info(atlas_info):
    pass

class atlas_threads_info(atlas_info):
    pass

class atlas_blas_threads_info(atlas_blas_info):
    pass

class lapack_atlas_info(atlas_info):
    pass

class lapack_atlas_threads_info(atlas_threads_info):
    pass

class atlas_3_10_info(atlas_info):
    pass

class atlas_3_10_blas_info(atlas_3_10_info):
    pass

class atlas_3_10_threads_info(atlas_3_10_info):
    pass

class atlas_3_10_blas_threads_info(atlas_3_10_blas_info):
    pass

class lapack_atlas_3_10_info(atlas_3_10_info):
    pass

class lapack_atlas_3_10_threads_info(atlas_3_10_threads_info):
    pass

class lapack_info(system_info):
    pass

class lapack_src_info(system_info):
    pass

def get_atlas_version(**config):
    pass

class lapack_opt_info(system_info):
    pass

class _ilp64_opt_info_mixin:
    pass

class lapack_ilp64_opt_info(lapack_opt_info, _ilp64_opt_info_mixin):
    pass

class lapack_ilp64_plain_opt_info(lapack_ilp64_opt_info):
    pass

class lapack64__opt_info(lapack_ilp64_opt_info):
    pass

class blas_opt_info(system_info):
    pass

class blas_ilp64_opt_info(blas_opt_info, _ilp64_opt_info_mixin):
    pass

class blas_ilp64_plain_opt_info(blas_ilp64_opt_info):
    pass

class blas64__opt_info(blas_ilp64_opt_info):
    pass

class cblas_info(system_info):
    pass

class blas_info(system_info):
    pass

class openblas_info(blas_info):
    pass

class openblas_lapack_info(openblas_info):
    pass

class openblas_clapack_info(openblas_lapack_info):
    pass

class openblas_ilp64_info(openblas_info):
    pass

class openblas_ilp64_lapack_info(openblas_ilp64_info):
    pass

class openblas64__info(openblas_ilp64_info):
    pass

class openblas64__lapack_info(openblas_ilp64_lapack_info, openblas64__info):
    pass

class blis_info(blas_info):
    pass

class flame_info(system_info):
    pass

class accelerate_info(system_info):
    pass

class blas_src_info(system_info):
    pass

class x11_info(system_info):
    pass

class _numpy_info(system_info):
    pass

class numarray_info(_numpy_info):
    pass

class Numeric_info(_numpy_info):
    pass

class numpy_info(_numpy_info):
    pass

class numerix_info(system_info):
    pass

class f2py_info(system_info):
    pass

class boost_python_info(system_info):
    pass

class agg2_info(system_info):
    pass

class _pkg_config_info(system_info):
    pass

class wx_info(_pkg_config_info):
    pass

class gdk_pixbuf_xlib_2_info(_pkg_config_info):
    pass

class gdk_pixbuf_2_info(_pkg_config_info):
    pass

class gdk_x11_2_info(_pkg_config_info):
    pass

class gdk_2_info(_pkg_config_info):
    pass

class gdk_info(_pkg_config_info):
    pass

class gtkp_x11_2_info(_pkg_config_info):
    pass

class gtkp_2_info(_pkg_config_info):
    pass

class xft_info(_pkg_config_info):
    pass

class freetype2_info(_pkg_config_info):
    pass

class amd_info(system_info):
    pass

class umfpack_info(system_info):
    pass

def combine_paths(*args, **kws):
    pass

def dict_append(d, **kws):
    pass

def parseCmdLine(argv=(None,)):
    pass

def show_all(argv=None):
    pass