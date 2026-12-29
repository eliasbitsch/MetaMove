"""The bridge must survive a controller that closes its EGM port (pytest, no robot, no ROS)."""
import socket

import pytest

from egm_bridge_servo import receive


class FakeSocket:
    def __init__(self, result):
        self.result = result

    def recvfrom(self, _size):
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


@pytest.mark.parametrize("error", [socket.timeout(), ConnectionResetError(10054, "port closed")])
def test_no_packet_is_silence(error):
    assert receive(FakeSocket(error)) == (b"", None)


def test_packet_is_passed_on():
    assert receive(FakeSocket((b"egm", ("192.168.125.1", 6515)))) == (b"egm", ("192.168.125.1", 6515))
