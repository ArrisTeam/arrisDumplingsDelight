# -*- coding: utf-8 -*-
"""Player-owned persistent collection with write-before-notify semantics."""
from __future__ import unicode_literals
import json
from ..modCommon.explorationConfig import (
    PUBLIC_IDS, COLLECTION_BITS, ALL_FOODS_MASK, DUMPLING_IDS, MILESTONES,
    PROGRESS_KEY, PROGRESS_VERSION,
)


def item_name(item):
    return (item or {}).get("newItemName") or (item or {}).get("itemName", "")


def decode_progress(raw):
    if raw is None:
        return {b"schema": PROGRESS_VERSION, b"foods": 0, b"milestones": 0}
    if not isinstance(raw, dict) or isinstance(raw.get("schema"), bool) or raw.get("schema") != PROGRESS_VERSION:
        raise ValueError("Unsupported progress schema; existing data preserved")
    foods, flags = raw.get("foods"), raw.get("milestones")
    for value, maximum in ((foods, ALL_FOODS_MASK), (flags, 31)):
        if isinstance(value, bool) or not isinstance(value, (int, long)) or not 0 <= value <= maximum:
            raise ValueError("Invalid progress mask; existing data preserved")
    # JSON/save loaders can return unicode keys. Normalize this flat record at
    # the storage boundary without changing bit positions or saved key names.
    return dict((key.encode("utf-8") if isinstance(key, unicode) else key, value)
                for key, value in raw.items())


class ProgressionService(object):
    def __init__(self, api, level):
        self.api, self.level = api, level
        self.factory = api.GetEngineCompFactory()
        self.cache = {}
        self.reported = set()

    def _update(self, player, name, eaten=False):
        if not player or name not in PUBLIC_IDS and not (eaten and name in DUMPLING_IDS):
            return False
        try:
            current = self.cache.get(player)
            if current is None:
                current = decode_progress(self.factory.CreateExtraData(player).GetExtraData(PROGRESS_KEY))
            updated = dict(current)
            flags = current["milestones"]
            if name in PUBLIC_IDS:
                flags |= 1
            if name == "qichengjiaozi:pufferfish_boiled_dumpling":
                flags |= 8
            if eaten:
                updated["foods"] |= COLLECTION_BITS.get(name, 0)
                if name in DUMPLING_IDS:
                    flags |= 2
                if name == "qichengjiaozi:dandelion_leaf_boiled_dumpling":
                    flags |= 4
            if updated["foods"] == ALL_FOODS_MASK:
                flags |= 16
            updated["milestones"] = flags
            if updated == current:
                self.cache[player] = current
                return False
            extra = self.factory.CreateExtraData(player)
            if extra.SetExtraData(PROGRESS_KEY, updated, True) is False:
                raise RuntimeError("Progress autosave rejected")
            if extra.GetExtraData(PROGRESS_KEY) != updated:
                raise RuntimeError("Progress readback failed")
            self.cache[player] = updated
            for milestone, bit in MILESTONES:
                if flags & bit and not current["milestones"] & bit:
                    self._notify(player, milestone)
            return True
        except Exception as error:
            if player not in self.reported:
                print("[Dumplings M5] progress unavailable: %s" % error)
                self.reported.add(player)
            return False

    def _notify(self, player, milestone):
        try:
            command = self.factory.CreateCommand(self.level)
            message = {"rawtext": [{"translate": "qichengjiaozi.milestone." + milestone}]}
            command.SetCommand("/tellraw @s " + json.dumps(message, ensure_ascii=False), player)
            sound = "random.levelup" if milestone == "king" else "random.orb"
            command.SetCommand("/playsound %s @s ~ ~ ~ 0.8 1.0" % sound, player)
        except Exception:
            # Saved completion remains authoritative if the UI feedback fails.
            pass

    def on_acquired(self, args):
        item = args.get("itemDict") or {}
        if int(item.get("count", 0)) <= 0:
            return False
        return self._update(args.get("actor"), item_name(item))

    def on_inventory_changed(self, args):
        item = args.get("newItemDict") or {}
        if int(item.get("count", 0)) <= 0:
            return False
        return self._update(args.get("playerId"), item_name(item))

    def on_eat(self, args):
        return self._update(args.get("playerId"), item_name(args.get("itemDict")), True)

    def on_player_ready(self, args):
        player = args.get("playerId")
        if not player:
            return
        self.cache.pop(player, None)
        # One inventory scan at entry recovers acquisition milestones for saves
        # created before M5; it does not infer which foods were previously eaten.
        try:
            items = self.factory.CreateItem(player).GetPlayerAllItems(
                self.api.GetMinecraftEnum().ItemPosType.INVENTORY, True) or []
            for item in items:
                if item and int(item.get("count", 0)) > 0:
                    self._update(player, item_name(item))
        except Exception:
            pass

    def remove_player(self, player):
        self.cache.pop(player, None)
        self.reported.discard(player)

    def destroy(self):
        self.cache.clear()
        self.reported.clear()
