// The routes the drone flies, and the conversion from metres to latitude and longitude.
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

// A waypoint. The altitude is metres above the take-off point.
struct Stop {
    Place place;
    double altitude;
};

// The four corners in flying order. The last one is the take-off point.
std::vector<Place> square(double side);

// Parallel tracks back and forth over a field, and home again. The field extends north and east from the take-off
// point. vision/flights/tracks.py does the same calculation, and test_route.cpp checks that the two agree.
std::vector<Place> search(double width, double length, double spacing);

// The tracks midway between those of search(), for a second search at another angle. They begin at the end nearest to
// `start`, and do not go home. Empty for a field with only one track.
std::vector<Place> between(Place start, double width, double length, double spacing);

// Whether the finder has answered every find and none of them is a person. `answered` is what it has written so far: the
// number of answers, and the number of people among them.
bool nobody_among(const std::vector<double>& answered, std::size_t finds);

// A square with this side around each find, in the order given. Each square begins at its nearest corner.
std::vector<Place> around(Place start, const std::vector<Place>& finds, double side);

// The whole route at one altitude.
std::vector<Stop> level(const std::vector<Place>& route, double altitude);

// The route flown backwards at a lower altitude, with a vertical descent where it ended and a vertical climb where it
// began.
std::vector<Stop> back_lower_down(const std::vector<Stop>& there, double altitude);

// The altitude for find number `find`, from the heights measured so far. Empty if it has not been measured yet or lies
// outside lowest..highest.
std::optional<double> height_for(const std::vector<double>& heights, std::size_t find, double lowest, double highest);

GlobalPlace to_global(GlobalPlace origin, Place place);

// PX4 converts to metres on a spherical earth. This corrects them to the WGS84 ellipsoid.
Place from_sphere(GlobalPlace origin, Place place);
