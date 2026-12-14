#include "../include/BusSystem.h"

#include <iostream>
#include <stdexcept>
#include <string>

namespace {
void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}
}

int main() {
    try {
        BusSystem busSystem(0);
        require(busSystem.loadNetwork("tests\\fixtures\\network.txt"),
                "The network test fixture should load.");
        require(busSystem.getCities().size() == 5,
                "The network fixture should contain five cities.");
        require(busSystem.getCityIndex("Delhi") == 0,
                "Delhi should be the first city in the shared network.");

        const RouteResult shortest =
            busSystem.shortestRoute(0, 4, RoutePreference::ShortestDistance);
        require(shortest.reachable && shortest.totalDistance == 14,
                "The fixture shortest-distance route should total 14.");
        require(shortest.legDistances.size() == 4,
                "The fixture route should report four leg distances.");

        const RouteResult fewest =
            busSystem.shortestRoute(0, 2, RoutePreference::FewestStops);
        require(fewest.reachable && fewest.path.size() == 2 &&
                    fewest.totalDistance == 10,
                "Fewest-stops should choose the direct Delhi-Ghaziabad route.");
    } catch (const std::exception& error) {
        std::cerr << "Test failed: " << error.what() << '\n';
        return 1;
    }

    std::cout << "All network tests passed.\n";
    return 0;
}
