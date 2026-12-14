# User guide

## Requirements

- Python 3.8 or newer.
- A C++17 compiler available as `g++`, or set the `CXX` environment variable
  to the compiler command.
- A web browser.

The browser app and API use only the Python standard library.

## Start the browser app

From `D:\busroute`, double-click `run_project.bat`, or run:

```powershell
python run_web.py
```

The launcher builds the C++ route API, starts the local server, and opens the
page in your browser. Keep the terminal open while using the app; press
`Ctrl+C` to stop it. Set `BUSROUTE_PORT` to choose a specific local port. If
8000 is already in use, it selects an available port between 8000 and 8019
and prints the URL.

## Find a route

1. Select the starting city and destination.
2. Choose **Shortest distance** to minimize the total edge weights, or
   **Fewest stops** to minimize the number of route legs. Fewest-stops ties
   are resolved by total distance.
3. Select **Find my route**. The result shows the city sequence, distance for
   each leg, and total distance.
4. Swap the endpoints with the arrow button if needed.

Distances use **project units**. The sample values are illustrative and are
not confirmed real-world distances.

## Manage the network

Open **Manage cities & routes** below the planner:

- Add a city or rename an existing city.
- Add a bidirectional route between two different cities.
- Change a route's distance or remove the route.
- Delete a city only after removing all routes attached to it.

Names must be unique (case-insensitive), contain 1–80 characters, and cannot
contain tabs or line breaks. Distances are whole numbers from zero through
2,147,483,647. Each city pair can have only one route.

Changes are saved to `data\routes.txt` and are shared by the browser and
console app. City indexes in route records are updated if a disconnected city
is removed.

## Use the hosted app

For the Render deployment steps, paid-service details, and persistent-data
behavior, see [Deployment guide](DEPLOYMENT.md). Public route searches are
available to everyone. Network edits require the administrator token
configured in the Render service environment; enter it in the access panel
above the planner. The token is kept in the current browser tab and is never
included in the app's source files.

## Run the console app

```powershell
g++ -std=c++17 -Wall -Wextra -pedantic -Iinclude src\main.cpp src\BusSystem.cpp src\Graph.cpp src\DSU.cpp -o busroute.exe
.\busroute.exe
```

The console menu uses the same network file and offers the same two route
preferences.

## Network file format

The file is UTF-8, tab-delimited, and contains all city records before route
records:

```text
CITY<TAB>Delhi
CITY<TAB>Noida
ROUTE<TAB>0<TAB>1<TAB>4
```

City indexes are their zero-based order in the file. Routes are bidirectional.
Blank lines are allowed. Route records must refer to existing cities, connect
different cities, and contain a non-negative integer distance. The browser
validates edits and writes the file atomically.
