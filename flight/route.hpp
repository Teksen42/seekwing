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
// point. vision/tracks.py does the same calculation, and test_route.cpp checks that the two agree.
std::vector<Place> search(double width, double length, double spacing);

// A square with this side around each find, in the order given. Each square begins at its nearest corner.
std::vector<Place> around(Place start, const std::vector<Place>& finds, double side);

// The whole route at one altitude.
std::vector<Stop> level(const std::vector<Place>& route, double altitude);

// The route flown backwards at a lower altitude, with a vertical descent where it ended and a vertical climb where it
// began.
std::vector<Stop> back_lower_down(const std::vector<Stop>& there, double altitude);

// The second round around a find, after the round `there` with this side at search altitude. It is the way back lower
// down. Over tall trees `altitude` is that of the search, and the round is then a wider square there, with the same angle
// to the find as the usual one from the lowest altitude. aside() in vision/second_look.py is the same calculation.
std::vector<Stop> second_round(const std::vector<Stop>& there, Place find, double side, double lowest, double altitude);

// The altitude for find number `find`, from the heights measured so far. Empty if it has not been measured yet or lies
// outside lowest..highest.
std::optional<double> height_for(const std::vector<double>& heights, std::size_t find, double lowest, double highest);

GlobalPlace to_global(GlobalPlace origin, Place place);

// PX4 converts to metres on a spherical earth. This corrects them to the WGS84 ellipsoid.
Place from_sphere(GlobalPlace origin, Place place);
