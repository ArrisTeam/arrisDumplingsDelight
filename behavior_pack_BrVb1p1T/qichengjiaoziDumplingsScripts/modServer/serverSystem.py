# -*- coding: utf-8 -*-

import mod.server.extraServerApi as serverApi

from ..modCommon.constants import (
    BONE_MEAL_REQUEST_EVENT,
    HARVEST_REQUEST_EVENT,
    PICK_SEEDS_REQUEST_EVENT,
    CLIENT_SYSTEM_NAME,
    MOD_NAME,
)
from .arrisCompat import ArrisCompatibility
from .crop import CabbageCropService
from .medley import MedleyService
from .foodEffects import FoodEffects
from .exploration import ExplorationService
from .progression import ProgressionService
from ..modCommon.medleyConfig import MEDLEY_REQUEST, MEDLEY_SERVINGS, MEDLEY_ID


class QichengJiaoziDumplingsServerSystem(serverApi.GetServerSystemCls()):
    """Thin event router; crops have no global or block-entity tick."""

    def __init__(self, namespace, system_name):
        super(QichengJiaoziDumplingsServerSystem, self).__init__(
            namespace, system_name
        )
        self.level_id = serverApi.GetLevelId()
        self.engine_namespace = serverApi.GetEngineNamespace()
        self.engine_system = serverApi.GetEngineSystemName()
        self.crop = CabbageCropService(serverApi, self.level_id)
        self.arris = ArrisCompatibility(self.crop)
        self.medley = MedleyService(serverApi, self.level_id)
        self.food_effects = FoodEffects(serverApi)
        self.exploration = ExplorationService(serverApi, self.level_id)
        self.progression = ProgressionService(serverApi, self.level_id)
        self.engine_listeners = (
            ("BlockRandomTickServerEvent", self.on_random_tick),
            ("BlockNeighborChangedServerEvent", self.on_neighbor_changed),
            ("ServerItemUseOnEvent", self.on_server_item_use_on),
            ("ServerBlockUseEvent", self.on_block_use),
            ("OnEntityInsideBlockServerEvent", self.on_entity_inside),
            ("DelServerPlayerEvent", self.on_player_left),
            ("PlayerEatFoodServerEvent", self.on_eat),
            ("ActorAcquiredItemServerEvent", self.on_acquired),
            ("AddEffectServerEvent", self.on_effect_changed),
            ("RefreshEffectServerEvent", self.on_effect_changed),
            ("RemoveEffectServerEvent", self.on_effect_changed),
            ("OnContainerFillLoottableServerEvent", self.on_container_fill),
            ("EntityDieLoottableServerEvent", self.on_entity_loot),
            ("InventoryItemChangedServerEvent", self.on_inventory_changed),
            ("ClientLoadAddonsFinishServerEvent", self.on_player_ready),
        )
        self.client_listeners = (
            (BONE_MEAL_REQUEST_EVENT, self.on_bone_meal_request),
            (HARVEST_REQUEST_EVENT, self.on_harvest_request),
            (PICK_SEEDS_REQUEST_EVENT, self.on_pick_seeds_request),
            (MEDLEY_REQUEST, self.on_medley_request),
        )
        self._listen_all()
        print("[饺子乐事] M5 服务端已加载；探索掉落与五项持久进度已启用")

    def _listen_all(self):
        # Register in __init__ before either mod sees LoadServerAddonScriptsAfter.
        self.ListenForEvent(
            "arrisFarmersDelight", "ExtensionApi", "ServerExtensionApiReady",
            self, self.on_arris_ready,
        )
        for event_name, handler in self.engine_listeners:
            self.ListenForEvent(
                self.engine_namespace,
                self.engine_system,
                event_name,
                self,
                handler,
            )
        for event_name, handler in self.client_listeners:
            self.ListenForEvent(
                MOD_NAME,
                CLIENT_SYSTEM_NAME,
                event_name,
                self,
                handler,
            )

    def on_arris_ready(self, args):
        self.arris.register(args.get("extension"))

    def on_random_tick(self, args):
        self.crop.on_random_tick(args)

    def on_neighbor_changed(self, args):
        self.crop.on_neighbor_changed(args)
        self.medley.on_neighbor(args)

    def on_server_item_use_on(self, args):
        self.crop.cancel_server_bone_meal(args)
        item = args.get("itemDict") or {}
        if args.get("blockName") in MEDLEY_SERVINGS or (item.get("newItemName") or item.get("itemName")) == MEDLEY_ID:
            args["ret"] = True

    def on_bone_meal_request(self, args):
        self.crop.on_bone_meal_request(args)

    def on_block_use(self, args):
        self.crop.on_block_use(args)
        self.medley.on_block_use(args)

    def on_medley_request(self, args):
        self.medley.on_request(args)

    def on_eat(self, args):
        self.food_effects.on_eat(args)
        self.progression.on_eat(args)

    def on_acquired(self, args):
        self.medley.on_acquired(args)
        self.progression.on_acquired(args)

    def on_container_fill(self, args):
        self.exploration.on_container_fill(args)

    def on_entity_loot(self, args):
        self.exploration.on_entity_loot(args)

    def on_inventory_changed(self, args):
        self.progression.on_inventory_changed(args)

    def on_player_ready(self, args):
        self.progression.on_player_ready(args)

    def on_effect_changed(self, args):
        self.medley.on_effect_changed(args)

    def on_harvest_request(self, args):
        self.crop.on_harvest_request(args)

    def on_pick_seeds_request(self, args):
        self.crop.on_pick_seeds_request(args)

    def on_entity_inside(self, args):
        self.crop.on_entity_inside(args)

    def on_player_left(self, args):
        if isinstance(args, dict):
            self.crop.remove_player(args.get("id", args.get("playerId", "")))
            self.medley.remove_player(args.get("id", args.get("playerId", "")))
            self.progression.remove_player(args.get("id", args.get("playerId", "")))

    def Destroy(self):
        self.UnListenForEvent(
            "arrisFarmersDelight", "ExtensionApi", "ServerExtensionApiReady",
            self, self.on_arris_ready,
        )
        for event_name, handler in self.engine_listeners:
            self.UnListenForEvent(
                self.engine_namespace,
                self.engine_system,
                event_name,
                self,
                handler,
            )
        for event_name, handler in self.client_listeners:
            self.UnListenForEvent(
                MOD_NAME,
                CLIENT_SYSTEM_NAME,
                event_name,
                self,
                handler,
            )
        self.crop.destroy()
        self.medley.destroy()
        self.progression.destroy()
