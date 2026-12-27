// Flies one mission in the simulator: takes off, follows the route, lands.
//
//   fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG square SIDE
//   fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG search WIDTH LENGTH SPACING [FINDS LOWER SIDE]
//
// PORT is where PX4 sends its messages: 14540 for the first drone, 14541 for the next. Then comes
// the place it takes off from. The rest are metres and metres per second.
// LOG gets one line of JSON for each thing that happens, and for each place the drone believes it
// is in: metres from where it took off, and its attitude as a quaternion.
// FINDS is a file that somebody else writes when the search is over, with the metres north and east of
// each find on a line. The drone then flies around each of them in a square with this SIDE, at the
// altitude LOWER, before it goes home. LOWER must be above the trees: the drone cannot see them.

#include "route.hpp"

#include <mavsdk/mavsdk.hpp>
#include <mavsdk/plugins/action/action.hpp>
#include <mavsdk/plugins/mission/mission.hpp>
#include <mavsdk/plugins/telemetry/telemetry.hpp>

#include <atomic>
#include <chrono>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <mutex>
#include <optional>
#include <string>
#include <thread>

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

// Landing is part of the mission. If this program stops, PX4 notices that nobody answers, and then
// it flies home and lands (NAV_DLL_ACT).
static Mission::MissionPlan make_mission(
    GlobalPlace origin, const std::vector<Place>& route, double altitude, double speed, bool on_the_ground)
{
    Mission::MissionPlan plan;
    if (on_the_ground) {
        auto takeoff = waypoint(origin, altitude, speed);
        takeoff.vehicle_action = Mission::MissionItem::VehicleAction::Takeoff;
        plan.mission_items.push_back(takeoff);
    }
    for (const auto& place : route) {
        plan.mission_items.push_back(waypoint(to_global(origin, place), altitude, speed));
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
    double altitude;
    double side;
};

// Waits for the file for this long, while the drone is on its way home. In the simulator that may be five
// times as long for the drone, and it has 50 seconds before it is home.
static std::optional<std::vector<Place>> read_finds(const std::string& path)
{
    for (int waited = 0; !std::filesystem::exists(path); ++waited) {
        if (waited == 50) {
            return std::nullopt;
        }
        std::this_thread::sleep_for(100ms);
    }
    std::ifstream file(path);
    std::vector<Place> finds;
    for (Place find{}; file >> find.north >> find.east;) {
        finds.push_back(find);
    }
    return finds;
}

// Nothing here may stop the program. Until PX4 has the whole new mission it keeps the old one, which goes
// home and lands, and the new one ends in the same way. going_home is true while the last item is flown.
static void look_again(Log& log, Mission& mission, const Action& action, const Telemetry& telemetry, GlobalPlace origin,
                       Place from, const SecondLook& look, double speed, const std::atomic<bool>& going_home)
{
    const auto finds = read_finds(look.finds);
    if (!finds) {
        log.event("not looking again", "nobody said where");
        return;
    }
    auto route = around(from, *finds, look.side);
    if (route.empty()) {
        log.event("not looking again", "nothing was found");
        return;
    }
    // From lower down it would fly up at a slant between the trees. Before the first message this is not a number.
    if (!(telemetry.position().relative_altitude_m > look.altitude)) {
        log.event("not looking again", "it is already on its way down");
        return;
    }
    route.push_back({0, 0});
    const auto result = mission.upload_mission(make_mission(origin, route, look.altitude, speed, false));
    if (result != Mission::Result::Success) {
        log.event("not looking again", std::string(to_string(result)));
        return;
    }
    log.event("looking again", std::to_string(finds->size()) + " finds");
    // PX4 says yes before it has checked the mission. If it then finds a fault, it stays where it is.
    for (int waited = 0; going_home; ++waited) {
        if (waited == 50) {
            log.event("going home", "the new mission did not begin: " + std::string(to_string(action.return_to_launch())));
            return;
        }
        std::this_thread::sleep_for(100ms);
    }
}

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
                     "       fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG search WIDTH LENGTH SPACING [FINDS LOWER SIDE]\n";
        return EXIT_FAILURE;
    }
    const GlobalPlace origin{std::stod(words[1]), std::stod(words[2])};
    const double altitude = std::stod(words[3]);
    const double speed = std::stod(words[4]);
    std::optional<SecondLook> second_look;
    if (words.size() == 13) {
        second_look = {words[10], std::stod(words[11]), std::stod(words[12])};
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
            mission.upload_mission(make_mission(origin, route, altitude, speed, true)));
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

    // PX4 stops the motors by itself a moment after it has landed.
    while (telemetry.armed()) {
        if (!(*system)->is_connected()) {
            log.event("failed", "lost the connection to the drone");
            return EXIT_FAILURE;
        }
        if (second_look && going_home) {
            look_again(log, mission, action, telemetry, origin, route[route.size() - 2], *second_look, speed, going_home);
            second_look.reset();
        }
        std::this_thread::sleep_for(200ms);
    }
    log.event("landed");
    return EXIT_SUCCESS;
}
