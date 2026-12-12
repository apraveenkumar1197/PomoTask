import { BRAND, NEUTRAL, RADIUS, SURFACE } from '@/constants/theme';
import Points, { PointItem, PointSettings, pointsError } from '@/src/repo/Points';
import React, { useState } from 'react';
import { ScrollView, StyleSheet, View, useWindowDimensions } from 'react-native';
import { Button, Checkbox, HelperText, Modal, Portal, Text, TextInput } from 'react-native-paper';
import RepeatFields from './RepeatFields';
import { repeatDraft, repeatPayload } from '@/utils/repeat';

interface Props {
    item: PointItem | null;
    today: string;
    onDismiss: () => void;
    onSaved: (effective?: string) => void;
}

export default function PointItemEditor({ item, today, onDismiss, onSaved }: Props) {
    const { height } = useWindowDimensions();
    const settings = item?.settings;
    const [title, setTitle] = useState(settings?.title ?? '');
    const [start, setStart] = useState(settings?.start_date ?? today);
    const [schedule, setSchedule] = useState(() => ({ ...repeatDraft(settings), repeat: settings?.repeat ?? 'daily' }));
    const [showTask, setShowTask] = useState(settings?.show_task ?? false);
    const [from, setFrom] = useState(settings?.from_time?.slice(0, 5) ?? '');
    const [to, setTo] = useState(settings?.to_time?.slice(0, 5) ?? '');
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState('');

    const needsTaskDate = (schedule.repeat === 'weekly' && schedule.weekday === null) ||
        (schedule.repeat === 'monthly' && !schedule.month_day.trim());

    const save = async () => {
        if (!title.trim()) {
            setError('Enter an item name.');
            return;
        }
        const validTime = /^([01]\d|2[0-3]):[0-5]\d$/;
        if (showTask && (!validTime.test(from.trim()) || !validTime.test(to.trim()) || from.trim() >= to.trim())) {
            setError('Enter start and end in HH:mm format, with the end after the start.');
            return;
        }
        setSaving(true);
        setError('');
        try {
            const recurrence = repeatPayload(schedule);
            if (!recurrence) return;
            const data: PointSettings = {
                ...recurrence, title: title.trim(), start_date: start.trim(), show_task: showTask,
                from_time: showTask ? from.trim() : null,
                to_time: showTask ? to.trim() : null,
            };
            const result = await Points.save(data, item?.id);
            onSaved(result.effective);
        } catch (err) {
            setError(pointsError(err, err instanceof Error ? err.message : 'Could not save this item. Try again.'));
        } finally {
            setSaving(false);
        }
    };

    return (
        <Portal>
            <Modal visible onDismiss={onDismiss} dismissable={!saving} dismissableBackButton={!saving}
                contentContainerStyle={styles.modal}>
                <ScrollView style={{ maxHeight: Math.max(240, height * 0.83) }} keyboardShouldPersistTaps="handled"
                    contentContainerStyle={styles.form}>
                    <Text variant="titleLarge" style={styles.title}>{item ? 'Edit Point item' : 'Add Point item'}</Text>
                    <TextInput mode="outlined" label="Item name" value={title} onChangeText={setTitle}
                        maxLength={120} editable={!saving} />
                    {!item && <TextInput mode="outlined" label="Start date (YYYY-MM-DD)" value={start}
                        onChangeText={setStart} autoCapitalize="none" editable={!saving} />}
                    <RepeatFields value={schedule} onChange={value => {
                        if (value.repeat !== 'never') setSchedule({ ...value, repeat: value.repeat });
                    }} disabled={saving} />
                    <View style={styles.taskSection}>
                        <Checkbox.Item label="Show as task" status={showTask ? 'checked' : 'unchecked'}
                            position="leading" color={BRAND.primary} onPress={() => setShowTask(value => !value)}
                            disabled={saving} style={styles.checkbox} />
                        {showTask && (
                            <>
                                <View style={styles.timeFields}>
                                    <TextInput style={styles.time} mode="outlined" label="Planned start"
                                        placeholder="HH:mm" value={from} onChangeText={setFrom} editable={!saving} />
                                    <TextInput style={styles.time} mode="outlined" label="Planned end"
                                        placeholder="HH:mm" value={to} onChangeText={setTo} editable={!saving} />
                                </View>
                                <Text style={styles.note}>
                                    {needsTaskDate
                                        ? 'Choose a date for each occurrence in Tasks to put it on Calendar.'
                                        : 'Each occurrence appears in Tasks and Calendar at these times.'}
                                </Text>
                            </>
                        )}
                    </View>
                    {item && <Text style={styles.note}>
                        Earlier results stay in history. Changes to the repeat schedule start after the current occurrence.
                    </Text>}
                    {!!error && <HelperText type="error" visible accessibilityLiveRegion="polite">{error}</HelperText>}
                    <View style={styles.actions}>
                        <Button onPress={onDismiss} disabled={saving}>Cancel</Button>
                        <Button mode="contained" onPress={save} loading={saving} disabled={saving}>Save item</Button>
                    </View>
                </ScrollView>
            </Modal>
        </Portal>
    );
}

const styles = StyleSheet.create({
    modal: { backgroundColor: SURFACE.card, borderRadius: RADIUS.xl, alignSelf: 'center', width: '94%', maxWidth: 570 },
    form: { padding: 20, gap: 12 },
    title: { color: NEUTRAL[900], fontWeight: '700' },
    taskSection: { borderTopWidth: 1, borderColor: NEUTRAL[200], gap: 8, marginTop: 4, paddingTop: 4 },
    checkbox: { paddingHorizontal: 0 },
    timeFields: { flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
    time: { flex: 1, minWidth: 120 },
    note: { color: NEUTRAL[500], fontSize: 13 },
    actions: { flexDirection: 'row', justifyContent: 'flex-end', gap: 8 },
});
