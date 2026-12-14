#include "../include/BusSystem.h"

#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <tuple>
#include <utility>

namespace {
std::size_t checkedCityCount(int count) {
    if (count < 0) {
        throw std::invalid_argument("City count cannot be negative.");
    }
    return static_cast<std::size_t>(count);
}
}

BusSystem::BusSystem(int n) : g(n), city(checkedCityCount(n)) {}

void BusSystem::setCity(int idx, const std::string& name) {
    if (idx < 0 || static_cast<std::size_t>(idx) >= city.size()) {
        throw std::out_of_range("City index is outside the bus system.");
    }
    city[idx] = name;
}

void BusSystem::addRoute(int u, int v, int d) {
    g.addEdge(u, v, d);
}

bool BusSystem::loadRoutes(const std::string& file) {
    std::ifstream input(file);
    if (!input) {
        std::cerr << "Error: could not open routes file: " << file << '\n';
        return false;
    }

    std::vector<std::tuple<int, int, int>> routes;
    std::string line;
    std::size_t lineNumber = 0;
    while (std::getline(input, line)) {
        ++lineNumber;
        std::istringstream row(line);
        row >> std::ws;
        if (row.eof()) {
            continue;
        }

        int u;
        int v;
        int distance;
        std::string extra;
        if (!(row >> u >> v >> distance) || (row >> extra)) {
            std::cerr << "Error: malformed route on line " << lineNumber
                      << " of " << file << ". Expected: source destination distance.\n";
            return false;
        }
        if (u < 0 || v < 0 ||
            static_cast<std::size_t>(u) >= city.size() ||
            static_cast<std::size_t>(v) >= city.size() ||
            distance < 0) {
            std::cerr << "Error: invalid route on line " << lineNumber
                      << " of " << file << ". Check city indexes and distance.\n";
            return false;
        }
        routes.emplace_back(u, v, distance);
    }

    if (input.bad()) {
        std::cerr << "Error: failed while reading routes file: " << file << '\n';
        return false;
    }

    for (const auto& route : routes) {
        addRoute(std::get<0>(route), std::get<1>(route), std::get<2>(route));
    }
    return true;
}

bool BusSystem::loadNetwork(const std::string& file) {
    std::ifstream input(file);
    if (!input) {
        std::cerr << "Error: could not open network file: " << file << '\n';
        return false;
    }

    std::vector<std::string> loadedCities;
    std::vector<std::tuple<int, int, int>> loadedRoutes;
    std::string line;
    std::size_t lineNumber = 0;
    bool sawRoute = false;
    while (std::getline(input, line)) {
        ++lineNumber;
        if (line.empty()) {
            continue;
        }

        const std::size_t firstTab = line.find('\t');
        if (firstTab == std::string::npos) {
            std::cerr << "Error: malformed network entry on line " << lineNumber
                      << " of " << file << ".\n";
            return false;
        }
        const std::string type = line.substr(0, firstTab);
        const std::string fields = line.substr(firstTab + 1);
        if (type == "CITY") {
            if (sawRoute || fields.empty() || fields.find('\t') != std::string::npos) {
                std::cerr << "Error: invalid city entry on line " << lineNumber
                          << " of " << file << ". Cities must precede routes.\n";
                return false;
            }
            loadedCities.push_back(fields);
            continue;
        }
        if (type != "ROUTE") {
            std::cerr << "Error: unknown network entry on line " << lineNumber
                      << " of " << file << ".\n";
            return false;
        }

        sawRoute = true;
        std::istringstream row(fields);
        char separator1 = '\0';
        char separator2 = '\0';
        int u;
        int v;
        int distance;
        if (!(row >> u) || !row.get(separator1) || !(row >> v) ||
            !row.get(separator2) || !(row >> distance) ||
            separator1 != '\t' || separator2 != '\t') {
            std::cerr << "Error: malformed route on line " << lineNumber
                      << " of " << file << ". Expected ROUTE<TAB>source<TAB>destination<TAB>distance.\n";
            return false;
        }
        row >> std::ws;
        if (!row.eof()) {
            std::cerr << "Error: malformed route on line " << lineNumber
                      << " of " << file << ". Extra route data is not allowed.\n";
            return false;
        }
        if (u < 0 || v < 0 || static_cast<std::size_t>(u) >= loadedCities.size() ||
            static_cast<std::size_t>(v) >= loadedCities.size() || u == v || distance < 0) {
            std::cerr << "Error: invalid route on line " << lineNumber
                      << " of " << file << ". Check city indexes and distance.\n";
            return false;
        }
        loadedRoutes.emplace_back(u, v, distance);
    }

    if (input.bad() || loadedCities.empty()) {
        std::cerr << "Error: could not read a valid network from " << file << ".\n";
        return false;
    }

    Graph loadedGraph(static_cast<int>(loadedCities.size()));
    try {
        for (const auto& route : loadedRoutes) {
            loadedGraph.addEdge(std::get<0>(route), std::get<1>(route), std::get<2>(route));
        }
    } catch (const std::exception& error) {
        std::cerr << "Error: invalid route in " << file << ": " << error.what() << '\n';
        return false;
    }

    city = std::move(loadedCities);
    g = std::move(loadedGraph);
    return true;
}

RouteResult BusSystem::shortestRoute(
    int src,
    int dest,
    RoutePreference preference) const {
    return g.shortestPath(src, dest, preference);
}

void BusSystem::findRoute(int src, int dest, RoutePreference preference) {
    const RouteResult result = shortestRoute(src, dest, preference);
    if (!result.reachable) {
        std::cout << "\n+---------------- ROUTE NOT FOUND ----------------+\n"
                  << "| No route is available between " << city[src]
                  << " and " << city[dest] << ".\n"
                  << "+--------------------------------------------------+\n";
        return;
    }

    std::cout << "\n+---------------- SELECTED ROUTE -----------------+\n"
              << "| ";
    for (std::size_t i = 0; i < result.path.size(); ++i) {
        if (i > 0) {
            std::cout << " -> ";
        }
        std::cout << city[result.path[i]];
    }
    for (std::size_t i = 0; i < result.legDistances.size(); ++i) {
        std::cout << "\n| Leg " << i + 1 << ": " << city[result.path[i]]
                  << " to " << city[result.path[i + 1]]
                  << " - " << result.legDistances[i] << " project units";
    }
    std::cout << "\n| Total distance: " << result.totalDistance
              << "\n+--------------------------------------------------+\n";
}

void BusSystem::showCities() const {
    std::size_t cityWidth = 4;
    for (const std::string& name : city) {
        if (name.size() > cityWidth) {
            cityWidth = name.size();
        }
    }

    const std::string border = "+" + std::string(cityWidth + 10, '-') + "+";
    std::cout << "\n" << border << '\n'
              << "| " << std::left << std::setw(3) << "ID"
              << "| " << std::setw(static_cast<int>(cityWidth)) << "City"
              << " |\n"
              << border << '\n';
    for (std::size_t i = 0; i < city.size(); ++i) {
        std::cout << "| " << std::setw(3) << i
                  << "| " << std::setw(static_cast<int>(cityWidth)) << city[i]
                  << " |\n";
    }
    std::cout << border << std::right << '\n';
}

int BusSystem::getCityIndex(const std::string& name) const {
    for (std::size_t i = 0; i < city.size(); ++i) {
        if (city[i] == name) {
            return static_cast<int>(i);
        }
    }
    return -1;
}

const std::vector<std::string>& BusSystem::getCities() const {
    return city;
}