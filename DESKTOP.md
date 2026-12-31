# CompressorLab Desktop for Windows x64

This preview uses a local USB serial adapter and the CF05D protocol in [protocol.py](protocol.py). The launcher serves the [dashboard](desktop/index.html) on a dynamically assigned port on `127.0.0.1`. The ESP32 installation steps and `install.cmd` do not apply.

## Download and run

1. Sign in to GitHub and open [successful Windows builds](https://github.com/A3omrani/CompressorLab/actions/workflows/desktop-windows.yml?query=branch%3Adesktop-windows+is%3Asuccess). Choose the newest completed run with an available **CompressorLab-Windows-x64** artifact. [GitHub artifacts expire](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts).
2. Download the ZIP, extract **CompressorLab.exe** and run it. The EXE is unsigned. To check the extracted file, compare `Get-FileHash .\CompressorLab.exe -Algorithm SHA256` in PowerShell with the hash in that run's **Smoke test packaged executable** log.
3. Keep the launcher open. If the browser does not open automatically, click **Open dashboard**. Use one dashboard tab per session.

Target systems are Windows 10/11 x64 with a modern default browser. The executable bundles Python and PySerial. No ESP32, Python installation or internet connection is required to run it. A USB serial driver may be required for Windows to expose a COM port.

## First test with the inverter disconnected

- Inspect the adapter's own pinout and voltage configuration. For a loopback test only, isolate the adapter completely from the inverter and link its TX to RX as specified by its manufacturer. Use matching TX/RX polarity.
- In **Settings**, choose the adapter's COM port and **600 baud**. Defaults are 8N1, no flow control, 400 ms between queries and an 850 ms response timeout. Choose **Verified for intended test** only after checking the test setup, then **Connect / Apply**. This confirmation is manual. The application cannot measure the wiring.
- In **Diagnostics**, select **UART loopback test**. A pass means the adapter echoed `AA 55 01 02`. It does not validate polarity against the inverter, isolation or safe operating voltages. Disconnect the adapter and remove the loopback link before any inverter connection.

## Using a verified interface

Follow the [CF05D manual, section 4, figures 4.5–4.6](https://www.embraco.com/wp-content/uploads/2025/11/cf05d-product-manual.pdf#page=31). Before wiring, isolate mains power and follow the manufacturer's discharge and safety procedures. Verify the CN204 pinout, interface isolation rating, signal levels, TX/RX polarity and open-collector pull-up. Do not use You Control simultaneously. Desktop does not program FTDI EEPROM or change electrical polarity. A 5 V label alone does not establish compatibility.

1. With the verified interface ready, select **Connect / Apply**. In **Diagnostics**, choose **Resume polling** to read the seven fields. No speed command is sent on launch or connection.
2. Check status and the serial log. **Start / Apply** requires explicit confirmation, active polling, 600 baud and a valid recent status without fault flags. The UI accepts 1800–4500 RPM. Verify each speed for the specific compressor and firmware. A reply confirms neither mechanical rotation nor stoppage.
3. **Trends & CSV** displays the last 120 completed scans. Select **Start recording** to capture up to 3,600 rows. Readings are sequential. Missing values stay blank. Requested RPM is the panel input. Export before refreshing or closing the tab.
4. **Stop** requests zero RPM. Use independent safety controls and verify stoppage before disconnecting. Closing a tab leaves the launcher running. Disconnecting or exiting does not send Stop. There is no automatic reconnect or watchdog stop.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| No port appears | Check Windows Device Manager and the adapter driver, then select **Refresh ports**. |
| Port busy | Close other serial tools or another launcher using that COM port. |
| Connected but no readings | Check **Resume polling**, then inspect timeouts and RX frames. Verify the interface before changing wiring. |
| Link lost | Ensure the equipment is safe independently, reconnect manually and resume polling. |

## Validation and development

[Build 1](https://github.com/A3omrani/CompressorLab/actions/runs/52923234944) passed [four automated tests](test_desktop.py) and the bundled EXE self-test. The tests cover disconnected startup, basic command guards, simulated polling, loopback and local HTTP handling. The self-test checks imports, bundled assets and local server creation. Real hardware, full browser interaction and clean-PC operation remain unverified.

## Build from source
On Windows x64 with Python 3.12:
```powershell
python -m pip install -r requirements-desktop.txt
python -m unittest -v test_desktop
python -m PyInstaller --noconfirm --clean --onefile --windowed --name CompressorLab --add-data "desktop/index.html;desktop" desktop_app.py
```
The output is `dist/CompressorLab.exe`. See the [automated Windows build](.github/workflows/desktop-windows.yml) for packaging and smoke testing.
