
import sys
import os
import pytest
from tempfile import NamedTemporaryFile, 
from io import StringIO

import numpy as np
from numpy.ma.testutils import assert_equal
from numpy.testing import assert_array_equal, HAS_REFCOUNT, IS_PYPY


def test_scientific_notation():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("comment", ["..", "//", "@-", "this is a comment:"])
def test_comment_multiple_chars(comment):
    pass  # [NSGD] 函数体被裁剪


@pytest.fixture
def mixed_types_structured():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize('skiprows', [0, 1, 2, 3])
def test_structured_dtype_and_skiprows_no_empty_lines(
        skiprows, mixed_types_structured):
    pass  # [NSGD] 函数体被裁剪


def test_unpack_structured(mixed_types_structured):
    pass  # [NSGD] 函数体被裁剪


def test_structured_dtype_with_shape():
    pass  # [NSGD] 函数体被裁剪


def test_structured_dtype_with_multi_shape():
    pass  # [NSGD] 函数体被裁剪


def test_nested_structured_subarray():
    pass  # [NSGD] 函数体被裁剪


def test_structured_dtype_offsets():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("param", ("skiprows", "max_rows"))
def test_exception_negative_row_limits(param):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("param", ("skiprows", "max_rows"))
def test_exception_noninteger_row_limits(param):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize(
    "data, shape",
    [
        ("1 2 3 4 5\n", (1, 5)),  # Single row
        ("1\n2\n3\n4\n5\n", (5, 1)),  # Single column
    ]
)
def test_ndmin_single_row_or_col(data, shape):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("badval", [-1, 3, None, "plate of shrimp"])
def test_bad_ndmin(badval):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize(
    "ws",
    (
            " ",  # space
            "\t",  # tab
            "\u2003",  # em
            "\u00A0",  # non-break
            "\u3000",  # ideographic space
    )
)
def test_blank_lines_spaces_delimit(ws):
    pass  # [NSGD] 函数体被裁剪


def test_blank_lines_normal_delimiter():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", (float, object))
def test_maxrows_no_blank_lines(dtype):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_PYPY and sys.implementation.version <= (7, 3, 8),
                    reason="PyPy bug in error formatting")
@pytest.mark.parametrize("dtype", (np.dtype("f8"), np.dtype("i2")))
def test_exception_message_bad_values(dtype):
    pass  # [NSGD] 函数体被裁剪


def test_converters_negative_indices():
    pass  # [NSGD] 函数体被裁剪


def test_converters_negative_indices_with_usecols():
    pass  # [NSGD] 函数体被裁剪

def test_ragged_usecols():
    pass  # [NSGD] 函数体被裁剪


def test_empty_usecols():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("c1", ["a", "の", "🫕"])
@pytest.mark.parametrize("c2", ["a", "の", "🫕"])
def test_large_unicode_characters(c1, c2):
    pass  # [NSGD] 函数体被裁剪


def test_unicode_with_converter():
    pass  # [NSGD] 函数体被裁剪


def test_converter_with_structured_dtype():
    pass  # [NSGD] 函数体被裁剪


def test_converter_with_unicode_dtype():
    pass  # [NSGD] 函数体被裁剪


def test_read_huge_row():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", "edfgFDG")
def test_huge_float(dtype):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize(
    ("given_dtype", "expected_dtype"),
    [
        ("S", np.dtype("S5")),
        ("U", np.dtype("U5")),
    ],
)
def test_string_no_length_given(given_dtype, expected_dtype):
    pass  # [NSGD] 函数体被裁剪


def test_float_conversion():
    pass  # [NSGD] 函数体被裁剪


def test_bool():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_PYPY and sys.implementation.version <= (7, 3, 8),
                    reason="PyPy bug in error formatting")
