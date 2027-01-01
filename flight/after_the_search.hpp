// Where the drone goes when the search is over: to each find twice, perhaps over the field once more, and home.
#pragma once

#include "route.hpp"

#include <cstddef>
#include <functional>
#include <optional>
#include <string>
#include <vector>

// What finder.py has written, asked for when it is needed. main.cpp reads the files, and the tests supply the answers.
struct Finder {
    // Metres north and east of each find from the search that is over. Empty if it has not written them.
    std::function<std::optional<std::vector<double>>(bool second_search)> finds;
    // A safe altitude for each find that has been seen from above. There are fewer than `least` if it is late.
    std::function<std::vector<double>(std::size_t least)> heights;
    // How many finds it has answered, and how many of them are people. It may be late here too.
    std::function<std::vector<double>(std::size_t finds)> answered;
};

struct Field {
    double width;
    double length;
    double spacing;  // of the tracks
};

// A part of the flight, without the way home. The name and the text are written in the log when it begins.
struct Leg {
    std::string name;
    std::string text;
    std::vector<Stop> route;
};

class AfterTheSearch {
public:
    // `at` is where the drone turned for home, `altitude` that of the search and `side` that of the square around a
    // find. `again` is the field to search once more if nobody is found.
    AfterTheSearch(Place at, double altitude, double side, std::optional<Field> again, Finder finder,
                   std::function<void(const std::string& name, const std::string& text)> log);

    // The next part of the flight, each time the drone has turned for home. Empty if it is to fly home.
    std::optional<Leg> next();

private:
    void read_finds();
    Leg look_from_above();
    std::optional<Leg> look_again();
    std::optional<Leg> search_again();

    Place at;
    const double altitude;
    const double side;
    const std::optional<Field> again;
    const Finder finder;
    const std::function<void(const std::string&, const std::string&)> log;
    std::vector<Place> finds{};
    std::size_t done = 0;  // how many of them the drone has been sent down to
    std::vector<Stop> there{};  // the square around the next find at search altitude. Empty when none is under way
    bool searching = true;
    bool searched_twice = false;
    bool heard = false;  // whether the finder has said what it found
};
