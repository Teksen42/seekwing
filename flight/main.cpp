// Flies one mission in the simulator: takes off, follows the route, lands.
//
//   fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG square SIDE
//   fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG search WIDTH LENGTH SPACING [FINDS HEIGHTS SIDE [ANSWERED FINDS_2]]
//
// PORT is where PX4 sends its messages: 14540 for the first drone, 14541 for the next. LATITUDE and LONGITUDE are the
// take-off point. The rest are metres and metres per second.
// LOG gets one line of JSON for each event and for each position estimate of the drone: metres from the take-off point,
// and the attitude as a quaternion.
// FINDS and HEIGHTS are written by vision/drone/finder.py. FINDS appears when the search is over, with one line per
// find: metres north and east. At each find the drone first flies a square with this SIDE at search altitude, so that
// the camera sees every tree on the way from directly above. finder.py then adds a line to HEIGHTS, an altitude that
// clears those trees. The drone descends vertically to it, flies the square backwards and climbs again.
// ANSWERED has two numbers: how many finds have been answered, and how many of them are people. With it, if all are
// answered and nobody was found, the drone searches once more, midway between the first tracks, and goes back to what is
// in FINDS_2.

#include "route.hpp"

#include <mavsdk/mavsdk.hpp>
#include <mavsdk/plugins/action/action.hpp>
#include <mavsdk/plugins/mission/mission.hpp>
#include <mavsdk/plugins/telemetry/telemetry.hpp>

#include <algorithm>
#include <atomic>
#include <charconv>
#include <chrono>
#include <cmath>
#include <cstdlib>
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

// MAVSDK runs the callbacks in its own thread, so a lock guards the file.
class Log {
public:
    Log(const std::string& path, GlobalPlace origin) : file(path), origin(origin)
    {
        file << std::fixed << std::setprecision(5);
    }

    bool opened() const { return file.is_open(); }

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
        file << "}" << std::endl;  // endl also flushes, so that other programs can follow the file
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
    // The nose points north all the way, so the wide side of the picture always lies across the search tracks and the
    // drone does not have to turn at the end of each one.
    item.yaw_deg = 0;
    return item;
}

// Seconds. In test flights the drone was still up to 3 m off after 2 seconds, and in place after 4.
static constexpr float TURN_BACK = 4;

// Landing is part of the mission. If this program stops, PX4 notices that the ground station is gone, flies home and
// lands (NAV_DLL_ACT).
static Mission::MissionPlan make_mission(
    GlobalPlace origin, const std::vector<Stop>& route, double speed, bool on_the_ground)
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
        // The drone has already turned for home, but PX4 counts the first waypoint as reached because it is still
        // close. During this wait it flies back there before it descends.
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
        // Exits at once. A drone that is already in the air lands without this program.
        std::exit(EXIT_FAILURE);
    }
    log.event(step);
}

// Retries for up to ten seconds and returns the last result.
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
    std::string answered;  // empty if the drone is to search only once
    std::string more_finds;
    double width;
    double length;
    double spacing;
};

// Metres. The second look has never been tested from lower down, so a lower altitude is treated as an error.
static constexpr double LOWEST = 25;

struct Written {
    bool appeared = false;  // whether the file was there at all
    std::vector<double> numbers{};
};

// What finder.py has written in a file so far. Waits up to 5 seconds for at least `least` numbers while the drone
// flies towards home. At five times real time that is 25 simulated seconds, and the way home from the end of the search
// takes 50.
static Written read_numbers(const std::string& path, std::size_t least)
{
    Written written;
    for (int waited = 0; waited < 50; ++waited) {
        if (std::ifstream file(path); file) {
            written.appeared = true;
            written.numbers.assign(std::istream_iterator<double>(file), {});
            if (written.numbers.size() >= least) {
                break;
            }
        }
        std::this_thread::sleep_for(100ms);
    }
    return written;
}

