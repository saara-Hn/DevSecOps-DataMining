"""Interface web de démonstration (bibliothèque standard uniquement).

Usage : python app.py [--port 8000]   puis ouvrir http://127.0.0.1:8000
"""

import argparse
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from config import DEMO_DIR, EXIT_CODES, RESULTS_DIR, ROOT
from orchestrator import Orchestrator, save_results

PAGE = ROOT / "web" / "index.html"
MAX_BODY = 1_000_000  # octets


def list_demos():
    if not DEMO_DIR.is_dir():
        return []
    return sorted(p.name for p in DEMO_DIR.iterdir() if p.is_dir())


class Handler(BaseHTTPRequestHandler):
    orchestrator = None
    lock = threading.Lock()  # une analyse à la fois

    def _send(self, status, body, content_type="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(
            body, ensure_ascii=False
        ).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _local(self):
        """Refuse les requêtes émises par un autre site web."""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (
            origin is None or origin in {f"http://{h}" for h in hosts}
        )

    def do_GET(self):
        if not self._local():
            return self._send(403, {"error": "Accès refusé."})
        if self.path == "/":
            return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/demos":
            return self._send(200, {"demos": list_demos(), "exit_codes": EXIT_CODES})
        return self._send(404, {"error": "Page introuvable."})

    def do_POST(self):
        if not self._local():
            return self._send(403, {"error": "Accès refusé."})
        if self.path != "/api/analyze":
            return self._send(404, {"error": "Page introuvable."})
        if not self.headers.get("Content-Type", "").startswith("application/json"):
            return self._send(415, {"error": "JSON attendu."})

        try:
            length = int(self.headers.get("Content-Length", ""))
            if not 0 < length <= MAX_BODY:
                return self._send(413, {"error": "Requête vide ou trop volumineuse."})
            request = json.loads(self.rfile.read(length))
            mode, value = request["mode"], request["value"]
            if not isinstance(value, str) or not value.strip():
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self._send(400, {"error": "Requête invalide : champ vide ou mal formé."})

        try:
            with self.lock:
                if mode == "code":
                    result = self.orchestrator.analyze_code(value)
                elif mode == "demo" and value in list_demos():
                    result = self.orchestrator.analyze_path(DEMO_DIR / value)
                elif mode == "path":
                    result = self.orchestrator.analyze_path(value.strip().strip('"'))
                else:
                    return self._send(400, {"error": "Mode inconnu."})
                save_results(result, RESULTS_DIR)
        except ValueError as error:
            return self._send(400, {"error": str(error)})
        except Exception as error:
            print("Erreur :", repr(error), file=sys.stderr)
            return self._send(500, {"error": f"Analyse impossible : {error}"})
        return self._send(200, result)

    def log_message(self, *args):
        pass


def create_server(port, orchestrator):
    handler = type("BoundHandler", (Handler,), {"orchestrator": orchestrator})
    return ThreadingHTTPServer(("127.0.0.1", port), handler)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Interface web de démonstration.")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    print("Chargement des trois agents...", flush=True)
    server = create_server(args.port, Orchestrator())
    print(f"Prêt : http://127.0.0.1:{args.port}  (Ctrl+C pour arrêter)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
