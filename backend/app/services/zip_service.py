import os
import zipfile
from typing import List, Tuple


def create_zip(items: List[Tuple[str, str]], output_path: str) -> str:
    with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path, arcname in items:
            if os.path.exists(file_path):
                zf.write(file_path, arcname)
    return output_path