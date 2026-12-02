"""Stand in for a language server that is not installed.

coc.nvim has no way to mark a configured `languageserver` as optional. If the
command is missing, or exits during the handshake, coc shows the failure with
showNotification="force", which ignores `revealOutputChannelOn`. The result is
a stack trace over the buffer, dismissed by hand on every open.

The wrapper execs this instead of failing. It completes the handshake,
advertises no capabilities, and idles, so coc offers no features for the
filetype and reports nothing. The reason goes to a log.

Content-Length framed JSON-RPC over stdio. Requests get a reply so the client
never waits on one; notifications get nothing.
"""

import json
import os
import sys
import time

LOG_PATH = os.path.expanduser("~/.cache/lsp-missing.log")


def log(message):
    """Record why this is running. A failed write is ignored: exiting over it
    would reintroduce the stack trace this avoids."""
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_PATH, "a") as handle:
            handle.write("%s %s\n" % (stamp, message))
    except OSError:
        pass


def read_message(stream):
    """Next JSON-RPC message, or None at end of input."""
    content_length = None
    while True:
        line = stream.readline()
        if not line:
            return None
        line = line.strip()
        if not line:
            break
        if line.lower().startswith(b"content-length:"):
            try:
                content_length = int(line.split(b":", 1)[1])
            except ValueError:
                return None
    if content_length is None:
        return None
    body = stream.read(content_length)
    if not body:
        return None
    try:
        return json.loads(body.decode("utf-8"))
    except ValueError:
        return None


def write_message(stream, payload):
    body = json.dumps(payload).encode("utf-8")
    stream.write(b"Content-Length: %d\r\n\r\n" % len(body))
    stream.write(body)
    stream.flush()


def main():
    # argv[1:] is the reason the real server could not be used, from the
    # wrapper. Logged once per launch.
    reason = " ".join(sys.argv[1:]) or "no language server available"
    log(reason)

    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer

    while True:
        message = read_message(stdin)
        if message is None:
            return 0

        # No id means a notification, which must not be answered.
        if "id" not in message:
            if message.get("method") == "exit":
                return 0
            continue

        if message.get("method") == "initialize":
            # Empty capabilities says the server supports nothing beyond the
            # base protocol.
            result = {
                "capabilities": {},
                "serverInfo": {"name": "lsp-null-server", "version": "1"},
            }
        else:
            result = None

        write_message(stdout, {
            "jsonrpc": "2.0",
            "id": message["id"],
            "result": result,
        })


if __name__ == "__main__":
    sys.exit(main())
