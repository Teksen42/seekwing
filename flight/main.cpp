// Flies one mission in the simulator: takes off, follows the route, lands.
//
//   fly LATITUDE LONGITUDE SIDE ALTITUDE SPEED LOG
//
// The first two are the middle of the world. The rest are metres and metres per second.
// LOG gets one line of JSON for each thing that happens.

#include "route.hpp"

#include <mavsdk/mavsdk.hpp>
#include <mavsdk/plugins/action/action.hpp>
#include <mavsdk/plugins/mission/mission.hpp>
#include <mavsdk/plugins/telemetry/telemetry.hpp>

#include <atomic>
#include <chrono>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <mutex>
#include <string>
#include <thread>

using namespace mavsdk;
using namespace std::chrono_literals;

// MAVSDK calls us from its own thread, so writing is guarded by a lock.
class Log {
public:
    explicit Log(const std::string& path) : file(path)
    {
        file << std::fixed << std::setprecision(3);
    }

    void clock(double seconds) { now = seconds; }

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
    std::mutex lock;
    std::atomic<double> now{0};
};

static Mission::MissionItem waypoint(GlobalPlace place, double altitude, double speed)
{
    Mission::MissionItem item;
    item.latitude_deg = place.latitude;
    item.longitude_deg = place.longitude;
    item.relative_altitude_m = static_cast<float>(altitude);
    item.speed_m_s = static_cast<float>(speed);
    return item;
}

// Landing is part of the mission, so the drone comes down even if this program stops.
static Mission::MissionPlan make_mission(
    GlobalPlace origin, const std::vector<Place>& route, double altitude, double speed)
{
    Mission::MissionPlan plan;
    auto takeoff = waypoint(origin, altitude, speed);
    takeoff.vehicle_action = Mission::MissionItem::VehicleAction::Takeoff;
    plan.mission_items.push_back(takeoff);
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

int main(int argc, char** argv)
{
    if (argc != 7) {
        std::cerr << "Usage: fly LATITUDE LONGITUDE SIDE ALTITUDE SPEED LOG\n";
        return EXIT_FAILURE;
    }
    const GlobalPlace origin{std::stod(argv[1]), std::stod(argv[2])};
    const double side = std::stod(argv[3]);
    const double altitude = std::stod(argv[4]);
    const double speed = std::stod(argv[5]);
    Log log(argv[6]);

    // PX4 does not take off without a ground station. This program is the ground station.
    Mavsdk mavsdk{Mavsdk::Configuration{ComponentType::GroundStation}};
    require(log, "listening", mavsdk.add_any_connection("udpin://0.0.0.0:14540"));
    const auto system = mavsdk.first_autopilot(60);
    if (!system) {
        log.event("failed", "no drone within 60 seconds");
        return EXIT_FAILURE;
    }
    Telemetry telemetry{*system};
    Mission mission{*system};
    Action action{*system};

    telemetry.subscribe_odometry(
        [&log](Telemetry::Odometry odometry) { log.clock(odometry.time_usec / 1e6); });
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
            mission.upload_mission(make_mission(origin, square(side), altitude, speed)));
    mission.subscribe_mission_progress([&log](Mission::MissionProgress progress) {
        log.event("mission item", std::to_string(progress.current) + " of "
                                      + std::to_string(progress.total));
    });
    // PX4 only looks now and then whether it has a mission, so right after the upload it can
    // still say no. The motors wait until it has said yes.
    auto started = mission.start_mission();
    for (int tries = 1; started != Mission::Result::Success && tries < 20; ++tries) {
        std::this_thread::sleep_for(500ms);
        started = mission.start_mission();
    }
    require(log, "mission chosen", started);
    require(log, "armed", action.arm());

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
        std::this_thread::sleep_for(200ms);
    }
    log.event("landed");
    return EXIT_SUCCESS;
}
