package com.pomotask.widget

import android.content.Context
import androidx.work.Constraints
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.Worker
import androidx.work.WorkerParameters
import java.util.concurrent.TimeUnit

class WidgetSyncWorker(context: Context, parameters: WorkerParameters) : Worker(context, parameters) {
    override fun doWork(): Result = synchronized(syncLock) {
        val context = applicationContext
        if (isStopped || !MyDayWidgetProvider.isPinned(context)) return Result.success()
        val id = WidgetSession.read(context)?.optString("id") ?: return Result.success()
        try {
            WidgetApi.sync(context)
            MyDayWidgetProvider.renderAll(context)
            Result.success()
        } catch (_: Exception) {
            WidgetSession.update(context, id) { it.put("syncFailed", true) }
            MyDayWidgetProvider.renderAll(context)
            if (runAttemptCount < 2) Result.retry() else Result.success()
        }
    }

    companion object {
        private const val ON_DEMAND = "pomotask-my-day-sync"
        private const val PERIODIC = "pomotask-my-day-periodic"
        private val syncLock = Any()
        private val online = Constraints.Builder().setRequiredNetworkType(NetworkType.CONNECTED).build()

        fun request(context: Context) {
            if (!MyDayWidgetProvider.isPinned(context)) return
            val workManager = WorkManager.getInstance(context)
            workManager.enqueueUniquePeriodicWork(PERIODIC, ExistingPeriodicWorkPolicy.KEEP,
                PeriodicWorkRequestBuilder<WidgetSyncWorker>(15, TimeUnit.MINUTES)
                    .setConstraints(online).build())
            workManager.enqueueUniqueWork(ON_DEMAND, ExistingWorkPolicy.APPEND_OR_REPLACE,
                OneTimeWorkRequestBuilder<WidgetSyncWorker>().setConstraints(online).build())
        }

        fun cancel(context: Context) {
            WorkManager.getInstance(context).apply {
                cancelUniqueWork(ON_DEMAND)
                cancelUniqueWork(PERIODIC)
            }
        }
    }
}
