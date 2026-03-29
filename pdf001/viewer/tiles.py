"""
Gestión de tiles para renderizado eficiente de PDFs.
"""

from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass
import numpy as np


@dataclass
class Tile:
    """Representa un tile individual."""
    page_num: int
    x: int  # Coordenada X del tile en la cuadrícula
    y: int  # Coordenada Y del tile en la cuadrícula
    width: int  # Ancho del tile en píxeles
    height: int  # Alto del tile en píxeles
    data: Optional[np.ndarray] = None
    
    @property
    def key(self) -> str:
        """Genera una clave única para el tile."""
        return f"{self.page_num}_{self.x}_{self.y}"


class TileManager:
    """Gestiona la creación y organización de tiles para renderizado."""
    
    def __init__(self, tile_size: int = 256):
        """
        Inicializa el gestor de tiles.
        
        Args:
            tile_size: Tamaño de cada tile en píxeles
        """
        self.tile_size = tile_size
        self._tile_cache: Dict[str, Tile] = {}
    
    def calculate_tiles_for_page(
        self,
        page_width: float,
        page_height: float,
        zoom: float = 1.0
    ) -> Tuple[int, int]:
        """
        Calcula el número de tiles necesarios para una página.
        
        Args:
            page_width: Ancho de la página en puntos
            page_height: Alto de la página en puntos
            zoom: Factor de zoom
            
        Returns:
            Tupla (num_tiles_x, num_tiles_y)
        """
        scaled_width = page_width * zoom
        scaled_height = page_height * zoom
        
        num_tiles_x = int(np.ceil(scaled_width / self.tile_size))
        num_tiles_y = int(np.ceil(scaled_height / self.tile_size))
        
        return (num_tiles_x, num_tiles_y)
    
    def get_tile_rect(
        self,
        tile_x: int,
        tile_y: int,
        page_width: float,
        page_height: float,
        zoom: float = 1.0
    ) -> Tuple[int, int, int, int]:
        """
        Obtiene el rectángulo de un tile en coordenadas de página.
        
        Args:
            tile_x: Coordenada X del tile en la cuadrícula
            tile_y: Coordenada Y del tile en la cuadrícula
            page_width: Ancho de la página en puntos
            page_height: Alto de la página en puntos
            zoom: Factor de zoom
            
        Returns:
            Tupla (x, y, width, height) en coordenadas de página escaladas
        """
        scaled_width = page_width * zoom
        scaled_height = page_height * zoom
        
        x = tile_x * self.tile_size
        y = tile_y * self.tile_size
        
        # Calcular ancho y alto reales (puede ser menor en los bordes)
        width = min(self.tile_size, int(scaled_width) - x)
        height = min(self.tile_size, int(scaled_height) - y)
        
        return (int(x), int(y), width, height)
    
    def get_visible_tiles(
        self,
        viewport_x: int,
        viewport_y: int,
        viewport_width: int,
        viewport_height: int,
        page_width: float,
        page_height: float,
        zoom: float = 1.0
    ) -> List[Tile]:
        """
        Obtiene los tiles visibles dentro del viewport.
        
        Args:
            viewport_x: Posición X del viewport
            viewport_y: Posición Y del viewport
            viewport_width: Ancho del viewport
            viewport_height: Alto del viewport
            page_width: Ancho de la página en puntos
            page_height: Alto de la página en puntos
            zoom: Factor de zoom
            
        Returns:
            Lista de tiles visibles
        """
        num_tiles_x, num_tiles_y = self.calculate_tiles_for_page(
            page_width, page_height, zoom
        )
        
        # Calcular rango de tiles visibles
        start_tile_x = max(0, viewport_x // self.tile_size)
        start_tile_y = max(0, viewport_y // self.tile_size)
        end_tile_x = min(num_tiles_x, (viewport_x + viewport_width) // self.tile_size + 1)
        end_tile_y = min(num_tiles_y, (viewport_y + viewport_height) // self.tile_size + 1)
        
        visible_tiles = []
        
        for ty in range(start_tile_y, end_tile_y):
            for tx in range(start_tile_x, end_tile_x):
                tile_x, tile_y, tile_w, tile_h = self.get_tile_rect(
                    tx, ty, page_width, page_height, zoom
                )
                
                tile = Tile(
                    page_num=0,  # Se establecerá externamente
                    x=tx,
                    y=ty,
                    width=tile_w,
                    height=tile_h
                )
                
                visible_tiles.append(tile)
        
        return visible_tiles
    
    def create_tile(
        self,
        page_num: int,
        tile_x: int,
        tile_y: int,
        page_width: float,
        page_height: float,
        zoom: float = 1.0
    ) -> Tile:
        """
        Crea un nuevo tile.
        
        Args:
            page_num: Número de página
            tile_x: Coordenada X del tile en la cuadrícula
            tile_y: Coordenada Y del tile en la cuadrícula
            page_width: Ancho de la página en puntos
            page_height: Alto de la página en puntos
            zoom: Factor de zoom
            
        Returns:
            Tile creado
        """
        px, py, width, height = self.get_tile_rect(
            tile_x, tile_y, page_width, page_height, zoom
        )
        
        return Tile(
            page_num=page_num,
            x=tile_x,
            y=tile_y,
            width=width,
            height=height
        )
    
    def set_tile_data(self, tile: Tile, data: np.ndarray) -> None:
        """
        Establece los datos de un tile.
        
        Args:
            tile: Tile al que asignar los datos
            data: Array numpy con los datos de imagen
        """
        tile.data = data
        self._tile_cache[tile.key] = tile
    
    def get_cached_tile(self, page_num: int, tile_x: int, tile_y: int) -> Optional[Tile]:
        """
        Obtiene un tile de la caché local.
        
        Args:
            page_num: Número de página
            tile_x: Coordenada X del tile
            tile_y: Coordenada Y del tile
            
        Returns:
            Tile si está en caché, None en caso contrario
        """
        key = f"{page_num}_{tile_x}_{tile_y}"
        return self._tile_cache.get(key)
    
    def clear_cache(self) -> None:
        """Limpia la caché local de tiles."""
        self._tile_cache.clear()
    
    def get_total_tiles(
        self,
        page_width: float,
        page_height: float,
        zoom: float = 1.0
    ) -> int:
        """
        Obtiene el número total de tiles para una página.
        
        Args:
            page_width: Ancho de la página en puntos
            page_height: Alto de la página en puntos
            zoom: Factor de zoom
            
        Returns:
            Número total de tiles
        """
        num_x, num_y = self.calculate_tiles_for_page(page_width, page_height, zoom)
        return num_x * num_y
