# CartonMark Studio - Windows 11 Test Build

This repository builds the Windows application using GitHub Actions on a Windows runner.
The resulting application bundles Python; the end user does not need to install Python.

See `BUILD_ON_GITHUB.txt` for the short build and download steps.

Important prototype limitations:
- This is an early test build, not a production release.
- Tesseract is needed for OCR of images and scanned PDFs.
- LibreOffice is recommended for layout-preserving conversion of Word/Excel documents.
- Always verify OCR output and page layout before using exported artwork.
