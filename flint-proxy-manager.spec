# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

# Python 3.15 can load abi3t wheels through this compatibility DLL.
abi3t = Path(sys.base_prefix) / 'abi3t-compat' / 'python3t.dll'


a = Analysis(
    ['app.py'],
    pathex=[],
    binaries=[(str(abi3t), '.')] if abi3t.is_file() else [],
    datas=[(name, '.') for name in ('full_vpn_router.sh', 'routing_bootstrap_router.sh',
                                     'routing_bootstrap_rules.sh', 'routing_bootstrap_switch.sh', 'router_restore.sh')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='flint-proxy-manager',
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
)
