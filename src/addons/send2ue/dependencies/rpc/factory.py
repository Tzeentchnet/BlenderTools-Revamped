import ast
import os
import re
import sys
import logging
import types
import inspect
import textwrap
import unittest
from pathlib import Path
from typing import Any, Iterator, Optional, Union, List, Tuple, Callable
from xmlrpc.client import Fault

from .client import RPCClient
from .validations import (
    validate_key_word_parameters,
    validate_class_method,
    get_source_file_path,
    get_line_link,
    validate_arguments,
    validate_file_is_saved,
)

logger = logging.getLogger(__package__)


def get_shared_paths():
    """
    Gets the python paths that the server needs to import the same modules as the client. The paths of the client's own
    python installation are left out, because the server can have a different python version.

    :return list[str]: A list of folder paths.
    """
    excluded_folders = {sys.prefix, sys.base_prefix, sys.exec_prefix}
    if 'bpy' in sys.modules:
        # blender keeps its python installation next to its scripts
        excluded_folders.add(os.path.dirname(sys.prefix))
    excluded_folders = tuple(os.path.normcase(os.path.abspath(folder)) + os.sep for folder in excluded_folders)

    paths = []
    for path in sys.path:
        full_path = os.path.normcase(os.path.abspath(path)) + os.sep
        if path and not full_path.startswith(excluded_folders):
            paths.append(path)
    return paths


