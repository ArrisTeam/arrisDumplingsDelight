# -*- coding: utf-8 -*-
from __future__ import unicode_literals
import random
from ..modCommon.explorationConfig import (
    CALAMARI_ID, CHEST_TABLES, LOOT_VERSION, normalize_chest_table,
    roll_chest, roll_squid,
)


class ExplorationService(object):
    EVENT_MARKER = b"qichengjiaozi:exploration_callback_version"
    SQUID_MARKER = b"qichengjiaozi:squid_loot_version"

    def __init__(self, api, level, rng=None):
        self.api, self.level = api, level
        self.factory = api.GetEngineCompFactory()
        self.rng = rng or random
        self.reported = False
        self.reported_chests = set()

    def _report_chest(self, table, kind, additions):
        """One diagnostic per table, bounded across a server lifecycle."""
        key = table or b"<invalid>"
        if key in self.reported_chests or len(self.reported_chests) >= 16:
            return
        self.reported_chests.add(key)
        if kind is None:
            if table and "/village/" in table:
                print("[Dumplings M5] chest-pool unsupported table=%s" % table)
            return
        summary = ",".join("%sx%s" % (item.get(b"newItemName"), item.get(b"count"))
                           for item in additions) or "none"
        print("[Dumplings M5] chest-pool kind=%s table=%s added=%s" %
              (kind, table, summary))

    def on_container_fill(self, args):
        raw_table = args.get(b"loottable")
        table = raw_table
        kind = CHEST_TABLES.get(table)
        # Engine normally sends a canonical path. Unknown canonical tables can
        # exit immediately; only paths with a different shape need cleanup.
        if kind is None and not (
            isinstance(raw_table, basestring)
            and raw_table.startswith("loot_tables/")
            and raw_table.endswith(".json")
        ):
            table = normalize_chest_table(raw_table)
            kind = CHEST_TABLES.get(table)
        if kind is None or args.get(self.EVENT_MARKER):
            if kind is None and table and "/village/" in table:
                self._report_chest(table, None, ())
            return False
        items = args.get(b"itemList")
        if not isinstance(items, list):
            return False
        # Only this native first-fill event is subscribed. The engine persists
        # its consumed loot table, so reopening/reloading does not reroll a chest.
        # No position is exposed here: never infer a container from player coords.
        additions = roll_chest(kind, self.rng)
        self._report_chest(table, kind, additions)
        args[self.EVENT_MARKER] = LOOT_VERSION
        if additions:
            args[b"itemList"] = list(items) + additions
            args[b"dirty"] = True
        return True

    def _looting_level(self, attacker):
        if not attacker or attacker == "-1":
            return 0
        try:
            if self.factory.CreateEngineType(attacker).GetEngineTypeStr() != "minecraft:player":
                return 0
            enum = self.api.GetMinecraftEnum()
            carried = self.factory.CreateItem(attacker).GetPlayerItem(enum.ItemPosType.CARRIED, 0, True) or {}
            enchantments = carried.get("enchantData") or []
            return max([0] + [min(3, max(0, int(value[1]))) for value in enchantments
                              if len(value) == 2 and value[0] == enum.EnchantType.WeaponLoot])
        except Exception:
            return 0  # Plan-approved base behavior when the attacker is unavailable.

    def on_entity_loot(self, args):
        entity = args.get("dieEntityId")
        if not entity or args.get(self.EVENT_MARKER):
            return False
        try:
            if self.factory.CreateEngineType(entity).GetEngineTypeStr() != "minecraft:squid":
                return False
            items = args.get("itemList")
            if not isinstance(items, list):
                return False
            extra = self.factory.CreateExtraData(entity)
            if extra.GetExtraData(self.SQUID_MARKER):
                return False
            if extra.SetExtraData(self.SQUID_MARKER, LOOT_VERSION, True) is False:
                return False
            if extra.GetExtraData(self.SQUID_MARKER) != LOOT_VERSION:
                return False
            args[self.EVENT_MARKER] = LOOT_VERSION
            rules = self.factory.CreateGame(self.level).GetGameRulesInfoServer() or {}
            if rules.get("option_info", {}).get("mob_loot") is False:
                return True
            count = roll_squid(self.rng, self._looting_level(args.get("attacker")))
            if count:
                args["itemList"] = list(items) + [{b"newItemName": CALAMARI_ID,
                                                   b"newAuxValue": 0, b"count": count}]
                args["dirty"] = True
            return True
        except Exception as error:
            if not self.reported:
                print("[Dumplings M5] squid loot failed: %s" % error)
                self.reported = True
            return False
