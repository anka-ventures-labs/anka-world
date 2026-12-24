"""Where the engine, the measurements and the photographs are. ENGINE and WORK (which holds ph/<key>.jpg) may be set."""
import os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ENGINE=Path(os.environ.get('ENGINE') or (HERE.parents[2] if (HERE.parents[2]/'tools/vehicles').is_dir() else '/home/user/atum-world'))
MEASURED=HERE/'measured' if (HERE/'measured').is_dir() else HERE
WORK=Path(os.environ.get('WORK',HERE))
if str(ENGINE) not in sys.path: sys.path.insert(0,str(ENGINE))