// Runs the second look after the search. No failure here may stop the program: PX4 keeps the old mission until a new
// one is fully uploaded, and every mission ends by flying home and landing.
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
    std::size_t done = 0;  // how many of them the drone has been sent down to
    std::vector<Stop> there{};  // the square around the next find at search altitude. Empty when none is under way
    bool heard = false;  // whether the finder has said what it found in the first search
    bool searching_again = false;
    bool searched_twice = false;

    void read_finds(const std::string& path)
    {
        const auto [appeared, numbers] = read_numbers(path, 0);
        heard = appeared;
        const auto before = finds.size();
        for (std::size_t i = 0; i + 1 < numbers.size(); i += 2) {
            finds.push_back({numbers[i], numbers[i + 1]});
        }
        if (finds.size() == before) {
            log.event("not looking again", heard ? "nothing was found" : "no finds file");
        }
    }

    // Waits up to 5 s for the last answer. If the finder is too slow or has stopped, a second search would be flown
    // without anybody looking, so the drone goes home.
    bool nobody_was_found() const
    {
        std::vector<double> answered;
        for (int waited = 0; heard && waited < 50; ++waited) {
            answered = read_numbers(look.answered, 2).numbers;
            if (answered.size() != 2 || answered[0] >= static_cast<double>(finds.size())) {
                break;
            }
            std::this_thread::sleep_for(100ms);
        }
        return heard && nobody_among(answered, finds.size());
    }

    bool search_again()
    {
        const auto tracks = between(at, look.width, look.length, look.spacing);
        if (look.answered.empty() || searched_twice || tracks.empty() || !nobody_was_found()) {
            return false;
        }
        searched_twice = searching_again = true;
        at = tracks.back();
        return send(level(tracks, altitude), "searching again", "nobody was found");
    }

    // Called when the drone has turned for home. Sends it on to the next step, or returns false if it is to go home.
    bool next()
    {
        if (std::exchange(searching_again, false)) {
            log.event("searched again");
            read_finds(look.more_finds);
        }
        if (there.empty()) {
            if (done == finds.size()) {
                return search_again();
            }
            there = level(around(at, finds[done], look.side), altitude);
            at = there.front().place;  // the way back ends where this one begins
            return send(there, "looking from above");
        }
        log.event("seen from above");
        const auto height = height_for(read_numbers(look.heights, done + 1).numbers, done, LOWEST, altitude);
        // finder.py writes a valid height for every find, so without one it is late or has stopped. The finds that are
        // left are then dropped too, because nobody would look at the pictures of them.
        if (!height) {
            log.event("not looking again", "no safe altitude for this find");
            return false;
        }
        ++done;
        return send(back_lower_down(std::exchange(there, {}), *height), "looking again",
                    "from " + std::to_string(std::lround(*height)) + " m");
    }

    bool send(std::vector<Stop> route, const std::string& name, const std::string& text = "")
    {
        // If the drone is already descending, a new mission would take it at a slant through the trees. The margin is
        // 2 m because PX4 counts a climb as done within 0.8 m (NAV_MC_ALT_RAD). The test is negated so that NaN, the
        // value before the first message, also stops here.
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
        // PX4 accepts the upload before it validates the mission, and hovers if the validation fails. So this waits
        // until the drone has left the way home.
        for (int waited = 0; going_home; ++waited) {
            if (waited == 50) {
                log.event("going home",
                          "the new mission did not begin: " + std::string(to_string(action.return_to_launch())));
                return false;
            }
            std::this_thread::sleep_for(100ms);
        }
        return true;
    }
};

// Nothing has been sent to the drone while the arguments are read, so a mistake in them can stop the program.
static double number(const std::string& word)
{
    double value = 0;
    const auto end = word.data() + word.size();
    const auto read = std::from_chars(word.data(), end, value);
    if (read.ec != std::errc{} || read.ptr != end) {
        std::cerr << "Not a number: " << word << '\n';
        std::exit(EXIT_FAILURE);
    }
    return value;
}

// Parses the arguments after LOG. The route is empty if they are not one of the two kinds at the top of this file.
static std::vector<Place> read_route(const std::vector<std::string>& words)
{
    if (words.size() == 2 && words[0] == "square") {
        return square(number(words[1]));
    }
    if ((words.size() == 4 || words.size() == 7 || words.size() == 9) && words[0] == "search") {
        return search(number(words[1]), number(words[2]), number(words[3]));
    }
    return {};
}

int main(int argc, char** argv)
{
    const std::vector<std::string> words(argv + 1, argv + argc);
    const auto route = words.size() < 7 ? std::vector<Place>{} : read_route({words.begin() + 6, words.end()});
    if (route.empty()) {
        std::cerr << "Usage: fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG square SIDE\n"
                     "       fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG "
                     "search WIDTH LENGTH SPACING [FINDS HEIGHTS SIDE [ANSWERED FINDS_2]]\n";
        return EXIT_FAILURE;
    }
    const GlobalPlace origin{number(words[1]), number(words[2])};
    const double altitude = number(words[3]);
    const double speed = number(words[4]);
    std::optional<SecondLook> second_look;
    if (words.size() >= 13) {
        const bool twice = words.size() == 15;
        second_look = {words[10], words[11], number(words[12]), twice ? words[13] : "", twice ? words[14] : "",
                       number(words[7]), number(words[8]), number(words[9])};
    }
    Log log(words[5], origin);
    if (!log.opened()) {
        std::cerr << "Cannot write to " << words[5] << '\n';
        return EXIT_FAILURE;
    }

    // PX4 refuses to take off without a ground station, so this program acts as one.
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
    // PX4 checks only now and then whether it has a mission, so it can still refuse right after the upload. The motors
    // do not start until it has accepted.
    require(log, "mission chosen", until_success([&] { return mission.start_mission(); }));
    // PX4 also refuses for a moment after a late sensor reading, which happens on a busy computer.
    require(log, "armed", until_success([&] { return action.arm(); }));

    // telemetry.armed() is updated once a second, so just after arming it can still be false, and the loop below would
    // end at once. in_air() has never been true before, so it cannot be out of date here.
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
    // PX4 disarms by itself shortly after landing.
    while (telemetry.armed()) {
        if (!(*system)->is_connected()) {
            log.event("failed", "lost the connection to the drone");
            return EXIT_FAILURE;
        }
        if (second_look && going_home) {
            if (!after) {
                after.emplace(AfterTheSearch{log, mission, action, telemetry, origin, altitude, speed, going_home,
                                             *second_look, route[route.size() - 2]});
                after->read_finds(second_look->finds);
            }
            if (!after->next()) {
                second_look.reset();
            }
        }
        // Without a valid mission PX4 hovers until the battery is low. It also hovers for 5 seconds before its own
        // return to launch, so this waits 15. PX4 can refuse, so it is asked again for as long as the drone hovers.
        hovering = telemetry.flight_mode() == Telemetry::FlightMode::Hold ? hovering + 1 : 0;
        if (hovering > 0 && hovering % 75 == 0) {
            log.event("going home",
                      "hovering without a mission: " + std::string(to_string(action.return_to_launch())));
        }
        std::this_thread::sleep_for(200ms);
    }
    log.event("landed");
    return EXIT_SUCCESS;
}