@pytest.mark.parametrize("dtype", np.typecodes["AllInteger"])
@pytest.mark.filterwarnings("error:.*integer via a float.*:DeprecationWarning")
def test_integer_signs(dtype):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_PYPY and sys.implementation.version <= (7, 3, 8),
                    reason="PyPy bug in error formatting")
@pytest.mark.parametrize("dtype", np.typecodes["AllInteger"])
@pytest.mark.filterwarnings("error:.*integer via a float.*:DeprecationWarning")
def test_implicit_cast_float_to_int_fails(dtype):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("dtype", (np.complex64, np.complex128))
@pytest.mark.parametrize("with_parens", (False, True))
def test_complex_parsing(dtype, with_parens):
    pass  # [NSGD] 函数体被裁剪


def test_read_from_generator():
    pass  # [NSGD] 函数体被裁剪


def test_read_from_generator_multitype():
    pass  # [NSGD] 函数体被裁剪


def test_read_from_bad_generator():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(not HAS_REFCOUNT, reason="Python lacks refcounts")
def test_object_cleanup_on_read_error():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_PYPY and sys.implementation.version <= (7, 3, 8),
                    reason="PyPy bug in error formatting")
def test_character_not_bytes_compatible():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("conv", (0, [float], ""))
def test_invalid_converter(conv):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_PYPY and sys.implementation.version <= (7, 3, 8),
                    reason="PyPy bug in error formatting")
def test_converters_dict_raises_non_integer_key():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("bad_col_ind", (3, -3))
def test_converters_dict_raises_non_col_key(bad_col_ind):
    pass  # [NSGD] 函数体被裁剪


def test_converters_dict_raises_val_not_callable():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("q", ('"', "'", "`"))
def test_quoted_field(q):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("q", ('"', "'", "`"))
def test_quoted_field_with_whitepace_delimiter(q):
    pass  # [NSGD] 函数体被裁剪


def test_quote_support_default():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_PYPY and sys.implementation.version <= (7, 3, 8),
                    reason="PyPy bug in error formatting")
def test_quotechar_multichar_error():
    pass  # [NSGD] 函数体被裁剪


def test_comment_multichar_error_with_quote():
    pass  # [NSGD] 函数体被裁剪


def test_structured_dtype_with_quotes():
    pass  # [NSGD] 函数体被裁剪


def test_quoted_field_is_not_empty():
    pass  # [NSGD] 函数体被裁剪

def test_quoted_field_is_not_empty_nonstrict():
    pass  # [NSGD] 函数体被裁剪

def test_consecutive_quotechar_escaped():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("data", ("", "\n\n\n", "# 1 2 3\n# 4 5 6\n"))
@pytest.mark.parametrize("ndmin", (0, 1, 2))
@pytest.mark.parametrize("usecols", [None, (1, 2, 3)])
def test_warn_on_no_data(data, ndmin, usecols):
    pass  # [NSGD] 函数体被裁剪

@pytest.mark.parametrize("skiprows", (2, 3))
def test_warn_on_skipped_data(skiprows):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize(["dtype", "value"], [
        ("i2", 0x0001), ("u2", 0x0001),
        ("i4", 0x00010203), ("u4", 0x00010203),
        ("i8", 0x0001020304050607), ("u8", 0x0001020304050607),
        # The following values are constructed to lead to unique bytes:
        ("float16", 3.07e-05),
        ("float32", 9.2557e-41), ("complex64", 9.2557e-41+2.8622554e-29j),
        ("float64", -1.758571353180402e-24),
        # Here and below, the repr side-steps a small loss of precision in
        # complex `str` in PyPy (which is probably fine, as repr works):
        ("complex128", repr(5.406409232372729e-29-1.758571353180402e-24j)),
        # Use integer values that fit into double.  Everything else leads to
        # problems due to longdoubles going via double and decimal strings
        # causing rounding errors.
        ("longdouble", 0x01020304050607),
        ("clongdouble", repr(0x01020304050607 + (0x00121314151617 * 1j))),
        ("U2", "\U00010203\U000a0b0c")])
