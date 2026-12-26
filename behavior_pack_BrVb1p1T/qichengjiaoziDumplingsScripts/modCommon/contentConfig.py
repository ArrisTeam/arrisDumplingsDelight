# -*- coding: utf-8 -*-
"""Gameplay data shared by the server, client, and offline tests."""

from __future__ import unicode_literals


NAMESPACE = "qichengjiaozi"

CABBAGE_STAGE_IDS = tuple(
    "%s:chinese_cabbages_stage%d" % (NAMESPACE, stage)
    for stage in range(8)
)
IMMATURE_CABBAGE_STAGE_IDS = frozenset(CABBAGE_STAGE_IDS[:-1])
CABBAGE_STAGE_INDEX = dict(
    (block_id, stage) for stage, block_id in enumerate(CABBAGE_STAGE_IDS)
)
CABBAGE_NEXT_STAGE = dict(
    (CABBAGE_STAGE_IDS[stage], CABBAGE_STAGE_IDS[stage + 1])
    for stage in range(7)
)

VALID_CABBAGE_SUBSTRATES = frozenset(
    (
        "minecraft:farmland",
        "arris:rich_soil_farmland",
        "arris:rich_soil_farmland_moist",
    )
)

CROP_NAMES = (
    "chinese_cabbages", "eggplant", "fennel", "garlic_chive",
    "garlic", "greenonion",
)
CROP_STAGES = dict(
    (name, tuple("%s:%s_stage%d" % (NAMESPACE, name, age) for age in range(8)))
    for name in CROP_NAMES
)
CROP_STAGE_INDEX = dict(
    (block_id, (name, age))
    for name, stages in CROP_STAGES.items()
    for age, block_id in enumerate(stages)
)
CROP_NEXT_STAGE = dict(
    (stages[age], stages[age + 1])
    for stages in CROP_STAGES.values() for age in range(7)
)
IMMATURE_CROP_STAGE_IDS = frozenset(CROP_NEXT_STAGE)
VALID_CROP_SUBSTRATES = VALID_CABBAGE_SUBSTRATES
EGGPLANT_MATURE_ID = CROP_STAGES["eggplant"][7]
EGGPLANT_REGROW_ID = CROP_STAGES["eggplant"][5]
EGGPLANT_ID = "%s:eggplant" % NAMESPACE
EGGPLANT_SEEDS_ID = b"qichengjiaozi:eggplant_seeds"
EGGPLANT_STAGE_IDS = frozenset(CROP_STAGES["eggplant"])

BONE_MEAL_ID = "minecraft:bone_meal"
CABBAGE_ID = "%s:chinese_cabbage" % NAMESPACE
CABBAGE_SEEDS_ID = "%s:chinese_cabbage_seeds" % NAMESPACE
CABBAGE_LEAF_ID = "%s:chinese_cabbage_leaf" % NAMESPACE
GREEN_ONION_ID = "%s:greenonion" % NAMESPACE
PORK_CABBAGE_DUMPLING_ID = "%s:pork_cabbage_boiled_dumpling" % NAMESPACE
SEED_CROPS = {
    CABBAGE_SEEDS_ID: CROP_STAGES["chinese_cabbages"][0],
    EGGPLANT_SEEDS_ID: CROP_STAGES["eggplant"][0],
    NAMESPACE + ":fennel_seeds": CROP_STAGES["fennel"][0],
    NAMESPACE + ":garlic_chive_seeds": CROP_STAGES["garlic_chive"][0],
    NAMESPACE + ":garlic": CROP_STAGES["garlic"][0],
    GREEN_ONION_ID: CROP_STAGES["greenonion"][0],
}

