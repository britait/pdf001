"""
Renderer principal para el visor de PDF.
"""

from typing import Optional, List, Tuple
import numpy as np

from .tiles import TileManager, Tile
from .viewport import Viewport
from .cache import Cache

try:
    from ..utils.pdf_loader import PdfLoader
    from ..config import TILE_SIZE, RENDER_DPI
except ImportError:
    from utils.pdf_loader import PdfLoader
    from config import TILE_SIZE, RENDER_DPI


class Renderer:
    """
    Renderer principal que coordina la visualización del PDF.
    
    Integra el cargador de PDF, gestión de tiles, viewport y caché
    para proporcionar una visualización eficiente.
    """
    
    def __init__(
        self,
        tile_size: int = TILE_SIZE,
        cache_size_mb: int = 512,
        dpi: int = RENDER_DPI
    ):
        """
        Inicializa el renderer.
        
        Args:
            tile_size: Tamaño de los tiles en píxeles
            cache_size_mb: Tamaño máximo de la caché en MB
            dpi: Resolución para renderizado
        """
        self.tile_manager = TileManager(tile_size=tile_size)
        self.cache = Cache(max_size_mb=cache_size_mb)
        self.viewport = Viewport()
        self.pdf_loader = PdfLoader()
        self.dpi = dpi
        
        # Callbacks para notificaciones
        self._on_tile_rendered_callback = None
        self._on_page_changed_callback = None
        self._on_error_callback = None
    
    def load_pdf(self, filepath: str) -> bool:
        """
        Carga un archivo PDF.
        
        Args:
            filepath: Ruta al archivo PDF
            
        Returns:
            True si la carga fue exitosa
        """
        success = self.pdf_loader.load(filepath)
        
        if success and self.pdf_loader.page_count > 0:
            # Configurar viewport con la primera página
            width, height = self.pdf_loader.get_page_size(0)
            self.viewport.set_page_dimensions(width, height)
            
            # Limpiar caché al cargar nuevo documento
            self.cache.clear()
        
        return success
    
    def close_pdf(self) -> None:
        """Cierra el PDF actual."""
        self.pdf_loader.close()
        self.cache.clear()
        self.viewport.set_page_dimensions(0, 0)
    
    def set_current_page(self, page_num: int) -> bool:
        """
        Cambia a una página específica.
        
        Args:
            page_num: Número de página (0-indexed)
            
        Returns:
            True si el cambio fue exitoso
        """
        if not self.pdf_loader.is_loaded:
            return False
        
        if page_num < 0 or page_num >= self.pdf_loader.page_count:
            return False
        
        self.viewport.set_page(page_num)
        
        # Actualizar dimensiones de la nueva página
        width, height = self.pdf_loader.get_page_size(page_num)
        self.viewport.set_page_dimensions(width, height)
        
        # Invalidar caché de la página anterior
        self.cache.invalidate_page(self.viewport.page_num)
        
        if self._on_page_changed_callback:
            self._on_page_changed_callback(page_num)
        
        return True
    
    @property
    def current_page(self) -> int:
        """Número de página actual."""
        return self.viewport.page_num
    
    @property
    def total_pages(self) -> int:
        """Número total de páginas."""
        return self.pdf_loader.page_count
    
    def get_visible_tiles(self) -> List[Tile]:
        """
        Obtiene los tiles visibles en el viewport actual.
        
        Returns:
            Lista de tiles visibles
        """
        if not self.pdf_loader.is_loaded:
            return []
        
        page_width, page_height = self.pdf_loader.get_page_size(self.current_page)
        
        visible_rect = self.viewport.get_visible_rect()
        tiles = self.tile_manager.get_visible_tiles(
            viewport_x=visible_rect[0],
            viewport_y=visible_rect[1],
            viewport_width=visible_rect[2],
            viewport_height=visible_rect[3],
            page_width=page_width,
            page_height=page_height,
            zoom=self.viewport.zoom
        )
        
        # Asignar número de página a cada tile
        for tile in tiles:
            tile.page_num = self.current_page
        
        return tiles
    
    def render_tile(self, tile: Tile) -> Optional[np.ndarray]:
        """
        Renderiza un tile o lo recupera de la caché.
        
        Args:
            tile: Tile a renderizar
            
        Returns:
            Array numpy con los datos del tile o None si falla
        """
        # Intentar obtener de la caché
        cached = self.cache.get(
            tile.page_num,
            tile.x,
            tile.y,
            self.viewport.zoom
        )
        
        if cached is not None:
            tile.data = cached
            return cached
        
        # Renderizar el tile
        page_x, page_y, width, height = self.tile_manager.get_tile_rect(
            tile.x,
            tile.y,
            self.viewport.scaled_page_width / self.viewport.zoom,
            self.viewport.scaled_page_height / self.viewport.zoom,
            zoom=1.0
        )
        
        # Ajustar coordenadas por zoom
        page_x = int(page_x / self.viewport.zoom)
        page_y = int(page_y / self.viewport.zoom)
        
        tile_data = self.pdf_loader.render_page_region(
            page_num=tile.page_num,
            x=page_x,
            y=page_y,
            width=width,
            height=height,
            zoom=self.viewport.zoom,
            dpi=self.dpi
        )
        
        if tile_data is not None:
            tile.data = tile_data
            
            # Guardar en caché
            self.cache.put(
                tile.page_num,
                tile.x,
                tile.y,
                self.viewport.zoom,
                tile_data
            )
            
            if self._on_tile_rendered_callback:
                self._on_tile_rendered_callback(tile)
        
        return tile_data
    
    def render_visible_area(self) -> dict:
        """
        Renderiza toda el área visible del viewport.
        
        Returns:
            Diccionario con información sobre el renderizado
        """
        tiles = self.get_visible_tiles()
        rendered_count = 0
        cached_count = 0
        
        for tile in tiles:
            if tile.data is None:
                result = self.render_tile(tile)
                if result is not None:
                    rendered_count += 1
            else:
                cached_count += 1
        
        return {
            'total_tiles': len(tiles),
            'rendered': rendered_count,
            'cached': cached_count,
            'zoom': self.viewport.zoom,
            'page': self.current_page
        }
    
    def zoom_in(self) -> bool:
        """
        Acerca el zoom.
        
        Returns:
            True si el zoom se aplicó correctamente
        """
        old_zoom = self.viewport.zoom
        success = self.viewport.zoom_in()
        
        if success and old_zoom != self.viewport.zoom:
            # Invalidar caché del nivel de zoom anterior
            self.cache.invalidate_zoom_level(old_zoom)
        
        return success
    
    def zoom_out(self) -> bool:
        """
        Aleja el zoom.
        
        Returns:
            True si el zoom se aplicó correctamente
        """
        old_zoom = self.viewport.zoom
        success = self.viewport.zoom_out()
        
        if success and old_zoom != self.viewport.zoom:
            self.cache.invalidate_zoom_level(old_zoom)
        
        return success
    
    def set_zoom(self, zoom: float) -> bool:
        """
        Establece un nivel de zoom específico.
        
        Args:
            zoom: Nivel de zoom deseado
            
        Returns:
            True si el zoom se estableció correctamente
        """
        old_zoom = self.viewport.zoom
        success = self.viewport.set_zoom(zoom)
        
        if success and old_zoom != self.viewport.zoom:
            self.cache.invalidate_zoom_level(old_zoom)
        
        return success
    
    def scroll(self, dx: int, dy: int) -> None:
        """
        Desplaza el viewport.
        
        Args:
            dx: Desplazamiento horizontal
            dy: Desplazamiento vertical
        """
        self.viewport.scroll_by(dx, dy)
    
    def next_page(self) -> bool:
        """
        Avanza a la siguiente página.
        
        Returns:
            True si se avanzó correctamente
        """
        return self.set_current_page(self.current_page + 1)
    
    def previous_page(self) -> bool:
        """
        Retrocede a la página anterior.
        
        Returns:
            True si se retrocedió correctamente
        """
        return self.set_current_page(self.current_page - 1)
    
    def first_page(self) -> bool:
        """Va a la primera página."""
        return self.set_current_page(0)
    
    def last_page(self) -> bool:
        """Va a la última página."""
        return self.set_current_page(self.total_pages - 1)
    
    def fit_to_page(self) -> bool:
        """Ajusta el zoom para mostrar la página completa."""
        return self.viewport.fit_to_page()
    
    def fit_to_width(self) -> bool:
        """Ajusta el zoom para mostrar el ancho completo."""
        return self.viewport.fit_to_width()
    
    def fit_to_height(self) -> bool:
        """Ajusta el zoom para mostrar el alto completo."""
        return self.viewport.fit_to_height()
    
    # Callbacks
    
    def set_on_tile_rendered(self, callback) -> None:
        """Establece el callback para cuando se renderiza un tile."""
        self._on_tile_rendered_callback = callback
    
    def set_on_page_changed(self, callback) -> None:
        """Establece el callback para cuando cambia la página."""
        self._on_page_changed_callback = callback
    
    def set_on_error(self, callback) -> None:
        """Establece el callback para errores."""
        self._on_error_callback = callback
    
    def get_page_thumbnail(
        self, 
        page_num: int, 
        max_width: int = 200,
        max_height: int = 200
    ) -> Optional[np.ndarray]:
        """
        Genera una miniatura de una página.
        
        Args:
            page_num: Número de página
            max_width: Ancho máximo de la miniatura
            max_height: Alto máximo de la miniatura
            
        Returns:
            Array numpy con la miniatura o None si falla
        """
        if not self.pdf_loader.is_loaded:
            return None
        
        if page_num < 0 or page_num >= self.total_pages:
            return None
        
        page_width, page_height = self.pdf_loader.get_page_size(page_num)
        
        # Calcular zoom para ajustar al tamaño máximo
        zoom_x = max_width / page_width
        zoom_y = max_height / page_height
        zoom = min(zoom_x, zoom_y, 1.0)  # No ampliar
        
        return self.pdf_loader.render_page(page_num, zoom=zoom, dpi=self.dpi)
    
    def search_text(self, text: str) -> List[Tuple[int, Tuple[float, float, float, float]]]:
        """
        Busca texto en el documento.
        
        Args:
            text: Texto a buscar
            
        Returns:
            Lista de tuplas (página, rectángulo) donde se encontró
        """
        results = self.pdf_loader.search_text(text)
        return [(page_num, (rect.x0, rect.y0, rect.x1, rect.y1)) 
                for page_num, rect in results]
    
    def get_page_text(self, page_num: int) -> str:
        """
        Obtiene el texto de una página.
        
        Args:
            page_num: Número de página
            
        Returns:
            Texto de la página
        """
        return self.pdf_loader.get_page_text(page_num)
