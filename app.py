"""Demo HTTP service for GCE (`g4g-operate-demo`).

Used to trigger a Cloud Monitoring high-CPU alert on GCE (`g4g-operate-demo`)
and verify end-to-end automated alert triage in the staging Gemini Enterprise agent.
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import logging
import os
import signal
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [cpu-burner-demo] %(message)s",
    stream=sys.stdout,
)
LOG = logging.getLogger("cpu-burner-demo")

REPO_URL = os.environ.get("SOURCE_REPO", "https://github.com/gsiddh/cpu-burner-demo")
ENABLE_CPU_BUG = False
PORT = int(os.environ.get("PORT", "8080"))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/healthz":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            body = f'{{"status":"ok","cpu_bug_enabled":{str(ENABLE_CPU_BUG).lower()},"repo":"{REPO_URL}"}}\n'
            self.wfile.write(body.encode())
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.end_headers()
        self.wfile.write(b"cpu-burner-demo running\n")

    def log_message(self, fmt, *args):
        LOG.info("HTTP %s", fmt % args)


def main() -> None:
    LOG.info("Running healthy without eat_cpu()")

    def _shutdown(signum, _frame):
        LOG.info("Received signal %d; shutting down", signum)
        sys.exit(0)

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    server = HTTPServer(("0.0.0.0", PORT), Handler)
    LOG.info("Listening on :%d", PORT)
    server.serve_forever()


if __name__ == "__main__":
    main()