class RPCFactory:
    def __init__(self, rpc_client, remap_pairs=None, default_imports=None):
        self.rpc_client = rpc_client
        self.file_path = None
        self.remap_pairs = remap_pairs
        self.default_imports = default_imports or []

    @staticmethod
    def _save_execution_history(code, function, args):
        """
        Saves out the executed code to a file.

        :param list code: A list of code lines.
        :param callable function: A function.
        :param list args: A list of function arguments.
        """
        history_file_path = os.environ.get('RPC_EXECUTION_HISTORY_FILE')

        if history_file_path and os.path.exists(os.path.dirname(history_file_path)):
            with open(history_file_path, 'a') as history_file:
                # space out the functions
                history_file.write('\n\n')

                for line in code:
                    history_file.write(f'{line}\n')

                # convert the args to strings
                formatted_args = []
                for arg in args:
                    formatted_args.append(repr(arg))

                # write the call with the arg values
                params = ", ".join(formatted_args) if formatted_args else ''
                history_file.write(f'{function.__name__}({params})\n')

    def _get_server_path(self, file_path):
        """
        Gets the path that the server can use to load a file of the client. This is only different when the server and
        client are not on the same machine.

        :param str file_path: The file path on the client.
        :return str: The file path on the server.
        """
        for client_path_root, matching_server_path_root in self.remap_pairs or []:
            if client_path_root and file_path.startswith(client_path_root):
                return os.path.join(
                    matching_server_path_root,
                    file_path.replace(client_path_root, '').replace(os.sep, '/').strip('/')
                )
        return file_path

    def _get_import_code(self, function, names):
        """
        Gets the code that makes everything the function uses from its own module available on the server.

        :param callable function: A callable.
        :param set[str] names: The names that are used in the function.
        :return list[str]: A list of code lines.
        """
        # this has to be a copy, since the default imports are used for every call
        import_code = list(self.default_imports)

        self.file_path = get_source_file_path(function)
        client_module = inspect.getmodule(function)
        references = sorted(
            name for name in names
            if name != function.__name__ and name in vars(client_module) and not name.startswith('__')
        )
        if references:
            file_path = Path(self.file_path)
            module_name = file_path.parent.name if file_path.stem == '__init__' else file_path.stem
            # the prefix keeps this from replacing a module on the server, i.e. the unreal module
            module_name = f'rpc_client_{re.sub(r"[^0-9a-zA-Z_]", "_", module_name)}'
            server_path = self._get_server_path(self.file_path)

            import_code.append('from importlib.util import module_from_spec, spec_from_file_location')
            import_code.append(f'_rpc_spec = spec_from_file_location({module_name!r}, {server_path!r})')
            import_code.append('_rpc_module = module_from_spec(_rpc_spec)')
            import_code.append('_rpc_spec.loader.exec_module(_rpc_module)')
            for name in references:
                import_code.append(f'{name} = _rpc_module.{name}')

        return import_code

    def _get_code(self, function):
        """
        Gets the code from a callable, without its decorators and docstring, and with the needed imports added to it.

        :param callable function: A callable.
        :return list[str]: The lines of code of the callable.
        """
        lines = textwrap.dedent(inspect.getsource(function)).splitlines()
        definition = ast.parse('\n'.join(lines)).body[0]
        names = {
            node.id
            for statement in definition.body
            for node in ast.walk(statement)
            if isinstance(node, ast.Name)
        }
        # an import must never replace an argument
        names.difference_update(
            node.arg for node in ast.walk(definition.args) if isinstance(node, ast.arg)
        )

        first_statement = definition.body[0]
        # the columns are byte offsets
        first_line = lines[first_statement.lineno - 1].encode('utf-8')
        header = lines[definition.lineno - 1:first_statement.lineno - 1]
        text_before = first_line[:first_statement.col_offset].decode('utf-8')
        if text_before.strip():
            # the function is on a single line
            header.append(text_before.rstrip())
            indent = ' ' * 4
            body = [indent + first_line[first_statement.col_offset:].decode('utf-8')]
            body.extend(lines[first_statement.lineno:])
        else:
            indent = text_before
            body = lines[first_statement.lineno - 1:]

        if ast.get_docstring(definition, clean=False) is not None:
            if len(definition.body) == 1:
                body = [f'{indent}pass']
            else:
                body = body[definition.body[1].lineno - first_statement.lineno:]

        # comments between the header and the first statement can have any indentation
        header = [line for line in header if not line.strip().startswith('#')]
        import_code = [f'{indent}{line}' for line in self._get_import_code(function, names)]
        return header + import_code + body

    def _register(self, function):
        """
        Registers a given callable with the server.

        :param  callable function: A callable.
        :return: The code of the function.
        :rtype: list
        """
        code = self._get_code(function)
        try:
            # if additional paths are explicitly set, then use them. This is useful with the client is on another
            # machine and the python paths are different
            additional_paths = list(filter(None, os.environ.get('RPC_ADDITIONAL_PYTHON_PATHS', '').split(',')))

            if not additional_paths:
                # otherwise use the current system path
                additional_paths = get_shared_paths()

            response = self.rpc_client.proxy.add_new_callable(
                function.__name__, '\n'.join(code),
                additional_paths
            )
            if os.environ.get('RPC_DEBUG'):
                logger.debug(response)

        except ConnectionRefusedError:
            server_name = os.environ.get(f'RPC_SERVER_{self.rpc_client.port}', self.rpc_client.port)
            raise ConnectionRefusedError(f'No connection could be made with "{server_name}"')

        return code

    def run_function_remotely(self, function, args):
        """
        Handles running the given function on remotely.

        :param callable function: A function reference.
        :param tuple(Any) args: The function's arguments.
        :return callable: A remote callable.
        """
        validate_arguments(function, args)

        # get the remote function instance
        code = self._register(function)
        remote_function = getattr(self.rpc_client.proxy, function.__name__)
        self._save_execution_history(code, function, args)

        # step back 2 frames in the callstack
        caller_frame = sys._getframe(2)
        # create a trace back that is relevant to the remote code rather than the code transporting it
        call_traceback = types.TracebackType(None, caller_frame, caller_frame.f_lasti, caller_frame.f_lineno)
        # call the remote function
        if not self.rpc_client.marshall_exceptions:
            # if exceptions are not marshalled then receive the default Fault
            return remote_function(*args)

        # otherwise catch them and add a line link to them
        try:
            return remote_function(*args)
        except Exception as exception:
            stack_trace = str(exception) + get_line_link(function)
            if isinstance(exception, Fault):
                raise Fault(exception.faultCode, exception.faultString)
            raise exception.__class__(stack_trace).with_traceback(call_traceback)


def remote_call(port, default_imports=None, remap_pairs=None):
    """
    A decorator that makes this function run remotely.

    :param Enum port: The name of the port application i.e. maya, blender, unreal.
    :param list[str] default_imports: A list of import commands that include modules in every call.
    :param list(tuple) remap_pairs: A list of tuples with first value being the client file path root and the
    second being the matching server path root. This can be useful if the client and server are on two different file
    systems and the root of the import paths need to be dynamically replaced.
    """
    def decorator(function):
        def wrapper(*args, **kwargs):
            validate_file_is_saved(function)
            validate_key_word_parameters(function, kwargs)
            rpc_factory = RPCFactory(
                rpc_client=RPCClient(port),
                remap_pairs=remap_pairs,
                default_imports=default_imports
            )
            return rpc_factory.run_function_remotely(function, args)
        return wrapper
    return decorator


def remote_class(decorator):
    """
    A decorator that makes this class run remotely.

    :param remote_call decorator: The remote call decorator.
    :return: A decorated class.
    """
    def decorate(cls):
        for attribute, value in cls.__dict__.items():
            validate_class_method(cls, value)
            if callable(getattr(cls, attribute)):
                setattr(cls, attribute, decorator(getattr(cls, attribute)))
        return cls
    return decorate

