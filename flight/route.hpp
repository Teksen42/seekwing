// The routes the drone flies, and the step from metres to latitude and longitude.
#pragma once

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

// The four corners in the order they are flown. The last one is where the drone took off.
std::vector<Place> square(double side);

// Back and forth over a field that begins at the start and goes north and east, and home again.
// vision/tracks.py is the same calculation, and the two are compared in the tests.
std::vector<Place> search(double width, double length, double spacing);

// Around each of the finds in a square with this side, in the order they are given, each from its nearest corner.
std::vector<Place> around(Place start, const std::vector<Place>& finds, double side);

GlobalPlace to_global(GlobalPlace origin, Place place);

// PX4 counts its metres on a sphere. This gives the metres on the real shape of the earth.
Place from_sphere(GlobalPlace origin, Place place);
