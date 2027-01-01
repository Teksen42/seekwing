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
// answered and nobody was found, the drone searches once more, midway between the first tracks, and goes back to what
// is in FINDS_2.

#include "after_the_search.hpp"
#include "route.hpp"

#include <mavsdk/mavsdk.hpp>
#include <mavsdk/plugins/action/action.hpp>
#include <mavsdk/plugins/mission/mission.hpp>
#include <mavsdk/plugins/telemetry/telemetry.hpp>

#include <atomic>
#include <charconv>
#include <chrono>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <mutex>
#include <optional>
#include <string>
#include <thread>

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
        // Only used before take-off, so the program can stop at once.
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

// The numbers that finder.py has written in a file so far, or nothing if the file has not appeared. Waits up to 5
// seconds for at least `least` of them while the drone flies towards home. At five times real time that is 25 simulated
// seconds, and the way home from the end of the search takes 50.
static std::optional<std::vector<double>> read_numbers(const std::string& path, std::size_t least)
{
    std::optional<std::vector<double>> numbers;
    for (int waited = 0; waited < 50; ++waited) {
        if (std::ifstream file(path); file) {
            numbers.emplace(std::istream_iterator<double>(file), std::istream_iterator<double>());
            if (numbers->size() >= least) {
                break;
            }
        }
        std::this_thread::sleep_for(100ms);
    }
    return numbers;
}

// The files and the square for going back to each find, named as at the top of this file.
struct SecondLook {
    std::string finds;
    std::string heights;
    double side;
};

struct SecondSearch {
    std::string answered;
    std::string finds;
};

// Reads the files that finder.py writes.
static Finder files_from_the_finder(const SecondLook& look, const std::optional<SecondSearch>& search)
{
    return {
        .finds = [first = look.finds, second = search ? search->finds : ""](bool second_search) {
            return read_numbers(second_search ? second : first, 0);
        },
        .heights = [path = look.heights](std::size_t least) {
            return read_numbers(path, least).value_or(std::vector<double>{});
        },
        // Waits up to 5 seconds for the last answer.
        .answered = [path = search ? search->answered : ""](std::size_t finds) {
            std::vector<double> answered;
            for (int waited = 0; waited < 50; ++waited) {
                answered = read_numbers(path, 2).value_or(std::vector<double>{});
                if (answered.size() != 2 || answered[0] >= static_cast<double>(finds)) {
                    break;
                }
                std::this_thread::sleep_for(100ms);
            }
            return answered;
        },
    };
}

// Sends a drone that is flying home on to the next part of the flight. No failure here may stop the program: PX4 keeps
// the old mission until a new one is fully uploaded, and every mission ends by flying home and landing.
struct Sender {
    Log& log;
    Mission& mission;
    const Action& action;
    const Telemetry& telemetry;
    const GlobalPlace origin;
    const double altitude;  // of the search
    const double speed;
    const std::atomic<bool>& going_home;  // true while the last item is flown

    // If the drone is already descending, a new mission would take it at a slant through the trees. The margin is 2 m
    // because PX4 counts a climb as done within 0.8 m (NAV_MC_ALT_RAD). NaN, the value before the first message, gives
    // false.
    bool is_still_high() const { return telemetry.position().relative_altitude_m > altitude - 2; }

    bool send(Leg leg) const
    {
        leg.route.push_back({{0, 0}, altitude});
        const auto plan = make_mission(origin, leg.route, speed, false);
        // PX4 refuses a mission if its disk is busy for 5 seconds, and then keeps the old one. The drone is on its way
        // home meanwhile, so there is time to ask again.
        auto result = Mission::Result::Unknown;
        for (int tries = 0; result != Mission::Result::Success; ++tries) {
            if (!is_still_high()) {
                log.event("not " + leg.name, "it is already on its way down");
                return false;
            }
            if (tries == 3) {
                log.event("not " + leg.name, std::string(to_string(result)));
                return false;
            }
            result = mission.upload_mission(plan);
            if (result != Mission::Result::Success) {
                log.event("mission refused", std::string(to_string(result)));
            }
        }
        log.event(leg.name, leg.text);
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

struct Arguments {
    std::string port;
    GlobalPlace origin;
    double altitude;
    double speed;
    std::string log;
    std::vector<Place> route{};
    std::optional<Field> field{};  // the rest is for a search only
    std::optional<SecondLook> second_look{};
    std::optional<SecondSearch> second_search{};
};

// Empty if the words are not one of the two kinds at the top of this file.
static std::optional<Arguments> read_arguments(const std::vector<std::string>& words)
{
    const auto count = words.size();
    const bool is_square = count == 8 && words[6] == "square";
    const bool is_search = (count == 10 || count == 13 || count == 15) && words[6] == "search";
    if (!is_square && !is_search) {
        return {};
    }
    Arguments arguments{words[0], {number(words[1]), number(words[2])}, number(words[3]), number(words[4]), words[5]};
    if (is_square) {
        arguments.route = square(number(words[7]));
        return arguments;
    }
    const Field field{number(words[7]), number(words[8]), number(words[9])};
    arguments.field = field;
    arguments.route = search(field.width, field.length, field.spacing);
    if (count >= 13) {
        arguments.second_look = {words[10], words[11], number(words[12])};
    }
    if (count == 15) {
        arguments.second_search = {words[13], words[14]};
    }
    return arguments;
}

int main(int argc, char** argv)
{
    const auto arguments = read_arguments({argv + 1, argv + argc});
    if (!arguments) {
        std::cerr << "Usage: fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG square SIDE\n"
                     "       fly PORT LATITUDE LONGITUDE ALTITUDE SPEED LOG "
                     "search WIDTH LENGTH SPACING [FINDS HEIGHTS SIDE [ANSWERED FINDS_2]]\n";
        return EXIT_FAILURE;
    }
    const auto& [port, origin, altitude, speed, log_file, route, field, second_look, second_search] = *arguments;
    Log log(log_file, origin);
    if (!log.opened()) {
        std::cerr << "Cannot write to " << log_file << '\n';
        return EXIT_FAILURE;
    }
    std::optional<AfterTheSearch> after;
    if (second_look) {
        after.emplace(route[route.size() - 2], altitude, second_look->side, second_search ? field : std::nullopt,
                      files_from_the_finder(*second_look, second_search),
                      [&log](const std::string& name, const std::string& text) { log.event(name, text); });
    }

    // PX4 refuses to take off without a ground station, so this program acts as one.
    Mavsdk mavsdk{Mavsdk::Configuration{ComponentType::GroundStation}};
    require(log, "listening", mavsdk.add_any_connection("udpin://0.0.0.0:" + port));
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

    const Sender sender{log, mission, action, telemetry, origin, altitude, speed, going_home};
    int hovering = 0;
    // PX4 disarms by itself shortly after landing.
    while (telemetry.armed()) {
        if (!(*system)->is_connected()) {
            log.event("failed", "lost the connection to the drone");
            return EXIT_FAILURE;
        }
        if (after && going_home) {
            const auto leg = after->next();
            if (!leg || !sender.send(*leg)) {
                after.reset();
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
