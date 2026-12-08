import posixpath
import shlex

from logger import log_event

HOSTNAME = "srv-db01"
KERNEL = "6.8.0-87-generic"
UNAME_A = (
    f"Linux {HOSTNAME} {KERNEL} #101-Ubuntu SMP Tue Nov 14 13:30:08 UTC 2026 "
    "x86_64 x86_64 x86_64 GNU/Linux"
)

MAX_FILES = 200
MAX_FILE_SIZE = 64 * 1024

DIRS = {
    "/", "/bin", "/etc", "/home", "/home/admin", "/root", "/tmp", "/var", "/var/log", "/var/www",
}

FILES = {
    "/bin/bash":"\x7fELF", "/bin/cat":"\x7fELF", "/bin/ls":"\x7fELF",
    "/etc/hostname": HOSTNAME,
    "/etc/os-release": 'NAME="Ubuntu"\nVERSION="24.04.5 LTS (Noble Numbat)"',
    "/etc/passwd": (
        "root:x:0:0:root:/root:/bin/bash\n"
        "daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin\n"
        "admin:x:1000:1000:admin:/home/admin:/bin/bash"
    ),
    "/root/notes.txt": "nimic lmao",
}

class FS:
    def __init__(self):
        self.dirs = DIRS
        self.files = FILES

    def exists(self, path):
        return path in self.dirs or path in self.files

    def isdir(self, path):
        return path in self.dirs

    def listdir(self, path):
        paths = self.dirs | set(self.files)
        return sorted(
            posixpath.basename(p) for p in paths
            if p != "/" and posixpath.dirname(p) == path
        )

    def children(self, path):
        prefix = path.rstrip("/") + "/"
        return [d for d in self.dirs | set(self.files) if d.startswith(prefix)]

class Session:
    def __init__(self, conn, ip, username, read_line):
        self.conn, self.ip, self.username = conn, ip, username
        self.read_line = read_line
        self.fs = FS()
        self.cwd = "/root" if username == "root" else "/home/admin"

    def resolve(self, path):
        if "path" == "~":
            path = "/root" if self.username == "root"  else "/home/admin"
        if not path.startswith("/"):
            path = posixpath.join(self.cwd, path)
        return posixpath.normpath(path)

    def can_write(self, path):
        if self.username == "root":
            return True
        return path.startswith("/home/admin") or path == "/tmp" or path.startswith("/tmp")

    def write_file(self, path, content, append = False):
        parent = posixpath.dirname(path)
        if parent not in self.fs.dirs:
            return "No such file or directory"
        if path in self.fs.dirs:
            return "Is a directory"
        if not self.can_write(path):
            return "Permission denied"
        if path not in self.fs.files and len(self.fs.files) >= MAX_FILES:
            return "No space left on device"
        old = self.fs.files.get(path, "") if append else ""
        self.fs.files[path] = (old + content) [:MAX_FILE_SIZE]
        log_event(self.ip, self.username, None, event="file_write", extra={"path": path, "append": append, "content": content[:4096]})
        return None


def _send(conn, text):
    conn.sendall(text.replace("\n", "\r\n").encode() + b"\r\n")

def _prompt(sess):
    home = "/root" if sess.username == "root" else "/home/admin"
    shown = "~" if sess.cwd == home else sess.cwd
    if sess.cwd.startswith(home + "/"):
        shown = "~" + sess.cwd[len(home):]
    sign = "#" if sess.username == "root" else "$"
    return f"{sess.username}@{HOSTNAME}:{shown}{sign} "

def _ls(sess, args):
    flags = "".join(a[1:] for a in args if a.startswith("-"))
    paths = [a for a in args if not a.startswith("-")] or ["."]
    fs, out = sess.fs, []
    for p in paths:
        t = sess.resolve(p)
        if not fs.exists(t):
            out.append(f"ls: cannot access '{p}': No such file or directory")
            continue
        names = fs.listdir(t) if fs.isdir(t) else [posixpath.basename(t)]
        if "a" not in flags:
            names = [n for n in names if not n.startswith(".")]
        if "l" not in flags:
            out.append("  ".join(names))
            continue
        owner = "root" if t.startswith("/root") or t in ("/", "/etc", "/bin", "/var") else sess.username
        for n in names:
            full = t if not fs.isdir(t) else posixpath.join(t, n)
            if fs.isdir(full):
                out.append(f"drwxr-xr-x 2 {owner} {owner} 4096 Nov 14 13:30 {n}")
            else:
                out.append(f"-rw-r--r-- 1 {owner} {owner} {len(fs.files[full]):>4} Nov 14 13:30 {n}")
    return "\n".join(out)

def _mkdir(sess, args):
    parents = "-p" in args
    out = []
    for a in [x for x in args if not x.startswith("-")]:
        t = sess.resolve(a)
        if sess.fs.exists(t):
            if not parents:
                out.append(f"mkdir: cannot create directory '{a}': File exists")
            continue
        parent = posixpath.dirname(t)
        if parent not in sess.fs.dirs and not parents:
            out.append(f"mkdir: cannot create directory '{a}': No such file or directory")
            continue
        if not sess.can_write(t):
            out.append(f"mkdir: cannot create directory '{a}': Permission denied")
            continue
        # -p creeaza si directoarele intermediare
        cur = ""
        for part in [p for p in t.split("/") if p]:
            cur += "/" + part
            sess.fs.dirs.add(cur)
        log_event(sess.ip, sess.username, None, event="mkdir", extra={"path": t})
    return "\n".join(out) or ""

