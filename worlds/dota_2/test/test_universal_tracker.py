from unittest.mock import patch

from BaseClasses import CollectionState, MultiWorld
from .bases import Dota2TestBase


class UniversalTracker(Dota2TestBase):
    """Universal Tracker regenerates the world from the YAML with its own random draws, then gives the real seed's
    slot_data back (re_gen_passthrough): the draws must come from there, or its logic doesn't match the seed."""
    options = {"starting_check_unlocks": 8}

    def regenerate(self, seed_data: dict, seed: int) -> None:
        with patch.object(MultiWorld, "re_gen_passthrough", {"DOTA 2": seed_data}, create=True):
            self.world_setup(seed)

    def test_draws_from_the_seed(self) -> None:
        self.world_setup(1)
        real = self.world.fill_slot_data()
        real_pool = sorted(item.name for item in self.multiworld.itempool)
        self.regenerate(real, 2)
        regen = self.world.fill_slot_data()
        for key in ("starting_hero_pool", "hero_groups", "starting_check_unlocks", "check_unlocks"):
            self.assertEqual(regen[key], real[key], key)
        self.assertEqual(sorted(item.name for item in self.multiworld.itempool), real_pool)
        # The starting unlocks' checks need nothing, as in the real seed
        state = CollectionState(self.multiworld)
        starting = {name for item in real["starting_check_unlocks"] for name in self.unlock_names(item)}
        for location in self.multiworld.get_locations(self.player):
            if location.name in starting:
                self.assertTrue(location.can_reach(state), location.name)

    def test_seed_from_before_check_unlocks(self) -> None:
        self.world_setup(1)
        old = {key: value for key, value in self.world.fill_slot_data().items() if key not in ("check_unlocks", "starting_check_unlocks")}
        self.regenerate(old, 2)
        self.assertEqual(self.world.check_unlocks, {})
        self.assertFalse([item for item in self.multiworld.itempool if item.name.startswith(("Stat: ", "Quest: ", "Challenge: "))])

    def unlock_names(self, item: str) -> list[str]:
        from ..challenges import unlock_groups
        return unlock_groups(self.world.options.check_unlocks.value)[item]
