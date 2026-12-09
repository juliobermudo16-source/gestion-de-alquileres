import os

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage, Storage
from django.utils.deconstruct import deconstructible


@deconstructible
class AlmacenPrivado(FileSystemStorage):
    """Carpeta fuera de la web. Es el almacén de uso local."""

    @property
    def location(self):
        return os.path.abspath(settings.PRIVATE_MEDIA_ROOT)

    @property
    def base_location(self):
        return str(settings.PRIVATE_MEDIA_ROOT)

    @property
    def base_url(self):
        return None  # nunca se sirve por una URL directa (RNF-10)


@deconstructible
class AlmacenEnBase(Storage):
    """Guarda los archivos en la base de datos.

    Se usa en el despliegue gratuito: el disco de Render se borra en cada reinicio y se
    perderían los comprobantes. Los archivos pesan 5 MB como máximo (RF-12).
    """

    def _archivos(self):
        from documentos.models import ArchivoGuardado  # models importa este módulo

        return ArchivoGuardado.objects

    def _open(self, name, mode="rb"):
        contenido = self._archivos().filter(nombre=name).values_list("contenido", flat=True).first()
        if contenido is None:
            raise FileNotFoundError(name)
        return ContentFile(bytes(contenido), name=name)

    def _save(self, name, content):
        content.seek(0)
        self._archivos().create(nombre=name, contenido=content.read())
        return name

    def delete(self, name):
        self._archivos().filter(nombre=name).delete()

    def exists(self, name):
        return self._archivos().filter(nombre=name).exists()

    def size(self, name):
        return self._open(name).size

    def url(self, name):
        raise ValueError("Los documentos privados no tienen URL directa (RNF-10).")


def almacen_documentos():
    """Almacén según el entorno (DOCUMENTOS_EN_BASE)."""
    return AlmacenEnBase() if settings.DOCUMENTOS_EN_BASE else AlmacenPrivado()
