# -*- coding: utf-8 -*-

from mod.common.mod import Mod

from .modCommon.constants import (
    CLIENT_SYSTEM_NAME,
    CLIENT_SYSTEM_PATH,
    MOD_NAME,
    MOD_VERSION,
    SERVER_SYSTEM_NAME,
    SERVER_SYSTEM_PATH,
)


@Mod.Binding(name=MOD_NAME, version=MOD_VERSION)
class QichengJiaoziDumplingsRuntime(object):
    """Register the thin client/server systems used by the M0 slice."""

    def __init__(self):
        pass

    @Mod.InitServer()
    def init_server(self):
        import mod.server.extraServerApi as serverApi
        serverApi.RegisterSystem(
            MOD_NAME, SERVER_SYSTEM_NAME, SERVER_SYSTEM_PATH
        )

    @Mod.InitClient()
    def init_client(self):
        import mod.client.extraClientApi as clientApi
        clientApi.RegisterSystem(
            MOD_NAME, CLIENT_SYSTEM_NAME, CLIENT_SYSTEM_PATH
        )

    @Mod.DestroyServer()
    def destroy_server(self):
        pass

    @Mod.DestroyClient()
    def destroy_client(self):
        pass
