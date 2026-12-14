# Bus Route System

A C++17 bus route planner with a console interface and an interactive browser
app. The browser lets you manage cities and bidirectional routes, then uses
the same C++ graph engine to find the shortest-distance or fewest-stops path.

## Run the browser app on Windows

Install Python 3 and MinGW g++ and double-click `run_project.bat`. It builds
the C++ route backend, starts the local server, and opens the page in your
browser. `start_web.bat` remains as an alias. To start from a terminal:

```powershell
python run_web.py
```

Leave the launcher terminal open while you use the app; press `Ctrl+C` to
stop it. The server binds to this computer only and uses no third-party
packages. If port 8000 is occupied, the launcher selects an available port
from 8000 through 8019. The actual URL is printed in the terminal.

The app's city and route changes are saved in `data\routes.txt`. Both the
browser and console app read this same file. Back it up before making
substantial changes.

## Host publicly on Render

The project includes a Docker setup and Render Blueprint in `render.yaml`.
See [deployment instructions](docs/DEPLOYMENT.md) before deploying. Public
hosting uses a paid Render web service and persistent disk so route changes
survive restarts; the Blueprint generates an admin token for protected edits.
For the `College_Project` monorepo layout, use `render.monorepo.yaml`.

## Build and run the console app

From the project root:

```powershell
g++ -std=c++17 -Wall -Wextra -pedantic -Iinclude src\main.cpp src\BusSystem.cpp src\Graph.cpp src\DSU.cpp -o busroute.exe
.\busroute.exe
```

The console menu also offers shortest-distance and fewest-stops preferences.

## Tests

Run the C++ graph tests:

```powershell
g++ -std=c++17 -Wall -Wextra -pedantic -Iinclude tests\GraphTests.cpp src\Graph.cpp -o graph_tests.exe
.\graph_tests.exe
```

Check the console network loader against its test fixture:

```powershell
g++ -std=c++17 -Wall -Wextra -pedantic -Iinclude tests\NetworkTests.cpp src\BusSystem.cpp src\Graph.cpp -o network_tests.exe
.\network_tests.exe
```

Run browser API, persistence, and routing tests:

```powershell
python -m unittest tests.test_web
```

## Documentation

- [Project overview](docs/PROJECT_OVERVIEW.md)
- [Architecture](docs/ARCHITECTURE.md)
- [User guide](docs/USER_GUIDE.md)
- [Development guide](docs/DEVELOPMENT.md)
- [Deployment guide](docs/DEPLOYMENT.md)

## Current scope

Distances are project-defined units, not verified real-world measurements.
Schedules, fares, live service status, and map locations are not included
because the project has no authoritative source data for them.
