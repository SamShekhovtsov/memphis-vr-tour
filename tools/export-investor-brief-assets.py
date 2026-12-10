"""Export the exact embedded photographs from the approved PDF, in page draw order.

Run with Python + pypdf. Normal website builds use the checked-in assets and do
not need Python, the author's original image directory, or temporary screenshots.
"""
from pathlib import Path
import shutil
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'output/pdf/Ancient_Memphis_Investor_Brief.pdf'
DEST = ROOT / 'apps/web-tour/public/pages/investor-briefing'
PAGES = {
    0: ['cinematic-memphis'],
    1: ['oculus-rift', 'meta-quest-3', 'apple-vision-pro'],
    3: ['prototype-threshold', 'prototype-craftsmen', 'prototype-ptah'],
    7: ['street-life', 'urban-scale', 'crowds-light', 'atmosphere', 'depth-colour'],
    8: ['memphis-1', 'memphis-2', 'memphis-3', 'memphis-4', 'memphis-5', 'memphis-6', 'memphis-7', 'memphis-12'],
}

def main():
    reader = PdfReader(SOURCE)
    if len(reader.pages) != 9:
        raise ValueError('Expected the approved nine-page investor brief; review mappings before exporting.')
    DEST.mkdir(parents=True, exist_ok=True)
    for number, names in PAGES.items():
        page = reader.pages[number]
        keys = [str(args[0]) for args, operation in page.get_contents().operations if operation == b'Do']
        if len(keys) != len(names):
            raise ValueError(f'Unexpected image count on page {number + 1}')
        for key, name in zip(keys, names):
            embedded = page.images[key]
            if not embedded.name.lower().endswith(('.jpg', '.jpeg')):
                raise ValueError(f'Expected embedded JPEG: {embedded.name}')
            (DEST / f'{name}.jpg').write_bytes(embedded.data)
    shutil.copyfile(SOURCE, DEST / 'Ancient_Memphis_Investor_Brief.pdf')
    print('Exported 20 original embedded images and the downloadable PDF.')

if __name__ == '__main__':
    main()
