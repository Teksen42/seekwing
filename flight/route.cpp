#include "route.hpp"

#include <cmath>
#include <numbers>

std::vector<Place> square(double side)
{
    return {{side, 0}, {side, side}, {0, side}, {0, 0}};
}

std::vector<Place> search(double width, double length, double spacing)
{
    const int tracks = static_cast<int>(std::ceil(width / spacing));
    const double first = (width - (tracks - 1) * spacing) / 2;
    std::vector<Place> route;
    for (int i = 0; i < tracks; ++i) {
        const double east = first + i * spacing;
        const bool northwards = i % 2 == 0;
        route.push_back({northwards ? 0 : length, east});
        route.push_back({northwards ? length : 0, east});
    }
    route.push_back({0, 0});
    return route;
}

static constexpr double degrees = 180 / std::numbers::pi;

struct Radii {
    double north;
    double east;  // of the ellipsoid itself. The circle of latitude is cos(latitude) times this.
};

// The simulator turns metres into latitude and longitude on the WGS84 ellipsoid. MAVSDK and PX4
// use a sphere, and the two differ by 0.3 % to the east: 0.6 m on a field of 200 m.
static Radii wgs84(GlobalPlace origin)
{
    constexpr double equator = 6378137.0;
    constexpr double eccentricity_2 = 0.00669437999014;  // squared
    const double w = 1 - eccentricity_2 * std::pow(std::sin(origin.latitude / degrees), 2);
    return {equator * (1 - eccentricity_2) / std::pow(w, 1.5), equator / std::sqrt(w)};
}

GlobalPlace to_global(GlobalPlace origin, Place place)
{
    const auto radius = wgs84(origin);
    return {origin.latitude + place.north / radius.north * degrees,
            origin.longitude + place.east / (radius.east * std::cos(origin.latitude / degrees)) * degrees};
}

Place from_sphere(GlobalPlace origin, Place place)
{
    constexpr double sphere = 6371000.0;  // CONSTANTS_RADIUS_OF_EARTH in PX4's geo.h
    const auto radius = wgs84(origin);
    return {place.north * radius.north / sphere, place.east * radius.east / sphere};
}
