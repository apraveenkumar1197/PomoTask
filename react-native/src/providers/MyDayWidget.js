import { requireOptionalNativeModule } from 'expo';
import { Platform } from 'react-native';

const MyDayWidget = Platform.OS === 'android'
  ? requireOptionalNativeModule('PomotaskMyDayWidget')
  : null;

export const refreshMyDayWidget = () => {
  MyDayWidget?.refreshWidget().catch(() => {
    console.warn('Could not schedule a My Day widget refresh.');
  });
};

export default MyDayWidget;
