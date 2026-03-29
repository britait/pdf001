# PDF Viewer

Un visor de archivos PDF con renderizado por tiles y soporte para navegación por pestañas.

## Estructura del proyecto

```
pdf001/
├─ README.md
├─ requirements.txt
├─ main.py
├─ config.py
├─ viewer/
│  ├─ __init__.py
│  ├─ renderer.py
│  ├─ tiles.py
│  ├─ viewport.py
│  ├─ cache.py
│  └─ tabs.py
└─ utils/
   ├─ __init__.py
   └─ pdf_loader.py
```

## Instalación

```bash
pip install -r requirements.txt
```

## Uso

```bash
python main.py [archivo.pdf]
```

## Características

- Renderizado eficiente mediante tiles
- Sistema de caché para mejorar el rendimiento
- Navegación por pestañas múltiples
- Viewport dinámico con zoom
