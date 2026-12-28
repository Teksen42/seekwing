#include "route.hpp"

#include <algorithm>
#include <cmath>
#include <iostream>
#include <string>

static int failures = 0;

static void check(const std::string& what, double got, double expected, double tolerance)
{
    if (!(std::abs(got - expected) <= tolerance)) {
        std::cerr << "FAILED " << what << ": got " << got << ", expected " << expected << '\n';
        ++failures;
    }
}

static void square_goes_north_east_south_west()
{
    const auto corners = square(40);
    check("number of corners", corners.size(), 4, 0);
    const Place expected[] = {{40, 0}, {40, 40}, {0, 40}, {0, 0}};
    for (int i = 0; i < 4; ++i) {
        check("north of corner " + std::to_string(i), corners[i].north, expected[i].north, 0);
        check("east of corner " + std::to_string(i), corners[i].east, expected[i].east, 0);
    }
}

static void check_route(const std::string& name, const std::vector<Place>& got,
                        const std::vector<Place>& expected)
{
    check(name + ": number of places", got.size(), expected.size(), 0);
    for (std::size_t i = 0; i < std::min(got.size(), expected.size()); ++i) {
        check(name + ": north of place " + std::to_string(i), got[i].north, expected[i].north, 1e-9);
        check(name + ": east of place " + std::to_string(i), got[i].east, expected[i].east, 1e-9);
    }
}

// The field in PLAN.md phase 3. The expected places are what vision/tracks.py gives for it:
// python3 -c "from tracks import *; print(parallel_tracks(200, 200, 28))"
static void search_covers_the_field_and_goes_home()
{
    check_route("field of 200 x 200 m", search(200, 200, 28),
                {{0, 2}, {200, 2}, {200, 30}, {0, 30}, {0, 58}, {200, 58}, {200, 86}, {0, 86},
                 {0, 114}, {200, 114}, {200, 142}, {0, 142}, {0, 170}, {200, 170}, {200, 198}, {0, 198},
                 {0, 0}});
    check_route("one track in the middle of a narrow field", search(20, 50, 28),
                {{0, 10}, {50, 10}, {0, 0}});
}

// From (0, 198), where the search ends, (94, 56) is the nearest corner around (100, 50), and the round ends in
// (94, 44). From there the nearest corner around (10, 190) is (16, 184), although that find was nearer at first.
static void finds_are_looked_at_again_in_the_order_given()
{
    check_route("around two finds", around({0, 198}, {{100, 50}, {10, 190}}, 12),
                {{94, 56}, {106, 56}, {106, 44}, {94, 44}, {16, 184}, {4, 184}, {4, 196}, {16, 196}});
    check_route("around nothing", around({0, 198}, {}, 12), {});
}

// Length of a degree of latitude and of longitude in metres:
// https://en.wikipedia.org/wiki/Geographic_coordinate_system#Length_of_a_degree
static void a_degree_has_the_known_length()
{
    const struct { double latitude, north, east; } table[] = {
        {0, 110574, 111320}, {45, 111132, 78847}, {60, 111412, 55800}};
    for (const auto& row : table) {
        // A hundredth of a degree, because the length changes with latitude.
        const auto moved = to_global({row.latitude, 8.5}, {row.north / 100, row.east / 100});
        const auto at = " at latitude " + std::to_string(row.latitude);
        check("latitude" + at, moved.latitude, row.latitude + 0.01, 1e-6);
        check("longitude" + at, moved.longitude, 8.51, 1e-6);
    }
}

// On a sphere of 6371 km a circle of latitude at 60 degrees is 6371000 x cos 60 = 3185500 m in radius.
// On the ellipsoid it is 6378137 / sqrt(1 - 0.00669438 x 0.75) x 0.5 = 3197105 m, which is 0.364 % more.
// The other way the radius is 6335439 / (1 - 0.00669438 x 0.75)^1.5 = 6383454 m, which is 0.195 % more.
static void px4_counts_its_metres_on_a_sphere()
{
    const auto place = from_sphere({60, 8.5}, {100, 200});
    check("north from the sphere", place.north, 100.195, 0.001);
    check("east from the sphere", place.east, 200.729, 0.001);
}

int main()
{
    square_goes_north_east_south_west();
    search_covers_the_field_and_goes_home();
    finds_are_looked_at_again_in_the_order_given();
    a_degree_has_the_known_length();
    px4_counts_its_metres_on_a_sphere();
    if (failures == 0) {
        std::cout << "All tests passed\n";
    }
    return failures;
}
