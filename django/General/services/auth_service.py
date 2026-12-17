from datetime import datetime, timedelta, timezone

import jwt
from decouple import config
from django.utils.crypto import salted_hmac

from Task.services.service_response import ServiceResponse


class AuthService:
    def __init__(self):
        self.static_username = config('AUTH_USERNAME')
        self.static_password = config('AUTH_PASSWORD')
        self.jwt_secret = config('JWT_SECRET')
        self.jwt_expiry_minutes = int(config('JWT_EXPIRY_MINUTES', default=60))

    def validate_and_generate_token(self, username, password, remember_session=False):
        if username == self.static_username and password == self.static_password:
            now = datetime.now(timezone.utc)
            data = {'token': self._access_token(username, now)}
            if remember_session:
                data['refresh_token'] = jwt.encode({
                    'sub': username,
                    'purpose': 'widget-refresh',
                    'iat': now,
                    'exp': now + timedelta(days=30),
                }, self._refresh_key(), algorithm='HS256')
            return ServiceResponse().data(data)

        return ServiceResponse().msg('Invalid credentials').code(401)

    def refresh_session(self, token):
        invalid = ServiceResponse('The saved session has expired or is invalid.', 401)
        if not isinstance(token, str) or not token:
            return invalid
        try:
            claims = jwt.decode(token, self._refresh_key(), algorithms=['HS256'],
                                options={'require': ['sub', 'purpose', 'iat', 'exp']})
        except jwt.InvalidTokenError:
            return invalid
        if claims['purpose'] != 'widget-refresh' or claims['sub'] != self.static_username:
            return invalid
        now = datetime.now(timezone.utc)
        expires = min(now + timedelta(minutes=self.jwt_expiry_minutes),
                      datetime.fromtimestamp(claims['exp'], timezone.utc))
        return ServiceResponse().data({'token': self._access_token(self.static_username, now, expires)})

    def _access_token(self, username, now, expires=None):
        return jwt.encode({
            'username': username,
            'exp': expires or now + timedelta(minutes=self.jwt_expiry_minutes),
            'iat': now,
        }, self.jwt_secret, algorithm='HS256')

    def _refresh_key(self):
        # Use a separate key for refresh tokens. Changing the password invalidates them.
        return salted_hmac('pomotask.widget-refresh.v1', self.static_password,
                           secret=self.jwt_secret, algorithm='sha256').hexdigest()
