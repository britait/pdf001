"""
Gestión del viewport para navegación y visualización.
"""

from typing import Tuple, Optional
from dataclasses import dataclass


@dataclass
class ViewportState:
    """Estado actual del viewport."""
    x: int  # Posición X del scroll
    y: int  # Posición Y del scroll
    width: int  # Ancho visible
    height: int  # Alto visible
    zoom: float  # Nivel de zoom
    page_num: int = 0  # Página actual


class Viewport:
    """Gestiona el viewport para navegación y visualización del PDF."""
    
    def __init__(
        self, 
        width: int = 800, 
        height: int = 600,
        min_zoom: float = 0.25,
        max_zoom: float = 4.0
    ):
        """
        Inicializa el viewport.
        
        Args:
            width: Ancho inicial del viewport en píxeles
            height: Alto inicial del viewport en píxeles
            min_zoom: Zoom mínimo permitido
            max_zoom: Zoom máximo permitido
        """
        self._width = width
        self._height = height
        self._x = 0
        self._y = 0
        self._zoom = 1.0
        self._page_num = 0
        
        self._min_zoom = min_zoom
        self._max_zoom = max_zoom
        
        # Dimensiones de la página actual (en puntos)
        self._page_width = 0.0
        self._page_height = 0.0
    
    def set_page_dimensions(self, width: float, height: float) -> None:
        """
        Establece las dimensiones de la página actual.
        
        Args:
            width: Ancho de la página en puntos
            height: Alto de la página en puntos
        """
        self._page_width = width
        self._page_height = height
        self._reset_position()
    
    def _reset_position(self) -> None:
        """Reseta la posición del viewport al inicio."""
        self._x = 0
        self._y = 0
    
    @property
    def x(self) -> int:
        """Posición X del viewport."""
        return self._x
    
    @property
    def y(self) -> int:
        """Posición Y del viewport."""
        return self._y
    
    @property
    def width(self) -> int:
        """Ancho del viewport."""
        return self._width
    
    @property
    def height(self) -> int:
        """Alto del viewport."""
        return self._height
    
    @property
    def zoom(self) -> float:
        """Nivel de zoom actual."""
        return self._zoom
    
    @property
    def page_num(self) -> int:
        """Número de página actual."""
        return self._page_num
    
    @property
    def scaled_page_width(self) -> int:
        """Ancho de la página escalado por el zoom."""
        return int(self._page_width * self._zoom)
    
    @property
    def scaled_page_height(self) -> int:
        """Alto de la página escalado por el zoom."""
        return int(self._page_height * self._zoom)
    
    def resize(self, width: int, height: int) -> None:
        """
        Cambia el tamaño del viewport.
        
        Args:
            width: Nuevo ancho
            height: Nuevo alto
        """
        self._width = width
        self._height = height
        self._clamp_position()
    
    def scroll_to(self, x: int, y: int) -> None:
        """
        Mueve el viewport a una posición específica.
        
        Args:
            x: Nueva posición X
            y: Nueva posición Y
        """
        self._x = x
        self._y = y
        self._clamp_position()
    
    def scroll_by(self, dx: int, dy: int) -> None:
        """
        Desplaza el viewport relativamente.
        
        Args:
            dx: Desplazamiento en X
            dy: Desplazamiento en Y
        """
        self._x += dx
        self._y += dy
        self._clamp_position()
    
    def scroll_to_top(self) -> None:
        """Mueve el viewport al inicio de la página."""
        self._y = 0
    
    def scroll_to_bottom(self) -> None:
        """Mueve el viewport al final de la página."""
        max_y = max(0, self.scaled_page_height - self._height)
        self._y = max_y
    
    def scroll_to_left(self) -> None:
        """Mueve el viewport al borde izquierdo."""
        self._x = 0
    
    def scroll_to_right(self) -> None:
        """Mueve el viewport al borde derecho."""
        max_x = max(0, self.scaled_page_width - self._width)
        self._x = max_x
    
    def _clamp_position(self) -> None:
        """Limita la posición del viewport dentro de los límites de la página."""
        max_x = max(0, self.scaled_page_width - self._width)
        max_y = max(0, self.scaled_page_height - self._height)
        
        self._x = max(0, min(self._x, max_x))
        self._y = max(0, min(self._y, max_y))
    
    def set_zoom(self, zoom: float) -> bool:
        """
        Establece el nivel de zoom.
        
        Args:
            zoom: Nuevo nivel de zoom
            
        Returns:
            True si el zoom se estableció correctamente, False si está fuera de rango
        """
        if zoom < self._min_zoom or zoom > self._max_zoom:
            return False
        
        # Guardar posición relativa antes del zoom
        rel_x = self._x / max(1, self.scaled_page_width)
        rel_y = self._y / max(1, self.scaled_page_height)
        
        self._zoom = zoom
        self._clamp_position()
        
        # Mantener posición relativa después del zoom
        self._x = int(rel_x * max(1, self.scaled_page_width))
        self._y = int(rel_y * max(1, self.scaled_page_height))
        self._clamp_position()
        
        return True
    
    def zoom_in(self, factor: float = 1.2) -> bool:
        """
        Acerca el zoom.
        
        Args:
            factor: Factor de zoom incremental
            
        Returns:
            True si el zoom se aplicó correctamente
        """
        new_zoom = self._zoom * factor
        return self.set_zoom(new_zoom)
    
    def zoom_out(self, factor: float = 1.2) -> bool:
        """
        Aleja el zoom.
        
        Args:
            factor: Factor de zoom incremental
            
        Returns:
            True si el zoom se aplicó correctamente
        """
        new_zoom = self._zoom / factor
        return self.set_zoom(new_zoom)
    
    def fit_to_width(self) -> bool:
        """
        Ajusta el zoom para que la página quepa en el ancho del viewport.
        
        Returns:
            True si el zoom se aplicó correctamente
        """
        if self._page_width == 0:
            return False
        
        new_zoom = self._width / self._page_width
        return self.set_zoom(new_zoom)
    
    def fit_to_height(self) -> bool:
        """
        Ajusta el zoom para que la página quepa en el alto del viewport.
        
        Returns:
            True si el zoom se aplicó correctamente
        """
        if self._page_height == 0:
            return False
        
        new_zoom = self._height / self._page_height
        return self.set_zoom(new_zoom)
    
    def fit_to_page(self) -> bool:
        """
        Ajusta el zoom para que la página completa sea visible.
        
        Returns:
            True si el zoom se aplicó correctamente
        """
        if self._page_width == 0 or self._page_height == 0:
            return False
        
        zoom_width = self._width / self._page_width
        zoom_height = self._height / self._page_height
        new_zoom = min(zoom_width, zoom_height)
        
        return self.set_zoom(new_zoom)
    
    def set_page(self, page_num: int) -> None:
        """
        Cambia a una página específica.
        
        Args:
            page_num: Número de página (0-indexed)
        """
        self._page_num = page_num
        self._reset_position()
    
    def get_state(self) -> ViewportState:
        """
        Obtiene el estado actual del viewport.
        
        Returns:
            ViewportState con el estado actual
        """
        return ViewportState(
            x=self._x,
            y=self._y,
            width=self._width,
            height=self._height,
            zoom=self._zoom,
            page_num=self._page_num
        )
    
    def restore_state(self, state: ViewportState) -> None:
        """
        Restaura un estado previo del viewport.
        
        Args:
            state: Estado a restaurar
        """
        self._x = state.x
        self._y = state.y
        self._zoom = state.zoom
        self._page_num = state.page_num
        self._clamp_position()
    
    def is_point_visible(self, x: int, y: int) -> bool:
        """
        Verifica si un punto está visible en el viewport.
        
        Args:
            x: Coordenada X del punto (escalada por zoom)
            y: Coordenada Y del punto (escalada por zoom)
            
        Returns:
            True si el punto es visible
        """
        return (self._x <= x <= self._x + self._width and
                self._y <= y <= self._y + self._height)
    
    def get_visible_rect(self) -> Tuple[int, int, int, int]:
        """
        Obtiene el rectángulo visible en coordenadas de página escaladas.
        
        Returns:
            Tupla (x, y, width, height)
        """
        return (self._x, self._y, self._width, self._height)
