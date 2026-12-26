import os
import sys
import bpy
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

logging.basicConfig(level=logging.DEBUG)

REPO_ROOT = Path(__file__).parent.parent.parent.parent
debug = os.environ.get('BLENDER_DEBUGGING_ON', 'no').lower() == 'yes'

ADDONS = ['send2ue', 'ue2rigify']
SCRIPTS_FOLDER = REPO_ROOT / 'src'

script_directories = bpy.context.preferences.filepaths.script_directories
if SCRIPTS_FOLDER not in [Path(item.directory) for item in script_directories]:
    script_directory = script_directories.new()
    script_directory.name = 'BlenderTools'
    script_directory.directory = str(SCRIPTS_FOLDER)

if str(SCRIPTS_FOLDER / 'addons') not in sys.path:
    sys.path.append(str(SCRIPTS_FOLDER / 'addons'))

for addon in ADDONS:
    try:
        bpy.ops.preferences.addon_enable(module=addon)
    except Exception as e:
        logger.warning(f'Failed to enable addon {addon}: {e}')

if debug:
    try:
        import debugpy
        port = int(os.environ.get('BLENDER_DEBUG_PORT', 5678))
        debugpy.configure(python=os.environ.get('BLENDER_PYTHON_EXE', sys.executable))
        if os.environ.get('TEST_ENVIRONMENT'):
            debugpy.listen(('0.0.0.0', port))
        else:
            debugpy.listen(port)
        logger.info(f'Waiting for debugger to attach on port {port}...')
        debugpy.wait_for_client()
    except ImportError:
        logger.error(
            'Failed to initialize debugger because debugpy is not available '
            'in the current python environment.'
        )


if os.environ.get('TEST_ENVIRONMENT'):
    from send2ue.dependencies.rpc.server import RPCServer
    rpc_server = RPCServer()
    rpc_server.start_server_blocking()
else:
    from send2ue.dependencies.rpc import blender_server
    rpc_server = blender_server.RPCServer()
    rpc_server.start(threaded=True)

print('Blender RPC Server started')
