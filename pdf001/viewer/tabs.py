"""
Gestión de pestañas para múltiples documentos PDF.
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class TabInfo:
    """Información de una pestaña."""
    id: int
    name: str
    filepath: str
    page_count: int
    current_page: int = 0


class TabManager:
    """Gestor de pestañas para manejar múltiples documentos PDF."""
    
    def __init__(self):
        """Inicializa el gestor de pestañas."""
        self._tabs: Dict[int, TabInfo] = {}
        self._active_tab_id: Optional[int] = None
        self._next_id: int = 0
    
    def add_tab(self, name: str, filepath: str, page_count: int) -> int:
        """
        Añade una nueva pestaña.
        
        Args:
            name: Nombre de la pestaña
            filepath: Ruta al archivo PDF
            page_count: Número de páginas del documento
            
        Returns:
            ID de la nueva pestaña
        """
        tab_id = self._next_id
        self._next_id += 1
        
        self._tabs[tab_id] = TabInfo(
            id=tab_id,
            name=name,
            filepath=filepath,
            page_count=page_count,
            current_page=0
        )
        
        # Si es la primera pestaña, activarla automáticamente
        if self._active_tab_id is None:
            self._active_tab_id = tab_id
        
        return tab_id
    
    def remove_tab(self, tab_id: int) -> bool:
        """
        Elimina una pestaña.
        
        Args:
            tab_id: ID de la pestaña a eliminar
            
        Returns:
            True si se eliminó correctamente, False si no existe
        """
        if tab_id not in self._tabs:
            return False
        
        del self._tabs[tab_id]
        
        # Si era la pestaña activa, seleccionar otra
        if self._active_tab_id == tab_id:
            if self._tabs:
                # Activar la primera pestaña disponible
                self._active_tab_id = next(iter(self._tabs.keys()))
            else:
                self._active_tab_id = None
        
        return True
    
    def get_tab(self, tab_id: int) -> Optional[TabInfo]:
        """
        Obtiene información de una pestaña.
        
        Args:
            tab_id: ID de la pestaña
            
        Returns:
            Información de la pestaña o None si no existe
        """
        return self._tabs.get(tab_id)
    
    def set_active_tab(self, tab_id: int) -> bool:
        """
        Establece la pestaña activa.
        
        Args:
            tab_id: ID de la pestaña a activar
            
        Returns:
            True si se activó correctamente, False si no existe
        """
        if tab_id not in self._tabs:
            return False
        
        self._active_tab_id = tab_id
        return True
    
    @property
    def active_tab(self) -> Optional[TabInfo]:
        """Obtiene la pestaña activa."""
        if self._active_tab_id is not None:
            return self._tabs.get(self._active_tab_id)
        return None
    
    @property
    def active_tab_id(self) -> Optional[int]:
        """Obtiene el ID de la pestaña activa."""
        return self._active_tab_id
    
    def get_all_tabs(self) -> List[TabInfo]:
        """Obtiene todas las pestañas."""
        return list(self._tabs.values())
    
    def update_current_page(self, tab_id: int, page_num: int) -> bool:
        """
        Actualiza la página actual de una pestaña.
        
        Args:
            tab_id: ID de la pestaña
            page_num: Número de página (0-indexed)
            
        Returns:
            True si se actualizó correctamente, False si no existe
        """
        tab = self._tabs.get(tab_id)
        if not tab:
            return False
        
        if page_num < 0 or page_num >= tab.page_count:
            return False
        
        tab.current_page = page_num
        return True
    
    @property
    def tab_count(self) -> int:
        """Número de pestañas."""
        return len(self._tabs)
    
    def clear(self) -> None:
        """Elimina todas las pestañas."""
        self._tabs.clear()
        self._active_tab_id = None
        self._next_id = 0
