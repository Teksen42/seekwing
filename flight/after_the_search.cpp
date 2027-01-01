#include "after_the_search.hpp"

#include <cmath>
#include <utility>

// Metres. The second look has never been tested from lower down, so a lower altitude is treated as an error.
static constexpr double LOWEST = 25;

AfterTheSearch::AfterTheSearch(Place at, double altitude, double side, std::optional<Field> again, Finder finder,
                               std::function<void(const std::string&, const std::string&)> log)
    : at(at), altitude(altitude), side(side), again(again), finder(std::move(finder)), log(std::move(log))
{
}

std::optional<Leg> AfterTheSearch::next()
{
    if (std::exchange(searching, false)) {
        if (searched_twice) {
            log("searched again", "");
        }
        read_finds();
    }
    if (!there.empty()) {
        return look_again();
    }
    if (done < finds.size()) {
        return look_from_above();
    }
    return search_again();
}

void AfterTheSearch::read_finds()
{
    const auto numbers = finder.finds(searched_twice);
    heard = numbers.has_value();
    const auto before = finds.size();
    for (std::size_t i = 0; numbers && i + 1 < numbers->size(); i += 2) {
        finds.push_back({(*numbers)[i], (*numbers)[i + 1]});
    }
    if (finds.size() == before) {
        log("not looking again", heard ? "nothing was found" : "no finds file");
    }
}

// The camera sees every tree on the way from directly above, and the finder measures them.
Leg AfterTheSearch::look_from_above()
{
    there = level(around(at, finds[done], side), altitude);
    at = there.front().place;  // the way back ends where this one begins
    return {"looking from above", "", there};
}

std::optional<Leg> AfterTheSearch::look_again()
{
    log("seen from above", "");
    const auto height = height_for(finder.heights(done + 1), done, LOWEST, altitude);
    // finder.py writes a valid height for every find, so without one it is late or has stopped. The finds that are left
    // are then dropped too, because nobody would look at the pictures of them.
    if (!height) {
        log("not looking again", "no safe altitude for this find");
        return {};
    }
    ++done;
    return Leg{"looking again", "from " + std::to_string(std::lround(*height)) + " m",
               back_lower_down(std::exchange(there, {}), *height)};
}

// If the finder is too slow or has stopped, a second search would be flown without anybody looking, so the drone goes
// home.
std::optional<Leg> AfterTheSearch::search_again()
{
    if (!again || searched_twice || !heard) {
        return {};
    }
    const auto tracks = between(at, again->width, again->length, again->spacing);
    if (tracks.empty() || !nobody_among(finder.answered(finds.size()), finds.size())) {
        return {};
    }
    searched_twice = searching = true;
    at = tracks.back();
    return Leg{"searching again", "nobody was found", level(tracks, altitude)};
}
