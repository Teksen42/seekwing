// Flies one mission in the simulator: takes off, follows the route, lands.
//
//   fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG square SIDE
//   fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG search WIDTH LENGTH SPACING [FINDS HEIGHTS SIDE]
//
// PORT is where PX4 sends its messages: 14540 for the first drone, 14541 for the next. Then comes
// the place it takes off from. The rest are metres and metres per second.
// LOG gets one line of JSON for each thing that happens, and for each place the drone believes it
// is in: metres from where it took off, and its attitude as a quaternion.
// FINDS and HEIGHTS are files that somebody else writes. FINDS comes when the search is over: the metres north and east
// of each find, each on a line. At each of them the drone first flies in a square with this SIDE, still as high as the
// search, so that the camera sees every tree on the way from right above. Then HEIGHTS gets a line more: an altitude over
// those trees. The drone goes straight down to it, the same way back, and straight up again.

#include "route.hpp"

#include <mavsdk/mavsdk.hpp>
#include <mavsdk/plugins/action/action.hpp>
#include <mavsdk/plugins/mission/mission.hpp>
#include <mavsdk/plugins/telemetry/telemetry.hpp>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <mutex>
#include <optional>
#include <string>
#include <thread>
#include <utility>

using namespace mavsdk;
using namespace std::chrono_literals;

// MAVSDK calls us from its own thread, so writing is guarded by a lock.
class Log {
public:
    Log(const std::string& path, GlobalPlace origin) : file(path), origin(origin)
    {
        file << std::fixed << std::setprecision(5);
    }

    void pose(const Telemetry::Odometry& drone)
    {
        const std::lock_guard guard(lock);
        now = drone.time_usec / 1e6;
        const auto place = from_sphere(origin, {drone.position_body.x_m, drone.position_body.y_m});
        const auto& q = drone.q;
        file << "{\"time\": " << now << ", \"north\": " << place.north << ", \"east\": " << place.east
             << ", \"altitude\": " << -drone.position_body.z_m << ", \"q\": [" << q.w << ", " << q.x << ", " << q.y
             << ", " << q.z << "]}" << std::endl;
    }

    void event(const std::string& name, const std::string& text = "")
    {
        const std::lock_guard guard(lock);
        file << "{\"time\": " << now << ", \"event\": " << std::quoted(name);
        if (!text.empty()) {
            file << ", \"text\": " << std::quoted(text);
        }
        file << "}" << std::endl;  // endl also empties the buffer, so the file can be followed
        std::cout << name << (text.empty() ? "" : ": ") << text << std::endl;
    }

private:
    std::ofstream file;
    GlobalPlace origin;
    std::mutex lock;
    double now = 0;
};

static Mission::MissionItem waypoint(GlobalPlace place, double altitude, double speed)
{
    Mission::MissionItem item;
    item.latitude_deg = place.latitude;
    item.longitude_deg = place.longitude;
    item.relative_altitude_m = static_cast<float>(altitude);
    item.speed_m_s = static_cast<float>(speed);
    // The nose points north all the way. Then the wide side of the picture always lies across
    // the search tracks, and the drone does not have to turn at the end of each one.
    item.yaw_deg = 0;
    return item;
}

// Seconds. In the first flights the drone was up to 3 m from the place 2 seconds after it was sent back, and there again after 4.
static constexpr float TURN_BACK = 4;

// Landing is part of the mission. If this program stops, PX4 notices that nobody answers, and then
// it flies home and lands (NAV_DLL_ACT).
static Mission::MissionPlan make_mission(GlobalPlace origin, const std::vector<Stop>& route, double speed, bool on_the_ground)
{
    Mission::MissionPlan plan;
    if (on_the_ground) {
        auto takeoff = waypoint(origin, route.front().altitude, speed);
        takeoff.vehicle_action = Mission::MissionItem::VehicleAction::Takeoff;
        plan.mission_items.push_back(takeoff);
    }
    for (const auto& stop : route) {
        plan.mission_items.push_back(waypoint(to_global(origin, stop.place), stop.altitude, speed));
    }
    if (!on_the_ground) {
        // The drone was on its way home when it got this, and counts as being at the first place because it is still near it. While it
        // waits it comes back there, before it goes down.
        plan.mission_items.front().loiter_time_s = TURN_BACK;
    }
    plan.mission_items.back().vehicle_action = Mission::MissionItem::VehicleAction::Land;
    return plan;
}

