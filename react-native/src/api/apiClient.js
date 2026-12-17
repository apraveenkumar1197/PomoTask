import axios from 'axios';
import { router } from 'expo-router';
import LocalStorage from '../providers/LocalStorage';
import MyDayWidget, { refreshMyDayWidget } from '../providers/MyDayWidget';

const apiClient = axios.create();

let logoutHandler = null;

export const setLogoutHandler = (handler) => {
    logoutHandler = handler;
};

apiClient.interceptors.request.use(async (config) => {
    if (MyDayWidget && config.headers.get('Authorization')) {
        const token = await MyDayWidget.accessToken();
        config.headers.set('Authorization', 'Bearer ' + (token || ''));
    }
    return config;
});

apiClient.interceptors.response.use(
    (response) => {
        const { method, url } = response.config;
        const base = process.env.EXPO_PUBLIC_API_BASE_URL_MS1;
        if (MyDayWidget && base && url?.startsWith(base) &&
            ['post', 'put', 'patch', 'delete'].includes(method) &&
            /^(?:task\/[^/]+|points\/items(?:\/|$))/.test(url.slice(base.length))) {
            refreshMyDayWidget();
        }
        return response;
    },
    async (error) => {
        const request = error.config;
        const authorization = request?.headers?.get('Authorization');
        if (error.response?.status === 401 && authorization) {
            const base = process.env.EXPO_PUBLIC_API_BASE_URL_MS1;
            const token = authorization.slice('Bearer '.length);
            if (MyDayWidget && base && request.url?.startsWith(base) && token && !request.pomotaskRetried) {
                const renewed = await MyDayWidget.renewAccessToken(token);
                if (renewed) {
                    request.pomotaskRetried = true;
                    return apiClient.request(request);
                }
            }
            if (logoutHandler) {
                await logoutHandler();
            } else {
                LocalStorage.remove('accessToken');
                LocalStorage.remove('refreshToken');
                await MyDayWidget?.clearSession();
                router.replace('/login');
            }
        }
        return Promise.reject(error);
    }
);

export default apiClient;
