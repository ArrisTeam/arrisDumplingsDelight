# -*- coding: utf-8 -*-
"""Reposition whole native creative cells; never change items or click bindings."""
from __future__ import unicode_literals


ORDER = tuple("qichengjiaozi:" + name for name in (
    "chinese_cabbage_crate", "eggplant_crate", "fennel_crate",
    "garlic_chive_crate", "garlic_crate", "greenonion_crate",
    "chinese_cabbage", "chinese_cabbage_seeds", "chinese_cabbage_leaf",
    "eggplant", "eggplant_seeds", "fennel", "fennel_seeds",
    "garlic_chive", "garlic_chive_seeds", "garlic", "garlic_clove",
    "greenonion", "calamari", "vinegar",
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
    "dumpling_medley",
))
RANK = dict((name, index) for index, name in enumerate(ORDER))
ITEM_SET = frozenset(ORDER)
CREATIVE_OPEN = False


def is_own_title(value):
    """Native GetText may return UTF-8 str, while translations are unicode."""
    if isinstance(value, str):
        try:
            value = value.decode("utf-8")
        except UnicodeDecodeError:
            return False
    if not isinstance(value, unicode):
        return False
    return value.strip() in (
        u"饺子乐事", u"Dumplings Delight", u"Пельменный Восторг",
        u"itemCategory.name.qichengjiaozi",
    )


def plan_positions(entries):
    """entries: (item identifier, position). Incomplete/foreign pages are ignored."""
    if len(entries) != len(ORDER) or set(name for name, pos in entries) != ITEM_SET:
        return None
    positions = [tuple(pos) for name, pos in entries]
    if len(set(positions)) != len(ORDER):
        return None
    positions.sort(key=lambda pos: (pos[1], pos[0]))
    return [positions[RANK[name]] for name, pos in entries]


class CellPlacement(object):
    """Small reversible UI-only transaction, preserving native control identity."""
    def __init__(self):
        self.moves = []

    def restore(self):
        moves, self.moves = self.moves, []
        for control, before, after in moves:
            # Native layout may already have reset this node on a tab/size change.
            if tuple(control.GetPosition()) == after:
                control.SetPosition(before)

    def apply(self, cells):
        entries = [(name, tuple(control.GetPosition())) for name, control in cells]
        targets = plan_positions(entries)
        if targets is None:
            return False
        try:
            for (name, control), (unused, before), after in zip(cells, entries, targets):
                if before != after:
                    self.moves.append((control, before, after))
                    control.SetPosition(after)
            if any(tuple(control.GetPosition()) != after for control, before, after in self.moves):
                raise ValueError("Native grid rejected cell positions")
        except Exception:
            self.restore()
            raise
        return True

    def is_stable(self):
        return all(tuple(control.GetPosition()) == after for control, before, after in self.moves)


def register_proxy(api):
    # Only the extension's proxy is registered; no vanilla JSON is replaced.
    manager = api.GetNativeScreenManagerCls().instance()
    manager.RegisterScreenProxy(
        b"crafting.inventory_screen",
        b"qichengjiaoziDumplingsScripts.modClient.creativeOrderProxy.CreativeOrderProxy",
    )
