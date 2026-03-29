#!/usr/bin/env python3
"""
Punto de entrada principal para el visor de PDF.
"""

import sys
import argparse
from viewer.renderer import Renderer
from utils.pdf_loader import PdfLoader
from config import DEFAULT_ZOOM, MIN_ZOOM, MAX_ZOOM


def main():
    """Función principal del visor de PDF."""
    parser = argparse.ArgumentParser(
        description='Visor de archivos PDF con renderizado por tiles'
    )
    parser.add_argument(
        'pdf_file',
        nargs='?',
        help='Ruta al archivo PDF a visualizar'
    )
    parser.add_argument(
        '-p', '--page',
        type=int,
        default=0,
        help='Página inicial (0-indexed)'
    )
    parser.add_argument(
        '-z', '--zoom',
        type=float,
        default=DEFAULT_ZOOM,
        help=f'Nivel de zoom inicial (default: {DEFAULT_ZOOM})'
    )
    
    args = parser.parse_args()
    
    # Crear instancia del renderer
    renderer = Renderer()
    
    # Si se proporcionó un archivo, cargarlo
    if args.pdf_file:
        print(f"Cargando archivo: {args.pdf_file}")
        
        if not renderer.load_pdf(args.pdf_file):
            print(f"Error: No se pudo cargar el archivo '{args.pdf_file}'")
            sys.exit(1)
        
        print(f"Páginas totales: {renderer.total_pages}")
        
        # Establecer página inicial
        if args.page > 0 and args.page < renderer.total_pages:
            renderer.set_current_page(args.page)
        
        # Establecer zoom inicial
        if MIN_ZOOM <= args.zoom <= MAX_ZOOM:
            renderer.set_zoom(args.zoom)
        
        # Mostrar información básica
        print(f"Página actual: {renderer.current_page + 1}/{renderer.total_pages}")
        print(f"Zoom: {renderer.viewport.zoom * 100:.0f}%")
        
        # Renderizar área visible inicial
        stats = renderer.render_visible_area()
        print(f"Tiles renderizados: {stats['rendered']}, en caché: {stats['cached']}")
        
        # Ejemplo de uso básico (sin GUI)
        print("\n--- Información de la página ---")
        page_text = renderer.get_page_text(renderer.current_page)
        if page_text:
            # Mostrar primeros 500 caracteres
            preview = page_text[:500].strip()
            if len(page_text) > 500:
                preview += "..."
            print(f"Texto (preview):\n{preview}")
        
    else:
        print("Visor de PDF - Modo interactivo")
        print("Uso: python main.py [archivo.pdf] [opciones]")
        print("\nOpciones:")
        print("  -p, --page   Página inicial")
        print("  -z, --zoom   Nivel de zoom inicial")
        print("\nEjemplo:")
        print("  python main.py documento.pdf -p 5 -z 1.5")
    
    # Cerrar recursos al finalizar
    renderer.close_pdf()
    print("\nVisor cerrado correctamente.")


if __name__ == '__main__':
    main()
