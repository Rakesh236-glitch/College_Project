#include "../include/Graph.h"

#include <iostream>
#include <stdexcept>
#include <string>

namespace {
void require(bool condition, const std::string& message) {
    if (!condition) {
        throw std::runtime_error(message);
    }
}

void testShortestRoute() {
    Graph graph(5);
    graph.addEdge(0, 1, 4);
    graph.addEdge(1, 2, 3);
    graph.addEdge(2, 3, 2);
    graph.addEdge(3, 4, 5);
    graph.addEdge(0, 2, 10);

    const RouteResult route = graph.shortestPath(0, 4);
    require(route.reachable, "Expected a route from city 0 to city 4.");
    require(route.totalDistance == 14, "Expected shortest distance 14.");
    require(route.path == std::vector<int>({0, 1, 2, 3, 4}),
            "Expected the route through cities 1, 2, and 3.");
    require(route.legDistances == std::vector<long long>({4, 3, 2, 5}),
            "Expected the distance for every leg.");
}

void testRoutePreferences() {
    Graph graph(4);
    graph.addEdge(0, 1, 2);
    graph.addEdge(1, 3, 2);
    graph.addEdge(0, 2, 2);
    graph.addEdge(2, 3, 2);
    graph.addEdge(0, 3, 7);

    const RouteResult shortestDistance = graph.shortestPath(0, 3);
    require(shortestDistance.totalDistance == 4 &&
            shortestDistance.path.size() == 3,
            "Shortest-distance preference should select the four-unit route.");

    const RouteResult fewestStops =
        graph.shortestPath(0, 3, RoutePreference::FewestStops);
    require(fewestStops.totalDistance == 7 &&
            fewestStops.path == std::vector<int>({0, 3}),
            "Fewest-stops preference should select the direct route.");
    require(fewestStops.legDistances == std::vector<long long>({7}),
            "Fewest-stops route should report its leg distance.");
}

void testUnreachableRoute() {
    Graph graph(3);
    graph.addEdge(0, 1, 8);

    const RouteResult route = graph.shortestPath(0, 2);
    require(!route.reachable, "Expected city 2 to be unreachable.");
    require(route.path.empty(), "Unreachable route should not contain a path.");
}

void testSameCityAndZeroDistance() {
    Graph graph(2);
    graph.addEdge(0, 1, 0);

    const RouteResult sameCity = graph.shortestPath(0, 0);
    require(sameCity.reachable && sameCity.totalDistance == 0,
            "A city should have a zero-distance route to itself.");
    require(sameCity.path == std::vector<int>({0}),
            "Same-city route should contain only that city.");

    const RouteResult zeroDistance = graph.shortestPath(0, 1);
    require(zeroDistance.reachable && zeroDistance.totalDistance == 0,
            "Zero-distance routes should be supported.");
}

void testInvalidRoutesAreRejected() {
    Graph graph(2);

    bool rejectedNegativeDistance = false;
    try {
        graph.addEdge(0, 1, -1);
    } catch (const std::invalid_argument&) {
        rejectedNegativeDistance = true;
    }
    require(rejectedNegativeDistance, "Negative distances must be rejected.");

    bool rejectedInvalidVertex = false;
    try {
        graph.shortestPath(0, 2);
    } catch (const std::out_of_range&) {
        rejectedInvalidVertex = true;
    }
    require(rejectedInvalidVertex, "Out-of-range city indexes must be rejected.");

    bool rejectedNegativeGraphSize = false;
    try {
        Graph invalidGraph(-1);
    } catch (const std::invalid_argument&) {
        rejectedNegativeGraphSize = true;
    }
    require(rejectedNegativeGraphSize, "Negative graph sizes must be rejected.");
}
}

int main() {
    try {
        testShortestRoute();
        testRoutePreferences();
        testUnreachableRoute();
        testSameCityAndZeroDistance();
        testInvalidRoutesAreRejected();
    } catch (const std::exception& error) {
        std::cerr << "Test failed: " << error.what() << '\n';
        return 1;
    }

    std::cout << "All graph tests passed.\n";
    return 0;
}
