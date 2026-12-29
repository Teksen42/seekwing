// The routes the drone flies, and the step from metres to latitude and longitude.
#pragma once

#include <cstddef>
#include <optional>
#include <vector>

// Metres from the middle of the world.
struct Place {
    double north;
    double east;
};

struct GlobalPlace {
    double latitude;
    double longitude;
};

// Where the drone has to be, and how high over the place where it took off.
struct Stop {
    Place place;
    double altitude;
};

// The four corners in the order they are flown. The last one is where the drone took off.
std::vector<Place> square(double side);

// Back and forth over a field that begins at the start and goes north and east, and home again.
// vision/tracks.py is the same calculation, and the two are compared in the tests.
std::vector<Place> search(double width, double length, double spacing);

// Around each of the finds in a square with this side, in the order they are given, each from its nearest corner.
std::vector<Place> around(Place start, const std::vector<Place>& finds, double side);

// The whole route at one altitude.
std::vector<Stop> level(const std::vector<Place>& route, double altitude);

// The same way back, lower down: straight down where that route ended, and straight up again where it began.
std::vector<Stop> back_lower_down(const std::vector<Stop>& there, double altitude);

// How high to be over the find with this number, when these are the heights that have been measured so far. Nothing if it has
// not been measured, or if the height is not from lowest to highest.
std::optional<double> height_for(const std::vector<double>& heights, std::size_t find, double lowest, double highest);

GlobalPlace to_global(GlobalPlace origin, Place place);

// PX4 counts its metres on a sphere. This gives the metres on the real shape of the earth.
Place from_sphere(GlobalPlace origin, Place place);
