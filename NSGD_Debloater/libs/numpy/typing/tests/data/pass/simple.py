import operator
import numpy as np

def ndarray_func(x):
    pass
ndarray_func(np.array([1, 2]))
array == 1
array.dtype == float
np.dtype(float)
np.dtype(np.float64)
np.dtype(None)
np.dtype('float64')
np.dtype(np.dtype(float))
np.dtype(('U', 10))
np.dtype((np.int32, (2, 2)))
np.dtype(two_tuples_dtype)
np.dtype(three_tuples_dtype)
np.dtype(mixed_tuples_dtype)
np.dtype(shape_tuple_dtype)
np.dtype(shape_like_dtype)
np.dtype(object_dtype)
np.dtype((np.int32, (np.int8, 4)))
np.dtype(float) == float
np.dtype(float) != np.float64
np.dtype(float) < None
np.dtype(float) <= 'float64'
np.dtype(float) > np.dtype(float)
np.dtype(float) >= np.dtype(('U', 10))

def iterable_func(x):
    pass
iterable_func(array)
[element for element in array]
iter(array)
zip(array, array)
array[1]
array[:]
array[...]
array_2d[:2, :2]
array_2d[..., 0]
len(array)
str(array)
int(array_scalar)
float(array_scalar)
bytes(array_scalar)
operator.index(array_scalar)
bool(array_scalar)
array < 1
array <= 1
array == 1
array != 1
array > 1
array >= 1
1 < array
1 <= array
1 == array
1 != array
1 > array
1 >= array
array + 1
1 + array
array += 1
array - 1
1 - array
array -= 1
array * 1
1 * array
array *= 1
array / 1
1 / nonzero_array
float_array /= 1
array // 1
1 // nonzero_array
array //= 1
array % 1
1 % nonzero_array
array %= 1
divmod(array, 1)
divmod(1, nonzero_array)
array ** 1
1 ** array
array **= 1
array << 1
1 << array
array <<= 1
array >> 1
1 >> array
array >>= 1
array & 1
1 & array
array &= 1
array ^ 1
1 ^ array
array ^= 1
array | 1
1 | array
array |= 1
-array
+array
abs(array)
~array
np.array([1, 2]).transpose()