def execute_remotely(
        port: int,
        function: Callable, 
        args: Optional[Union[List, Tuple]] = None,
        kwargs: Optional[dict] = None,
        remap_pairs: Optional[List[Tuple[str, str]]] = None,
        default_imports: Optional[List[str]] = None,
    ):
    """
    Executes the given function remotely.
    """
    if not args:
        args = []

    validate_file_is_saved(function)
    validate_key_word_parameters(function, kwargs)
    rpc_factory = RPCFactory(
        rpc_client=RPCClient(port),
        remap_pairs=remap_pairs,
        default_imports=default_imports
    )
    return rpc_factory.run_function_remotely(function, args)

def _make_remote(
        port: int, 
        remap_pairs: Optional[List[Tuple[str, str]]] = None, 
        default_imports: Optional[List[str]] = None
    ):
    def decorator(function):
        def wrapper(*args, **kwargs):
            validate_key_word_parameters(function, kwargs)
            return execute_remotely(
                function=function,
                args=args,
                kwargs=kwargs,
                port=port,
                remap_pairs=remap_pairs,
                default_imports=default_imports
            )

        return wrapper

    return decorator


def get_all_parent_classes(cls) -> Iterator[Any]:
    """
    Gets all parent classes recursively upward from the given class.
    """
    for _cls in cls.__bases__:
        if object not in _cls.__bases__ and len(_cls.__bases__) >= 1:
            yield from get_all_parent_classes(_cls)
        yield _cls

def make_remote(
        reference: Any, 
        port: Optional[int] = None,
        default_imports: Optional[List[str]] = None,
    ) -> Callable:
    """
    Makes the given class or function run remotely when invoked.
    """
    if not default_imports:
        default_imports = ['import unreal']
    remap_pairs = []
    unreal_port = int(os.environ.get('UNREAL_PORT', 9998))

    # use a different remap pairs when inside a container
    if os.environ.get('TEST_ENVIRONMENT'):
        unreal_port = int(os.environ.get('UNREAL_PORT', 8998))
        remap_pairs = [(os.environ.get('HOST_REPO_FOLDER', ''), os.environ.get('CONTAINER_REPO_FOLDER', ''))]

    if not port:
        port = unreal_port

    # if this is not a class then decorate it
    if not inspect.isclass(reference):
        return _make_remote(
            port=port,
            remap_pairs=remap_pairs,
            default_imports=default_imports
        )(reference)

    # if this is a class then decorate all its methods
    methods = {}
    for _cls in [*get_all_parent_classes(reference), reference]:
        for attribute, value in _cls.__dict__.items():
            # dont look at magic methods
            if not attribute.startswith('__'):
                validate_class_method(_cls, value)
                # note that we use getattr instead of passing the value directly.
                methods[attribute] = _make_remote(
                    port=port,
                    remap_pairs=remap_pairs,
                    default_imports=default_imports
                )(getattr(_cls, attribute))

    # return a new class with the decorated methods all in the same class
    return type(
        reference.__name__,
        (object,),
        methods
    )


class RPCTestCase(unittest.TestCase):
    """
    Subclasses unittest.TestCase to implement a RPC compatible TestCase.
    """
    port = None
    remap_pairs = None
    default_imports = None

    @classmethod
    def run_remotely(cls, method, args):
        """
        Run the given method remotely.

        :param callable method: A method to wrap.
        """
        default_imports = cls.__dict__.get('default_imports', None)
        port = cls.__dict__.get('port', None)
        remap_pairs = cls.__dict__.get('remap_pairs', None)
        rpc_factory = RPCFactory(
            rpc_client=RPCClient(port),
            default_imports=default_imports,
            remap_pairs=remap_pairs
        )
        return rpc_factory.run_function_remotely(method, args)

    def _callSetUp(self):
        """
        Overrides the TestCase._callSetUp method by passing it to be run remotely.
        Notice None is passed as an argument instead of self. This is because only static methods
        are allowed by the RPCClient.
        """
        self.run_remotely(self.setUp, [None])

    def _callTearDown(self):
        """
        Overrides the TestCase._callTearDown method by passing it to be run remotely.
        Notice None is passed as an argument instead of self. This is because only static methods
        are allowed by the RPCClient.
        """
        # notice None is passed as an argument instead of self so self can't be used
        self.run_remotely(self.tearDown, [None])

    def _callTestMethod(self, method):
        """
        Overrides the TestCase._callTestMethod method by capturing the test case method that would be run and then
        passing it to be run remotely. Notice no arguments are passed. This is because only static methods
        are allowed by the RPCClient.

        :param callable method: A method from the test case.
        """
        self.run_remotely(method, [])
