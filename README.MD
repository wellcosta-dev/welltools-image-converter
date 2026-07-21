# wellcosta-dev / image-converter

> Kostyál Árpád — [wellcosta.dev](https://wellcosta.dev)

Universal image converter with a modern dark GUI. Convert between any image format with drag & drop support, batch processing, quality control, and optional resizing.

## Features

- **Drag & drop** — drop files directly onto the app
- **Batch conversion** — convert multiple files at once
- **All major formats** — JPG, PNG, WEBP, HEIC, AVIF, BMP, TIFF, GIF, ICO, PDF
- **Quality control** — set JPG/WEBP compression level
- **Resize** — optional width × height resize on conversion
- **Dark UI** — clean PyQt6 interface

## Supported input formats

`JPG` `PNG` `WEBP` `HEIC` `HEIF` `AVIF` `BMP` `TIFF` `GIF` `ICO` `PDF`

## Supported output formats

`JPG` `PNG` `WEBP` `BMP` `TIFF` `GIF` `ICO` `PDF`

## Installation

```bash
pip install -r requirements.txt
python converter.py
```

## Requirements

- Python 3.9+
- PyQt6
- Pillow
- pillow-heif

## License

MIT