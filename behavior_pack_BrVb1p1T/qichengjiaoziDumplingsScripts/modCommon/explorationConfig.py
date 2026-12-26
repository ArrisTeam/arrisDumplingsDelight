# -*- coding: utf-8 -*-
"""Versioned exploration pools and stable, append-only collection bit positions."""
from __future__ import unicode_literals

NAMESPACE = "qichengjiaozi:"
CALAMARI_ID = b"qichengjiaozi:calamari"
LOOT_VERSION = 1
# ExtraData's native Python 2 boundary rejects unicode keys.
# Keep the persisted spelling unchanged; only the Python string type changes.
PROGRESS_KEY = b"qichengjiaozi:progress"
PROGRESS_VERSION = 1

# Never reorder: these indices are saved in player data.
COLLECTION_NAMES = (
    "pork_cabbage_boiled_dumpling", "pork_kelp_boiled_dumpling",
    "pork_potato_boiled_dumpling", "pork_fennel_boiled_dumpling",
    "tomato_egg_boiled_dumpling", "beef_tomato_boiled_dumpling",
    "mutton_boiled_dumpling", "chicken_mushroom_boiled_dumpling",
    "cod_boiled_dumpling", "salmon_boiled_dumpling",
    "eggplant_egg_boiled_dumpling", "mushroom_boiled_dumpling",
    "fungus_boiled_dumpling", "calamari_boiled_dumpling",
    "garlic_chive_egg_boiled_dumpling", "dandelion_leaf_boiled_dumpling",
    "pufferfish_boiled_dumpling", "rabbit_meat_boiled_dumpling",
    "pork_carrot_wonton", "pork_mushroom_wonton", "pork_cabbage_wonton",
)
COLLECTION_BITS = dict((NAMESPACE + name, 1 << index) for index, name in enumerate(COLLECTION_NAMES))
ALL_FOODS_MASK = (1 << len(COLLECTION_NAMES)) - 1
DUMPLING_IDS = frozenset(NAMESPACE + name for name in COLLECTION_NAMES[:18]) | frozenset(["arris:dumplings"])
PUBLIC_IDS = frozenset(COLLECTION_BITS) | frozenset(NAMESPACE + name for name in (
    "chinese_cabbage", "chinese_cabbage_seeds", "eggplant", "eggplant_seeds",
    "fennel", "fennel_seeds", "garlic_chive", "garlic_chive_seeds", "garlic", "greenonion",
    "calamari", "chinese_cabbage_leaf", "garlic_clove", "vinegar", "dumpling_medley",
    "chinese_cabbage_crate", "eggplant_crate", "fennel_crate", "garlic_chive_crate", "garlic_crate", "greenonion_crate",
))
MILESTONES = (("root", 1), ("dumpling_time", 2), ("bitter", 4), ("safety", 8), ("king", 16))
MILESTONE_TRANSLATIONS = {
    "root": (u"饺子乐事：好吃不如饺子！", u"Dumplings Delight: Nothing beats dumplings!", u"Пельменный Восторг: лучше пельменей ничего нет!"),
    "dumpling_time": (u"饺子时间！吃任意一种饺子", u"Dumpling Time! Eat any dumpling.", u"Время пельменей! Съешьте любой пельмень."),
    "bitter": (u"苦！吃一个蒲公英水饺", u"Bitter! Eat a dandelion dumpling.", u"Горько! Съешьте вареник с одуванчиком."),
    "safety": (u"小心为上：获得一个河豚水饺", u"Safety First: Obtain a pufferfish dumpling.", u"Осторожность прежде всего: получите пельмень с иглобрюхом."),
    "king": (u"饺子大王：品尝全部21种水饺与馄饨！", u"Dumpling King: Taste all 21 dumplings and wontons!", u"Король пельменей: попробуйте все 21 вид пельменей и вонтонов!"),
}

