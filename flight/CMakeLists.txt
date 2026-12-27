cmake_minimum_required(VERSION 3.28)
project(flight LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE RelWithDebInfo)
endif()
add_compile_options(-Wall -Wextra)

find_package(MAVSDK 4.7.0 EXACT REQUIRED)

add_executable(fly main.cpp route.cpp)
target_link_libraries(fly PRIVATE MAVSDK::mavsdk)

add_executable(test_route test_route.cpp route.cpp)
enable_testing()
add_test(NAME route COMMAND test_route)
