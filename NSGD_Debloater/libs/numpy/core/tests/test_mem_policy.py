import numpy as np

def get_module(tmp_path):
    pass

def test_set_policy(get_module):
    pass

def test_default_policy_singleton(get_module):
    pass

def test_policy_propagation(get_module):
    pass

async def concurrent_context1(get_module, orig_policy_name, event):
    event.set()

async def concurrent_context2(get_module, orig_policy_name, event):
    await event.wait()
    assert np.core.multiarray.get_handler_name() == orig_policy_name

async def async_test_context_locality(get_module):
    await concurrent_task1
    await concurrent_task2
    assert np.core.multiarray.get_handler_name() == orig_policy_name

def test_context_locality(get_module):
    pass

def concurrent_thread1(get_module, event):
    pass

def concurrent_thread2(get_module, event):
    pass

def test_thread_locality(get_module):
    pass

def test_new_policy(get_module):
    pass

def test_switch_owner(get_module, policy):
    pass

def test_owner_is_base(get_module):
    pass