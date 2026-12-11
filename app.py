"""Demo HTTP service with an intentional CPU burn bug (`eat_cpu`).

Used to trigger a Cloud Monitoring high-CPU alert on GCE (`g4g-operate-demo`)
and verify end-to-end automated alert triage in the staging Gemini Enterprise agent.
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
import hashlib
import logging
import multiprocessing
import os
import signal
import sys
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [cpu-burner-demo] %(message)s",
    stream=sys.stdout,
)
LOG = logging.getLogger("cpu-burner-demo")

REPO_URL = os.environ.get("SOURCE_REPO", "https://github.com/guptasiddharth/cpu-burner-demo")
ENABLE_CPU_BUG = os.environ.get("ENABLE_CPU_BUG", "1") == "1"
PORT = int(os.environ.get("PORT", "8080"))


def eat_cpu(worker_id: int) -> None:
    """Intentional CPU-burning busy loop to trigger Cloud Monitoring alerts."""
    LOG.warning(
        "BUG ACTIVE: worker=%d entered eat_cpu() busy loop (source=%s/blob/main/app.py)",
        worker_id,
        REPO_URL,
    )
    counter = 0
    last_log = time.time()
    payload = b"cpu-burner-demo-hot-loop"
    while True:
        # Tight CPU-bound hashing loop to pin vCPU near 100%.
        hashlib.sha256(payload + counter.to_bytes(8, "little")).digest()
        counter += 1
        if counter % 500_000 == 0:
            now = time.time()
            if now - last_log >= 30:
                LOG.warning(
                    "eat_cpu() worker=%d still spinning (iterations=%d, source=%s/blob/main/app.py)",
                    worker_id,
                    counter,
                    REPO_URL,
                )
                last_log = now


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
    workers = []
    if ENABLE_CPU_BUG:
        num_workers = max(2, multiprocessing.cpu_count())
        LOG.warning(
            "Starting %d eat_cpu() worker processes (ENABLE_CPU_BUG=1, source=%s)",
            num_workers,
            REPO_URL,
        )
        for i in range(num_workers):
            p = multiprocessing.Process(target=eat_cpu, args=(i,), daemon=True)
            p.start()
            workers.append(p)
    else:
        LOG.info("ENABLE_CPU_BUG=0; running healthy without eat_cpu()")

    def _shutdown(signum, _frame):
        LOG.info("Received signal %d; stopping workers", signum)
        for p in workers:
            p.terminate()
        sys.exit(0)

    signal.signal(signal.SIGTERM, _shutdown)
    signal.signal(signal.SIGINT, _shutdown)

    server = HTTPServer(("0.0.0.0", PORT), Handler)
    LOG.info("Listening on :%d", PORT)
    server.serve_forever()


if __name__ == "__main__":
    main()
