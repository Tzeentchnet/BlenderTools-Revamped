"""Plays the part of Unreal on the other side of the socket, so this needs neither Blender nor Unreal."""
import json
import socket
import sys
import threading
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / 'src' / 'addons' / 'send2ue' / 'dependencies'))

import remote_execution


class TestCommands(unittest.TestCase):
    def setUp(self):
        # the configuration is only needed to open the connection, and is read from the preferences in Blender
        self.connection = remote_execution._RemoteExecutionCommandConnection(None, 'blender', 'unreal')

    def run_command(self, parts):
        """
        Runs a command, that is answered with the parts of the reply one after the other.
        """
        received = []
        self.connection._command_channel_socket, unreal = socket.socketpair()

        def answer():
            with unreal:
                received.append(json.loads(unreal.recv(65536)))
                for part in parts:
                    unreal.sendall(part)
                    time.sleep(0.01)

        thread = threading.Thread(target=answer)
        thread.start()
        with self.connection._command_channel_socket:
            try:
                result = self.connection.run_command('print("ü")', True, remote_execution.MODE_EXEC_FILE)
            finally:
                thread.join()
        self.assertEqual(received[0]['data']['command'], 'print("ü")')
        return result

    @staticmethod
    def get_reply(output):
        return remote_execution._RemoteExecutionMessage(
            'command_result', 'unreal', 'blender', {'success': True, 'result': 'None', 'output': output}
        ).to_json_bytes()

    def test_reply_in_parts(self):
        # a part can end in the middle of a character, or with a bracket that isn't the last one
        reply = self.get_reply([{'type': 'Info', 'output': '{ü}' * 5}])
        for size in (7, 50, 1000):
            with self.subTest(size=size):
                result = self.run_command([reply[start:start + size] for start in range(0, len(reply), size)])
                self.assertTrue(result['success'])
                self.assertEqual(result['output'][0]['output'], '{ü}' * 5)

    def test_large_reply(self):
        output = [{'type': 'Info', 'output': 'line {}'} for _ in range(5000)]
        self.assertEqual(self.run_command([self.get_reply(output)])['output'], output)

    def test_closed_connection(self):
        with self.assertRaisesRegex(RuntimeError, 'valid response'):
            self.run_command([self.get_reply([])[:-10]])


if __name__ == '__main__':
    unittest.main()
