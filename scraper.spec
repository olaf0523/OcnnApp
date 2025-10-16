# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['yahoo_scraper.py'],
    pathex=[],
    binaries=[],
    datas=[('個別出品ツール.xlsx', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='YahooScraper',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # Add icon path here if you have one
)

# For macOS, add this:
if platform.system() == 'Darwin':
    app = BUNDLE(
        exe,
        name='YahooScraper.app',
        icon=None,  # Add .icns file path here for macOS
        bundle_identifier=None,
    )