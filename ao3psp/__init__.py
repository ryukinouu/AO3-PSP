"""AO3 -> PSP story converter.

The package turns an Archive of Our Own work into a small folder of text
files that the PSP homebrew reader in ``psp_reader/`` can open:

    fetch.py     polite HTTP access to archiveofourown.org
    ao3.py       pulls title / author / chapters out of AO3's HTML
    css.py       a small CSS engine for AO3 "work skins"
    convert.py   HTML + CSS  ->  the reader's block markup
    textnorm.py  Unicode clean-up against the PSP font coverage table
    bundle.py    writes meta.txt, about.txt and chNN.txt
    library.py   the local story library and copying to a memory stick
    gui.py       the desktop application
    paths.py     where files are kept, from a checkout and as a packaged program
    console.py   terminal output for the packaged (windowed) program
"""

__version__ = "1.0.0"

# Version of the on-disk story format (docs/FORMAT.md).  The PSP reader
# refuses bundles with a newer major format than it understands.
FORMAT_VERSION = 1
