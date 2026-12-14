#include "../include/BusSystem.h"

#include <iostream>
#include <string>

namespace {
void printHeader() {
    std::cout << "\n"
              << "+--------------------------------------------------+\n"
              << "|                 BUS ROUTE FINDER                 |\n"
              << "|       Find the shortest path between cities      |\n"
              << "+--------------------------------------------------+\n";
}

void printMenu() {
    std::cout << "\n"
              << "+-------------------- MAIN MENU -------------------+\n"
              << "|  [1] View available cities                       |\n"
              << "|  [2] Find a route                                 |\n"
              << "|  [3] Exit                                          |\n"
              << "+--------------------------------------------------+\n"
              << "Select an option [1-3]: ";
}

std::string trim(const std::string& value) {
    const std::string whitespace = " \t\r\n";
    const std::size_t first = value.find_first_not_of(whitespace);
    if (first == std::string::npos) {
        return "";
    }
    const std::size_t last = value.find_last_not_of(whitespace);
    return value.substr(first, last - first + 1);
}

void menu(BusSystem& busSystem) {
    printHeader();
    while (true) {
        printMenu();

        std::string choice;
        if (!std::getline(std::cin, choice)) {
            return;
        }
        choice = trim(choice);

        if (choice == "3") {
            std::cout << "\nThank you for using Bus Route Finder.\n";
            return;
        }

        if (choice == "1") {
            busSystem.showCities();
        } else if (choice == "2") {
            busSystem.showCities();
            std::string source;
            std::string destination;
            std::cout << "\nEnter source city name: ";
            if (!std::getline(std::cin, source)) {
                return;
            }
            source = trim(source);
            std::cout << "Enter destination city name: ";
            if (!std::getline(std::cin, destination)) {
                return;
            }
            destination = trim(destination);

            const int sourceIndex = busSystem.getCityIndex(source);
            const int destinationIndex = busSystem.getCityIndex(destination);
            if (sourceIndex == -1) {
                std::cout << "\n[!] Unknown city: " << source << '\n';
            } else if (destinationIndex == -1) {
                std::cout << "\n[!] Unknown city: " << destination << '\n';
            } else {
                std::cout << "Route preference: 1) shortest distance, 2) fewest stops: ";
                std::string preference;
                if (!std::getline(std::cin, preference)) {
                    return;
                }
                preference = trim(preference);
                if (preference == "2") {
                    busSystem.findRoute(
                        sourceIndex, destinationIndex, RoutePreference::FewestStops);
                } else if (preference == "1") {
                    busSystem.findRoute(sourceIndex, destinationIndex);
                } else {
                    std::cout << "\n[!] Invalid route preference.\n";
                }
            }
        } else {
            std::cout << "\n[!] Invalid choice. Please enter 1, 2, or 3.\n";
        }
    }
}
}

int main(int argc, char* argv[]) {
    const std::string networkFile = argc > 1 ? argv[1] : "data/routes.txt";
    BusSystem busSystem(0);

    if (!busSystem.loadNetwork(networkFile)) {
        return 1;
    }

    menu(busSystem);

    return 0;
}