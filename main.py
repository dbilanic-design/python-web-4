import json
import os
import socket
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs
from datetime import datetime

HTTP_PORT = 3000
UDP_PORT = 5000

STORAGE_DIR = "storage"
DATA_FILE = os.path.join(STORAGE_DIR, "data.json")


def init_storage():
    os.makedirs(STORAGE_DIR, exist_ok=True)
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w") as f:
            json.dump({}, f)


def save_message(data):
    with open(DATA_FILE, "r") as f:
        storage = json.load(f)

    storage[str(datetime.now())] = data

    with open(DATA_FILE, "w") as f:
        json.dump(storage, f, indent=2)


def udp_server():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("localhost", UDP_PORT))

    while True:
        data, _ = sock.recvfrom(4096)
        msg = json.loads(data.decode())
        save_message(msg)


class Handler(BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path in ["/", "/index.html"]:
            self.render("templates/index.html")
        elif self.path == "/message":
            self.render("templates/message.html")
        elif self.path.startswith("/static/"):
            self.serve_static()
        else:
            self.render("templates/error.html", 404)

    def do_POST(self):
        if self.path == "/message":
            length = int(self.headers["Content-Length"])
            body = self.rfile.read(length).decode()
            data = parse_qs(body)

            username = data["username"][0]
            message = data["message"][0]

            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.sendto(
                json.dumps({"username": username, "message": message}).encode(),
                ("localhost", UDP_PORT)
            )

            self.send_response(302)
            self.send_header("Location", "/message")
            self.end_headers()

    def serve_static(self):
        path = self.path.lstrip("/")
        if os.path.exists(path):
            self.send_response(200)
            if path.endswith(".css"):
                self.send_header("Content-Type", "text/css")
            if path.endswith(".png"):
                self.send_header("Content-Type", "image/png")
            self.end_headers()
            self.wfile.write(open(path, "rb").read())
        else:
            self.render("templates/error.html", 404)

    def render(self, template, code=200):
        self.send_response(code)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(open(template, "rb").read())


def http_server():
    server = HTTPServer(("localhost", HTTP_PORT), Handler)
    server.serve_forever()


if name == "__main__":
    init_storage()

    threading.Thread(target=http_server, daemon=True).start()
    threading.Thread(target=udp_server, daemon=True).start()

    while True:
        pass
