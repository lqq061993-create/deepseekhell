from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from studio import render
for key in ['Chibi','Muse']:
    render('Starlight'+key+'_Icon',[(key,12,0)],512,512,36.5,tilt=3,icon=True,quality=6)
