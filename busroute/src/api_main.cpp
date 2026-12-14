#include "../include/BusSystem.h"

#include <iostream>
#include <string>

namespace {
void writeError(const std::string& code, const std::string& message) {
    std::cout << "{\"error\":{\"code\":\"" << code
              << "\",\"message\":\"" << message << "\"}}\n";
}

bool parseNonNegativeInt(const char* value, int& result) {
    try {
        std::size_t parsedLength = 0;
        const int parsed = std::stoi(value, &parsedLength);
        if (value[parsedLength] != '\0' || parsed < 0) {
            return false;
        }
        result = parsed;
        return true;
    } catch (const std::exception&) {
        return false;
    }
}
}

int main(int argc, char* argv[]) {
    if (argc != 7 || std::string(argv[1]) != "--route") {
        std::cerr << "Usage: busroute_api --route SOURCE DESTINATION CITY_COUNT "
                     "distance|stops ROUTES_FILE\n";
        return 2;
    }

    int source;
    int destination;
    int cityCount;
    if (!parseNonNegativeInt(argv[2], source) ||
        !parseNonNegativeInt(argv[3], destination) ||
        !parseNonNegativeInt(argv[4], cityCount) ||
        source >= cityCount || destination >= cityCount || cityCount == 0) {
        writeError("invalid_city", "The requested city index is invalid.");
        return 0;
    }

    const std::string preferenceName = argv[5];
    RoutePreference preference;
    if (preferenceName == "distance") {
        preference = RoutePreference::ShortestDistance;
    } else if (preferenceName == "stops") {
        preference = RoutePreference::FewestStops;
    } else {
        writeError("invalid_preference", "Choose distance or stops as the route preference.");
        return 0;
    }

    BusSystem busSystem(cityCount);
    if (!busSystem.loadRoutes(argv[6])) {
        return 1;
    }

    const RouteResult route = busSystem.shortestRoute(source, destination, preference);
    std::cout << "{\"reachable\":" << (route.reachable ? "true" : "false")
              << ",\"distance\":";
    if (route.reachable) {
        std::cout << route.totalDistance;
    } else {
        std::cout << "null";
    }
    std::cout << ",\"path\":[";
    for (std::size_t i = 0; i < route.path.size(); ++i) {
        if (i > 0) {
            std::cout << ',';
        }
        std::cout << route.path[i];
    }
    std::cout << "],\"leg_distances\":[";
    for (std::size_t i = 0; i < route.legDistances.size(); ++i) {
        if (i > 0) {
            std::cout << ',';
        }
        std::cout << route.legDistances[i];
    }
    std::cout << "]}\n";
    return 0;
}