def _touch(sess, args):
    out = []
    for a in [x for x in args if not x.startswith("-")]:
        t = sess.resolve(a)
        if sess.fs.exists(t):
            continue
        err = sess.write_file(t, "")
        if err:
            out.append(f"touch: cannot touch '{a}': {err}")
    if not args:
        return "touch: missing file operand\nTry 'touch --help' for more information."
    return "\n".join(out)


def _cat(sess, args):
    out = []
    for a in [x for x in args if not x.startswith("-")]:
        t = sess.resolve(a)
        if t in sess.fs.files:
            out.append(sess.fs.files[t])
        elif t in sess.fs.dirs:
            out.append(f"cat: {a}: Is a directory")
        else:
            out.append(f"cat: {a}: No such file or directory")
    return "\n".join(out)


def _rm(sess, args):
    flags = "".join(a[1:] for a in args if a.startswith("-"))
    out = []
    for a in [x for x in args if not x.startswith("-")]:
        t = sess.resolve(a)
        if t == "/" or not sess.fs.exists(t):
            if "f" not in flags:
                out.append(f"rm: cannot remove '{a}': No such file or directory")
            continue
        if not sess.can_write(t):
            out.append(f"rm: cannot remove '{a}': Permission denied")
            continue
        if t in sess.fs.dirs:
            if "r" not in flags and "R" not in flags:
                out.append(f"rm: cannot remove '{a}': Is a directory")
                continue
            for c in sess.fs.children(t):
                sess.fs.dirs.discard(c)
                sess.fs.files.pop(c, None)
            sess.fs.dirs.discard(t)
        else:
            del sess.fs.files[t]
        log_event(sess.ip, sess.username, None, event="rm", extra={"path": t})
    return "\n".join(out)


def _rmdir(sess, args):
    out = []
    for a in args:
        t = sess.resolve(a)
        if t not in sess.fs.dirs:
            out.append(f"rmdir: failed to remove '{a}': No such file or directory")
        elif sess.fs.children(t):
            out.append(f"rmdir: failed to remove '{a}': Directory not empty")
        elif not sess.can_write(t):
            out.append(f"rmdir: failed to remove '{a}': Permission denied")
        else:
            sess.fs.dirs.discard(t)
    return "\n".join(out)

def _execute(sess, cmd, args):
    if cmd == "whoami":
        return sess.username
    if cmd == "pwd":
        return sess.cwd
    if cmd == "hostname":
        return HOSTNAME
    if cmd == "id":
        uid = 0 if sess.username == "root" else 1000
        return f"uid={uid}({sess.username}) gid={uid}({sess.username}) groups={uid}({sess.username})"
    if cmd == "uname":
        return UNAME_A if "-a" in args else KERNEL if "-r" in args else "Linux"
    if cmd == "echo":
        return " ".join(args)
    if cmd == "ls":
        return _ls(sess, args)
    if cmd == "cd":
        target = sess.resolve(args[0]) if args else sess.resolve("~")
        if target in sess.fs.dirs:
            sess.cwd = target
            return ""
        if target in sess.fs.files:
            return f"bash: cd: {args[0]}: Not a directory"
        return f"bash: cd: {args[0]}: No such file or directory"
    if cmd == "cat":
        return _cat(sess, args)
    if cmd == "mkdir":
        return _mkdir(sess, args) if args else "mkdir: missing operand"
    if cmd == "touch":
        return _touch(sess, args)
    if cmd == "rm":
        return _rm(sess, args) if args else "rm: missing operand"
    if cmd == "rmdir":
        return _rmdir(sess, args) if args else "rmdir: missing operand"
    return f"bash: {cmd}: command not found"

def _split_redirect(line):
    for op in (">>", ">"):
        if op in line:
            left, right = line.split(op, 1)
            return left.strip(), op, right.strip()
    return line, None, None

def run_shell(conn, ip, username, read_line):
    sess = Session(conn, ip, username, read_line)
    _send(conn, f"Welcome to Ubuntu 24.04.5 LTS ({KERNEL} x86_64)\n")

    while True:
        conn.sendall(_prompt(sess).encode())
        line = read_line(conn, echo=True).strip()
        if not line:
            continue

        log_event(ip, username, None, event="command", extra={"command": line})

        body, op, target = _split_redirect(line)
        try:
            parts = shlex.split(body)
        except ValueError:
            parts = body.split()
        if not parts:
            continue
        cmd, args = parts[0], parts[1:]

        if cmd in ("exit", "logout"):
            _send(conn, "logout")
            return

        output = _execute(sess, cmd, args)

        if op and target:
            path = sess.resolve(target.strip("'\""))
            err = sess.write_file(path, (output + "\n") if output else "", append = (op == ">>"))
            output = f"bash: {target}: {err}" if err else ""

        if output:
            _send(conn, output)