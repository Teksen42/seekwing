cmake_minimum_required(VERSION 3.28)
project(flight LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE RelWithDebInfo)
endif()
add_compile_options(-Wall -Wextra)

find_package(MAVSDK 4.7.0 EXACT REQUIRED)

add_executable(fly main.cpp after_the_search.cpp route.cpp)
target_link_libraries(fly PRIVATE MAVSDK::mavsdk)

enable_testing()
add_executable(test_route test_route.cpp route.cpp)
add_test(NAME route COMMAND test_route)
add_executable(test_after_the_search test_after_the_search.cpp after_the_search.cpp route.cpp)
add_test(NAME after_the_search COMMAND test_after_the_search)

# A mistake in the arguments stops the program before it looks for a drone.
add_test(NAME a_word_too_few COMMAND fly 0 60 8.5 40 4 flight.jsonl search 200 200)
set_tests_properties(a_word_too_few PROPERTIES PASS_REGULAR_EXPRESSION "Usage: fly PORT")
add_test(NAME not_a_number COMMAND fly 0 60 8.5 40 five flight.jsonl square 40)
set_tests_properties(not_a_number PROPERTIES PASS_REGULAR_EXPRESSION "Not a number: five")
add_test(NAME no_folder_for_the_log COMMAND fly 0 60 8.5 40 5 no/such/folder/flight.jsonl square 40)
set_tests_properties(no_folder_for_the_log PROPERTIES PASS_REGULAR_EXPRESSION "Cannot write to no/such/folder")
