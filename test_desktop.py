import json
import threading
import unittest
from urllib.request import urlopen, Request
from urllib.error import HTTPError

from desktop_app import Controller, create_server
from protocol import FIELDS


class FakePort:
    def __init__(self, **kwargs):
        self.is_open = True
        self.buf = b""
        self.writes = []
    @property
    def in_waiting(self):
        return len(self.buf)
    def reset_input_buffer(self):
        self.buf = b""
    def write(self, packet):
        self.writes.append(packet)
        if packet[0] == 0xA5:
            code = packet[2] if packet[1] == 0x3C else 0x83
            payload = bytes((0x5A, code, 0, 0xFF if code == 0x83 else 0))
            self.buf = payload + bytes(((-sum(payload)) & 255,))
        else:
            self.buf = packet
    def read(self, n):
        b, self.buf = self.buf[:n], self.buf[n:]
        return b
    def close(self):
        self.is_open = False


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.c = Controller(opener=FakePort, ports=lambda: [{"device":"COM9","label":"Fake COM9"}])

    def connect(self):
        self.c.action("/settings", {"port":"COM9","verified":"1","baud":"600"})

    def test_initial_and_guard(self):
        self.assertFalse(self.c.port_open)
        self.assertFalse(self.c.polling)
        with self.assertRaises(ValueError):
            self.c.action("/speed", {"rpm":"1800","confirm":"1"})
        with self.assertRaises(ValueError):
            self.c.action("/settings", {"port":"COM9","verified":"0"})
        self.connect()
        self.assertFalse(self.c.polling)
        self.assertEqual(self.c.uart.writes, [])
        with self.assertRaises(ValueError):
            self.c.action("/speed", {"rpm":"1800","confirm":"1"})

    def test_poll_and_readback(self):
        self.connect()
        self.c.action("/poll", {"on":"1"})
        for _ in FIELDS:
            self.c.poll_one()
        snap = self.c.snapshot()
        self.assertTrue(snap["connected"])
        self.assertEqual(snap["state"], "Stopped")
        self.assertEqual(snap["stats"]["valid"], len(FIELDS))
        self.assertIsNotNone(snap["sample"])
        self.c.action("/disconnect", {})
        self.assertFalse(self.c.snapshot()["connected"])
        self.assertTrue(all(v is None for v in self.c.snapshot()["values"].values()))

    def test_loopback(self):
        self.connect()
        self.assertTrue(self.c.action("/loopback", {"confirm":"1"})["ok"])
        self.assertFalse(self.c.polling)

    def test_local_http(self):
        server = create_server(self.c)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            self.assertIn(b"CompressorLab", urlopen(base + "/").read())
            self.assertFalse(json.load(urlopen(base + "/api"))["port_open"])
            with self.assertRaises(HTTPError) as err:
                urlopen(Request(base + "/clear", method="POST"))
            self.assertEqual(err.exception.code, 403)
            req = Request(base + "/clear", method="POST",
                          headers={"X-CompressorLab-Key":self.c.key})
            self.assertTrue(json.load(urlopen(req))["ok"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == "__main__":
    unittest.main()
