"""CompressorLab desktop host for the existing dashboard (local USB UART only)."""
import argparse
import hmac
import json
import secrets
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from protocol import FIELDS, read_frame, speed_frame, decode, status_text

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    serial = None
    list_ports = None

UI = Path(__file__).resolve().parent / "desktop" / "index.html"
RATES = (600, 1200, 2400, 4800, 9600, 19200, 38400)
TEST_POINTS = (1800, 2400, 3000, 3600, 4500)


def available_ports():
    if list_ports is None:
        return []
    return [{"device": p.device, "label": p.device + " — " + (p.description or "Serial")}
            for p in list_ports.comports()]


def hx(data):
    return " ".join(f"{b:02X}" for b in data)


class Controller:
    def __init__(self, opener=None, ports=None):
        self.lock = threading.RLock()
        self.opener = opener or (serial.Serial if serial else None)
        self.ports = ports or available_ports
        self.settings = dict(port="", baud=600, verified=0, interval=400, timeout=850)
        self.uart = None
        self.polling = False
        self.stats = dict(sent=0, valid=0, timeouts=0, bad=0, errors=0)
        self.logs = []
        self.command = "No speed command sent"
        self.key = secrets.token_hex(24)
        self.boot = time.monotonic()
        self.seq = 0
        self.stopping = threading.Event()
        self.reset_data()

    def reset_data(self):
        self.values = {name: None for _, name in FIELDS}
        self.stamps = self.values.copy()
        self.last_ok = None
        self.pos = 0
        self.sample = None
        self.seq += 1
        self.next_poll = time.monotonic()

    def log(self, kind, data=b"", detail=""):
        self.logs.append([int(time.monotonic() - self.boot), kind, hx(data), detail])
        self.logs = self.logs[-40:]

    @property
    def port_open(self):
        return self.uart is not None and self.uart.is_open

    def close_port(self):
        self.polling = False
        if self.uart is not None:
            try:
                self.uart.close()
            finally:
                self.uart = None
                self.reset_data()
        else:
            self.reset_data()

    def configure(self, q):
        cfg = {"port": q.get("port", ""), **{k: int(q.get(k, self.settings[k]))
               for k in ("baud", "verified", "interval", "timeout")}}
        if cfg["port"] not in [p["device"] for p in self.ports()]:
            raise ValueError("Select an available serial port.")
        if cfg["verified"] != 1:
            raise ValueError("Verify the physical interface for the intended test first.")
        if cfg["baud"] not in RATES or not 150 <= cfg["interval"] <= 5000 or not 300 <= cfg["timeout"] <= 2000:
            raise ValueError("Invalid UART settings.")
        if self.opener is None:
            raise ValueError("Serial runtime unavailable.")
        self.close_port()
        self.settings = cfg
        self.uart = self.opener(port=cfg["port"], baudrate=cfg["baud"], bytesize=8,
                                parity="N", stopbits=1, timeout=0, write_timeout=1,
                                xonxoff=False, rtscts=False, dsrdtr=False)
        self.reset_data()
        self.log("PORT", detail=f"Opened {cfg['port']}; polling paused")
        return {"ok": True, "message": "Connected. Resume polling in Diagnostics when ready."}

    def exchange(self, packet, expected):
        if not self.port_open:
            raise ValueError("Serial port not connected.")
        self.uart.reset_input_buffer()
        self.log("TX", packet)
        self.stats["sent"] += 1
        self.uart.write(packet)
        buf = b""
        received = b""
        deadline = time.monotonic() + self.settings["timeout"] / 1000
        while time.monotonic() < deadline:
            if self.uart.in_waiting:
                chunk = self.uart.read(min(self.uart.in_waiting, 256))
                received = (received + chunk)[-96:]
                buf = (buf + chunk)[-96:]
                while len(buf) >= 5:
                    if buf[0] != 0x5A or sum(buf[:5]) & 255:
                        buf = buf[1:]
                        continue
                    f, buf = buf[:5], buf[5:]
                    v, err = decode(f, expected)
                    self.log("RX", f, err or "OK")
                    if err == "Unexpected response":
                        continue
                    if err:
                        self.stats["errors"] += 1
                        return None, err
                    self.stats["valid"] += 1
                    self.last_ok = time.monotonic()
                    return v, None
            time.sleep(.005)
        if received:
            self.log("RX?", received, "No matching valid response")
            self.stats["bad"] += 1
            return None, "Invalid/unmatched response"
        self.log("TIMEOUT", detail="No data")
        self.stats["timeouts"] += 1
        return None, "No response"

    def failed_io(self, exc):
        self.stats["errors"] += 1
        self.log("ERROR", detail=str(exc))
        try:
            self.close_port()
        except Exception as closing:
            self.log("ERROR", detail=str(closing))

    def poll_one(self):
        code, name = FIELDS[self.pos]
        try:
            v, _ = self.exchange(read_frame(code), code)
        except Exception as exc:
            self.failed_io(exc)
            return
        self.values[name] = v
        self.stamps[name] = time.monotonic() if v is not None else None
        self.pos = (self.pos + 1) % len(FIELDS)
        if self.pos == 0:
            self.seq += 1
            self.sample = self.values.copy()
        self.next_poll = time.monotonic() + self.settings["interval"] / 1000

    def worker(self):
        while not self.stopping.wait(.025):
            with self.lock:
                if self.polling and self.port_open and time.monotonic() >= self.next_poll:
                    self.poll_one()

    def snapshot(self):
        now = time.monotonic()
        age = {k: None if t is None else int(now - t) for k, t in self.stamps.items()}
        stale = max(12, ((self.settings["timeout"] + self.settings["interval"]) * len(FIELDS) * 2) // 1000)
        data = {k: v if age[k] is not None and age[k] <= stale else None for k, v in self.values.items()}
        state, flags = status_text(data["status"])
        return dict(values=data, age=age, state=state, flags=flags, stats=self.stats.copy(),
                    logs=self.logs[:], seq=self.seq, sample=self.sample, polling=self.polling,
                    connected=self.port_open and self.last_ok is not None and now - self.last_ok < stale,
                    port_open=self.port_open, command=self.command, settings=self.settings.copy(),
                    ports=self.ports(), key=self.key, uptime=int(now - self.boot))

    def action(self, route, q):
        if route == "/settings":
            return self.configure(q)
        if route == "/disconnect":
            self.close_port()
            return {"ok": True, "message": "Serial disconnected. No stop command sent."}
        if route == "/clear":
            self.logs.clear()
            for k in self.stats:
                self.stats[k] = 0
            return {"ok": True}
        if route == "/poll":
            enable = q.get("on") == "1"
            if enable and not self.port_open:
                raise ValueError("Connect an adapter first.")
            self.polling = enable
            self.reset_data()
            return {"ok": True}
        if route == "/speed":
            rpm = int(q.get("rpm", "-1"))
            if not self.port_open:
                raise ValueError("Connect an adapter first.")
            if rpm != 0:
                if not 1800 <= rpm <= 4500 or q.get("confirm") != "1":
                    raise ValueError("Confirm speed in permitted range 1800–4500 RPM.")
                status = self.snapshot()
                stamp = self.stamps["status"]
                if not self.polling or self.settings["baud"] != 600 or not status["connected"] or stamp is None or status["values"]["status"] is None or time.monotonic() - stamp > 15:
                    raise ValueError("Fresh inverter status and 600 baud required before starting.")
                if status["state"] not in ("Running", "Stopped") or status["flags"]:
                    raise ValueError("Inverter fault or unknown state; inspect equipment before starting.")
                if rpm not in TEST_POINTS and q.get("custom") != "1":
                    raise ValueError("Verify intermediate speed for this compressor.")
            try:
                v, err = self.exchange(speed_frame(rpm), 0x83)
            except Exception as exc:
                self.failed_io(exc)
                raise ValueError("Serial write/read failed; command outcome unknown.") from exc
            state, flags = status_text(v)
            self.values["status"] = v
            self.stamps["status"] = time.monotonic() if v is not None else None
            self.command = ("STOP" if rpm == 0 else str(rpm) + " RPM") + ": " + (err or ("Reply: " + state + (" / " + ", ".join(flags) if flags else "")))
            self.values["rpm"] = self.stamps["rpm"] = None
            self.pos, self.sample, self.next_poll = 0, None, time.monotonic()
            return {"ack": v, "message": self.command}
        if route == "/loopback":
            if q.get("confirm") != "1" or not self.port_open:
                raise ValueError("Disconnect inverter, connect adapter loopback and confirm.")
            self.polling = False
            self.reset_data()
            packet, result = b"\xaa\x55\x01\x02", b""
            try:
                self.uart.reset_input_buffer()
                self.uart.write(packet)
                deadline = time.monotonic() + self.settings["timeout"] / 1000
                while time.monotonic() < deadline and len(result) < len(packet):
                    if self.uart.in_waiting:
                        result += self.uart.read(min(self.uart.in_waiting, 64))
                    time.sleep(.005)
            except Exception as exc:
                self.failed_io(exc)
                raise ValueError("Loopback failed: " + str(exc)) from exc
            self.log("LOOP TX", packet)
            self.log("LOOP RX", result)
            return {"ok": result == packet, "tx": hx(packet), "rx": hx(result)}
        raise ValueError("Unknown endpoint.")


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True


def create_server(controller):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send_bytes(self, data, mime, status=200):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(data)

        def reply(self, value, status=200):
            self.send_bytes(json.dumps(value).encode(), "application/json; charset=utf-8", status)

        def valid_host(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def do_GET(self):
            if not self.valid_host():
                return self.reply({"error": "Invalid host"}, 403)
            route = urlsplit(self.path).path
            if route == "/":
                return self.send_bytes(UI.read_bytes(), "text/html; charset=utf-8")
            with controller.lock:
                if route == "/api":
                    return self.reply(controller.snapshot())
                if route == "/ports":
                    return self.reply({"ports": controller.ports()})
            return self.reply({"error": "Not found"}, 404)

        def do_POST(self):
            if not self.valid_host() or not hmac.compare_digest(self.headers.get("X-CompressorLab-Key", ""), controller.key):
                return self.reply({"error": "Invalid session"}, 403)
            origin = self.headers.get("Origin")
            if origin and origin != f"http://127.0.0.1:{self.server.server_port}":
                return self.reply({"error": "Invalid origin"}, 403)
            parsed = urlsplit(self.path)
            q = {k: v[-1] for k, v in parse_qs(parsed.query, keep_blank_values=True).items()}
            try:
                with controller.lock:
                    value = controller.action(parsed.path, q)
                return self.reply(value)
            except Exception as exc:
                return self.reply({"error": str(exc)}, 400)

    return LocalServer(("127.0.0.1", 0), Handler)


def run():
    import tkinter as tk
    from tkinter import messagebox, ttk
    controller = Controller()
    server = create_server(controller)
    url = f"http://127.0.0.1:{server.server_port}/"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    threading.Thread(target=controller.worker, daemon=True).start()
    root = tk.Tk()
    root.title("CompressorLab Desktop")
    root.resizable(False, False)
    frame = ttk.Frame(root, padding=18)
    frame.grid()
    ttk.Label(frame, text="CompressorLab Desktop", font=("Segoe UI", 16, "bold")).grid(sticky="w")
    ttk.Label(frame, text="Local USB serial dashboard\nSelect your COM port in Settings.", justify="left").grid(sticky="w", pady=8)
    ttk.Button(frame, text="Open dashboard", command=lambda: webbrowser.open(url)).grid(sticky="ew", pady=(5, 0))

    def close():
        if not messagebox.askyesno("Exit CompressorLab", "Confirm the equipment is safe and stopped independently. Exiting only disconnects the serial link; it does not stop the inverter."):
            return
        controller.stopping.set()
        with controller.lock:
            controller.close_port()
        server.shutdown()
        server.server_close()
        root.destroy()

    ttk.Button(frame, text="Exit application", command=close).grid(sticky="ew", pady=(5, 0))
    root.protocol("WM_DELETE_WINDOW", close)
    root.after(250, lambda: webbrowser.open(url))
    root.mainloop()


def self_test():
    import tkinter
    assert serial is not None, "PySerial not bundled"
    assert "CompressorLab" in UI.read_text(encoding="utf-8")
    assert len(read_frame(0x80)) == 5
    controller = Controller()
    assert not controller.snapshot()["port_open"]
    assert not controller.polling
    server = create_server(controller)
    server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    else:
        run()
