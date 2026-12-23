/opt/homebrew/bin/godot --path stage --audio-driver Dummy --script shot.gd -- ${ATUM_HUMANS:-$HOME/.local/share/atum-world/humans}/$1/out $PWD/out $PWD/stage/a/${SHOTS:-shots}.json 2>&1 | grep -v -e "^$" -e Godot -e Metal | tail -8
m/bin/python - <<'PY'
from PIL import Image
import json,sys,os
n=list(json.load(open('stage/a/'+(os.environ.get('SHOTS') or 'shots')+'.json'))['shots']); a=[Image.open(f'out/{k}.png').convert('RGB') for k in n]; W=Image.new('RGB',(sum(i.width for i in a),max(i.height for i in a))); x=0
for i in a: W.paste(i,(x,0)); x+=i.width
W.save('o1.png')
PY
