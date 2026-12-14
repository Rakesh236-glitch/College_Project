# Development guide

## Project layout

```text
data\       Shared city and route records
docs\       Project documentation
web\        Browser UI
include\    Public C++ headers
src\        Console app, graph, and local API adapter
tests\      C++ and Python tests
run_web.py  Local/public server, network API, and C++ API build launcher
Dockerfile  Container image used for Render hosting
render.yaml Render service, secret, health check, and persistent disk
```

## Build and run

Build the console app from the project root:

```powershell
g++ -std=c++17 -Wall -Wextra -pedantic -Iinclude src\main.cpp src\BusSystem.cpp src\Graph.cpp src\DSU.cpp -o busroute.exe
.\busroute.exe
```

Build and run the browser app:

```powershell
python run_web.py
```

The launcher compiles `src\api_main.cpp` into `build\busroute_api.exe` and
serves the page on an available loopback port. `run_project.bat` is the
Windows one-click launcher; `start_web.bat` aliases it.

## Tests

Compile and run the graph tests:

```powershell
g++ -std=c++17 -Wall -Wextra -pedantic -Iinclude tests\GraphTests.cpp src\Graph.cpp -o graph_tests.exe
.\graph_tests.exe
```

Compile and check the C++ loader against a fixed test fixture:

```powershell
g++ -std=c++17 -Wall -Wextra -pedantic -Iinclude tests\NetworkTests.cpp src\BusSystem.cpp src\Graph.cpp -o network_tests.exe
.\network_tests.exe
```

Run the API and persistence integration tests:

```powershell
python -m unittest tests.test_web
```

The tests cover route preferences, leg distances, unreachable destinations,
shared-file loading, network editing, data validation, and persisted route
queries, hosted-mode authorization, and seed initialization.

See [Deployment guide](DEPLOYMENT.md) for the public environment variables,
Render setup, and persistent-storage considerations.

## Extending the network model

The UI edits the shared `data\routes.txt` file. Keep its file format and
validation consistent in `run_web.py` and `BusSystem::loadNetwork`. City
indexes are assigned from record order; if a city is removed, route references
must be updated in the same persisted change.

Add focused tests for new route-selection behavior in `tests\GraphTests.cpp`
and for HTTP or persistence behavior in `tests\test_web.py`.

## Extending beyond this project

Schedules, fares, or maps should only be introduced with a documented,
reliable data source and an explicit update process. Do not present the sample
distance values as real transit measurements.
