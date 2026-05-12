# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

# 包含必要的资源文件
a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('cat_icon.png', '.'),
        ('cat_tray_icon.png', '.'),
    ],
    hiddenimports=[
        'pyttsx3',
        'pystray',
        'keyboard',
        'win32api',
        'win32gui',
        'win32con',
        'win32process',
        'win32clipboard',
        'win32com',
        'pythoncom',
    ],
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
    name='translate',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='cat_icon.png',
)
