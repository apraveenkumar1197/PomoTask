package com.pomotask.widget

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.IOException
import java.net.HttpURLConnection
import java.net.URI
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

internal object WidgetApi {
    private val refreshLock = Any()

    fun renew(context: Context, rejectedToken: String): String? = synchronized(refreshLock) {
        val session = WidgetSession.read(context) ?: return null
        val access = session.getString("access")
        if (access != rejectedToken) return access
        val id = session.getString("id")
        val refresh = session.optString("refresh")
        if (refresh.isEmpty()) {
            expire(context, id)
            return null
        }
        val (status, data) = post("auth/refresh", JSONObject().put("refresh_token", refresh))
        if (status == 401) {
            expire(context, id)
            return null
        }
        val next = data?.optString("token").orEmpty()
        if (next.isBlank()) throw IOException("The Pomotask session could not be renewed.")
        return if (WidgetSession.update(context, id) { it.put("access", next) }) next else null
    }

    fun sync(context: Context) {
        val session = WidgetSession.read(context) ?: return
        val id = session.getString("id")
        val access = session.getString("access")
        val request = JSONObject()
            .put("filters", JSONObject().put("filter", "my_day").put("tag_names", JSONArray()))
            .put("search_term", JSONObject.NULL)
        val day = today()
        var (status, data) = post("task", request, access)
        if (status == 401) {
            val renewed = renew(context, access) ?: return
            if (WidgetSession.read(context)?.optString("id") != id) return
            val result = post("task", request, renewed)
            status = result.first
            data = result.second
            if (status == 401) {
                expire(context, id)
                return
            }
        }
        val tasks = data?.optJSONArray("tasks") ?: throw IOException("My Day is currently unavailable.")
        val visibleTasks = JSONArray()
        var total = 0
        for (index in 0 until tasks.length()) {
            val task = tasks.optJSONObject(index) ?: continue
            if (task.optString("status") == "1") continue
            total++
            if (visibleTasks.length() < 12) {
                visibleTasks.put(JSONObject()
                    .put("id", task.optString("id"))
                    .put("title", task.optString("title").take(140))
                    .put("time", if (task.isNull("from_time")) "" else task.optString("from_time").take(24)))
            }
        }
        WidgetSession.update(context, id) {
            it.put("tasks", visibleTasks).put("count", total).put("day", day)
                .put("syncedAt", System.currentTimeMillis()).remove("syncFailed")
        }
    }

    fun today(): String = SimpleDateFormat("yyyy-MM-dd", Locale.ROOT).format(Date())

    private fun expire(context: Context, id: String) {
        WidgetSession.clear(context, id)
        MyDayWidgetProvider.renderAll(context)
    }

    private fun post(route: String, body: JSONObject, token: String? = null): Pair<Int, JSONObject?> {
        val url = URI(BuildConfig.API_BASE_URL.trimEnd('/') + "/" + route)
        check(url.scheme == "https" && url.host != null && url.userInfo == null &&
            url.query == null && url.fragment == null) { "Configure an HTTPS Pomotask API URL." }
        val connection = url.toURL().openConnection() as HttpURLConnection
        try {
            connection.requestMethod = "POST"
            connection.instanceFollowRedirects = false
            connection.connectTimeout = 10_000
            connection.readTimeout = 10_000
            connection.doOutput = true
            connection.setRequestProperty("Content-Type", "application/json")
            connection.setRequestProperty("Accept", "application/json")
            token?.let { connection.setRequestProperty("Authorization", "Bearer $it") }
            connection.outputStream.use { it.write(body.toString().toByteArray(Charsets.UTF_8)) }
            val status = connection.responseCode
            val data = if (status in 200..299) connection.inputStream.bufferedReader().use {
                JSONObject(it.readText()).optJSONObject("data")
            } else null
            return status to data
        } finally {
            connection.disconnect()
        }
    }
}
