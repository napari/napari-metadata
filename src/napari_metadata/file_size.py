"""The file size portion of the metadata widget is not part of the
metadata stored with the image (e.g. name, scale). Instead, it is
a property which is populated on the fly at runtime.
"""

import logging
import math
import urllib
from pathlib import Path
from typing import Union

from napari.layers import Layer

logger = logging.getLogger()


def _generate_text_for_size(size: Union[int, float], suffix: str = '') -> str:
    """Generate the text for the file size widget. Consumes size in bytes,
    reduces the order of magnitude and appends the units. Optionally adds
    an addition suffix to the end of the string.

    >>> generate_text_for_size(13)
    '13.00 bytes'
    >>> generate_text_for_size(1303131, suffix=' (in memory)')
    '1.30 MB (in memory)'

    Parameters
    ---------
    size: (int | float)
        The size in bytes
    suffix: (str, optional)
        Addition text suffix to add to the display. Defaults to ''.

    Returns
    -------
    str
        formatted text string for the file size
    """
    order = 0 if size == 0 else int(math.log10(size))

    logger.debug('order: %s', order)
    if order <= 2:
        text = f'{size:.2f} bytes'
    elif order >= 3 and order < 6:
        text = f'{size / (10**3):.2f} KB'
    elif order >= 6 and order < 9:
        text = f'{size / 10**6:.2f} MB'
    else:
        text = f'{size / 10**9:.2f} GB'
    return f'{text}{suffix}'


def generate_display_size(layer: Layer) -> str:
    """High level generator for the displayed file size text on the widget.
    If the provided layer has a source path, it will read the memory size on
    disk. If there is no source path on the layer, it will use the size of
    the data array.

    Parameters
    ----------
    layer: napari.Layer
        Napari Layer for which to generate file size text

    Returns
    -------
    str
        Formatted string for the file size or size in memory of the data.
    """
    is_url = urllib.parse.urlparse(layer.source.path).scheme in (
        'http',
        'https',
    )
    # data exists in file on disk
    if layer.source.path and not is_url:
        p = Path(layer.source.path)
        if p.is_dir():
            size = sum(
                file.stat().st_size for file in p.rglob('*') if file.is_file()
            )
        else:
            size = p.stat().st_size
        suffix = ''
    # data exists only in memory
    else:
        if (
            type(layer).__name__ == 'Shapes'
            or type(layer).__name__ == 'Surface'
            or layer.multiscale is True
        ):
            sizes = [
                getattr(layer_data, 'nbytes', None)
                for layer_data in layer.data
            ]
            if any(size is None for size in sizes):
                return 'Unavailable'
            size = sum(size for size in sizes if size is not None)
        else:
            size = getattr(layer.data, 'nbytes', None)
            if size is None:
                return 'Unavailable'
        suffix = ' (in memory)'
    text = _generate_text_for_size(size, suffix=suffix)

    return text