template <typename Result>
static void require(Log& log, const std::string& step, Result result)
{
    if (result != Result::Success) {
        log.event("failed", step + ": " + std::string(to_string(result)));
        // Leaves at once: the drone, if it is in the air, goes on with its mission and lands.
        std::exit(EXIT_FAILURE);
    }
    log.event(step);
}

// Asks again for ten seconds. Then the last answer counts.
template <typename Ask>
static auto until_success(Ask ask)
{
    auto result = ask();
    for (int tries = 1; result != decltype(result)::Success && tries < 20; ++tries) {
        std::this_thread::sleep_for(500ms);
        result = ask();
    }
    return result;
}

struct SecondLook {
    std::string finds;
    std::string heights;
    double side;
};

// Lower than this nobody has tried it, so an altitude under it is a mistake.
static constexpr double LOWEST = 25;

// The numbers in a file that somebody else writes. Waits this long for so many of them, while the drone is on its way home. In
// the simulator that may be five times as long for the drone, and after the search it has 50 seconds before it is home.
static std::vector<double> read_numbers(const std::string& path, std::size_t least)
{
    std::vector<double> numbers;
    for (int waited = 0; waited < 50; ++waited) {
        if (std::ifstream file(path); file) {
            numbers.assign(std::istream_iterator<double>(file), {});
            if (numbers.size() >= least) {
                break;
            }
        }
        std::this_thread::sleep_for(100ms);
    }
    return numbers;
}

// What the drone is told to do when the search is over. Nothing here may stop the program. Until PX4 has the whole of a new
// mission it keeps the old one, which goes home and lands, and each new one ends in the same way.
struct AfterTheSearch {
    Log& log;
    Mission& mission;
    const Action& action;
    const Telemetry& telemetry;
    const GlobalPlace origin;
    const double altitude;  // of the search
    const double speed;
    const std::atomic<bool>& going_home;  // true while the last item is flown
    const SecondLook look;
    Place at;  // where the drone turned for home
    std::vector<Place> finds{};
    std::size_t done = 0;  // how many of them it has been down to
    std::vector<Stop> there{};  // the way around the next one, when it has been seen from above

    void read_finds()
    {
        const auto numbers = read_numbers(look.finds, 0);
        for (std::size_t i = 0; i + 1 < numbers.size(); i += 2) {
            finds.push_back({numbers[i], numbers[i + 1]});
        }
        if (finds.empty()) {
            log.event("not looking again", std::filesystem::exists(look.finds) ? "nothing was found" : "nobody said where");
        }
    }

    // Sends the drone on when it has turned for home. False if it is to go home now.
    bool next()
    {
        if (there.empty()) {
            if (done == finds.size()) {
                return false;
            }
            there = level(around(at, {finds[done]}, look.side), altitude);
            at = there.front().place;  // the way back ends where this one begins
            return send(there, "looking from above");
        }
        log.event("seen from above");
        const auto height = height_for(read_numbers(look.heights, done + 1), done, LOWEST, altitude);
        if (!height) {
            log.event("not looking again", "nobody said how high the trees are");
            return false;
        }
        ++done;
        return send(back_lower_down(std::exchange(there, {}), *height), "looking again", "from " + std::to_string(std::lround(*height)) + " m");
    }

    bool send(std::vector<Stop> route, const std::string& name, const std::string& text = "")
    {
        // From lower down it would fly at a slant between the trees. PX4 says that it is up again when it is within 0.8 m
        // (NAV_MC_ALT_RAD). Before the first message this is not a number.
        if (!(telemetry.position().relative_altitude_m > altitude - 2)) {
            log.event("not " + name, "it is already on its way down");
            return false;
        }
        route.push_back({{0, 0}, altitude});
        const auto result = mission.upload_mission(make_mission(origin, route, speed, false));
        if (result != Mission::Result::Success) {
            log.event("not " + name, std::string(to_string(result)));
            return false;
        }
        log.event(name, text);
        // PX4 says yes before it has checked the mission. If it then finds a fault, it stays where it is.
        for (int waited = 0; going_home; ++waited) {
            if (waited == 50) {
                log.event("going home", "the new mission did not begin: " + std::string(to_string(action.return_to_launch())));
                return false;
            }
            std::this_thread::sleep_for(100ms);
        }
        return true;
    }
};

// The words after LOG. An empty route means that they were not understood.
static std::vector<Place> read_route(const std::vector<std::string>& words)
{
    if (words.size() == 2 && words[0] == "square") {
        return square(std::stod(words[1]));
    }
    if ((words.size() == 4 || words.size() == 7) && words[0] == "search") {
        return search(std::stod(words[1]), std::stod(words[2]), std::stod(words[3]));
    }
    return {};
}

