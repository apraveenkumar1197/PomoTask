import Base from "../api/Base";

/** @typedef {import('../../utils/repeat').RepeatSettings} RepeatSettings */

export default class Task {
    /**
     * @param {string | null} filter
     * @param {string[]} tag_names
     * @param {string | null} searchTerm
     */
    static list(filter, tag_names = [], searchTerm = null) {
        return Base.post(`task`, {
            filters: {
                filter: filter,
                tag_names: tag_names,
            },
            search_term: searchTerm,
        });
    }

    static calendarTaskList(start, end) {
        const range = start && end ? `?start=${start}&end=${end}` : '';
        return Base.get(`calendar/task${range}`);
    }

    static initData() {
        return Base.get(`task/new`);
    }

    /**
     * @param {string} taskTitle
     * @param {boolean | string | null} taskAddToMyDay
     * @param {boolean | string | null} taskImportant
     * @param {string | null} taskDueDate
     * @param {string | null} taskFromTime
     * @param {string | null} taskToTime
     * @param {string | null} taskRemindAt
     * @param {string | null} taskNotes
     * @param {string[] | null} taskTags
     * @param {any | null} taskGoal
     * @param {RepeatSettings | null} [repeat]
     */
    static create(
        taskTitle,
        taskAddToMyDay = null,
        taskImportant = null,
        taskDueDate = null,
        taskFromTime = null,
        taskToTime = null,
        taskRemindAt = null,
        taskNotes = null,
        taskTags = null,
        taskGoal = null,
        repeat
    ) {
        return Base.post('task/create', {
            task: Task.formatTaskData(null,
                taskTitle,
                null,
                taskAddToMyDay,
                taskImportant,
                taskDueDate,
                taskFromTime,
                taskToTime,
                taskRemindAt,
                taskNotes,
                taskTags,
                taskGoal,
                null,
                repeat)
        });
    }

    static edit(taskId) {
        return Base.get(`task/${taskId}/edit`);
    }

    static delete(taskId) {
        return Task.update(taskId, null, '3');
    }

    /**
     * @param {string} taskId
     * @param {string | null} taskTitle
     * @param {string | null} taskStatus
     * @param {boolean | string | null} taskAddToMyDay
     * @param {boolean | string | null} taskImportant
     * @param {string | null} taskDueDate
     * @param {string | null} taskFromTime
     * @param {string | null} taskToTime
     * @param {string | null} taskRemindAt
     * @param {string | null} taskNotes
     * @param {string[] | null} taskTags
     * @param {any | null} taskGoal
     * @param {string | null} taskStatusReason
     * @param {RepeatSettings | null} [repeat]
     */
    static update(
        taskId,
        taskTitle,
        taskStatus = null,
        taskAddToMyDay = null,
        taskImportant = null,
        taskDueDate = null,
        taskFromTime = null,
        taskToTime = null,
        taskRemindAt = null,
        taskNotes = null,
        taskTags = null,
        taskGoal = null,
        taskStatusReason = null,
        repeat,
        scheduleChangeStatus,
        updateAllOccurrences
    ) {
        let taskData = Task.formatTaskData(taskId,
            taskTitle,
            taskStatus,
            taskAddToMyDay,
            taskImportant,
            taskDueDate,
            taskFromTime,
            taskToTime,
            taskRemindAt,
            taskNotes,
            taskTags,
            taskGoal,
            taskStatusReason,
            repeat,
            scheduleChangeStatus,
            updateAllOccurrences);

        return Base.patch(`task/${taskId}`, {
            task: taskData
        });
    }

    /**
     * @param {string | null} taskId
     * @param {string | null} taskTitle
     * @param {string | null} taskStatus
     * @param {boolean | string | null} taskAddToMyDay
     * @param {boolean | string | null} taskImportant
     * @param {string | null} taskDueDate
     * @param {string | null} taskFromTime
     * @param {string | null} taskToTime
     * @param {string | null} taskRemindAt
     * @param {string | null} taskNotes
     * @param {string[] | null} taskTags
     * @param {any | null} taskGoal
     * @param {string | null} taskStatusReason
     * @param {RepeatSettings | null} [repeat]
     */
    static formatTaskData(taskId,
        taskTitle,
        taskStatus = null,
        taskAddToMyDay = null,
        taskImportant = null,
        taskDueDate = null,
        taskFromTime = null,
        taskToTime = null,
        taskRemindAt = null,
        taskNotes = null,
        taskTags = null,
        taskGoal = null,
        taskStatusReason = null,
        repeat,
        scheduleChangeStatus,
        updateAllOccurrences) {
        var taskData = {};

        if (taskTitle != null) taskData['title'] = taskTitle;
        if (taskStatus != null) taskData['status'] = taskStatus;
        if (taskStatusReason != null) taskData['cancellation_reason'] = taskStatusReason;
        if (taskAddToMyDay != null) taskData['add_to_my_day'] = taskAddToMyDay;
        if (taskImportant != null) taskData['important_flag'] = taskImportant;
        if (taskDueDate != null) taskData['due_date'] = taskDueDate;
        if (taskFromTime != null) taskData['from_time'] = taskFromTime;
        if (taskToTime != null) taskData['to_time'] = taskToTime;
        if (taskRemindAt != null) taskData['reminder_date_time'] = taskRemindAt;
        if (taskNotes != null) taskData['notes'] = taskNotes;
        if (taskTags != null) taskData['tags'] = taskTags;
        if (repeat !== undefined) taskData['repeat'] = repeat;
        if (scheduleChangeStatus != null) taskData['schedule_change_status'] = scheduleChangeStatus;
        if (updateAllOccurrences != null) taskData['update_all_occurrences'] = updateAllOccurrences;
        if (taskGoal != null) {
            if (taskGoal.id !== undefined)
                taskData['goal'] = taskGoal.id;
        }

        return taskData;
    }

    static reorder(filter, taskIds) {
        return Base.post('task/reorder', { filter, task_ids: taskIds });
    }

    static getTaskTimerStatus(taskId) {
        return Base.get(`task/${taskId}/timing`);
    }
    static taskTimerStatusUpdate(taskId, status) {
        return Base.post(`task/${taskId}/timing/update`, { status });
    }
    static getTaskTimingHistory(taskId) {
        return Base.get(`task/${taskId}/timing/history`);
    }
    static listTags() {
        return Base.get('tag/list');
    }
    static toggleTagHomePageOrder(tagName) {
        return Base.post(`tag/toggle-home-page`, { tag_name: tagName });
    }
    static listTags() {
        return Base.get('tag/list');
    }
}
