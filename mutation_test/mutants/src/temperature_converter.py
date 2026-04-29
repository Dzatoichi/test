from inspect import signature as _mutmut_signature
from typing import Annotated
from typing import Callable
from typing import ClassVar


MutantDict = Annotated[dict[str, Callable], "Mutant"]


def _mutmut_trampoline(orig, mutants, call_args, call_kwargs, self_arg = None):
    """Forward call to original or mutated function, depending on the environment"""
    import os
    mutant_under_test = os.environ['MUTANT_UNDER_TEST']
    if mutant_under_test == 'fail':
        from mutmut.__main__ import MutmutProgrammaticFailException
        raise MutmutProgrammaticFailException('Failed programmatically')      
    elif mutant_under_test == 'stats':
        from mutmut.__main__ import record_trampoline_hit
        record_trampoline_hit(orig.__module__ + '.' + orig.__name__)
        result = orig(*call_args, **call_kwargs)
        return result
    prefix = orig.__module__ + '.' + orig.__name__ + '__mutmut_'
    if not mutant_under_test.startswith(prefix):
        result = orig(*call_args, **call_kwargs)
        return result
    mutant_name = mutant_under_test.rpartition('.')[-1]
    if self_arg is not None:
        # call to a class method where self is not bound
        result = mutants[mutant_name](self_arg, *call_args, **call_kwargs)
    else:
        result = mutants[mutant_name](*call_args, **call_kwargs)
    return result
def x_celsius_to_fahrenheit__mutmut_orig(c):
    return c * 9 / 5 + 32
def x_celsius_to_fahrenheit__mutmut_1(c):
    return c * 9 / 5 - 32
def x_celsius_to_fahrenheit__mutmut_2(c):
    return c * 9 * 5 + 32
def x_celsius_to_fahrenheit__mutmut_3(c):
    return c / 9 / 5 + 32
def x_celsius_to_fahrenheit__mutmut_4(c):
    return c * 10 / 5 + 32
def x_celsius_to_fahrenheit__mutmut_5(c):
    return c * 9 / 6 + 32
def x_celsius_to_fahrenheit__mutmut_6(c):
    return c * 9 / 5 + 33

x_celsius_to_fahrenheit__mutmut_mutants : ClassVar[MutantDict] = {
'x_celsius_to_fahrenheit__mutmut_1': x_celsius_to_fahrenheit__mutmut_1, 
    'x_celsius_to_fahrenheit__mutmut_2': x_celsius_to_fahrenheit__mutmut_2, 
    'x_celsius_to_fahrenheit__mutmut_3': x_celsius_to_fahrenheit__mutmut_3, 
    'x_celsius_to_fahrenheit__mutmut_4': x_celsius_to_fahrenheit__mutmut_4, 
    'x_celsius_to_fahrenheit__mutmut_5': x_celsius_to_fahrenheit__mutmut_5, 
    'x_celsius_to_fahrenheit__mutmut_6': x_celsius_to_fahrenheit__mutmut_6
}

def celsius_to_fahrenheit(*args, **kwargs):
    result = _mutmut_trampoline(x_celsius_to_fahrenheit__mutmut_orig, x_celsius_to_fahrenheit__mutmut_mutants, args, kwargs)
    return result 

celsius_to_fahrenheit.__signature__ = _mutmut_signature(x_celsius_to_fahrenheit__mutmut_orig)
x_celsius_to_fahrenheit__mutmut_orig.__name__ = 'x_celsius_to_fahrenheit'

def x_fahrenheit_to_celsius__mutmut_orig(f):
    return (f - 32) * 5 / 9

def x_fahrenheit_to_celsius__mutmut_1(f):
    return (f - 32) * 5 * 9

def x_fahrenheit_to_celsius__mutmut_2(f):
    return (f - 32) / 5 / 9

def x_fahrenheit_to_celsius__mutmut_3(f):
    return (f + 32) * 5 / 9

def x_fahrenheit_to_celsius__mutmut_4(f):
    return (f - 33) * 5 / 9

def x_fahrenheit_to_celsius__mutmut_5(f):
    return (f - 32) * 6 / 9

def x_fahrenheit_to_celsius__mutmut_6(f):
    return (f - 32) * 5 / 10

x_fahrenheit_to_celsius__mutmut_mutants : ClassVar[MutantDict] = {
'x_fahrenheit_to_celsius__mutmut_1': x_fahrenheit_to_celsius__mutmut_1, 
    'x_fahrenheit_to_celsius__mutmut_2': x_fahrenheit_to_celsius__mutmut_2, 
    'x_fahrenheit_to_celsius__mutmut_3': x_fahrenheit_to_celsius__mutmut_3, 
    'x_fahrenheit_to_celsius__mutmut_4': x_fahrenheit_to_celsius__mutmut_4, 
    'x_fahrenheit_to_celsius__mutmut_5': x_fahrenheit_to_celsius__mutmut_5, 
    'x_fahrenheit_to_celsius__mutmut_6': x_fahrenheit_to_celsius__mutmut_6
}

def fahrenheit_to_celsius(*args, **kwargs):
    result = _mutmut_trampoline(x_fahrenheit_to_celsius__mutmut_orig, x_fahrenheit_to_celsius__mutmut_mutants, args, kwargs)
    return result 

fahrenheit_to_celsius.__signature__ = _mutmut_signature(x_fahrenheit_to_celsius__mutmut_orig)
x_fahrenheit_to_celsius__mutmut_orig.__name__ = 'x_fahrenheit_to_celsius'
