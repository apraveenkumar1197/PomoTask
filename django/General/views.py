from General.services.dashboard_details_fetcher import DashboardDetailsFetcher
from General.services.auth_service import AuthService
from common.http_utils import api_response
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.cache import never_cache
from django.views import View
from Task.services.service_response import ServiceResponse
import json


class GeneralView(View):

    @require_http_methods(["GET"])
    def dashboard(request):
        return api_response(DashboardDetailsFetcher().fetch())

    @csrf_exempt
    @never_cache
    @require_http_methods(["POST"])
    def login(request):
        try:
            data = json.loads(request.body)
        except ValueError:
            data = None
        if not isinstance(data, dict):
            return api_response(ServiceResponse('Invalid JSON body', 400))
        return api_response(AuthService().validate_and_generate_token(
            data.get('username'), data.get('password'), remember_session=data.get('remember_session') is True,
        ))

    @csrf_exempt
    @never_cache
    @require_http_methods(["POST"])
    def refresh_session(request):
        try:
            data = json.loads(request.body)
        except ValueError:
            data = None
        if not isinstance(data, dict):
            return api_response(ServiceResponse('Invalid JSON body', 400))
        return api_response(AuthService().refresh_session(data.get('refresh_token')))
