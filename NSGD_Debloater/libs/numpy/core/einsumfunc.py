import itertools
import operator

from numpy.core.multiarray import c_einsum
from numpy.core.numeric import asanyarray, 
from numpy.core.overrides import array_function_dispatch

__all__ = ['einsum', 'einsum_path']

einsum_symbols = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'
einsum_symbols_set = set(einsum_symbols)


def _flop_count(idx_contraction, inner, num_terms, size_dictionary):
    pass  # [NSGD] 函数体被裁剪

def _compute_size_by_dict(indices, idx_dict):
    pass  # [NSGD] 函数体被裁剪


def _find_contraction(positions, input_sets, output_set):
    pass  # [NSGD] 函数体被裁剪


def _optimal_path(input_sets, output_set, idx_dict, memory_limit):
    pass  # [NSGD] 函数体被裁剪

def _parse_possible_contraction(positions, input_sets, output_set, idx_dict, memory_limit, path_cost, naive_cost):
    pass  # [NSGD] 函数体被裁剪


def _update_other_results(results, best):
    pass  # [NSGD] 函数体被裁剪

def _greedy_path(input_sets, output_set, idx_dict, memory_limit):
    pass  # [NSGD] 函数体被裁剪


def _can_dot(inputs, result, idx_removed):
    pass  # [NSGD] 函数体被裁剪


def _parse_einsum_input(operands):
    pass  # [NSGD] 函数体被裁剪


def _einsum_path_dispatcher(*operands, optimize=None, einsum_call=None):
    pass  # [NSGD] 函数体被裁剪


@array_function_dispatch(_einsum_path_dispatcher, module='numpy')
def einsum_path(*operands, optimize='greedy', einsum_call=False):
    pass  # [NSGD] 函数体被裁剪


def _einsum_dispatcher(*operands, out=None, optimize=None, **kwargs):
    pass  # [NSGD] 函数体被裁剪


# Rewrite einsum to handle different cases
@array_function_dispatch(_einsum_dispatcher, module='numpy')
def einsum(*operands, out=None, optimize=False, **kwargs):
    pass  # [NSGD] 函数体被裁剪
