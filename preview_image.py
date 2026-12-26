"""Serialize PDFium calls because the underlying library is not thread-safe."""

import io
import threading
from contextlib import closing

_lock = threading.Lock()


def first_page(data: bytes) -> bytes:
    import pypdfium2 as pdfium

    with _lock, closing(pdfium.PdfDocument(data)) as doc, closing(doc[0]) as page:
        width, height = page.get_size()
        if min(width, height) < 1 or max(width, height) > 10000:
            raise ValueError("Unsupported page dimensions")
        with closing(page.render(scale=min(2, 1400 / max(width, height)))) as bitmap:
            out = io.BytesIO()
            bitmap.to_pil().save(out, format="PNG")
            return out.getvalue()
