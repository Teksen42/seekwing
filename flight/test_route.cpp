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

// The test field. The expected places are what vision/flights/tracks.py gives for it:
// python3 -c "from vision.flights.tracks import *; print(parallel_tracks(200, 200, 28))"
static void search_covers_the_field_and_goes_home()
{
    check_route("field of 200 x 200 m", search(200, 200, 28),
                {{0, 2}, {200, 2}, {200, 30}, {0, 30}, {0, 58}, {200, 58}, {200, 86}, {0, 86},
                 {0, 114}, {200, 114}, {200, 142}, {0, 142}, {0, 170}, {200, 170}, {200, 198}, {0, 198},
                 {0, 0}});
    check_route("one track in the middle of a narrow field", search(20, 50, 28),
                {{0, 10}, {50, 10}, {0, 0}});
}

static void a_second_search_goes_between_the_first_tracks()
{
    // The first tracks are 2, 30, 58, 86, 114, 142, 170 and 198 m east.
    const std::vector<Place> eastwards{{0, 16}, {200, 16}, {200, 44}, {0, 44}, {0, 72}, {200, 72}, {200, 100},
                                       {0, 100}, {0, 128}, {200, 128}, {200, 156}, {0, 156}, {0, 184}, {200, 184}};
    check_route("between the tracks, from the west", between({50, 60}, 200, 200, 28), eastwards);
    check_route("between the tracks, from the east", between({150, 160}, 200, 200, 28),
                {eastwards.rbegin(), eastwards.rend()});
    check_route("nothing between one track", between({0, 0}, 20, 50, 28), {});
}

static void it_searches_again_only_when_every_answer_is_no()
{
    check("two finds, two answers, no person", nobody_among({2, 0}, 2), true, 0);
    check("nothing was found", nobody_among({0, 0}, 0), true, 0);
    check("one of them is a person", nobody_among({2, 1}, 2), false, 0);
    check("one has no answer yet", nobody_among({1, 0}, 2), false, 0);
    check("nothing has been written", nobody_among({}, 0), false, 0);
}

// From (0, 198), where the search ends, (94, 56) is the nearest corner of the square around (100, 50), and that square
// ends at (94, 44). From there the nearest corner around (10, 190) is (16, 184), although that find was nearer at
// first.
static void finds_are_looked_at_again_in_the_order_given()
{
    check_route("around two finds", around({0, 198}, {{100, 50}, {10, 190}}, 12),
                {{94, 56}, {106, 56}, {106, 44}, {94, 44}, {16, 184}, {4, 184}, {4, 196}, {16, 196}});
    check_route("around nothing", around({0, 198}, {}, 12), {});
}

static void check_stops(const std::string& name, const std::vector<Stop>& got, const std::vector<Stop>& expected)
{
    check(name + ": number of stops", got.size(), expected.size(), 0);
    for (std::size_t i = 0; i < std::min(got.size(), expected.size()); ++i) {
        const auto stop = name + ": stop " + std::to_string(i);
        check(stop + ", north", got[i].place.north, expected[i].place.north, 0);
        check(stop + ", east", got[i].place.east, expected[i].place.east, 0);
        check(stop + ", altitude", got[i].altitude, expected[i].altitude, 0);
    }
}

// The descent and the climb are vertical and the route is the same, so the drone is never low over a place that it has
// not just seen from above.
static void the_way_back_is_the_same_but_lower()
{
    const auto there = level({{94, 56}, {106, 56}, {106, 44}}, 40);
    check_stops("there", there, {{{94, 56}, 40}, {{106, 56}, 40}, {{106, 44}, 40}});
    check_stops("back", back_lower_down(there, 25),
                {{{106, 44}, 40}, {{106, 44}, 25}, {{106, 56}, 25}, {{94, 56}, 25}, {{94, 56}, 40}});
    check_stops("back from nowhere", back_lower_down({}, 25), {});
}

// The heights arrive one at a time, in the order the finds are visited. Whenever a height is missing or implausible the
// drone stays at search altitude.
static void each_find_has_its_own_height()
{
    const struct { std::string name; std::vector<double> heights; std::size_t find; double expected; } table[] = {
        {"the first", {31, 27}, 0, 31},   {"the second", {31, 27}, 1, 27}, {"not measured yet", {31, 27}, 2, 0},
        {"nobody measures", {}, 0, 0},    {"the lowest", {25}, 0, 25},     {"too low", {31, 24.9}, 1, 0},
        {"the highest", {40}, 0, 40},     {"too high", {40.1}, 0, 0},      {"not a number", {std::nan("")}, 0, 0}};
    for (const auto& row : table) {
        check("height for a find, " + row.name, height_for(row.heights, row.find, 25, 40).value_or(0), row.expected, 0);
    }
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
// From south to north the radius is 6335439 / (1 - 0.00669438 x 0.75)^1.5 = 6383454 m, which is 0.195 % more.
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
    a_second_search_goes_between_the_first_tracks();
    it_searches_again_only_when_every_answer_is_no();
    finds_are_looked_at_again_in_the_order_given();
    the_way_back_is_the_same_but_lower();
    each_find_has_its_own_height();
    a_degree_has_the_known_length();
    px4_counts_its_metres_on_a_sphere();
    if (failures == 0) {
        std::cout << "All tests passed\n";
    }
    return failures;
}
