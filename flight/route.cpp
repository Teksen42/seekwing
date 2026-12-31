#include "route.hpp"

#include <algorithm>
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

static double metres_between(Place a, Place b)
{
    return std::hypot(a.north - b.north, a.east - b.east);
}

std::vector<Place> between(Place start, double width, double length, double spacing)
{
    auto route = search(width, length, spacing);
    route.resize(route.size() - 3);  // without the way home and the last track
    for (auto& place : route) {
        place.east += spacing / 2;
    }
    if (!route.empty() && metres_between(start, route.back()) < metres_between(start, route.front())) {
        std::reverse(route.begin(), route.end());
    }
    return route;
}

bool nobody_among(const std::vector<double>& answered, std::size_t finds)
{
    return answered.size() == 2 && answered[0] >= static_cast<double>(finds) && answered[1] == 0;
}

std::vector<Place> around(Place start, const std::vector<Place>& finds, double side)
{
    const double half = side / 2;
    std::vector<Place> route;
    for (const auto find : finds) {
        const auto nearer = [&start](Place a, Place b) { return metres_between(start, a) < metres_between(start, b); };
        // In flying order. The rotation below puts the nearest corner first.
        std::vector<Place> corners{{find.north - half, find.east - half}, {find.north - half, find.east + half},
                                   {find.north + half, find.east + half}, {find.north + half, find.east - half}};
        std::rotate(corners.begin(), std::min_element(corners.begin(), corners.end(), nearer), corners.end());
        route.insert(route.end(), corners.begin(), corners.end());
        start = corners.back();
    }
    return route;
}

std::vector<Stop> level(const std::vector<Place>& route, double altitude)
{
    std::vector<Stop> stops;
    for (const auto place : route) {
        stops.push_back({place, altitude});
    }
    return stops;
}

std::vector<Stop> back_lower_down(const std::vector<Stop>& there, double altitude)
{
    if (there.empty()) {
        return {};
    }
    std::vector<Stop> stops{there.back()};
    for (auto stop = there.rbegin(); stop != there.rend(); ++stop) {
        stops.push_back({stop->place, altitude});
    }
    stops.push_back(there.front());
    return stops;
}

std::optional<double> height_for(const std::vector<double>& heights, std::size_t find, double lowest, double highest)
{
    if (find < heights.size() && heights[find] >= lowest && heights[find] <= highest) {
        return heights[find];
    }
    return {};
}

static constexpr double degrees = 180 / std::numbers::pi;

struct Radii {
    double north;
    double east;  // of the ellipsoid itself. The circle of latitude is cos(latitude) times this.
};

// The simulator converts metres to latitude and longitude on the WGS84 ellipsoid. MAVSDK and PX4 use a sphere, and the
// two differ by 0.3 % to the east: 0.6 m on a field of 200 m.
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
