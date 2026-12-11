#!/usr/bin/env python3
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib import request, error
UPSTREAM = "http://192.168.1.2:9931"
LISTEN = ("127.0.0.1", 9932)
class H(BaseHTTPRequestHandler):
	def _proxy(self):
		n = int(self.headers.get("Content-Length") or 0)
		body = self.rfile.read(n) if n else None
		if body and self.command == "POST" and self.path.endswith("/chat/completions"):
			try:
				d = json.loads(body)
				d.setdefault("chat_template_kwargs", {})["enable_thinking"] = False
				body = json.dumps(d).encode()
			except Exception:
				pass
		req = request.Request(UPSTREAM + self.path, data=body, method=self.command)
		for k in ("Content-Type", "Authorization", "Accept"):
			if self.headers.get(k):
				req.add_header(k, self.headers[k])
		try:
			r = request.urlopen(req, timeout=3600)
		except error.HTTPError as e:
			r = e
		data = r.read()
		self.send_response(r.getcode())
		self.send_header("Content-Type", r.headers.get("Content-Type", "application/json"))
		self.send_header("Content-Length", str(len(data)))
		self.end_headers()
		self.wfile.write(data)
	do_GET = do_POST = _proxy
	def log_message(self, *a):
		pass
server = ThreadingHTTPServer(LISTEN, H)
try:
	print(f"Proxy started successfully at http://{LISTEN[0]}:{LISTEN[1]} -> {UPSTREAM}", flush=True)
	server.serve_forever()
except KeyboardInterrupt:
	print("\nProxy stopped.", flush=True)
finally:
	server.server_close()
