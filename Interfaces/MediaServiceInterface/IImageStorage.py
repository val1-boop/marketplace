"""Contrato del almacenamiento de fotos de productos.

Hoy hay una versión local (carpeta `instance/uploads`). Más adelante puede existir otra que guarde
en S3 sin cambiar las rutas: solo hay que registrar la nueva implementación en ServiceRegistry.
"""
from abc import ABC, abstractmethod


class IImageStorage(ABC):
    @abstractmethod
    def save(self, data, extension):
        """Guarda los bytes con un nombre aleatorio y devuelve ese nombre (la "clave")."""

    @abstractmethod
    def path_of(self, key):
        """Ruta del archivo si la clave es válida y existe; si no, None."""

    @abstractmethod
    def delete(self, key):
        """Borra la foto si existe. No falla si no existe."""
