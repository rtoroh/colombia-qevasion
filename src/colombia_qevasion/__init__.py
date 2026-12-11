"""QEvasion Colombia: pipeline reproducible de corpus y baselines.

El paquete se organiza por etapas del pipeline:

- ``ingest``     inventario, descarga y extraccion de texto
- ``transcribe`` ASR y diarizacion
- ``segment``    segmentacion pregunta-respuesta y deduplicacion
- ``annotate``   exportacion/importacion, IAA y adjudicacion
- ``dataset``    construccion, validacion y conversion
- ``models``     splits, metricas y baselines
"""

__version__ = "0.1.0"
__all__ = ["__version__"]
