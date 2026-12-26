"""The site of one checkout on this runner, with the server's catalogue, for a browser to look at (26/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_serve.py ROOT PORT
"""
import gzip
import os
import re
import sys
from pathlib import Path
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

root, port = Path(sys.argv[1]).resolve(), int(sys.argv[2])
os.chdir(root)
sys.path[:0] = [str(root), str(root / "src"), str(root / "deployment" / "server")]
from picwise_providers import prepared_catalogue  # noqa: E402

with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
    stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000)).group(1)
prepared_catalogue.code_fingerprint = lambda **_kwargs: stated
import wsgi_server  # noqa: E402


class Server(ThreadingMixIn, WSGIServer):
    daemon_threads = True


class Quiet(WSGIRequestHandler):
    def log_message(self, *_args):
        return


print("serving", port, flush=True)
make_server("127.0.0.1", port, wsgi_server.app, server_class=Server, handler_class=Quiet).serve_forever()
