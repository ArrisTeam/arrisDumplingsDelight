# -*- coding: utf-8 -*-

import mod.client.extraClientApi as clientApi
from ..modCommon.medleyConfig import MEDLEY_ID, MEDLEY_SERVINGS, MEDLEY_REQUEST

from ..modCommon.constants import BONE_MEAL_REQUEST_EVENT, HARVEST_REQUEST_EVENT, PICK_SEEDS_REQUEST_EVENT
from ..modCommon.contentConfig import (
    BONE_MEAL_ID,
    IMMATURE_CROP_STAGE_IDS,
    EGGPLANT_MATURE_ID,
    EGGPLANT_STAGE_IDS,
)


class QichengJiaoziDumplingsClientSystem(clientApi.GetClientSystemCls()):
    """Cancel native bone meal locally; the server RPC owns all mutations."""

    def __init__(self, namespace, system_name):
        super(QichengJiaoziDumplingsClientSystem, self).__init__(
            namespace, system_name
        )
        self.engine_namespace = clientApi.GetEngineNamespace()
        self.engine_system = clientApi.GetEngineSystemName()
        self.fertilizing_eggplant = False
        self.listeners = (
            ("ClientItemUseOnEvent", self.on_item_use_on),
            ("OnMouseMiddleDownClientEvent", self.on_middle_mouse),
            ("RightClickBeforeClientEvent", self.on_use_boundary),
            ("RightClickReleaseClientEvent", self.on_use_boundary),
            ("TapOrHoldReleaseClientEvent", self.on_use_boundary),
            ("ClientBlockUseEvent", self.on_crop_block_use),
        )
        for event_name, handler in self.listeners:
            self.ListenForEvent(
                self.engine_namespace,
                self.engine_system,
                event_name,
                self,
                handler,
            )

    def on_use_boundary(self, _args):
        self.fertilizing_eggplant = False

    def on_crop_block_use(self, args):
        if self.fertilizing_eggplant and args.get("blockName") == EGGPLANT_MATURE_ID:
            # The same held use that ripened the plant must not also harvest it.
            args["cancel"] = True

    def on_middle_mouse(self, args):
        if args.get("isDown") != 1:
            return
        try:
            top = clientApi.GetTopUI()
            if top and top not in ("hud_screen", "hud.hud_screen", "in_game_play_screen"):
                return
            factory = clientApi.GetEngineCompFactory()
            picked = factory.CreateCamera(clientApi.GetLocalPlayerId()).PickFacing() or {}
            if picked.get("type") != "Block":
                return
            position = (int(picked["x"]), int(picked["y"]), int(picked["z"]))
            block = factory.CreateBlockInfo(clientApi.GetLevelId()).GetBlock(position) or {}
            if block.get("name") not in EGGPLANT_STAGE_IDS:
                return
            self.NotifyToServer(PICK_SEEDS_REQUEST_EVENT, {
                "x": position[0], "y": position[1], "z": position[2],
            })
        except Exception:
            return

    def on_item_use_on(self, args):
        if not isinstance(args, dict) or args.get("ret", False):
            return
        item = args.get("itemDict") or {}
        held = item.get("newItemName") or item.get("itemName", "")
        block_name = args.get("blockName")
        if block_name in MEDLEY_SERVINGS or held == MEDLEY_ID:
            args["ret"] = True
            if held == MEDLEY_ID:
                # The event is cancelled so the server can place the custom
                # stage block atomically. Restore the native first-person hand
                # swing that the cancelled placement would otherwise provide.
                try:
                    clientApi.GetEngineCompFactory().CreatePlayer(
                        clientApi.GetLocalPlayerId()
                    ).Swing()
                except Exception:
                    pass
            self.NotifyToServer(MEDLEY_REQUEST, {
                "x": args.get("x"), "y": args.get("y"), "z": args.get("z"),
                "face": args.get("face"), "expected": block_name,
                "action": "use" if block_name in MEDLEY_SERVINGS else "place",
            })
            return
        if args.get("blockName", "") == EGGPLANT_MATURE_ID:
            # A cancelled item event may suppress native server block use.
            args["ret"] = True
            if self.fertilizing_eggplant:
                return
            self.NotifyToServer(HARVEST_REQUEST_EVENT, {
                "x": args.get("x"), "y": args.get("y"), "z": args.get("z"),
                "expected": EGGPLANT_MATURE_ID,
            })
            return
        item_id = (
            item.get("newItemName", "")
            or item.get("itemName", "")
            or item.get("name", "")
        )
        if (
            item_id != BONE_MEAL_ID
            or args.get("blockName", "") not in IMMATURE_CROP_STAGE_IDS
        ):
            return
        args["ret"] = True
        if block_name in EGGPLANT_STAGE_IDS:
            self.fertilizing_eggplant = True
        # Cancelling native item use also suppresses the PC hand animation.
        # This is visual feedback only; growth and item consumption stay server-owned.
        try:
            clientApi.GetEngineCompFactory().CreatePlayer(clientApi.GetLocalPlayerId()).Swing()
        except Exception:
            pass  # A visual failure must not prevent the authorized use request.
        self.NotifyToServer(
            BONE_MEAL_REQUEST_EVENT,
            {
                "x": args.get("x"),
                "y": args.get("y"),
                "z": args.get("z"),
                "face": args.get("face"),
                "expected": block_name,
            },
        )

    def Destroy(self):
        for event_name, handler in self.listeners:
            self.UnListenForEvent(
                self.engine_namespace,
                self.engine_system,
                event_name,
                self,
                handler,
            )
