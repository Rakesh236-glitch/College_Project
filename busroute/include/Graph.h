#pragma once

#include <cstddef>
#include <vector>

struct Edge {
    int v;
    int distance;
};

struct RouteResult {
    std::vector<int> path;
    std::vector<long long> legDistances;
    long long totalDistance = 0;
    bool reachable = false;
};

enum class RoutePreference {
    ShortestDistance,
    FewestStops
};

class Graph {
    std::vector<std::vector<Edge>> adj;

public:
    explicit Graph(int n);
    void addEdge(int u, int v, int d);
    RouteResult shortestPath(
        int src,
        int dest,
        RoutePreference preference = RoutePreference::ShortestDistance) const;
};