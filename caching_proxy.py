import argparse
import json
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
import requests

CACHE_FILE = "cache.json"

def load_cache():
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE, "r") as f:
            return json.load(f)
    return {}

def save_cache(cache):
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f)

def clear_cache():
    if os.path.exists(CACHE_FILE):
        os.remove(CACHE_FILE)
        print("Cache cleared.")
    else:
        print("No cache to clear.")

cache = load_cache()

SKIP_HEADERS = {"transfer-encoding", "content-encoding", "content-length"}

class ProxyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path  # e.g. /products

        if path in cache:
            # Cache HIT
            cached = cache[path]
            self.send_response(cached["status"])
            for key, value in cached["headers"].items():
                if key.lower() not in SKIP_HEADERS:
                    self.send_header(key, value)
            self.send_header("X-Cache", "HIT")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(cached["body"].encode())
            print(f"HIT  {path}")

        else:
            # Cache MISS
            url = self.server.origin + path
            response = requests.get(url)

            headers = {
                k: v for k, v in response.headers.items()
                if k.lower() not in SKIP_HEADERS
            }
            body = response.text
            status = response.status_code

            cache[path] = {
                "status": status,
                "headers": headers,
                "body": body
            }
            save_cache(cache)

            self.send_response(status)
            for key, value in headers.items():
                self.send_header(key, value)
            self.send_header("X-Cache", "MISS")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body.encode())
            print(f"MISS {path}")

    def log_message(self, format, *args):
        pass  # Suppress default server logs, we have our own


def main():
    parser = argparse.ArgumentParser(description="Caching Proxy Server")
    parser.add_argument("--port", type=int, help="Port to run the proxy on")
    parser.add_argument("--origin", type=str, help="Origin server URL")
    parser.add_argument("--clear-cache", action="store_true", help="Clear the cache")

    args = parser.parse_args()

    if args.clear_cache:
        clear_cache()
        return

    if not args.port or not args.origin:
        print("Error: --port and --origin are required.")
        return

    server = HTTPServer(("", args.port), ProxyHandler)
    server.origin = args.origin
    print(f"Starting proxy on port {args.port}, forwarding to {args.origin}")
    server.serve_forever()


if __name__ == "__main__":
    main()