"""
Cargador de archivos PDF usando PyMuPDF.
"""

import fitz  # PyMuPDF
from typing import Optional, List, Tuple
from PIL import Image
import numpy as np


class PdfLoader:
    """Clase para cargar y manipular documentos PDF."""
    
    def __init__(self, filepath: Optional[str] = None):
        """
        Inicializa el cargador de PDF.
        
        Args:
            filepath: Ruta al archivo PDF (opcional)
        """
        self.document: Optional[fitz.Document] = None
        self.filepath: Optional[str] = None
        
        if filepath:
            self.load(filepath)
    
    def load(self, filepath: str) -> bool:
        """
        Carga un archivo PDF.
        
        Args:
            filepath: Ruta al archivo PDF
            
        Returns:
            True si la carga fue exitosa, False en caso contrario
        """
        try:
            self.document = fitz.open(filepath)
            self.filepath = filepath
            return True
        except Exception as e:
            print(f"Error al cargar el PDF: {e}")
            return False
    
    def close(self) -> None:
        """Cierra el documento PDF."""
        if self.document:
            self.document.close()
            self.document = None
            self.filepath = None
    
    @property
    def page_count(self) -> int:
        """Número de páginas del documento."""
        return len(self.document) if self.document else 0
    
    @property
    def is_loaded(self) -> bool:
        """Indica si hay un documento cargado."""
        return self.document is not None
    
    def get_page_size(self, page_num: int) -> Tuple[float, float]:
        """
        Obtiene el tamaño de una página.
        
        Args:
            page_num: Número de página (0-indexed)
            
        Returns:
            Tupla (ancho, alto) en puntos
        """
        if not self.document or page_num < 0 or page_num >= self.page_count:
            return (0, 0)
        
        page = self.document[page_num]
        rect = page.rect
        return (rect.width, rect.height)
    
    def render_page(
        self, 
        page_num: int, 
        zoom: float = 1.0,
        dpi: int = 150
    ) -> Optional[np.ndarray]:
        """
        Renderiza una página completa como imagen.
        
        Args:
            page_num: Número de página (0-indexed)
            zoom: Factor de zoom
            dpi: Resolución en DPI
            
        Returns:
            Array numpy con la imagen renderizada (RGB) o None si falla
        """
        if not self.document or page_num < 0 or page_num >= self.page_count:
            return None
        
        page = self.document[page_num]
        
        # Calcular matriz de zoom
        matrix = fitz.Matrix(zoom * dpi / 72, zoom * dpi / 72)
        
        # Renderizar página
        pix = page.get_pixmap(matrix=matrix)
        
        # Convertir a numpy array
        img_data = np.frombuffer(pix.samples, dtype=np.uint8)
        img_data = img_data.reshape((pix.height, pix.width, pix.n))
        
        # Convertir a RGB si es necesario
        if pix.n == 4:  # RGBA
            img_data = img_data[:, :, :3]
        
        return img_data
    
    def render_page_region(
        self,
        page_num: int,
        x: int,
        y: int,
        width: int,
        height: int,
        zoom: float = 1.0,
        dpi: int = 150
    ) -> Optional[np.ndarray]:
        """
        Renderiza una región específica de una página.
        
        Args:
            page_num: Número de página (0-indexed)
            x: Coordenada X inicial
            y: Coordenada Y inicial
            width: Ancho de la región
            height: Alto de la región
            zoom: Factor de zoom
            dpi: Resolución en DPI
            
        Returns:
            Array numpy con la imagen renderizada o None si falla
        """
        if not self.document or page_num < 0 or page_num >= self.page_count:
            return None
        
        page = self.document[page_num]
        
        # Definir rectángulo de la región
        rect = fitz.Rect(x, y, x + width, y + height)
        
        # Calcular matriz de zoom
        matrix = fitz.Matrix(zoom * dpi / 72, zoom * dpi / 72)
        
        # Renderizar región
        pix = page.get_pixmap(matrix=matrix, clip=rect)
        
        # Convertir a numpy array
        img_data = np.frombuffer(pix.samples, dtype=np.uint8)
        img_data = img_data.reshape((pix.height, pix.width, pix.n))
        
        # Convertir a RGB si es necesario
        if pix.n == 4:  # RGBA
            img_data = img_data[:, :, :3]
        
        return img_data
    
    def get_page_text(self, page_num: int) -> str:
        """
        Extrae el texto de una página.
        
        Args:
            page_num: Número de página (0-indexed)
            
        Returns:
            Texto extraído de la página
        """
        if not self.document or page_num < 0 or page_num >= self.page_count:
            return ""
        
        page = self.document[page_num]
        return page.get_text()
    
    def search_text(self, text: str) -> List[Tuple[int, fitz.Rect]]:
        """
        Busca texto en el documento.
        
        Args:
            text: Texto a buscar
            
        Returns:
            Lista de tuplas (número_página, rectángulo) donde se encontró el texto
        """
        results = []
        
        if not self.document:
            return results
        
        for page_num in range(self.page_count):
            page = self.document[page_num]
            matches = page.search_for(text)
            
            for rect in matches:
                results.append((page_num, rect))
        
        return results
