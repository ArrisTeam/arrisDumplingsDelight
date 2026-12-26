# -*- coding: utf-8 -*-
from __future__ import unicode_literals
from .contentConfig import COOKING_POT_RECIPES

MEDLEY_ID = "qichengjiaozi:dumpling_medley"
GARLIC_EFFECT = b"qichengjiaozi:garlic"
MEDLEY_STAGES = tuple("qichengjiaozi:dumpling_medley_stage%d" % n for n in range(8))
MEDLEY_SERVINGS = dict((name, n) for n, name in enumerate(MEDLEY_STAGES))
MEDLEY_REQUEST = "MedleyUseRequest"
DUMPLING_IDS = frozenset(["qichengjiaozi:" + row[0] for row in COOKING_POT_RECIPES
                         if row[0].endswith("_boiled_dumpling")] + ["arris:dumplings"])
HIGH_IDS = frozenset("qichengjiaozi:" + name for name in (
    "pork_cabbage_boiled_dumpling", "beef_tomato_boiled_dumpling", "pork_potato_boiled_dumpling"))
LOW_IDS = frozenset("qichengjiaozi:" + name for name in (
    "salmon_boiled_dumpling", "garlic_chive_egg_boiled_dumpling", "dandelion_leaf_boiled_dumpling",
    "pufferfish_boiled_dumpling", "rabbit_meat_boiled_dumpling"))
MID_IDS = DUMPLING_IDS - HIGH_IDS - LOW_IDS - frozenset(["arris:dumplings"])


def tier_tag(item_id):
    for name, items in (("high", HIGH_IDS), ("mid", MID_IDS), ("low", LOW_IDS)):
        if item_id in items:
            return "qichengjiaozi:medley_" + name
    return None


def serving_nutrition(servings, hunger, saturation, garlic=False):
    food, sat = (5, 7.0) if servings >= 6 else ((6, 8.4) if servings >= 3 else (8, 14.4))
    target = min(20.0, max(0.0, hunger) + food + int(garlic))
    return target, min(target, max(0.0, saturation) + sat)
