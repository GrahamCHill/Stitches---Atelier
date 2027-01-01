"""Compile the optional live pattern accelerator into an extension directory."""
import os
from pathlib import Path
import subprocess
import sys
import shutil

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_workspace import build_workspace

def compile_preview(folder):
    folder=Path(folder).resolve()
    src=folder/'preview.cpp'
    with build_workspace() as tmp:
        if sys.platform=='win32':
            setup=''
            if not shutil.which('cl'):
                finder=Path(os.environ['ProgramFiles(x86)'])/'Microsoft Visual Studio/Installer/vswhere.exe'
                if not finder.exists():return False
                vs=subprocess.check_output([finder,'-latest','-products','*','-requires',
                    'Microsoft.VisualStudio.Component.VC.Tools.x86.x64','-property','installationPath'],text=True).strip()
                if not vs:return False
                setup=f'@call "{vs}\\VC\\Auxiliary\\Build\\vcvars64.bat" || exit /b 1\n'
            script=Path(tmp)/'compile.cmd'
            script.write_text(setup+f'cl /nologo /O2 /fp:fast /MD /EHsc /std:c++17 /LD "{src}" /Fe:pattern_preview.dll\n')
            subprocess.run(['cmd','/d','/c',script],cwd=tmp,check=True)
            shutil.copy(Path(tmp)/'pattern_preview.dll',folder)
        else:
            compiler=os.environ.get('CXX','c++')
            if not shutil.which(compiler):return False
            subprocess.run([compiler,'-std=c++17','-O3','-pthread','-fPIC','-shared',src,
                            '-o',folder/'pattern_preview.so'],cwd=tmp,check=True)
    return True

if __name__=='__main__':
    if not compile_preview(sys.argv[1]):
        if os.environ.get('CI'):raise SystemExit('No C++17 compiler')
        print('No C++ compiler found. Using Python preview.')