int main(int argc, char** argv)
{
    const std::vector<std::string> words(argv + 1, argv + argc);
    const auto route = words.size() < 7 ? std::vector<Place>{} : read_route({words.begin() + 6, words.end()});
    if (route.empty()) {
        std::cerr << "Usage: fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG square SIDE\n"
                     "       fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG search WIDTH LENGTH SPACING [FINDS HEIGHTS SIDE]\n";
        return EXIT_FAILURE;
    }
    const GlobalPlace origin{std::stod(words[1]), std::stod(words[2])};
    const double altitude = std::stod(words[3]);
    const double speed = std::stod(words[4]);
    std::optional<SecondLook> second_look;
    if (words.size() == 13) {
        second_look = {words[10], words[11], std::stod(words[12])};
    }
    Log log(words[5], origin);

    // PX4 does not take off without a ground station. This program is the ground station.
    Mavsdk mavsdk{Mavsdk::Configuration{ComponentType::GroundStation}};
    require(log, "listening", mavsdk.add_any_connection("udpin://0.0.0.0:" + words[0]));
    const auto system = mavsdk.first_autopilot(60);
    if (!system) {
        log.event("failed", "no drone within 60 seconds");
        return EXIT_FAILURE;
    }
    Telemetry telemetry{*system};
    Mission mission{*system};
    Action action{*system};

    telemetry.subscribe_odometry([&log](Telemetry::Odometry drone) { log.pose(drone); });
    telemetry.subscribe_status_text([&log](Telemetry::StatusText status) {
        // PX4 ends some of its texts with a tab, which is not allowed inside JSON.
        log.event("px4", status.text.substr(0, status.text.find('\t')));
    });

    for (int waited = 0; !(telemetry.health_all_ok() && telemetry.health().is_armable); ++waited) {
        if (waited == 120) {
            log.event("failed", "the drone was not ready within 120 seconds");
            return EXIT_FAILURE;
        }
        std::this_thread::sleep_for(1s);
    }

    require(log, "mission uploaded",
            mission.upload_mission(make_mission(origin, level(route, altitude), speed, true)));
    std::atomic<bool> going_home = false;
    bool route_is_flown = false;
    mission.subscribe_mission_progress([&](Mission::MissionProgress progress) {
        log.event("mission item", std::to_string(progress.current) + " of "
                                      + std::to_string(progress.total));
        const bool last = progress.current > 0 && progress.current == progress.total - 1;
        if (last && !route_is_flown) {
            route_is_flown = true;
            log.event("route flown");
        }
        going_home = last;
    });
    // PX4 only looks now and then whether it has a mission, so right after the upload it can
    // still say no. The motors wait until it has said yes.
    require(log, "mission chosen", until_success([&] { return mission.start_mission(); }));
    // It also says no for a moment if one of its sensors was late, which happens on a busy computer.
    require(log, "armed", until_success([&] { return action.arm(); }));

    // The status of the motors comes once a second, so just after "armed" it is still old.
    // Being in the air cannot be old: it has not been true before.
    for (int waited = 0; !telemetry.in_air(); ++waited) {
        if (waited == 60) {
            log.event("failed", "still on the ground after 60 seconds");
            return EXIT_FAILURE;
        }
        std::this_thread::sleep_for(1s);
    }
    log.event("in the air");

    std::optional<AfterTheSearch> after;
    int hovering = 0;
    // PX4 stops the motors by itself a moment after it has landed.
    while (telemetry.armed()) {
        if (!(*system)->is_connected()) {
            log.event("failed", "lost the connection to the drone");
            return EXIT_FAILURE;
        }
        if (second_look && going_home) {
            if (!after) {
                after.emplace(AfterTheSearch{log, mission, action, telemetry, origin, altitude, speed, going_home, *second_look, route[route.size() - 2]});
                after->read_finds();
            }
            if (!after->next()) {
                second_look.reset();
            }
        }
        // Without a mission that it can fly PX4 stays where it is, until the battery is low. It also does that for 5 seconds before it flies
        // home by itself, so this waits longer.
        hovering = telemetry.flight_mode() == Telemetry::FlightMode::Hold ? hovering + 1 : 0;
        if (hovering == 75) {
            log.event("going home", "it hung in the air: " + std::string(to_string(action.return_to_launch())));
        }
        std::this_thread::sleep_for(200ms);
    }
    log.event("landed");
    return EXIT_SUCCESS;
}
