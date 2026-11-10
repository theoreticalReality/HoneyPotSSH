import socket
import threading
from logger import log_event

HOST = "0.0.0.0"
PORT = 6023
BANNER = "SSH-2.0-OpenSSH_7.4\r\n"
MAX_ATTEMPTS = 3
TIMEOUT = 60 # secunde

def read_line(conn, echo = True):
    buf = b""
    while True:
        ch = conn.recv(1)
        if not ch:
            raise ConnectionError("Client disconnected")

        if ch == b"\xff":  # IAC (Interpret As Command)
            conn.recv(2)  # Skip the next two bytes (command and option)
            continue
        if ch in (b"\r", b"\n"):
            if echo:
                conn.sendall(b"\r\n")
            else:
                conn.sendall(b"\r\n")

            conn.settimeout(0.05)
            try:
                conn.recv(1)
            except (socket.timeout, OSError):
                pass
            conn.settimeout(TIMEOUT)
            return buf.decode("utf-8", errors = "replace")
        if ch in (b"\x7f", b"\x08"):
            if buf:
                buf = buf[:-1]
                if echo:
                    conn.sendall(b"\b \b")
            continue
        buf += ch
        if echo:
            conn.sendall(ch)

def handle_client(conn, addr):
    ip = addr[0]
    conn.settimeout(TIMEOUT)
    try:
        conn.sendall(BANNER.encode())
        for _ in range(MAX_ATTEMPTS):
            conn.sendall(b"login: ")
            username = read_line(conn, echo = True)
            conn.sendall(b"Password: ")
            password = read_line(conn, echo = False)

            log_event(ip, username, password)

            print(f"[+] {ip} -> {username!r} / {password!r}")
            # Simulate authentication failure
            conn.sendall(b"Authentication failed.\r\n\r\n")
    except (ConnectionError, socket.timeout, OSError):
        pass
    finally:
        conn.close()

def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(50)
    print(f"[*] Listening on {HOST}:{PORT} ...")

    try:
        while True:
            conn, addr = srv.accept()
            threading.Thread(target = handle_client, args = (conn, addr), daemon = True).start()
    except KeyboardInterrupt:
        print("\n[*] Shutting down...")
    finally:
        srv.close()

if __name__ == "__main__":
    main()