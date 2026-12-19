package com.pomotask.widget

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import android.text.format.DateFormat
import android.view.View
import android.widget.RemoteViews
import org.json.JSONObject
import java.util.Date

class MyDayWidgetProvider : AppWidgetProvider() {
    override fun onUpdate(context: Context, manager: AppWidgetManager, widgetIds: IntArray) {
        renderAll(context)
        WidgetSyncWorker.request(context)
    }

    override fun onAppWidgetOptionsChanged(context: Context, manager: AppWidgetManager, widgetId: Int, options: Bundle) {
        renderAll(context)
    }

    override fun onDisabled(context: Context) = WidgetSyncWorker.cancel(context)

    companion object {
        private fun ids(context: Context, manager: AppWidgetManager) =
            manager.getAppWidgetIds(ComponentName(context, MyDayWidgetProvider::class.java))

        fun isPinned(context: Context) = ids(context, AppWidgetManager.getInstance(context)).isNotEmpty()

        @Synchronized
        fun renderAll(context: Context) {
            val manager = AppWidgetManager.getInstance(context)
            val ids = ids(context, manager)
            if (ids.isEmpty()) return
            val session = WidgetSession.read(context)
            for (id in ids) {
                val height = manager.getAppWidgetOptions(id).getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT, 160)
                manager.updateAppWidget(id, render(context, session, height))
            }
        }

        private fun render(context: Context, session: JSONObject?, height: Int): RemoteViews {
            val views = RemoteViews(context.packageName, R.layout.my_day_widget)
            views.removeAllViews(R.id.my_day_rows)
            views.setOnClickPendingIntent(R.id.my_day_root, openApp(context))
            val isToday = session?.optString("day") == WidgetApi.today()
            val tasks = if (isToday) session?.optJSONArray("tasks") else null
            val count = if (isToday) session?.optInt("count") ?: 0 else 0
            val failed = session?.optBoolean("syncFailed") == true
            var status = when {
                session == null -> context.getString(R.string.my_day_widget_sign_in)
                tasks == null -> context.getString(
                    if (failed) R.string.my_day_widget_unavailable else R.string.my_day_widget_loading
                )
                count == 0 -> context.getString(R.string.my_day_widget_empty)
                else -> ""
            }
            val countText = if (tasks == null) "" else
                context.resources.getQuantityString(R.plurals.my_day_widget_open, count, count)
            views.setTextViewText(R.id.my_day_count, countText)
            if (tasks != null) {
                val shown = ((height - 76) / 42).coerceIn(1, tasks.length().coerceAtLeast(1))
                for (index in 0 until minOf(shown, tasks.length())) {
                    val task = tasks.getJSONObject(index)
                    val row = RemoteViews(context.packageName, R.layout.my_day_widget_row)
                    row.setTextViewText(R.id.my_day_row_title, task.optString("title"))
                    row.setTextViewText(R.id.my_day_row_time, task.optString("time"))
                    row.setOnClickPendingIntent(R.id.my_day_row, openApp(context, task.optString("id")))
                    views.addView(R.id.my_day_rows, row)
                }
                if (failed) status = context.getString(R.string.my_day_widget_stale)
                else if (count > shown) status = context.getString(R.string.my_day_widget_more, count - shown)
                val syncedAt = session?.optLong("syncedAt") ?: 0
                if (syncedAt > 0 && !failed) {
                    val time = DateFormat.getTimeFormat(context).format(Date(syncedAt))
                    val updated = context.getString(R.string.my_day_widget_updated, time)
                    status = if (status.isEmpty()) updated else context.getString(
                        R.string.my_day_widget_status_with_update, status, updated
                    )
                }
            }
            views.setTextViewText(R.id.my_day_status, status)
            views.setViewVisibility(R.id.my_day_status, if (status.isEmpty()) View.GONE else View.VISIBLE)
            return views
        }

        private fun openApp(context: Context, taskId: String = ""): PendingIntent? {
            val intent = context.packageManager.getLaunchIntentForPackage(context.packageName) ?: return null
            val link = Uri.Builder().scheme("pomotasknative").authority("").path("/")
                .appendQueryParameter("myDayWidget", "1")
            if (taskId.isNotEmpty()) link.appendQueryParameter("widgetTaskId", taskId)
            intent.action = Intent.ACTION_VIEW
            intent.data = link.build()
            return PendingIntent.getActivity(context, 0, intent, PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT)
        }
    }
}
