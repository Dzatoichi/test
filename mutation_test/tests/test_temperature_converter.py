import pytest
from temperature_converter import (
    celsius_to_fahrenheit,
    fahrenheit_to_celsius
)

def test_celsius_to_fahrenheit_basic():
    assert celsius_to_fahrenheit(0) == 32
    assert celsius_to_fahrenheit(100) == 212
    assert celsius_to_fahrenheit(-40) == -40

def test_fahrenheit_to_celsius_basic():
    assert fahrenheit_to_celsius(32) == 0
    assert fahrenheit_to_celsius(212) == 100
    assert fahrenheit_to_celsius(-40) == -40

def test_float_values():
    assert celsius_to_fahrenheit(36.6) == pytest.approx(97.88, abs=0.01)

def test_invalid_input():
    with pytest.raises(TypeError):
        celsius_to_fahrenheit("abc")
