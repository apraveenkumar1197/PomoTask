package com.pomotask.widget

import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition

class MyDayWidgetModule : Module() {
    private val context get() = requireNotNull(appContext.reactContext).applicationContext

    override fun definition() = ModuleDefinition {
        Name("PomotaskMyDayWidget")

        AsyncFunction("accessToken") {
            WidgetSession.read(context)?.optString("access")
        }

        AsyncFunction("startSession") { access: String, refresh: String? ->
            WidgetSession.start(context, access, refresh)
            MyDayWidgetProvider.renderAll(context)
            WidgetSyncWorker.request(context)
        }

        AsyncFunction("renewAccessToken") { rejectedToken: String ->
            WidgetApi.renew(context, rejectedToken)
        }

        AsyncFunction("clearSession") {
            WidgetSession.clear(context)
            MyDayWidgetProvider.renderAll(context)
        }

        AsyncFunction("refreshWidget") {
            WidgetSyncWorker.request(context)
        }
    }
}
