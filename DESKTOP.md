# CompressorLab Desktop — Windows preview

This branch preserves the existing ESP32 version and reuses its dashboard and CF05D protocol in a Windows desktop host. The launcher opens the unchanged-style dashboard in the existing default browser over 127.0.0.1 only. No ESP32, Wi-Fi, Python installation or internet is needed at runtime. Windows may require the FTDI VCP driver for the actual USB adapter.

## Portable build (Windows 10/11 x64 target)
Download the CompressorLab-Windows-x64 artifact from the successful GitHub Actions run. Extract CompressorLab.exe and double-click it. No administrator access or installer is intended. The EXE is unsigned; verify the source and build hash before running it.

1. With the inverter disconnected, verify the adapter's physical signal levels, inversion, isolation, output pull-up and pinout against the inverter manual. Use a properly rated interface.
2. Select the COM port in Settings, confirm the verified interface and Connect / Apply.
3. Polling is paused by default after connecting. For disconnected hardware tests, use Diagnostics → UART loopback. For validated inverter connections, explicitly resume polling.
4. Existing start/apply confirmations and fresh-status checks remain; starts are additionally blocked on reported fault bits or unknown state. Readback is a commanded setpoint, not measured shaft speed.
5. Export CSV before closing. Close the launcher after independently stopping the equipment; exit/disconnect does not send a stop command.

Physical TX/RX inversion is determined by the adapter hardware and its configuration (e.g. FTDI EEPROM), not the Windows COM API. This preview does not program EEPROM or claim that a particular adapter is electrically safe. It cannot replace a safety disconnect. No automatic start, simulation or reconnect.

## Build from source
On Windows x64 with Python 3.12:
```powershell
python -m pip install -r requirements-desktop.txt
python -m unittest -v test_desktop
python -m PyInstaller --noconfirm --clean --onefile --windowed --name CompressorLab --add-data "desktop/index.html;desktop" desktop_app.py
```
The build is in dist/CompressorLab.exe. The workflow tests the Python host with a mock serial port and checks the bundled EXE's imports and resources. Hardware validation and execution on a clean Windows PC still need to be done.
