"""Functions that are sent to the server by `test_rpc.py`."""
import os
import textwrap

CONSTANT = 'value from the client module'


def helper(value):
    return f'helped {value}'


def add(a, b):
    """
    Adds numbers.

    :param int a: This docstring has a "quote", a # hash and def nested(): in it.
    """
    return a + b


def one_line(value): return value * 2


def only_docstring():
    """Does nothing."""


def multi_line_string():
    # a comment before the first statement
    text = textwrap.dedent('''
    first
      second
    ''')
    return text


def uses_module(value):
    return [CONSTANT, helper(value), os.sep]


def argument_shadows(helper, os):
    return [helper, os]


def nested(value):
    def inner(number):
        """Inner docstring."""
        return number + 1
    return inner(value)


def unicode_text():
    """Ünïcode."""
    return 'Größe → 日本'


def uses_f_string(value):
    return f"{value!r} and {'nested'} {{literal}}"


def raises(message):
    raise ValueError(message)


def raises_attribute_error():
    return None.missing


def slow(seconds):
    import time
    time.sleep(seconds)
    return seconds


def none_and_containers(value):
    return value


class Remote:
    @staticmethod
    def method(value):
        """Docstring."""
        return helper(value)


class RemoteChild(Remote):
    @staticmethod
    def other(value):
        return value
