# Project overview

## Purpose

The Bus Route System is a route-planning and network-management app. It has a
C++ console interface and a browser UI served by Python. The browser lets users
edit cities and connections; route calculations run through the project's C++
graph implementation. It can run locally or be hosted publicly with protected
network editing and persistent route data.

## Features

- Add and rename cities; remove a city after its connected routes are removed.
- Add, edit, and remove bidirectional routes.
- Persist network changes in one shared data file.
- Find routes optimized for shortest distance or fewest stops.
- Show the complete city sequence, each leg's distance, and the total.
- Validate names, indexes, route duplication, and distance input.
- Run the browser app locally without third-party Python packages.
- Host the browser app on Render with persistent storage and admin-only edits.

## Current model

The starter network includes Delhi, Noida, Ghaziabad, Meerut, and Haridwar.
Users can change the live network in the browser's management section, so the
contents of `data\routes.txt` may differ from the starter data. Distances are
project-defined non-negative integer units, not verified real-world
measurements.

## Scope and limitations

This is not a live transit service. It has no schedules, fares, transfers,
traffic data, service alerts, maps, or general user accounts. Those features
require trustworthy data and broader operational requirements. Public hosting
is documented in [Deployment guide](DEPLOYMENT.md).

The `DSU` module is retained in the source but is not used by current route
searches.
