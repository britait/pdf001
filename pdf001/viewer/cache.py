"""
Sistema de caché LRU para tiles renderizados.
"""

from typing import Dict, Tuple, Optional, Any
from collections import OrderedDict
import numpy as np


class Cache:
    """Caché LRU (Least Recently Used) para almacenar tiles renderizados."""
    
    def __init__(self, max_size_mb: int = 512):
        """
        Inicializa la caché.
        
        Args:
            max_size_mb: Tamaño máximo de la caché en megabytes
        """
        self.max_size_bytes = max_size_mb * 1024 * 1024
        self.current_size_bytes = 0
        self._cache: OrderedDict[str, np.ndarray] = OrderedDict()
    
    def _get_key(self, page_num: int, tile_x: int, tile_y: int, zoom: float) -> str:
        """Genera una clave única para un tile."""
        return f"{page_num}_{tile_x}_{tile_y}_{zoom:.2f}"
    
    def get(
        self, 
        page_num: int, 
        tile_x: int, 
        tile_y: int, 
        zoom: float
    ) -> Optional[np.ndarray]:
        """
        Obtiene un tile de la caché.
        
        Args:
            page_num: Número de página
            tile_x: Coordenada X del tile
            tile_y: Coordenada Y del tile
            zoom: Nivel de zoom
            
        Returns:
            El tile si está en caché, None en caso contrario
        """
        key = self._get_key(page_num, tile_x, tile_y, zoom)
        
        if key in self._cache:
            # Mover al final (más recientemente usado)
            self._cache.move_to_end(key)
            return self._cache[key]
        
        return None
    
    def put(
        self,
        page_num: int,
        tile_x: int,
        tile_y: int,
        zoom: float,
        tile_data: np.ndarray
    ) -> None:
        """
        Almacena un tile en la caché.
        
        Args:
            page_num: Número de página
            tile_x: Coordenada X del tile
            tile_y: Coordenada Y del tile
            zoom: Nivel de zoom
            tile_data: Datos del tile como array numpy
        """
        key = self._get_key(page_num, tile_x, tile_y, zoom)
        tile_size = tile_data.nbytes
        
        # Si el tile es más grande que la caché completa, no lo guardamos
        if tile_size > self.max_size_bytes:
            return
        
        # Eliminar tiles antiguos si es necesario
        while self.current_size_bytes + tile_size > self.max_size_bytes:
            self._remove_oldest()
        
        # Si la clave ya existe, remover la entrada antigua primero
        if key in self._cache:
            old_data = self._cache.pop(key)
            self.current_size_bytes -= old_data.nbytes
        
        # Añadir el nuevo tile
        self._cache[key] = tile_data
        self.current_size_bytes += tile_size
    
    def _remove_oldest(self) -> None:
        """Elimina el tile menos recientemente usado."""
        if self._cache:
            key, data = self._cache.popitem(last=False)
            self.current_size_bytes -= data.nbytes
    
    def clear(self) -> None:
        """Limpia toda la caché."""
        self._cache.clear()
        self.current_size_bytes = 0
    
    @property
    def size(self) -> int:
        """Número de elementos en la caché."""
        return len(self._cache)
    
    @property
    def size_mb(self) -> float:
        """Tamaño actual de la caché en MB."""
        return self.current_size_bytes / (1024 * 1024)
    
    def invalidate_page(self, page_num: int) -> None:
        """
        Invalida todos los tiles de una página específica.
        
        Args:
            page_num: Número de página a invalidar
        """
        keys_to_remove = [
            key for key in self._cache.keys() 
            if key.startswith(f"{page_num}_")
        ]
        
        for key in keys_to_remove:
            data = self._cache.pop(key)
            self.current_size_bytes -= data.nbytes
    
    def invalidate_zoom_level(self, zoom: float) -> None:
        """
        Invalida todos los tiles de un nivel de zoom específico.
        
        Args:
            zoom: Nivel de zoom a invalidar
        """
        zoom_str = f"_{zoom:.2f}"
        keys_to_remove = [
            key for key in self._cache.keys()
            if key.endswith(zoom_str)
        ]
        
        for key in keys_to_remove:
            data = self._cache.pop(key)
            self.current_size_bytes -= data.nbytes