# (roll minimum, roll maximum, ((item suffix or None, weight, min, max), ...))
MINE_POOL = ((1, 4, (("eggplant_seeds", 1, 2, 4), ("chinese_cabbage_seeds", 1, 2, 4), (None, 2, 0, 0))),)
CHEST_POOLS = {
    "mineshaft": MINE_POOL,
    "dungeon": MINE_POOL,
    "outpost": ((1, 2, (("garlic", 5, 4, 12), ("garlic_chive_seeds", 2, 1, 3), ("greenonion", 2, 1, 3), (None, 2, 0, 0))),),
    "shipwreck": (
        (1, 2, tuple((name, 6, 2, 4) for name in ("eggplant_seeds", "fennel_seeds", "chinese_cabbage_seeds", "greenonion", "garlic"))),
        (1, 3, (("garlic_chive_seeds", 2, 4, 12), (None, 1, 0, 0))),
    ),
    "plains": ((1, 3, tuple((name, 1, 1, 3) for name in ("greenonion", "garlic", "garlic_chive_seeds", "fennel_seeds"))),),
    "snowy": ((1, 3, (("chinese_cabbage_seeds", 1, 1, 3), ("eggplant_seeds", 1, 1, 3))),),
    "taiga": ((1, 3, tuple((name, 1, 1, 3) for name in ("chinese_cabbage_seeds", "garlic", "eggplant_seeds"))),),
}
# Exact Bedrock paths verified in the installed 3.8 vanilla behavior pack.
CHEST_TABLES = {
    "loot_tables/chests/abandoned_mineshaft.json": "mineshaft",
    "loot_tables/chests/simple_dungeon.json": "dungeon",
    "loot_tables/chests/monster_room.json": "dungeon",
    "loot_tables/chests/pillager_outpost.json": "outpost",
    "loot_tables/chests/shipwrecksupply.json": "shipwreck",
    "loot_tables/chests/village/village_plains_house.json": "plains",
    "loot_tables/chests/village/village_snowy_house.json": "snowy",
    "loot_tables/chests/village/village_taiga_house.json": "taiga",
}

# Original 1.3.3 source coverage. Keep this explicit so adding/removing a chest
# cannot silently make a crop unobtainable through exploration.
CHEST_ITEM_SOURCES = {
    "chinese_cabbage_seeds": frozenset(("mineshaft", "dungeon", "shipwreck", "snowy", "taiga")),
    "eggplant_seeds": frozenset(("mineshaft", "dungeon", "shipwreck", "snowy", "taiga")),
    "garlic": frozenset(("outpost", "shipwreck", "plains", "taiga")),
    "fennel_seeds": frozenset(("shipwreck", "plains")),
    "garlic_chive_seeds": frozenset(("outpost", "shipwreck", "plains")),
}


def normalize_chest_table(value):
    """Normalize harmless engine path variants without broad substring matching."""
    if not isinstance(value, basestring):
        return None
    value = value.strip().replace("\\", "/").lower()
    while "//" in value:
        value = value.replace("//", "/")
    marker = "loot_tables/"
    index = value.rfind(marker)
    if index >= 0:
        value = value[index:]
    else:
        value = value.lstrip("/")
    if value and not value.endswith(".json"):
        value += ".json"
    return value


def roll_chest(kind, rng):
    results = []
    for low, high, entries in CHEST_POOLS[kind]:
        total = sum(entry[1] for entry in entries)
        for unused in range(rng.randint(low, high)):
            ticket = rng.randint(1, total)
            for name, weight, minimum, maximum in entries:
                ticket -= weight
                if ticket <= 0:
                    if name:
                        # OnContainerFillLoottableServerEvent forwards these
                        # dictionaries into the native inventory boundary.
                        results.append({b"newItemName": (NAMESPACE + name).encode("utf-8"),
                                        b"newAuxValue": 0,
                                        b"count": rng.randint(minimum, maximum)})
                    break
    return results


def roll_squid(rng, looting=0):
    if rng.random() >= 0.5:
        return 0
    count = rng.randint(1, 3)
    if looting > 0:
        # Java LootingEnchantFunction rounds U[0,1) * level, not randint(0, level).
        count += int(rng.random() * looting + 0.5)
    return count
