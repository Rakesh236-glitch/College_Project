#pragma once

#include "Graph.h"
#include <string>
#include <vector>

class BusSystem {
    Graph g;
    std::vector<std::string> city;

public:
    explicit BusSystem(int n);

    void setCity(int idx, const std::string& name);

    void addRoute(int u, int v, int d);

    bool loadRoutes(const std::string& file);

    bool loadNetwork(const std::string& file);

    RouteResult shortestRoute(
        int src,
        int dest,
        RoutePreference preference = RoutePreference::ShortestDistance) const;

    void findRoute(
        int src,
        int dest,
        RoutePreference preference = RoutePreference::ShortestDistance);

    void showCities() const;

    int getCityIndex(const std::string& name) const;

    const std::vector<std::string>& getCities() const;
};