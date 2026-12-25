#!/usr/bin/env python3
"""Shaders of what lies long and flat to the horizon ask for their place in the world only through anka_finite().

At the edge of a sliver the picture asks at a point beside it, which has no place there. One pixel worked out of that is a ball of light once there is glow: finite.gdshaderinc. That needs a
renderer to be seen, and even then a certain view at a certain size (tests/anka_finite_views.gd), so here only the words are read.
"""
import re
import sys
from pathlib import Path

from shader_names import ROOT, text_of

# paving/laid.gdshader bounds its pixel and catches its colour at the end itself.
LONG = [*sorted(ROOT.glob('lagoon/*.gdshader')), ROOT / 'water/sea.gdshader', ROOT / 'paving/seam.gdshader']


def loose(text):
    """What fragment() does with the varying `at` and with sizes from neighbours, but for the guards."""
    if not re.search(r'\bvarying\s+vec3\s+at\s*;', text) or 'void fragment()' not in text: return ['no varying vec3 at, or no fragment()']
    body = text[text.index('void fragment()'):]
    out = [body[m.start() - 30:m.end() + 20].strip().split('\n')[-1] for m in re.finditer(r'(?<!\.)\bat\b(?!\()', re.sub(r'anka_(?:finite|somewhere)\(at\)|(?:length\()?(?:dFdx|dFdy|fwidth)\(at\.xz\)', lambda m: ' ' * len(m[0]), body))]
    for m in re.finditer(r'\b(?:dFdx|fwidth)\(', body):
        line = body[body.rfind('\n', 0, m.start()) + 1:body.index('\n', m.end())]
        if 'anka_bounded(' not in line: out.append(line.strip())
    return out


if __name__ == '__main__':
    bad = {p.name: loose(text_of(p)) for p in LONG}
    # It would see one.
    assert loose('varying vec3 at;\nvoid fragment() {\n	ALBEDO = vec3(at.x);\n}\n') and loose('varying vec3 at;\nvoid fragment() {\n	float a = length(fwidth(at.xz));\n}\n')
    said = [f'{name}: {line}' for name, lines in bad.items() for line in lines]
    if said: sys.exit('FAIL a place on the horizon without a guard, see finite.gdshaderinc\n  ' + '\n  '.join(said))
    print(f'SHADER PLACES OK: {len(LONG)} shaders')