@pytest.mark.parametrize("swap", [True, False])
def test_byteswapping_and_unaligned(dtype, value, swap):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype",
        np.typecodes["AllInteger"] + "efdFD" + "?")
def test_unicode_whitespace_stripping(dtype):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("dtype", "FD")
def test_unicode_whitespace_stripping_complex(dtype):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_PYPY and sys.implementation.version <= (7, 3, 8),
                    reason="PyPy bug in error formatting")
@pytest.mark.parametrize("dtype", "FD")
@pytest.mark.parametrize("field",
        ["1 +2j", "1+ 2j", "1+2 j", "1+-+3", "(1j", "(1", "(1+2j", "1+2j)"])
def test_bad_complex(dtype, field):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_PYPY and sys.implementation.version <= (7, 3, 8),
                    reason="PyPy bug in error formatting")
@pytest.mark.parametrize("dtype",
            np.typecodes["AllInteger"] + "efgdFDG" + "?")
def test_nul_character_error(dtype):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_PYPY and sys.implementation.version <= (7, 3, 8),
                    reason="PyPy bug in error formatting")
@pytest.mark.parametrize("dtype",
        np.typecodes["AllInteger"] + "efgdFDG" + "?")
def test_no_thousands_support(dtype):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("data", [
    ["1,2\n", "2\n,3\n"],
    ["1,2\n", "2\r,3\n"]])
def test_bad_newline_in_iterator(data):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("data", [
    ["1,2\n", "2,3\r\n"],  # a universal newline
    ["1,2\n", "'2\n',3\n"],  # a quoted newline
    ["1,2\n", "'2\r',3\n"],
    ["1,2\n", "'2\r\n',3\n"],
])
def test_good_newline_in_iterator(data):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("newline", ["\n", "\r", "\r\n"])
def test_universal_newlines_quoted(newline):
    pass  # [NSGD] 函数体被裁剪


def test_null_character():
    pass  # [NSGD] 函数体被裁剪


def test_iterator_fails_getting_next_line():
    pass  # [NSGD] 函数体被裁剪


class TestCReaderUnitTests:
    pass  # [NSGD] 类体被裁剪


def test_delimiter_comment_collision_raises():
    pass  # [NSGD] 函数体被裁剪


def test_delimiter_quotechar_collision_raises():
    pass  # [NSGD] 函数体被裁剪


def test_comment_quotechar_collision_raises():
    pass  # [NSGD] 函数体被裁剪


def test_delimiter_and_multiple_comments_collision_raises():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize(
    "ws",
    (
        " ",  # space
        "\t",  # tab
        "\u2003",  # em
        "\u00A0",  # non-break
        "\u3000",  # ideographic space
    )
)
def test_collision_with_default_delimiter_raises(ws):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize("nl", ("\n", "\r"))
def test_control_character_newline_raises(nl):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.parametrize(
    ("generic_data", "long_datum", "unitless_dtype", "expected_dtype"),
    [
        ("2012-03", "2013-01-15", "M8", "M8[D]"),  # Datetimes
        ("spam-a-lot", "tis_but_a_scratch", "U", "U17"),  # str
    ],
)
@pytest.mark.parametrize("nrows", (10, 50000, 60000))  # lt, eq, gt chunksize
def test_parametric_unit_discovery(
    generic_data, long_datum, unitless_dtype, expected_dtype, nrows
):
    pass  # [NSGD] 函数体被裁剪


def test_str_dtype_unit_discovery_with_converter():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.skipif(IS_PYPY and sys.implementation.version <= (7, 3, 8),
                    reason="PyPy bug in error formatting")
def test_control_character_empty():
    pass  # [NSGD] 函数体被裁剪


def test_control_characters_as_bytes():
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.filterwarnings('ignore::UserWarning')
def test_field_growing_cases():
    pass  # [NSGD] 函数体被裁剪
