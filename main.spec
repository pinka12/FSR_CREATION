# -*- mode: python ; coding: utf-8 -*-
import os
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_submodules

# Get the project root directory
project_root = os.path.abspath(SPECPATH)

# Define data files to include
datas = [
    # Environment configuration (for demo app)
    (os.path.join(project_root, '.env'), '.'),
    # Excel template
    (os.path.join(project_root, 'src', 'excel', 'template.xlsx'), 'src/excel'),
    # JSON mapping files
    (os.path.join(project_root, 'src', 'excel', 'canonical_mapping.json'), 'src/excel'),
    (os.path.join(project_root, 'src', 'excel', 'excel_mapping_particulars.json'), 'src/excel'),
    (os.path.join(project_root, 'src', 'excel', 'canonical_mapping_assessment.json'), 'src/excel'),
    (os.path.join(project_root, 'src', 'excel', 'excel_mapping_assessment.json'), 'src/excel'),
]

# Hidden imports for dependencies that might not be auto-detected
hiddenimports = [
    # Excel handling
    'openpyxl',
    'openpyxl.cell',
    'openpyxl.cell._writer',
    'openpyxl.styles',
    'openpyxl.styles.alignment',
    'openpyxl.styles.borders',
    'openpyxl.styles.fills',
    'openpyxl.styles.fonts',
    'openpyxl.styles.numbers',
    'openpyxl.utils',
    'openpyxl.utils.cell',
    'openpyxl.worksheet',
    'openpyxl.worksheet.worksheet',
    'openpyxl.workbook',
    'openpyxl.workbook.workbook',
    'pandas',
    'pandas._libs',
    'pandas._libs.tslibs.timedeltas',
    # Database - PyMongo
    'pymongo',
    'pymongo.collection',
    'pymongo.database',
    'pymongo.mongo_client',
    'pymongo.errors',
    'pymongo.cursor',
    'pymongo.command_cursor',
    'pymongo.results',
    'pymongo.operations',
    'pymongo.write_concern',
    'pymongo.read_preferences',
    'pymongo.read_concern',
    'pymongo.topology',
    'pymongo.server',
    'pymongo.pool',
    'pymongo.network',
    'pymongo.monitor',
    'pymongo.periodic_executor',
    'pymongo.settings',
    'pymongo.ssl_support',
    'pymongo.auth',
    'pymongo.saslprep',
    'pymongo.uri_parser',
    'pymongo.common',
    'pymongo.encryption',
    'pymongo.encryption_options',
    'pymongo.client_session',
    'pymongo.change_stream',
    'pymongo.collation',
    'pymongo.driver_info',
    'pymongo.helpers',
    'pymongo.message',
    'pymongo.response',
    'pymongo.server_selectors',
    'pymongo.socket_checker',
    'pymongo.srv_resolver',
    'pymongo.timeout',
    # BSON
    'bson',
    'bson.objectid',
    'bson.binary',
    'bson.code',
    'bson.codec_options',
    'bson.dbref',
    'bson.decimal128',
    'bson.errors',
    'bson.int64',
    'bson.json_util',
    'bson.max_key',
    'bson.min_key',
    'bson.regex',
    'bson.son',
    'bson.timestamp',
    'bson.tz_util',
    'pydantic',
    'pydantic.dataclasses',
    'pydantic.networks',
    'email_validator',
    'bcrypt',
    # Cloud storage
    'cloudinary',
    'cloudinary.uploader',
    'cloudinary.api',
    # Configuration
    'dotenv',
    # UI
    'customtkinter',
    'PIL',
    'PIL._tkinter_finder',
    'PIL.Image',
    'PIL.ImageTk',
    # Document processing
    'fitz',
    'cv2',
    'pytesseract',
    'docx',
    # OpenAI
    'openai',
]

# Collect all submodules for problematic packages
binaries = []
try:
    datas_pymongo, binaries_pymongo, hiddenimports_pymongo = collect_all('pymongo')
    datas += datas_pymongo
    binaries += binaries_pymongo
    hiddenimports += hiddenimports_pymongo
    print(f"Collected pymongo: {len(hiddenimports_pymongo)} hidden imports")
except Exception as e:
    print(f"Warning: Could not collect pymongo: {e}")

try:
    datas_bson, binaries_bson, hiddenimports_bson = collect_all('bson')
    datas += datas_bson
    binaries += binaries_bson
    hiddenimports += hiddenimports_bson
    print(f"Collected bson: {len(hiddenimports_bson)} hidden imports")
except Exception as e:
    print(f"Warning: Could not collect bson: {e}")

try:
    datas_openpyxl, binaries_openpyxl, hiddenimports_openpyxl = collect_all('openpyxl')
    datas += datas_openpyxl
    binaries += binaries_openpyxl
    hiddenimports += hiddenimports_openpyxl
    print(f"Collected openpyxl: {len(hiddenimports_openpyxl)} hidden imports")
except Exception as e:
    print(f"Warning: Could not collect openpyxl: {e}")

try:
    datas_customtkinter, binaries_customtkinter, hiddenimports_customtkinter = collect_all('customtkinter')
    datas += datas_customtkinter
    binaries += binaries_customtkinter
    hiddenimports += hiddenimports_customtkinter
    print(f"Collected customtkinter: {len(hiddenimports_customtkinter)} hidden imports")
except Exception as e:
    print(f"Warning: Could not collect customtkinter: {e}")

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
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
    name='InsuranceClaimProcessor',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # Enable console for debugging
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
