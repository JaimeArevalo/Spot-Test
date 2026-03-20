import grpc
import logging
from bosdyn.api.mission import remote_pb2, remote_service_pb2_grpc
from bosdyn.api.service_customization_pb2 import DictParam, CustomParam, StringParam

class SpotCommandClient:
    def __init__(self, hostname, port):
        # Create gRPC channel
        self.channel = grpc.insecure_channel(f'{hostname}:{port}')
        self.stub = remote_service_pb2_grpc.RemoteMissionServiceStub(self.channel)
        self.session_id = None
        self.logger = logging.getLogger(__name__)

    def connect(self):
        """Establish session with the remote service"""
        establish_request = remote_pb2.EstablishSessionRequest()
        try:
            response = self.stub.EstablishSession(establish_request)
            if response.status != remote_pb2.EstablishSessionResponse.STATUS_OK:
                self.logger.error("Failed to establish session")
                return False
            self.session_id = response.session_id
            return True
        except grpc.RpcError as rpc_error:
            #self.logger.error(f"EstablishSession RPC failed: {rpc_error}")
            return False
        
    def send_command(self, command_name):
        """Send a single command to the simulation service"""
        if not self.session_id:
            self.logger.error("Session not established")
            return "Session not established"

        param = DictParam()
        string_param = StringParam(value=command_name)
        custom_param = CustomParam(string_value=string_param)
        param.values["command"].CopyFrom(custom_param)

        tick_request = remote_pb2.TickRequest(
            session_id=self.session_id,
            params=param
        )
        
        try:
            response = self.stub.Tick(tick_request)
            # Return the server's response message
            return response.error_message
        except grpc.RpcError as rpc_error:
            return f"RPC error: {rpc_error}"

    def send_multiple_commands(self, commands):
        """Send multiple commands to the simulation service in order"""
        if not self.session_id:
            self.logger.error("Session not established")
            return ["Session not established"]

        if not commands:
            return ["No commands to execute"]

        responses = []
        for i, command in enumerate(commands):
            self.logger.info(f"Executing command {i+1}/{len(commands)}: {command}")
            response = self.send_command(command)
            responses.append(response)
            
        return responses

    def disconnect(self):
        """Clean up resources and disconnect"""
        if self.session_id:
            # Teardown session
            teardown_request = remote_pb2.TeardownSessionRequest(session_id=self.session_id)
            try:
                self.stub.TeardownSession(teardown_request)
            except grpc.RpcError:
                pass  # Ignore errors during teardown
