import hmac
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit


PROJECT_ROOT = Path(__file__).resolve().parent
WEB_ROOT = PROJECT_ROOT / "web"
BUILD_ROOT = PROJECT_ROOT / "build"
API_EXECUTABLE = BUILD_ROOT / "busroute_api.exe"
NETWORK_FILE = Path(os.environ.get(
    "BUSROUTE_DATA_FILE", str(PROJECT_ROOT / "data" / "routes.txt")
))
DEFAULT_PORT = 8000
MAX_REQUEST_BYTES = 16 * 1024
MAX_CITY_NAME_LENGTH = 80
MAX_CITIES = 10000
MAX_DISTANCE = 2147483647
NETWORK_LOCK = threading.RLock()
PUBLIC_MODE = os.environ.get("BUSROUTE_PUBLIC", "").strip().lower() in (
    "1", "true", "yes"
)
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")


class BackendError(RuntimeError):
    pass


def build_backend():
    BUILD_ROOT.mkdir(exist_ok=True)
    compiler = os.environ.get("CXX", "g++")
    command = [
        compiler,
        "-std=c++17",
        "-Wall",
        "-Wextra",
        "-pedantic",
        "-I",
        str(PROJECT_ROOT / "include"),
        str(PROJECT_ROOT / "src" / "api_main.cpp"),
        str(PROJECT_ROOT / "src" / "BusSystem.cpp"),
        str(PROJECT_ROOT / "src" / "Graph.cpp"),
        "-o",
        str(API_EXECUTABLE),
    ]
    try:
        result = subprocess.run(
            command,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
    except OSError as error:
        raise SystemExit(
            "Could not start the C++ compiler. Install g++ or set the CXX "
            f"environment variable. Details: {error}"
        ) from error

    if result.returncode != 0:
        if result.stderr:
            sys.stderr.write(result.stderr)
        raise SystemExit("Could not build the C++ route backend.")


def validate_network(cities, routes):
    if not isinstance(cities, list) or not cities:
        raise ValueError("The network must contain at least one city.")
    if len(cities) > MAX_CITIES:
        raise ValueError(f"A network can contain at most {MAX_CITIES} cities.")

    normalized_cities = []
    seen_names = set()
    for name in cities:
        if not isinstance(name, str):
            raise ValueError("City names must be text.")
        name = name.strip()
        if not name or len(name) > MAX_CITY_NAME_LENGTH:
            raise ValueError(
                f"City names must contain 1 to {MAX_CITY_NAME_LENGTH} characters."
            )
        if "\t" in name or "\r" in name or "\n" in name:
            raise ValueError("City names cannot contain tabs or line breaks.")
        folded_name = name.casefold()
        if folded_name in seen_names:
            raise ValueError("City names must be unique.")
        seen_names.add(folded_name)
        normalized_cities.append(name)

    if not isinstance(routes, list):
        raise ValueError("Routes must be a list.")
    seen_edges = set()
    normalized_routes = []
    for route in routes:
        if not isinstance(route, dict):
            raise ValueError("Each route must be an object.")
        source = route.get("from_city_id")
        destination = route.get("to_city_id")
        distance = route.get("distance")
        if (not isinstance(source, int) or isinstance(source, bool) or
                not isinstance(destination, int) or isinstance(destination, bool) or
                source < 0 or destination < 0 or
                source >= len(normalized_cities) or destination >= len(normalized_cities)):
            raise ValueError("A route refers to an unknown city.")
        if source == destination:
            raise ValueError("A route must connect two different cities.")
        if (not isinstance(distance, int) or isinstance(distance, bool) or
                distance < 0 or distance > MAX_DISTANCE):
            raise ValueError(f"Distance must be an integer from 0 to {MAX_DISTANCE}.")
        edge = tuple(sorted((source, destination)))
        if edge in seen_edges:
            raise ValueError("A route already exists between these cities.")
        seen_edges.add(edge)
        normalized_routes.append({
            "from_city_id": source,
            "to_city_id": destination,
            "distance": distance,
        })

    return normalized_cities, normalized_routes


def read_network(path=None):
    cities = []
    routes = []
    saw_route = False
    network_path = NETWORK_FILE if path is None else Path(path)
    try:
        with network_path.open("r", encoding="utf-8", newline="") as network:
            for line_number, raw_line in enumerate(network, start=1):
                line = raw_line.rstrip("\r\n")
                if not line:
                    continue
                fields = line.split("\t")
                if fields[0] == "CITY" and len(fields) == 2 and not saw_route:
                    cities.append(fields[1])
                elif fields[0] == "ROUTE" and len(fields) == 4:
                    saw_route = True
                    try:
                        routes.append({
                            "from_city_id": int(fields[1]),
                            "to_city_id": int(fields[2]),
                            "distance": int(fields[3]),
                        })
                    except ValueError as error:
                        raise ValueError(
                            f"Invalid route values on line {line_number}."
                        ) from error
                else:
                    raise ValueError(f"Invalid network entry on line {line_number}.")
    except OSError as error:
        raise ValueError(f"Could not read the network data: {error}") from error

    return validate_network(cities, routes)


def initialize_network():
    if NETWORK_FILE.exists():
        return
    seed_path = PROJECT_ROOT / "data" / "routes.txt"
    cities, routes = read_network(seed_path)
    write_network(cities, routes)


def write_network(cities, routes):
    cities, routes = validate_network(cities, routes)
    NETWORK_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            newline="",
            dir=NETWORK_FILE.parent,
            prefix=NETWORK_FILE.name + ".",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            for name in cities:
                temporary.write(f"CITY\t{name}\n")
            for route in routes:
                temporary.write(
                    f"ROUTE\t{route['from_city_id']}\t"
                    f"{route['to_city_id']}\t{route['distance']}\n"
                )
        os.replace(temporary_path, NETWORK_FILE)
    except OSError:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise
    return cities, routes


def network_response(cities, routes):
    return {
        "cities": [
            {"id": index, "name": name}
            for index, name in enumerate(cities)
        ],
        "routes": [
            {
                "id": index,
                "from_city_id": route["from_city_id"],
                "to_city_id": route["to_city_id"],
                "from_city": cities[route["from_city_id"]],
                "to_city": cities[route["to_city_id"]],
                "distance": route["distance"],
            }
            for index, route in enumerate(routes)
        ],
        "distance_unit": "project units",
        "admin_auth_required": PUBLIC_MODE,
    }


def call_backend(source, destination, city_count, preference, routes):
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="ascii",
            newline="\n",
            dir=BUILD_ROOT,
            prefix="route-query-",
            suffix=".txt",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            for route in routes:
                temporary.write(
                    f"{route['from_city_id']} {route['to_city_id']} "
                    f"{route['distance']}\n"
                )

        result = subprocess.run(
            [
                str(API_EXECUTABLE),
                "--route",
                str(source),
                str(destination),
                str(city_count),
                preference,
                str(temporary_path),
            ],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=5,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise BackendError("The route backend took too long to respond.") from error
    except OSError as error:
        raise BackendError(f"Could not run the route backend: {error}") from error
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

    if result.returncode != 0:
        detail = result.stderr.strip()
        raise BackendError(detail or "The route backend returned an error.")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise BackendError("The route backend returned invalid JSON.") from error


class BusRouteHandler(SimpleHTTPRequestHandler):
    server_version = "BusRouteFinder"
    sys_version = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_ROOT), **kwargs)

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self'; "
            "script-src 'self'; object-src 'none'; base-uri 'self'; "
            "frame-ancestors 'none'; form-action 'self'",
        )
        if PUBLIC_MODE:
            self.send_header(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        super().end_headers()

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status, message, code="invalid_request"):
        self.send_json(status, {"error": {"code": code, "message": message}})

    @staticmethod
    def normalized_host(value):
        value = value.strip()
        if "://" in value:
            return (urlsplit(value).hostname or "").lower()
        return (urlsplit("//" + value).hostname or "").lower()

    def check_request(self, require_same_origin=False):
        host_header = self.headers.get("Host", "")
        host = self.normalized_host(host_header)
        allowed_hosts = {"127.0.0.1", "localhost"}
        if PUBLIC_MODE:
            configured_hosts = [
                os.environ.get("RENDER_EXTERNAL_HOSTNAME", ""),
                *os.environ.get("BUSROUTE_ALLOWED_HOSTS", "").replace(",", " ").split(),
            ]
            allowed_hosts.update(
                self.normalized_host(value)
                for value in configured_hosts
                if value.strip()
            )
        if host not in allowed_hosts:
            self.send_error_json(403, "This host is not allowed.", "forbidden")
            return False
        if require_same_origin:
            origin = self.headers.get("Origin")
            if origin:
                origin_url = urlsplit(origin)
                expected_scheme = "https" if PUBLIC_MODE else "http"
                if (origin_url.scheme != expected_scheme or
                        origin_url.netloc.lower() != host_header.lower()):
                    self.send_error_json(403, "Cross-origin changes are not allowed.")
                    return False
        return True

    def has_valid_admin_token(self):
        authorization = self.headers.get("Authorization", "")
        prefix = "Bearer "
        return (
            PUBLIC_MODE
            and authorization.startswith(prefix)
            and hmac.compare_digest(authorization[len(prefix):], ADMIN_TOKEN)
        )

    def read_json_body(self):
        if self.headers.get_content_type() != "application/json":
            raise ValueError("Send request data as application/json.")
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError as error:
            raise ValueError("Invalid request content length.") from error
        if content_length <= 0 or content_length > MAX_REQUEST_BYTES:
            raise ValueError("Request body must be between 1 byte and 16 KB.")
        try:
            payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError("Request body must contain valid JSON.") from error
        if not isinstance(payload, dict):
            raise ValueError("Request body must be a JSON object.")
        return payload

    def do_GET(self):
        if not self.check_request():
            return
        request = urlsplit(self.path)
        if request.path == "/healthz":
            self.send_json(200, {"status": "ok"})
        elif request.path == "/api/network":
            self.handle_network()
        elif request.path == "/api/admin/status":
            self.handle_admin_status()
        elif request.path == "/api/route":
            self.handle_route(request.query)
        elif request.path.startswith("/api/"):
            self.send_error_json(404, "API endpoint not found.", "not_found")
        else:
            self.path = request.path
            super().do_GET()

    def do_POST(self):
        self.handle_mutation("POST")

    def do_PUT(self):
        self.handle_mutation("PUT")

    def do_DELETE(self):
        self.handle_mutation("DELETE")

    def handle_network(self):
        try:
            with NETWORK_LOCK:
                cities, routes = read_network()
                payload = network_response(cities, routes)
        except ValueError as error:
            self.log_error("Network read failed: %s", error)
            self.send_error_json(500, str(error), "network_error")
            return
        self.send_json(200, payload)

    def handle_admin_status(self):
        if not PUBLIC_MODE or self.has_valid_admin_token():
            self.send_json(200, {"authorized": True})
            return
        self.send_error_json(401, "The admin token is invalid.", "unauthorized")

    def handle_route(self, query):
        parameters = parse_qs(query, keep_blank_values=True)
        try:
            source = int(parameters.get("source", [""])[0])
            destination = int(parameters.get("destination", [""])[0])
        except ValueError:
            self.send_error_json(400, "Choose a starting city and a destination.")
            return
        preference = parameters.get("preference", ["distance"])[0]
        if preference not in ("distance", "stops"):
            self.send_error_json(400, "Choose shortest distance or fewest stops.")
            return

        try:
            with NETWORK_LOCK:
                cities, routes = read_network()
                if source < 0 or source >= len(cities) or destination < 0 or destination >= len(cities):
                    self.send_error_json(400, "Choose cities from the available list.")
                    return
                payload = call_backend(source, destination, len(cities), preference, routes)
        except (ValueError, BackendError) as error:
            self.log_error("Route search failed: %s", error)
            self.send_error_json(500, "Could not calculate the route.", "backend_error")
            return

        if "error" in payload:
            self.send_error_json(400, payload["error"]["message"], payload["error"]["code"])
            return
        payload["source"] = cities[source]
        payload["destination"] = cities[destination]
        payload["path"] = [cities[index] for index in payload["path"]]
        payload["legs"] = [
            {
                "from": payload["path"][index],
                "to": payload["path"][index + 1],
                "distance": distance,
            }
            for index, distance in enumerate(payload["leg_distances"])
        ]
        payload["preference"] = preference
        payload["distance_unit"] = "project units"
        del payload["leg_distances"]
        self.send_json(200, payload)

    def handle_mutation(self, method):
        if not self.check_request(require_same_origin=True):
            return
        if PUBLIC_MODE and not self.has_valid_admin_token():
            self.send_error_json(
                401,
                "Enter the admin token to make network changes.",
                "unauthorized",
            )
            return
        path = urlsplit(self.path).path.rstrip("/")
        try:
            payload = {} if method == "DELETE" else self.read_json_body()
            with NETWORK_LOCK:
                cities, routes = read_network()
                updated = self.mutate_network(path, method, payload, cities, routes)
                if updated is None:
                    self.send_error_json(404, "Resource not found.", "not_found")
                    return
                cities, routes = write_network(*updated)
                response = network_response(cities, routes)
        except ValueError as error:
            self.send_error_json(400, str(error))
            return
        except OSError as error:
            self.log_error("Could not save network: %s", error)
            self.send_error_json(500, "Could not save network changes.", "storage_error")
            return
        self.send_json(200, response)

    def mutate_network(self, path, method, payload, cities, routes):
        parts = [unquote(part) for part in path.split("/") if part]
        if len(parts) == 3 and parts[:2] == ["api", "cities"]:
            if method == "POST" and parts[2] == "":
                return self.add_city(payload, cities, routes)
            try:
                city_id = int(parts[2])
            except ValueError:
                return None
            if city_id < 0 or city_id >= len(cities):
                return None
            if method == "PUT":
                name = validate_city_name(payload.get("name"), cities, city_id)
                updated_cities = list(cities)
                updated_cities[city_id] = name
                return updated_cities, routes
            if method == "DELETE":
                if any(
                    route["from_city_id"] == city_id or route["to_city_id"] == city_id
                    for route in routes
                ):
                    raise ValueError("Delete this city's routes before deleting the city.")
                updated_cities = cities[:city_id] + cities[city_id + 1:]
                updated_routes = []
                for route in routes:
                    updated_routes.append({
                        "from_city_id": route["from_city_id"] - (route["from_city_id"] > city_id),
                        "to_city_id": route["to_city_id"] - (route["to_city_id"] > city_id),
                        "distance": route["distance"],
                    })
                return updated_cities, updated_routes
        if parts == ["api", "cities"] and method == "POST":
            return self.add_city(payload, cities, routes)
        if parts == ["api", "routes"] and method == "POST":
            route = route_from_payload(payload, cities)
            updated_routes = list(routes)
            updated_routes.append(route)
            return cities, updated_routes
        if len(parts) == 3 and parts[:2] == ["api", "routes"]:
            try:
                route_id = int(parts[2])
            except ValueError:
                return None
            if route_id < 0 or route_id >= len(routes):
                return None
            if method == "DELETE":
                return cities, routes[:route_id] + routes[route_id + 1:]
            if method == "PUT":
                updated_routes = list(routes)
                updated_routes[route_id] = route_from_payload(
                    payload, cities, exclude_route_id=route_id, routes=routes
                )
                return cities, updated_routes
        return None

    @staticmethod
    def add_city(payload, cities, routes):
        name = validate_city_name(payload.get("name"), cities)
        if len(cities) >= MAX_CITIES:
            raise ValueError(f"A network can contain at most {MAX_CITIES} cities.")
        return cities + [name], routes


