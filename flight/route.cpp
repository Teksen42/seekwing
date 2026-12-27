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

// The simulator turns metres into latitude and longitude on the WGS84 ellipsoid. MAVSDK and PX4
// use a sphere, and the two differ by 0.3 % to the east: 0.6 m on a field of 200 m.
GlobalPlace to_global(GlobalPlace origin, Place place)
{
    constexpr double equator = 6378137.0;
    constexpr double eccentricity_2 = 0.00669437999014;  // squared
    constexpr double degrees = 180 / std::numbers::pi;

    const double latitude = origin.latitude / degrees;
    const double w = 1 - eccentricity_2 * std::pow(std::sin(latitude), 2);
    const double radius_north = equator * (1 - eccentricity_2) / std::pow(w, 1.5);
    const double radius_east = equator / std::sqrt(w) * std::cos(latitude);
    return {origin.latitude + place.north / radius_north * degrees,
            origin.longitude + place.east / radius_east * degrees};
}
