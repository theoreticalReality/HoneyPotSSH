import socket
import paramiko
import threading
from logger import log_event
from shell import run_shell

HOST = "0.0.0.0"
PORT = 6023
BANNER = "SSH-2.0-OpenSSH_7.4"
HOST_KEY = paramiko.RSAKey(filename="host_rsa")
TIMEOUT = 120
ACCEPTED = {("root", "root"), ("admin", "admin"), ("root", "123456")}

class Server(paramiko.ServerInterface):
    def __init__(self, ip):
        self.username = None
        self.ip = ip
        self.event = threading.Event()

    def get_banner(self):
        return ("", "")

    def check_channel_request(self, kind, chanid):
        if kind == "session":
            return paramiko.OPEN_SUCCEEDED
        return paramiko.OPEN_FAILED_ADMINISTRATIVELY_PROHIBITED

    def get_allowed_auths(self, username):
        return "password"

    def check_auth_password(self, username, password):
        log_event(self.ip, username, password)
        if (username, password) in ACCEPTED:
            self.username = username
            return paramiko.AUTH_SUCCESSFUL
        return paramiko.AUTH_FAILED

    def check_auth_publickey(self, username, key):
        log_event(self.ip, username, None, event="pubkey_attempt",
                  extra={"key_type": key.get_name(),
                         "fingerprint": key.get_fingerprint().hex()})
        return paramiko.AUTH_FAILED

    def check_channel_pty_request(self, channel, term, width, height, pw, ph, modes):
        return True

    def check_channel_shell_request(self, channel):
        self.event.set()
        return True

def read_line(chan, echo=True):
    buf = b""
    while True:
        ch = chan.recv(1)
        if not ch or ch == b"\x04":
            raise EOFError("Client disconnected")
        if ch in (b"\r", b"\n"):
            chan.sendall(b"\r\n")
            return buf.decode("utf-8", errors="replace")
        if ch in (b"\x7f", b"\x08"):
            if buf:
                buf = buf[:-1]
                if echo:
                    chan.sendall(b"\b \b")
            continue
        if ch < b" ":
            continue
        buf += ch
        if echo:
            chan.sendall(ch)

def handle_client(conn, addr):
    ip = addr[0]
    transport = paramiko.Transport(conn)
    transport.local_version = BANNER
    transport.add_server_key(HOST_KEY)
    server = Server(ip)
    try:
        transport.start_server(server=server)
        channel = transport.accept(30)
        if channel is None:
            return
        if not server.event.wait(10):
            return
        channel.settimeout(TIMEOUT)
        run_shell(channel, ip, server.username, read_line)
    except (paramiko.SSHException, EOFError, OSError):
        pass
    finally:
        transport.close()


def main():
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORT))
    srv.listen(50)
    print(f"[*] Listening on {HOST}:{PORT} ...")

    try:
        while True:
            conn, addr = srv.accept()
            threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
    except KeyboardInterrupt:
        print("\n[*] Shutting down...")
    finally:
        srv.close()


if __name__ == "__main__":
    main()


# ssh-keygen -R "[localhost]:6023"

