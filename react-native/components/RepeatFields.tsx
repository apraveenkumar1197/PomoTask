import React from 'react';
import { StyleSheet, View } from 'react-native';
import { Chip, Text, TextInput } from 'react-native-paper';

import { INTERVAL_LABEL, REPEAT_OPTIONS, RepeatDraft, WEEKDAYS } from '@/utils/repeat';

type Props = {
    value: RepeatDraft;
    onChange: (value: RepeatDraft) => void;
    allowNever?: boolean;
    disabled?: boolean;
};

export default function RepeatFields({ value, onChange, allowNever, disabled }: Props) {
    const { repeat } = value;
    const selectDay = (day: number) => {
        if (repeat === 'weekly') {
            onChange({ ...value, weekday: day });
        } else {
            const weekdays = value.weekdays.includes(day)
                ? value.weekdays.filter(selected => selected !== day)
                : [...value.weekdays, day];
            onChange({ ...value, weekdays });
        }
    };
    return (
        <View style={styles.section}>
            <Text variant="labelLarge">Repeat for</Text>
            <View style={styles.choices}>
                {REPEAT_OPTIONS.filter(option => allowNever || option.value !== 'never').map(option => (
                    <Chip key={option.value} selected={repeat === option.value} disabled={disabled}
                        onPress={() => {
                            if (repeat !== option.value) {
                                onChange({ ...value, repeat: option.value, interval: option.value === 'interval' ? '3' : '1' });
                            }
                        }}>
                        {option.label}
                    </Chip>
                ))}
            </View>
            {(repeat === 'interval' || repeat === 'weekly' || repeat === 'monthly') && (
                <TextInput mode="outlined" label={INTERVAL_LABEL[repeat]} value={value.interval}
                    onChangeText={interval => onChange({ ...value, interval })} editable={!disabled} keyboardType="number-pad" />
            )}
            {(repeat === 'weekly' || repeat === 'weekdays') && (
                <>
                    <Text variant="labelLarge">{repeat === 'weekly' ? 'Planned weekday (optional)' : 'Repeat on'}</Text>
                    <View style={styles.choices}>
                        {repeat === 'weekly' && (
                            <Chip selected={value.weekday === null} disabled={disabled}
                                onPress={() => onChange({ ...value, weekday: null })}>
                                {allowNever ? 'Use due date' : 'Any day'}
                            </Chip>
                        )}
                        {WEEKDAYS.map((label, day) => (
                            <Chip key={label} disabled={disabled} onPress={() => selectDay(day)}
                                selected={repeat === 'weekly' ? value.weekday === day : value.weekdays.includes(day)}>
                                {label}
                            </Chip>
                        ))}
                    </View>
                </>
            )}
            {repeat === 'monthly' && (
                <TextInput mode="outlined" label="Planned day of month (optional)" value={value.month_day}
                    placeholder={allowNever ? 'Use due date' : '1–31, or leave blank'}
                    onChangeText={month_day => onChange({ ...value, month_day })}
                    editable={!disabled} keyboardType="number-pad" />
            )}
        </View>
    );
}

const styles = StyleSheet.create({
    section: { gap: 8 },
    choices: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
});
