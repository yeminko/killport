#!/usr/bin/env python3

import socket
from typing import Iterable, List

import psutil

from models import PortInfo, ProcessInfo


def get_port_processes() -> List[PortInfo]:
    port_info_by_port: dict[int, PortInfo] = {}

    for connection in psutil.net_connections(kind="inet"):
        if not connection.laddr:
            continue

        port = connection.laddr.port
        is_tcp_listener = connection.status == psutil.CONN_LISTEN
        is_udp_socket = connection.type == socket.SOCK_DGRAM
        if port == 0 or not (is_tcp_listener or is_udp_socket):
            continue
        protocol = "TCP" if is_tcp_listener else "UDP"

        pid = connection.pid

        if pid is None:
            name = "unknown (PID unavailable)"
        else:
            try:
                name = psutil.Process(pid).name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                name = "unknown"

        port_info = port_info_by_port.get(port)
        if port_info is None:
            port_info = PortInfo(port=port)
            port_info_by_port[port] = port_info

        process_info = next(
            (
                process
                for process in port_info.processes
                if process.pid == pid and process.protocol == protocol
            ),
            None,
        )

        if process_info is None:
            port_info.processes.append(
                ProcessInfo(pid=pid, name=name, protocol=protocol)
            )
        else:
            process_info.name = name

    return list(port_info_by_port.values())


def show_ports(ports: List[PortInfo]) -> None:
    if not ports:
        print("No listening TCP or bound UDP ports found.")
        return

    print("PORT  PROTOCOL  PROGRAM                         PID")
    print("----  --------  ------------------------------  ----")
    for port_info in sorted(ports, key=lambda item: item.port):
        for process_info in sorted(
            port_info.processes,
            key=lambda process: -1 if process.pid is None else process.pid
        ):
            pid = process_info.pid
            pid_text = "-" if pid is None else str(pid)
            print("{:<5} {:<8}  {:<30} {}".format(
                port_info.port, process_info.protocol, process_info.name, pid_text))


def terminate_port_processes(processes: Iterable[ProcessInfo]) -> None:
    for process_info in processes:
        pid = process_info.pid
        name = process_info.name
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
        print("Permission denied. Try running with sudo.")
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

    port_info = next((item for item in ports if item.port == port), None)
    if port_info is None:
        print("Port {} is not in the list.".format(port))
        return

    terminate_port_processes(port_info.processes)


if __name__ == "__main__":
    main()
