from django.contrib import admin
from django.urls import include, path
from django.http import HttpResponse, JsonResponse
from django.conf import settings
from django.db import connection, DatabaseError
from game.models import GameRoom, RoomPlayer

def health(request):
    try:
        GameRoom.objects.exists()
        RoomPlayer.objects.exists()
    except DatabaseError:
        return JsonResponse({'status': 'database unavailable'}, status=503)
    return JsonResponse({'status': 'ok'})

def home(request):
    file = settings.BASE_DIR.parent / 'frontend' / 'dist' / 'index.html'
    if file.exists():
        return HttpResponse(file.read_text(), content_type='text/html')
    return JsonResponse({'service': 'Ludo Reverse API'})

urlpatterns = [path('', home), path('healthz/', health), path('admin/', admin.site.urls), path('api/', include('game.urls'))]
