# Connect a USB serial device

[Quick start](../README.md#quick-start) · [CLI reference](cli.md)

Read a device log, use a serial console or program a compatible board from a Linux workspace. You'll need **Python 3.10 or later on your Mac**. Runisle reuses compatible pySerial and esptool packages or installs them in a private environment under `~/.local/share/runisle`.

## Start with a device

Plug the board into your Mac. In a Mac terminal, create a workspace with serial support.

```sh
runisle new --name bench --serial
```

For an existing workspace, use `runisle open bench --serial`. If it's already running, [attach the device from another terminal](#manage-a-running-connection).

Runisle selects a single USB serial interface automatically. If several appear, choose one by number. If none appear, the workspace opens disconnected.

Check the USB ID and serial number. Both ESP32 sockets can appear as `cu.usbmodem*`. Espressif USB Serial/JTAG uses `303A:1001`. WCH UART adapters include `1A86:55D3`. To skip the picker, use `runisle open bench --serial /dev/cu.usbmodem2101` with your own port.

## Read the serial console

Inside the workspace, use `runisle-serial` from a shell or ask your coding agent to run it. The first two commands show the connection and URL without opening the board. **Opening a serial client can reset the board.**

```sh
runisle-serial status
runisle-serial url
runisle-serial monitor --baud 115200
```

The monitor defaults to 115200 baud. Press **Ctrl+]** to exit. Close the monitor before using another client.

## Manage a running connection

In a second **Mac terminal**, use these commands while the workspace is running. You can attach even if you started without `--serial`. Attachment returns immediately. Repeat it to switch devices.

| Command | Action |
| --- | --- |
| `runisle serial list` | List USB serial interfaces on your Mac. |
| `runisle serial attach bench` | Select a device for the running workspace. |
| `runisle serial status bench` | Show the current connection. |
| `runisle serial attach bench /dev/cu.usbmodem2101` | Switch to a specific port. Substitute your device path. |
| `runisle serial detach bench` | Release the connection. |

## Check an ESP32 or upload firmware

Inside the workspace, run `runisle-serial check` to reset an ESP32 and read its flash ID without writing firmware. The equivalent direct command is `runisle-serial exec esptool flash-id`.

To upload firmware from a PlatformIO project with PlatformIO installed, confirm the board and port first. Then run this in the workspace.

```sh
runisle-serial exec pio run -t upload
```

Runisle forwards native USB control signals. For direct esptool commands on Espressif USB Serial/JTAG it selects `--before usb-reset`. Explicit port or reset options take precedence. UART uses Espressif's standard UART reset handling. PlatformIO receives the upload port. If the project needs native USB reset, replace the default reset in its esptool upload flags with `--before usb-reset`.

## Reconnect or switch boards

Each connected workspace has one loopback RFC 2217 gateway and accepts one client at a time. Detach or exit to stop it.

- **Replugging a device.** The monitor waits for a matching device. Runisle can follow a changed path when the vendor ID, product ID and USB serial number uniquely identify the board. If Runisle detects an unplug without a unique identity, attach again explicitly.
- **Switching devices.** Run `runisle serial attach bench` on your Mac to select a different board or socket. Switching ends the old monitor. Runisle never restarts uploads or replays commands. Check board state before retrying an interrupted flash.
- **Using the current port.** When connected at startup, Runisle sets `RUNISLE_SERIAL_URL`, `ESPTOOL_PORT` and `PLATFORMIO_UPLOAD_PORT`. Attaching later can't change an existing shell's environment. Use `runisle-serial exec` or `--port "$(runisle-serial url)"` for the current endpoint.

## Troubleshooting

- **Missing helper.** The workspace image includes `runisle-serial`. Exit older sessions and reopen them with the updated Runisle version.
- **Unreachable gateway.** Check Colima connectivity to `host.docker.internal`. Run `runisle serial status bench` on your Mac. A busy port or permission error may only appear after a connection attempt.
- **No ESP32 response or only zero bytes.** Seeing the adapter alone doesn't confirm communication with the chip. Check the socket, cable and power, and close other clients. Hold BOOT, tap RESET and release BOOT before retrying.
