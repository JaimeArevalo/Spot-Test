"""Simple voice command simulation service for Spot."""

import logging
import threading
import time
import random
import string
import argparse

from bosdyn.api.mission import remote_pb2, remote_service_pb2_grpc
from bosdyn.client.server_util import GrpcServiceRunner, ResponseContext
from bosdyn.client.service_customization_helpers import (create_value_validator,
                                                         make_dict_child_spec,
                                                         make_dict_param_spec,
                                                         make_string_param_spec,
                                                         make_user_interface_info,
                                                         validate_dict_spec)

DIRECTORY_NAME = 'voice-command-simulator'
AUTHORITY = 'remote-mission'
SERVICE_TYPE = 'bosdyn.api.mission.RemoteMissionService'

_LOGGER = logging.getLogger(__name__)

_COMMAND_KEY = 'command'
_COMMAND_OPTIONS = [
    "sit down", "get up", "walk", "jump","turn left", "turn right", "run",  
     "bow", "spin", "wave", "crawl", "stretch", "lay down", "stop", 
     "look around","wiggle", "dance",
]

class CommandSimulatorServicer(remote_service_pb2_grpc.RemoteMissionServiceServicer):
    """Simulates execution of voice commands on Spot."""
    
    def __init__(self, logger=None):
        self.lock = threading.Lock()
        self.logger = logger or _LOGGER
        self.sessions_by_id = {}
        self._used_session_ids = []

        # Create custom parameters for the command input
        command_param = make_string_param_spec(options=_COMMAND_OPTIONS,
                                               default_value="sit down",
                                               editable=False)
        command_ui_info = make_user_interface_info('Voice Command',
                                                   'Command to simulate on Spot')
        
        dict_spec = make_dict_param_spec(
            {_COMMAND_KEY: make_dict_child_spec(command_param, command_ui_info)},
            is_hidden_by_default=False
        )
        validate_dict_spec(dict_spec)
        self.custom_params = dict_spec

    def Tick(self, request, context):
        response = remote_pb2.TickResponse()
        with ResponseContext(response, request):
            with self.lock:
                self._tick_implementation(request, response)
        return response

    def _tick_implementation(self, request, response):
        """Simulate command execution."""
        # Verify we know about the session ID
        if request.session_id not in self.sessions_by_id:
            self.logger.error('Unknown session ID "%s"', request.session_id)
            response.status = remote_pb2.TickResponse.STATUS_INVALID_SESSION_ID
            return

        # Get command from parameters
        command = ""
        if _COMMAND_KEY in request.params.values:
            command = request.params.values[_COMMAND_KEY].string_value.value
        else:
            self.logger.error('No command provided in parameters')
            response.status = remote_pb2.TickResponse.STATUS_CUSTOM_PARAMS_ERROR
            return

        # Log which node is triggering the command
        node_name = 'test_node'
        for keyvalue in request.inputs:
            if keyvalue.key == 'user-string':
                node_name = keyvalue.value.constant.string_value
        self.logger.info('Received command from client: "%s" for node "%s"', command, node_name)
        print(f"Executing Spot command: {command}")

        # Simulate command execution
        try:
            time.sleep(0.001)  # Simulate processing time
            response.status = remote_pb2.TickResponse.STATUS_SUCCESS
            response.error_message = f"Spot performs the '{command}' action"
            self.logger.info('Command executed successfully: %s', command)
            print(f"Command executed: {command}")
        except Exception as e:
            self.logger.error('Command simulation failed: %s', str(e))
            response.status = remote_pb2.TickResponse.STATUS_FAILURE
            response.error_message = str(e)

    def EstablishSession(self, request, context):
        response = remote_pb2.EstablishSessionResponse()
        with ResponseContext(response, request):
            with self.lock:
                session_id = self._get_unique_random_session_id()
                self.sessions_by_id[session_id] = True
                self._used_session_ids.append(session_id)
                response.session_id = session_id
                response.status = remote_pb2.EstablishSessionResponse.STATUS_OK
        return response

    def _get_unique_random_session_id(self):
        """Generate a unique session ID."""
        while True:
            session_id = ''.join(random.choices(string.ascii_letters + string.digits, k=16))
            if session_id not in self._used_session_ids:
                return session_id

    def Stop(self, request, context):
        response = remote_pb2.StopResponse()
        with ResponseContext(response, request):
            with self.lock:
                if request.session_id in self.sessions_by_id:
                    response.status = remote_pb2.StopResponse.STATUS_OK
                else:
                    response.status = remote_pb2.StopResponse.STATUS_INVALID_SESSION_ID
        return response

    def TeardownSession(self, request, context):
        response = remote_pb2.TeardownSessionResponse()
        with ResponseContext(response, request):
            with self.lock:
                if request.session_id in self.sessions_by_id:
                    del self.sessions_by_id[request.session_id]
                    response.status = remote_pb2.TeardownSessionResponse.STATUS_OK
                else:
                    response.status = remote_pb2.TeardownSessionResponse.STATUS_INVALID_SESSION_ID
        return response

    def GetRemoteMissionServiceInfo(self, request, context):
        response = remote_pb2.GetRemoteMissionServiceInfoResponse()
        with ResponseContext(response, request):
            response.custom_params.CopyFrom(self.custom_params)
        return response

def run_service(port, logger=None):
    add_servicer_to_server_fn = remote_service_pb2_grpc.add_RemoteMissionServiceServicer_to_server
    service_servicer = CommandSimulatorServicer(logger=logger)
    return GrpcServiceRunner(service_servicer, add_servicer_to_server_fn, port, logger=logger)

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=50051, help='Port to run service on')
    parser.add_argument('--host-ip', required=True, help='Host IP address for service registration')
    options = parser.parse_args()

    # Setup logging
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger()

    service_runner = run_service(options.port, logger=logger)

    # Since we're not using a robot, skip directory registration
    logger.info(f"Starting voice command simulator on port {options.port}")
    service_runner.run_until_interrupt()

if __name__ == '__main__':
    main()
