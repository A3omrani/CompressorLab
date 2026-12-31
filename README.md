# CompressorLab

CompressorLab is a personal laboratory tool for monitoring and controlling the Embraco CF05D variable-speed compressor inverter. It is independent of any employer.

**[Download the Windows preview](https://github.com/A3omrani/CompressorLab/actions/workflows/desktop-windows.yml?query=branch%3Adesktop-windows+is%3Asuccess)** · [Windows setup and troubleshooting](https://github.com/A3omrani/CompressorLab/blob/desktop-windows/DESKTOP.md) · [ESP32 setup](#esp32-setup)

| Edition | Connection | Where to start |
| --- | --- | --- |
| Windows Desktop preview | PC → compatible isolated USB–UART interface → CF05D | [Windows source](https://github.com/A3omrani/CompressorLab/tree/desktop-windows) |
| ESP32 V0.3 | Browser → local Wi-Fi → ESP32 → suitable UART interface → CF05D | [ESP32 source](https://github.com/A3omrani/CompressorLab/tree/main) |

This branch contains the Windows host in `desktop_app.py` and its dashboard in `desktop/index.html`. The root `main.py` and `index.html` belong to the ESP32 edition. Both use the native CF05D serial protocol at 600 baud, 8N1. Neither edition implements Modbus or an XWEB gateway.

## Windows quick start

1. Sign in to GitHub. Open the [latest successful Windows build](https://github.com/A3omrani/CompressorLab/actions/workflows/desktop-windows.yml?query=branch%3Adesktop-windows+is%3Asuccess), select the newest run and download **CompressorLab-Windows-x64** under **Artifacts**.
2. Extract `CompressorLab.exe` and double-click it. The launcher opens the dashboard in your default browser on this PC. Python, ESP32, Wi-Fi and internet access are unnecessary at runtime. Windows may need the adapter's virtual COM port driver.
3. You can inspect the dashboard without connecting hardware. Before connecting a COM port, follow the [interface checks and loopback procedure](https://github.com/A3omrani/CompressorLab/blob/desktop-windows/DESKTOP.md). Polling starts paused after connection.

> **Laboratory use only.** Keep an independent means of stopping the equipment. Closing the dashboard, exiting the app or disconnecting USB does not issue a stop command. The displayed RPM is the inverter's configured setpoint, not measured shaft speed.

## Windows Desktop preview

[![CompressorLab Desktop dashboard in dark mode](screenshots/hd/windows-dashboard-dark.png)](screenshots/hd/windows-dashboard-dark.png)

*Simulated readings and serial traffic. [View all 16 screenshots](#screenshots) in both themes.*

## Features

- RPM slider and numeric input, explicit start/apply and stop requests.
- Readback of configured speed, inverter temperature, power, DC bus voltage, power limitation, starting trials and operating status.
- Live trends and browser-side CSV recording (up to 3,600 samples).
- UART diagnostics, checksum validation, and loopback testing.
- Dark and light themes with local web assets. The ESP32 edition includes Wi-Fi AP, GPIO and polarity settings. Desktop uses a Windows COM port and requires hardware polarity configuration.

## Screenshots

Each screenshot opens at full resolution (2,400 pixels wide). Both editions were rendered in Chromium with simulated readings, port details and serial logs. These examples do not represent hardware tests.

### Windows Desktop

| Dark | Light |
| :---: | :---: |
| [![Windows Desktop Dashboard in dark mode](screenshots/hd/windows-dashboard-dark.png)](screenshots/hd/windows-dashboard-dark.png)<br>Dashboard | [![Windows Desktop Dashboard in light mode](screenshots/hd/windows-dashboard-light.png)](screenshots/hd/windows-dashboard-light.png)<br>Dashboard |
| [![Windows Desktop Trends and CSV in dark mode](screenshots/hd/windows-trends-dark.png)](screenshots/hd/windows-trends-dark.png)<br>Trends and CSV | [![Windows Desktop Trends and CSV in light mode](screenshots/hd/windows-trends-light.png)](screenshots/hd/windows-trends-light.png)<br>Trends and CSV |
| [![Windows Desktop Diagnostics in dark mode](screenshots/hd/windows-diagnostics-dark.png)](screenshots/hd/windows-diagnostics-dark.png)<br>Diagnostics | [![Windows Desktop Diagnostics in light mode](screenshots/hd/windows-diagnostics-light.png)](screenshots/hd/windows-diagnostics-light.png)<br>Diagnostics |
| [![Windows Desktop Settings in dark mode](screenshots/hd/windows-settings-dark.png)](screenshots/hd/windows-settings-dark.png)<br>Settings | [![Windows Desktop Settings in light mode](screenshots/hd/windows-settings-light.png)](screenshots/hd/windows-settings-light.png)<br>Settings |

### ESP32 V0.3

| Dark | Light |
| :---: | :---: |
| [![ESP32 V0.3 Dashboard in dark mode](screenshots/hd/esp32-dashboard-dark.png)](screenshots/hd/esp32-dashboard-dark.png)<br>Dashboard | [![ESP32 V0.3 Dashboard in light mode](screenshots/hd/esp32-dashboard-light.png)](screenshots/hd/esp32-dashboard-light.png)<br>Dashboard |
| [![ESP32 V0.3 Trends and CSV in dark mode](screenshots/hd/esp32-trends-dark.png)](screenshots/hd/esp32-trends-dark.png)<br>Trends and CSV | [![ESP32 V0.3 Trends and CSV in light mode](screenshots/hd/esp32-trends-light.png)](screenshots/hd/esp32-trends-light.png)<br>Trends and CSV |
| [![ESP32 V0.3 Diagnostics in dark mode](screenshots/hd/esp32-diagnostics-dark.png)](screenshots/hd/esp32-diagnostics-dark.png)<br>Diagnostics | [![ESP32 V0.3 Diagnostics in light mode](screenshots/hd/esp32-diagnostics-light.png)](screenshots/hd/esp32-diagnostics-light.png)<br>Diagnostics |
| [![ESP32 V0.3 Settings in dark mode](screenshots/hd/esp32-settings-dark.png)](screenshots/hd/esp32-settings-dark.png)<br>Settings | [![ESP32 V0.3 Settings in light mode](screenshots/hd/esp32-settings-light.png)](screenshots/hd/esp32-settings-light.png)<br>Settings |

## ESP32 setup

- ESP32-WROOM-class board (ESP32-D0WD-V3, 4 MB flash), MicroPython 1.29.0.
- Default UART2: GPIO17 TX, GPIO16 RX, 600 baud, 8N1.
- Suitable electrical interface for the CF05D is required: **do not directly connect the 3.3 V GPIO output to the inverter input as a compliant interface.** Verify polarity, isolation, connector numbering and output pull-up according to the manufacturer's specifications. Disconnect mains before wiring.
- Python and `mpremote` on the host. Arduino IDE is not required.

### Flash the project files to the ESP32

With MicroPython already installed, run `python -m pip install mpremote`. For ESP32 deployment from Windows only, execute `install.cmd COM18` (replace COM18 with your port), or use:

```sh
python -m mpremote connect COM18 fs cp protocol.py :protocol.py
python -m mpremote connect COM18 fs cp main.py :main.py
python -m mpremote connect COM18 fs cp index.html :index.html
python -m mpremote connect COM18 reset
```

Connect to Wi-Fi `NIDEC-Test` (lab default password `12345678`), then open `http://192.168.4.1`. Use only in a controlled laboratory network. Change the default AP password in `main.py` before broader use.

## ESP32 validation and limitations

V0.3 was reported working without issues by the project owner on the ESP32 setup. Full inverter/hardware validation and certification are not established. Speed readback is the commanded setpoint, not measured shaft speed. This prototype is not a safety controller or emergency stop and is not intended for unattended use. Confirm allowed speeds and operating conditions for the specific compressor and firmware. See [detailed setup and limitations](README.txt).

Protocol reference: [Embraco CF05D Inverter Product Manual](https://www.embraco.com/wp-content/uploads/2025/11/cf05d-product-manual.pdf), May 2020, pp. 29–34 (manual not redistributed here).

## Windows validation

[Build 1](https://github.com/A3omrani/CompressorLab/actions/runs/52923234944) passed four host tests using a simulated serial port and a packaged EXE self-test. Real USB adapter and inverter operation, the complete browser workflow and operation on a clean Windows PC still require validation. See the [desktop guide](https://github.com/A3omrani/CompressorLab/blob/desktop-windows/DESKTOP.md) for test coverage and limitations.

No software license has been selected yet.
