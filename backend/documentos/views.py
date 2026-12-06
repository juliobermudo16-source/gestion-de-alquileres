import os

from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404

from contratos.models import Inquilino
from documentos.servicios import abrir_token


def _puede_descargar(usuario, documento) -> bool:
    if usuario.is_staff:
        return True
    inquilino = Inquilino.objects.filter(usuario=usuario).first()
    if inquilino is None:
        return False
    contrato = documento.contrato or (documento.pago.contrato if documento.pago_id else None)
    return contrato is not None and contrato.inquilino_id == inquilino.pk


@login_required
def descargar(request, token):
    documento = abrir_token(token)
    if documento is None or not _puede_descargar(request.user, documento):
        raise Http404  # no se revela si el documento existe (CA-A05, CA-A06, CA-A08)
    return FileResponse(
        documento.archivo.open("rb"),
        as_attachment=True,
        filename=os.path.basename(documento.archivo.name),
    )
