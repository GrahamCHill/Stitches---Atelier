# SPDX-License-Identifier: MIT
"""Build the shared fitting-room library using a local Godot 4.5 header."""
from pathlib import Path
import os
import subprocess

repo=Path(__file__).resolve().parents[1]
import sys
if not (Path(__file__).parent/'build_workspace.py').exists():
    sys.path.insert(0,str(repo))
from build_workspace import build_workspace

out=repo/'godot/live'
if not out.is_dir():
    out=repo  # unpacked Godot project
with build_workspace() as tmp:
    subprocess.run([os.getenv('GODOT','godot'),'--headless','--dump-gdextension-interface'],cwd=tmp,check=True)
    src=repo/'tools/atelier.cpp'
    if os.name=='nt':
        finder=Path(os.environ['ProgramFiles(x86)'])/'Microsoft Visual Studio/Installer/vswhere.exe'
        root=subprocess.check_output([finder,'-latest','-products','*','-requires',
            'Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],text=True).strip()
        setup=Path(root)/'VC/Auxiliary/Build/vcvars64.bat'
        if not setup.exists():raise RuntimeError('Install Visual Studio C++ x64 tools')
        script=Path(tmp)/'kernel.cmd'
        script.write_text(f'@call "{setup}" && cl /nologo /EHsc /O2 /std:c++17 /LD /DGODOT /I. "{src}" /Fe:atelier.dll\n')
        subprocess.run(['cmd.exe','/d','/c','kernel.cmd'],cwd=tmp,check=True)
        target='atelier.dll'
    else:
        target='atelier.so'
        subprocess.run(['c++','-std=c++17','-O3','-fPIC','-shared','-DGODOT','-I.',src,'-o',target],
                       cwd=tmp,check=True)
    (out/target).write_bytes((Path(tmp)/target).read_bytes())
