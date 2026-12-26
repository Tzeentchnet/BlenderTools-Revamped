"""Runs the client and the server in one process, so this needs neither Blender nor Unreal."""
import os
import socket
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / 'src' / 'addons' / 'send2ue' / 'dependencies'))
sys.path.insert(0, str(Path(__file__).parent))

import rpc_functions as functions
from rpc import base_server, factory


def get_free_port():
    with socket.socket() as free_socket:
        free_socket.bind(('127.0.0.1', 0))
        return free_socket.getsockname()[1]


class ServerThread(base_server.BaseRPCServerThread):
    def thread_safe_call(self, callable_instance, *args):
        return lambda *args: base_server.run_in_main_thread(callable_instance, *args)


class TestRpc(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port = get_free_port()
        cls.server = ServerThread('TestServer', cls.port)
        cls.server.start()
        cls.stop_event = threading.Event()

        def execute():
            while not cls.stop_event.wait(0.005):
                base_server.execute_queued_calls()

        cls.executor = threading.Thread(target=execute, daemon=True)
        cls.executor.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.stop()
        cls.stop_event.set()
        cls.executor.join()

    def call(self, function, *args, **kwargs):
        return factory.make_remote(function, port=self.port, default_imports=['import json'])(*args, **kwargs)

    def test_results(self):
        self.assertEqual(self.call(functions.add, 1, 2), 3)
        self.assertEqual(self.call(functions.one_line, 4), 8)
        self.assertIsNone(self.call(functions.only_docstring))
        self.assertEqual(self.call(functions.multi_line_string), functions.multi_line_string())
        self.assertEqual(self.call(functions.uses_module, 'x'), functions.uses_module('x'))
        self.assertEqual(self.call(functions.argument_shadows, 'a', 'b'), ['a', 'b'])
        self.assertEqual(self.call(functions.nested, 1), 2)
        self.assertEqual(self.call(functions.unicode_text), functions.unicode_text())
        self.assertEqual(self.call(functions.uses_f_string, 'a'), functions.uses_f_string('a'))
        value = {'a': [1, 2.5, None, True], 'b': 'text'}
        self.assertEqual(self.call(functions.none_and_containers, value), value)

    def test_classes(self):
        remote = factory.make_remote(functions.RemoteChild, port=self.port, default_imports=['import json'])
        self.assertEqual(remote.method('x'), 'helped x')
        self.assertEqual(remote.other('y'), 'y')

    def test_default_imports_do_not_accumulate(self):
        default_imports = ['import json']
        remote = factory.make_remote(functions.uses_module, port=self.port, default_imports=default_imports)
        remote('a')
        remote('b')
        self.assertEqual(default_imports, ['import json'])

    def test_exceptions(self):
        with self.assertRaisesRegex(ValueError, 'line one\nline two'):
            self.call(functions.raises, 'line one\nline two')
        with self.assertRaisesRegex(AttributeError, 'missing'):
            self.call(functions.raises_attribute_error)
        # the server still works
        self.assertEqual(self.call(functions.add, 1, 2), 3)

    def test_key_word_arguments_are_refused(self):
        with self.assertRaisesRegex(Exception, 'does not support key word'):
            self.call(functions.add, 1, b=2)

    def test_time_out_does_not_leak_into_the_next_call(self):
        os.environ['RPC_TIME_OUT'] = '1'
        try:
            with self.assertRaises(TimeoutError):
                self.call(functions.slow, 1.5)
        finally:
            del os.environ['RPC_TIME_OUT']
        self.assertEqual(self.call(functions.add, 2, 3), 5)

    def test_stop_frees_the_port(self):
        port = get_free_port()
        for _ in range(2):
            server = ServerThread('Restarted', port)
            server.start()
            time.sleep(0.05)
            server.stop()


if __name__ == '__main__':
    unittest.main()
