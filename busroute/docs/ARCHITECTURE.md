# Architecture

## Components

| Component | Responsibility |
| --- | --- |
| `src\main.cpp` | Loads the shared network and runs the console menu. |
| `include\BusSystem.h`, `src\BusSystem.cpp` | Loads the network, resolves city names, and presents console results. |
| `include\Graph.h`, `src\Graph.cpp` | Stores the weighted graph and selects routes according to the requested preference. |
| `src\api_main.cpp` | Exposes a small JSON command interface for C++ route queries. |
| `run_web.py` | Compiles the route API, serves the UI, validates edits, and persists the network file. In public mode it restricts hosts and protects writes with an admin token. |
| `web\` | HTML, CSS, and JavaScript for the browser planner and management forms. |
| `data\routes.txt` | Seed network copied to the configured data path only when that path has no file. |
| `Dockerfile`, `render.yaml` | Container image and Render Blueprint for public hosting with persistent storage. |
| `tests\GraphTests.cpp` | C++ shortest-path and validation tests. |
| `tests\NetworkTests.cpp` | Shared network-file loader and route integration test. |
| `tests\test_web.py` | HTTP API, persistence, route-preference, and validation tests. |

## Shared network data

The network file is tab-delimited. `CITY` records appear first and define city
indexes by their order. `ROUTE` records contain two indexes and a non-negative
integer distance. Each route is bidirectional. Locally, this is
`data\routes.txt`; in the Render Blueprint it is `/var/data/routes.txt` on a
persistent disk.

The browser server serializes all local mutations with a lock, validates the
complete network, writes to a temporary file, and atomically replaces the
network file. Removing a city is blocked while routes reference it; after its
routes are removed, remaining route indexes are adjusted when the city is
deleted.

## Route searches

The browser sends city indexes and a preference to the local Python server.
The server writes the current routes into a temporary index-based route file,
then launches the C++ adapter with a fixed argument list (not through a shell).
The adapter calls `BusSystem` and `Graph`, returning the path, total distance,
and per-leg distances as JSON. The console uses the same network loader and
graph implementation directly.

`Graph::shortestPath` uses a min-priority queue with lexicographic costs:

- **Shortest distance:** minimize total distance, then minimize stops.
- **Fewest stops:** minimize route legs, then minimize total distance.

Both use non-negative edge weights. An adjacency list with a binary heap gives
`O((V + E) log V)` complexity.

## API and input safeguards

Local mode binds to loopback (`127.0.0.1`). Public mode binds to the configured
host, restricts accepted hosts, requires HTTPS same-origin mutation requests
when an origin is supplied, and requires a server-side admin token for all
network writes. The browser stores an entered token only for the current tab.
Both modes limit JSON request bodies, validate city and route values, and
launch the C++ backend without a shell.

The Render disk is attached to one service instance; do not scale this
file-backed service horizontally. Back up the disk data before removing or
replacing the disk.

## Current scope

Distances are project-defined units. The app does not infer geography or
provide schedules, fares, live transit status, or maps; those features require
authoritative data not included in this project.
