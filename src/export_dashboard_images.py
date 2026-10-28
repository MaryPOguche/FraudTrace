"""Convert an exported Power BI PDF into the five portfolio preview PNGs.

Power BI Desktop cannot export individual report pages as PNG, so the workflow
is: File -> Export -> Export to PDF, then run this script to rasterise each
report page back into `portfolio/dashboard_preview/`, overwriting the layout
mockups with real screenshots.

Pages are matched by position, so export the PDF with the report pages in the
same order as `PAGE_NAMES` below and leave out the drillthrough page. Extra
pages after page 5 are ignored with a warning.

Requires PyMuPDF:  pip install pymupdf

Usage:
    python src/export_dashboard_images.py
    python src/export_dashboard_images.py --pdf path/to/export.pdf
    python src/export_dashboard_images.py --width 2560
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / 'portfolio' / 'dashboard_preview'
DEFAULT_PDF = OUT_DIR / 'FraudTrace.pdf'
DEFAULT_WIDTH = 1920

PAGE_NAMES = [
    'page1_executive_summary',
    'page2_temporal_patterns',
    'page3_geography',
    'page4_channel_transaction_type',
    'page5_demographics_devices',
]


def render(pdf, out_dir, width):
    try:
        import pymupdf
    except ImportError:
        sys.exit('ERROR: PyMuPDF not installed. Run: pip install pymupdf')

    doc = pymupdf.open(pdf)
    if doc.page_count < len(PAGE_NAMES):
        sys.exit(f'ERROR: {pdf} has {doc.page_count} pages but '
                 f'{len(PAGE_NAMES)} are needed. Export every report page.')

    if doc.page_count > len(PAGE_NAMES):
        skipped = doc.page_count - len(PAGE_NAMES)
        print(f'NOTE: {skipped} extra page(s) at the end will be skipped '
              '(e.g. the drillthrough page).')

    out_dir.mkdir(parents=True, exist_ok=True)
    for i, name in enumerate(PAGE_NAMES):
        page = doc[i]
        zoom = width / page.rect.width
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
        dest = out_dir / f'{name}.png'
        pix.save(str(dest))
        print(f'  page {i + 1} -> {dest.name}  ({pix.width}x{pix.height})')
    doc.close()
    print(f'\nWrote {len(PAGE_NAMES)} PNGs to {out_dir}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--pdf', type=Path, default=DEFAULT_PDF,
                        help=f'Power BI PDF export (default: {DEFAULT_PDF})')
    parser.add_argument('--out-dir', type=Path, default=OUT_DIR,
                        help=f'output folder (default: {OUT_DIR})')
    parser.add_argument('--width', type=int, default=DEFAULT_WIDTH,
                        help=f'output width in px (default: {DEFAULT_WIDTH})')
    args = parser.parse_args(argv)

    if not args.pdf.exists():
        sys.exit(f'ERROR: {args.pdf} not found.\n'
                 'In Power BI Desktop use File -> Export -> Export to PDF, '
                 f'save it as {args.pdf}, then rerun.')

    print(f'Rasterising {args.pdf}')
    render(args.pdf, args.out_dir, args.width)


if __name__ == '__main__':
    main()
