# If it were a real drone

The rules that would apply in Denmark if this drone were real. Written 2026-12-25, as background only: the project does not fly anything outside the simulator. The rules change, so check droneregler.dk.

In Denmark the EU's rules apply, together with a Danish executive order. Ordinary flying belongs to the **open category** [1, 2]:

- At most 120 m above the ground.
- The drone must be visible to the naked eye at all times.
- The operator must be registered, put the registration number on the drone and have insurance. Registration costs 65 Danish kroner in 2026 [3].
- Above 249 grams, a drone certificate is required.
- Not over crowds. Keep 5 km from public airports.
- At least 1,000 m from a place where police or rescue workers are working.

The flight in this project would break those rules in two ways. A drone over a forest is quickly out of sight, and a search for a missing person is a place where rescue workers are working. A real flight would need a permit in the **specific category**, with a written assessment of the risk, and an agreement with those who lead the search.

The EU also distinguishes between automatic and autonomous. A drone that follows a route laid out in advance is automatic. Autonomous drones, which handle unexpected situations by themselves, are not allowed in the open category [4].

The drone here does more than follow a route. The search tracks are laid out in advance, but after the search it flies back to each place where it found something, and works out from the trees it has measured there how low it can go (`vision/drone/second_look.py` and `flight/main.cpp`). Which of the two words the rules would use for that has not been looked up.

A real system would also need a pilot who can take over, tests with real photographs in different weather, and a plan for how to treat pictures of people who are not missing.

## Sources

1. https://www.en.droneregler.dk/recreational-remote-pilot
2. https://www.easa.europa.eu/en/domains/drones-air-mobility/operating-drone/open-category-low-risk-civil-drones
3. https://www.en.droneregler.dk/fees-and-charges
4. https://www.easa.europa.eu/en/faq/116449
