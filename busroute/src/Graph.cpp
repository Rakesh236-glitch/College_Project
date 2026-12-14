#include "../include/Graph.h"

#include <functional>
#include <limits>
#include <algorithm>
#include <queue>
#include <stdexcept>
#include <tuple>
#include <utility>

namespace {
std::size_t checkedVertexCount(int count) {
    if (count < 0) {
        throw std::invalid_argument("Graph size cannot be negative.");
    }
    return static_cast<std::size_t>(count);
}

void validateVertex(int vertex, std::size_t vertexCount) {
    if (vertex < 0 || static_cast<std::size_t>(vertex) >= vertexCount) {
        throw std::out_of_range("City index is outside the graph.");
    }
}
}

Graph::Graph(int n) : adj(checkedVertexCount(n)) {}

void Graph::addEdge(int u, int v, int d) {
    validateVertex(u, adj.size());
    validateVertex(v, adj.size());
    if (d < 0) {
        throw std::invalid_argument("Route distance cannot be negative.");
    }

    adj[u].push_back({v, d});
    adj[v].push_back({u, d});
}

RouteResult Graph::shortestPath(int src, int dest, RoutePreference preference) const {
    validateVertex(src, adj.size());
    validateVertex(dest, adj.size());

    const long long infinity = std::numeric_limits<long long>::max();
    std::vector<long long> primary(adj.size(), infinity);
    std::vector<long long> secondary(adj.size(), infinity);
    std::vector<int> parent(adj.size(), -1);
    std::vector<int> parentEdgeDistance(adj.size(), 0);
    primary[src] = 0;
    secondary[src] = 0;

    using QueueEntry = std::tuple<long long, long long, int>;
    std::priority_queue<QueueEntry, std::vector<QueueEntry>, std::greater<QueueEntry>> pq;
    pq.push({0, 0, src});

    while (!pq.empty()) {
        const QueueEntry top = pq.top();
        pq.pop();
        const long long currentPrimary = std::get<0>(top);
        const long long currentSecondary = std::get<1>(top);
        const int u = std::get<2>(top);
        if (currentPrimary != primary[u] || currentSecondary != secondary[u]) {
            continue;
        }

        for (const Edge& e : adj[u]) {
            const long long edgePrimary =
                preference == RoutePreference::ShortestDistance ? e.distance : 1;
            const long long edgeSecondary =
                preference == RoutePreference::ShortestDistance ? 1 : e.distance;
            if (currentPrimary > infinity - edgePrimary ||
                currentSecondary > infinity - edgeSecondary) {
                continue;
            }
            const long long candidatePrimary = currentPrimary + edgePrimary;
            const long long candidateSecondary = currentSecondary + edgeSecondary;
            if (candidatePrimary < primary[e.v] ||
                (candidatePrimary == primary[e.v] &&
                 candidateSecondary < secondary[e.v])) {
                primary[e.v] = candidatePrimary;
                secondary[e.v] = candidateSecondary;
                parent[e.v] = u;
                parentEdgeDistance[e.v] = e.distance;
                pq.push({candidatePrimary, candidateSecondary, e.v});
            }
        }
    }

    if (primary[dest] == infinity) {
        return {};
    }

    RouteResult result;
    result.reachable = true;
    result.totalDistance =
        preference == RoutePreference::ShortestDistance ? primary[dest] : secondary[dest];
    for (int vertex = dest; vertex != src; vertex = parent[vertex]) {
        result.path.push_back(vertex);
        result.legDistances.push_back(parentEdgeDistance[vertex]);
    }
    result.path.push_back(src);
    std::reverse(result.path.begin(), result.path.end());
    std::reverse(result.legDistances.begin(), result.legDistances.end());
    return result;
}