def validate_city_name(value, cities, exclude_city_id=None):
    if not isinstance(value, str):
        raise ValueError("Enter a city name.")
    name = value.strip()
    if not name or len(name) > MAX_CITY_NAME_LENGTH:
        raise ValueError(f"City names must contain 1 to {MAX_CITY_NAME_LENGTH} characters.")
    if any(character in name for character in "\t\r\n"):
        raise ValueError("City names cannot contain tabs or line breaks.")
    for index, existing in enumerate(cities):
        if index != exclude_city_id and existing.casefold() == name.casefold():
            raise ValueError("A city with that name already exists.")
    return name


def route_from_payload(payload, cities, exclude_route_id=None, routes=None):
    source = payload.get("from_city_id")
    destination = payload.get("to_city_id")
    distance = payload.get("distance")
    route = {
        "from_city_id": source,
        "to_city_id": destination,
        "distance": distance,
    }
    _, normalized = validate_network(cities, [
        existing for index, existing in enumerate(routes or [])
        if index != exclude_route_id
    ] + [route])
    return normalized[-1]


def main():
    if PUBLIC_MODE and len(ADMIN_TOKEN) < 32:
        raise SystemExit(
            "Public mode requires an ADMIN_TOKEN of at least 32 characters."
        )
    build_backend()
    try:
        initialize_network()
        read_network()
    except (OSError, ValueError) as error:
        raise SystemExit(f"Network data could not be initialized or is invalid: {error}") from error

    requested_port = os.environ.get("BUSROUTE_PORT") or os.environ.get("PORT")
    port = int(requested_port) if requested_port else DEFAULT_PORT
    bind_host = os.environ.get(
        "BUSROUTE_HOST", "0.0.0.0" if PUBLIC_MODE else "127.0.0.1"
    )
    if not PUBLIC_MODE and bind_host not in ("127.0.0.1", "localhost"):
        raise SystemExit(
            "Binding beyond loopback requires BUSROUTE_PUBLIC=true and an admin token."
        )
    if not requested_port:
        for candidate in range(DEFAULT_PORT, DEFAULT_PORT + 20):
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
                if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                    probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                try:
                    probe.bind((bind_host, candidate))
                except OSError:
                    continue
                port = candidate
                break
        else:
            raise SystemExit("No available local port found between 8000 and 8019.")

    try:
        server = ThreadingHTTPServer((bind_host, port), BusRouteHandler)
    except OSError as error:
        raise SystemExit(f"Could not start the server on {bind_host}:{port}: {error}") from error
    url = f"http://127.0.0.1:{port}"
    if PUBLIC_MODE:
        print(f"Bus Route Finder is listening on {bind_host}:{port}")
        print("Public editing requires the admin token configured on the server.")
    else:
        print(f"Bus Route Finder is ready at {url}")
        print("Press Ctrl+C to stop the local server.")
        try:
            browser_opened = webbrowser.open(url)
        except webbrowser.Error as error:
            print(f"Could not open a browser automatically: {error}")
            browser_opened = False
        if not browser_opened:
            print(f"Open this URL in your browser: {url}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Bus Route Finder.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
