import socket
from typing import Dict, Optional

import psutil


def get_port_processes() -> Dict[int, Dict[Optional[int], str]]:
    ports: Dict[int, Dict[Optional[int], str]] = {}

    for connection in psutil.net_connections(kind="inet"):
        if not connection.laddr:
            continue

        port = connection.laddr.port
        is_tcp_listener = connection.status == psutil.CONN_LISTEN
        is_udp_socket = connection.type == socket.SOCK_DGRAM
        if port == 0 or not (is_tcp_listener or is_udp_socket):
            continue

        pid = connection.pid
        if pid is None:
            name = "unknown (PID unavailable)"
        else:
            try:
                name = psutil.Process(pid).name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                name = "unknown"

        ports.setdefault(port, {})[pid] = name

    return ports


def show_ports(ports: Dict[int, Dict[Optional[int], str]]) -> None:
    if not ports:
        print("No listening TCP or bound UDP ports found.")
        return

    print("PORT  PROGRAM                         PID")
    print("----  ------------------------------  ----")
    for port in sorted(ports):
        for pid, name in sorted(
                ports[port].items(), key=lambda item: (-1 if item[0] is None else item[0])
        ):
            pid_text = "-" if pid is None else str(pid)
            print("{:<5} {:<30} {}".format(port, name, pid_text))


def terminate_port_processes(processes: Dict[Optional[int], str]) -> None:
    for pid, name in processes.items():
        if pid is None:
            print("Cannot terminate {}: its PID is unavailable.".format(name))
            continue

        try:
            process = psutil.Process(pid)
            process.terminate()
            try:
                process.wait(timeout=3)
            except psutil.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
            print("Terminated {} (PID {}).".format(name, pid))
        except psutil.NoSuchProcess:
            print("Process {} has already exited.".format(pid))
        except psutil.AccessDenied:
            print("Permission denied while terminating {} (PID {}).".format(name, pid))
        except psutil.TimeoutExpired:
            print("Process {} did not exit after being killed.".format(pid))


def main() -> None:
    try:
        ports = get_port_processes()
    except psutil.AccessDenied:
        print("Permission denied while reading network connections.")
        return

    show_ports(ports)
    if not ports:
        return

    selection = input("Enter a port to kill (or q to quit): ").strip().lower()
    if selection == "q":
        return

    try:
        port = int(selection)
    except ValueError:
        print("Please enter a valid port number.")
        return

    if port not in ports:
        print("Port {} is not in the list.".format(port))
        return

    terminate_port_processes(ports[port])


if __name__ == "__main__":
    main()
