#include "after_the_search.hpp"

#include <iostream>

static int failures = 0;

// Everything that is different from one test to the next. The usual flight has two finds, and nobody is found.
struct Case {
    std::string name;
    std::optional<std::vector<double>> finds = std::vector<double>{50, 20, 60, 80};
    std::vector<double> heights = {25, 31};
    std::vector<double> answered = {2, 0};
    std::optional<Field> again{};
    std::optional<std::vector<double>> more_finds = std::vector<double>{};
    std::string expected;
};

// The flight in words: what is written in the log, and the legs with their altitudes.
static std::string flown(const Case& one)
{
    std::string words;
    const auto log = [&words](const std::string& name, const std::string& text) {
        words += "(" + name + (text.empty() ? "" : ": " + text) + ") ";
    };
    AfterTheSearch after({0, 198}, 40, 12, one.again,
                         {[&one](bool second) { return second ? one.more_finds : one.finds; },
                          [&one](std::size_t) { return one.heights; }, [&one](std::size_t) { return one.answered; }},
                         log);
    for (int legs = 0; legs < 20; ++legs) {
        const auto leg = after.next();
        if (!leg) {
            return words + "home";
        }
        words += leg->name + (leg->text.empty() ? "" : " " + leg->text) + ", ";
    }
    return words + "never home";
}

static void check(const Case& one)
{
    if (const auto got = flown(one); got != one.expected) {
        std::cout << one.name << ":\n  got      " << got << "\n  expected " << one.expected << '\n';
        ++failures;
    }
}

static void the_drone_goes_to_each_find_twice_and_then_home()
{
    const std::string first = "looking from above, (seen from above) looking again from 25 m, ";
    const std::string both = first + "looking from above, (seen from above) looking again from 31 m, ";
    const Field field{200, 200, 28};
    check({.name = "two finds", .expected = both + "home"});
    check({.name = "nothing was found", .finds = std::vector<double>{},
           .expected = "(not looking again: nothing was found) home"});
    check({.name = "the finder has stopped", .finds = {}, .again = field,
           .expected = "(not looking again: no finds file) home"});
    check({.name = "the second height is late", .heights = {25},
           .expected = first + "looking from above, (seen from above) "
                               "(not looking again: no safe altitude for this find) home"});
    check({.name = "the first height is too low", .heights = {24, 31}, .again = field,
           .expected = "looking from above, (seen from above) "
                       "(not looking again: no safe altitude for this find) home"});

    const std::string again = "searching again nobody was found, (searched again) ";
    check({.name = "nobody, and nothing new", .again = field,
           .expected = both + again + "(not looking again: nothing was found) home"});
    check({.name = "nobody, and one new find", .heights = {25, 31, 40}, .answered = {3, 0}, .again = field,
           .more_finds = std::vector<double>{10, 10},
           .expected = both + again + "looking from above, (seen from above) looking again from 40 m, home"});
    check({.name = "a person", .answered = {2, 1}, .again = field, .expected = both + "home"});
    check({.name = "an answer is late", .answered = {1, 0}, .again = field, .expected = both + "home"});
    check({.name = "a field with one track", .again = Field{20, 200, 28}, .expected = both + "home"});
}

// The square around a find begins at the corner nearest to where the drone is, and the way back ends where it began.
// From (0, 198) that is the corner (44, 26) of the find at (50, 20). From there (94, 26) is the nearest corner of the
// one at (100, 20). From (44, 14), where the way back begins, it would have been (94, 14).
static void each_leg_begins_near_the_end_of_the_one_before()
{
    AfterTheSearch after({0, 198}, 40, 12, {},
                         {[](bool) { return std::vector<double>{50, 20, 100, 20}; },
                          [](std::size_t) { return std::vector<double>{25, 25}; },
                          [](std::size_t) { return std::vector<double>{}; }},
                         [](const std::string&, const std::string&) {});
    const struct { Place first, last; } expected[] = {
        {{44, 26}, {44, 14}}, {{44, 14}, {44, 26}}, {{94, 26}, {94, 14}}, {{94, 14}, {94, 26}}};
    for (const auto& [first, last] : expected) {
        const auto leg = after.next();
        const auto a = leg->route.front().place, b = leg->route.back().place;
        if (a.north != first.north || a.east != first.east || b.north != last.north || b.east != last.east) {
            std::cout << leg->name << ": from (" << a.north << ", " << a.east << ") to (" << b.north << ", " << b.east
                      << "), expected from (" << first.north << ", " << first.east << ") to (" << last.north << ", "
                      << last.east << ")\n";
            ++failures;
        }
    }
}

int main()
{
    the_drone_goes_to_each_find_twice_and_then_home();
    each_leg_begins_near_the_end_of_the_one_before();
    if (failures == 0) {
        std::cout << "All tests passed\n";
    }
    return failures ? 1 : 0;
}
