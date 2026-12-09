# Runisle

Let agents run. Stay in control.

Run Codex in a Colima container with a persistent Docker workspace volume.
On macOS, install Docker CLI and Colima, then put this directory on
your PATH. For VS Code integration, install the `code` shell command and the
Dev Containers extension. Configure VS Code to use the Colima Docker context.

```sh
runisle new 'https://USERNAME:PAT@git.example.com/team/hello-world.git' --name hello-world --vscode
runisle up --name hello-world --vscode
runisle clean --name hello-world
runisle clean --all
```

Omit `--name` on new to use the repository name. Use URL encoding for special
characters in credentials. The PAT is stored inside the workspace volume and
can be used by processes in the workspace. A URL typed literally can appear in
shell history and command arguments can be visible to local processes.

Exiting Codex closes the container and disconnects VS Code. Keep durable
project files and dependencies under `/workspace/repo`. Each up creates a new
container and starts a fresh Codex session with the existing sign-in.

## ESP32

Install Python 3 and Espressif esptool with its RFC 2217 server module in the
host Python environment used by Runisle. Find the USB-to-UART device on macOS
with `ls /dev/cu.*`.

```sh
runisle up --name hello-world --serial /dev/cu.usbserial-0001
```

Inside the workspace, install your project's esptool and serial monitor.
Use `esptool --port "$RUNISLE_SERIAL_URL" flash-id` to check connectivity and
use the same port for flashing or monitoring, one client at a time. Native USB
Serial/JTAG and USB-OTG flashing are outside the USB-to-UART gateway's scope.
