import hmac

from django.conf import settings
from django.http import HttpResponseNotAllowed, JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from cobranza.servicios import procesar_tarea_diaria


@csrf_exempt
def tarea_diaria(request):
    """Endpoint que llama el Cron Trigger de Cloudflare (ADR-003). Solo POST, con token."""
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    token = settings.TAREAS_TOKEN
    recibido = request.headers.get("Authorization", "")
    if not token or not hmac.compare_digest(recibido.encode(), f"Bearer {token}".encode()):
        return JsonResponse({"error": "no autorizado"}, status=401)
    return JsonResponse(procesar_tarea_diaria(timezone.localdate()))
