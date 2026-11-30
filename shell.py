import posixpath

from logger import log_event

HOSTNAME = "srv-db01"
KERNEL = "5.15.0-91-generic"
UNAME_A = (
    f"Linux {HOSTNAME} {KERNEL} #101-Ubuntu SMP Tue Nov 14 13:30:08 UTC 2026 "
    "x86_64 x86_64 x86_64 GNU/Linux"
)

DIRS = {
    "/": ["bin", "etc", "home", "root", "tmp", "var"],
    "/bin": ["bash", "cat", "ls"],
    "/etc": ["hostname", "passwd", "os-release"],
    "/home": ["admin"],
    "/home/admin": [],
    "/root": ["notes.txt"],
    "/tmp": [],
    "/var": ["log", "www"],
}

FILES = {
    "/etc/hostname": HOSTNAME,
    "/etc/os-release": 'NAME="Ubuntu"\nVERSION="24.04.5 LTS (Noble Numbat)"',
    "/etc/passwd": (
        "root:x:0:0:root:/root:/bin/bash\n"
        "daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin\n"
        "admin:x:1000:1000:admin:/home/admin:/bin/bash"
    ),
    "/root/notes.txt": "lmfao u dumb",
}


def _send(conn, text):
    conn.sendall(text.replace("\n", "\r\n").encode() + b"\r\n")


def _resolve(cwd, path):
    if not path.startswith("/"):
        path = posixpath.join(cwd, path)
    return posixpath.normpath(path)


def _prompt(username, cwd):
    shown = "~" if cwd == "/root" else cwd
    sign = "#" if username == "root" else "$"
    return f"{username}@{HOSTNAME}:{shown}{sign} "


def _execute(cmd, args, username, cwd):
    if cmd == "whoami":
        return username, cwd
    if cmd == "pwd":
        return cwd, cwd
    if cmd == "hostname":
        return HOSTNAME, cwd
    if cmd == "id":
        uid = 0 if username == "root" else 1000
        return f"uid={uid}({username}) gid={uid}({username}) groups={uid}({username})", cwd
    if cmd == "uname":
        if "-a" in args:
            return UNAME_A, cwd
        if "-r" in args:
            return KERNEL, cwd
        return "Linux", cwd
    if cmd == "echo":
        return " ".join(args), cwd
    if cmd == "ls":
        target = _resolve(cwd, args[-1]) if args and not args[-1].startswith("-") else cwd
        if target in DIRS:
            return "  ".join(DIRS[target]), cwd
        if target in FILES:
            return posixpath.basename(target), cwd
        return f"ls: cannot access '{target}': No such file or directory", cwd
    if cmd == "cd":
        target = _resolve(cwd, args[0]) if args else "/root"
        if target in DIRS:
            return "", target
        return f"bash: cd: {args[0]}: No such file or directory", cwd
    if cmd == "cat":
        if not args:
            return "", cwd
        target = _resolve(cwd, args[0])
        if target in FILES:
            return FILES[target], cwd
        if target in DIRS:
            return f"cat: {args[0]}: Is a directory", cwd
        return f"cat: {args[0]}: No such file or directory", cwd
    return f"bash: {cmd}: command not found", cwd


def run_shell(conn, ip, username, read_line):
    cwd = "/root" if username == "root" else "/home/admin"
    _send(conn, f"Welcome to Ubuntu 24.04.5 LTS ({KERNEL} x86_64)\n")

    while True:
        conn.sendall(_prompt(username, cwd).encode())
        line = read_line(conn, echo=True).strip()
        if not line:
            continue

        log_event(ip, username, None, event="command", extra={"command": line})

        parts = line.split()
        cmd, args = parts[0], parts[1:]
        if cmd in ("exit", "logout"):
            _send(conn, "logout")
            return

        output, cwd = _execute(cmd, args, username, cwd)
        if output:
            _send(conn, output)