# Each token denotes one occupied pot slot. Keep green onion distinct from
# onion or the host's own dumpling recipe would claim the pork filling.
COOKING_INGREDIENTS = {
    "dough": ("#common:dough",),
    "pork": ("#common:raw_pork",),
    "beef": ("#common:raw_beef",),
    "chicken": ("#common:raw_chicken",),
    "mutton": ("#common:raw_mutton",),
    "cod": ("#common:raw_cod",),
    "salmon": ("#common:raw_salmon",),
    "cabbage": ("#common:cabbage", CABBAGE_ID, CABBAGE_LEAF_ID),
    "onion": ("#common:onion",),
    "tomato": ("#common:tomato",),
    "egg": ("#minecraft:egg",),
    "carrot": ("#common:carrot",),
    "potato": ("#common:potato",),
}
for _name in ("greenonion", "eggplant", "fennel", "garlic_chive", "calamari"):
    COOKING_INGREDIENTS[_name] = (NAMESPACE + ":" + _name,)
for _name in ("kelp", "brown_mushroom", "red_mushroom", "crimson_fungus",
              "warped_fungus", "pufferfish", "rabbit", "rabbit_foot",
              "dried_kelp", "dandelion"):
    COOKING_INGREDIENTS[_name] = ("minecraft:" + _name,)

COOKING_POT_RECIPES = (
    ("pork_cabbage_boiled_dumpling", u"白菜猪肉水饺", "pork cabbage greenonion"),
    ("pork_kelp_boiled_dumpling", u"猪肉海带水饺", "pork kelp greenonion"),
    ("pork_potato_boiled_dumpling", u"猪肉土豆水饺", "brown_mushroom pork onion potato"),
    ("pork_fennel_boiled_dumpling", u"猪肉茴香水饺", "pork fennel greenonion"),
    ("tomato_egg_boiled_dumpling", u"番茄鸡蛋水饺", "tomato egg greenonion"),
    ("beef_tomato_boiled_dumpling", u"番茄牛肉水饺", "greenonion beef tomato"),
    ("mutton_boiled_dumpling", u"羊肉水饺", "mutton onion"),
    ("chicken_mushroom_boiled_dumpling", u"香菇鸡肉水饺", "chicken brown_mushroom greenonion"),
    ("cod_boiled_dumpling", u"鳕鱼水饺", "cod egg greenonion"),
    ("salmon_boiled_dumpling", u"鲑鱼水饺", "salmon carrot"),
    ("eggplant_egg_boiled_dumpling", u"茄子鸡蛋水饺", "egg eggplant greenonion"),
    ("mushroom_boiled_dumpling", u"蘑菇水饺", "brown_mushroom red_mushroom greenonion"),
    ("fungus_boiled_dumpling", u"下界菌水饺", "crimson_fungus warped_fungus"),
    ("calamari_boiled_dumpling", u"鱿鱼水饺", "calamari brown_mushroom greenonion"),
    ("garlic_chive_egg_boiled_dumpling", u"韭菜鸡蛋水饺", "garlic_chive egg"),
    ("dandelion_leaf_boiled_dumpling", u"蒲公英水饺", "dandelion egg brown_mushroom"),
    ("pufferfish_boiled_dumpling", u"河豚水饺", "pufferfish greenonion"),
    ("rabbit_meat_boiled_dumpling", u"兔肉水饺", "rabbit rabbit_foot greenonion"),
    ("pork_cabbage_wonton", u"白菜猪肉馄饨", "pork cabbage greenonion dried_kelp"),
    ("pork_carrot_wonton", u"胡萝卜猪肉馄饨", "pork egg carrot dried_kelp"),
    ("pork_mushroom_wonton", u"香菇猪肉馄饨", "pork brown_mushroom greenonion dried_kelp"),
)


CUTTING_RECIPES = (
    (CABBAGE_ID, CABBAGE_LEAF_ID, 3),
    (NAMESPACE + ":garlic", NAMESPACE + ":garlic_clove", 5),
)


def build_composter_patch():
    """All six crops and their plant/leaf/clove entries use Arris's API."""
    result = dict(
        (("%s:%s" % (NAMESPACE, name), 0), 30)
        for name in (
            "chinese_cabbage_seeds", "eggplant_seeds", "fennel_seeds",
            "garlic_chive_seeds", "chinese_cabbage_leaf", "garlic_clove",
        )
    )
    result.update(dict(
        (("%s:%s" % (NAMESPACE, name), 0), 65)
        for name in ("chinese_cabbage", "eggplant", "fennel", "garlic_chive", "garlic", "greenonion")
    ))
    return result
