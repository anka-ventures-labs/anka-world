#!/usr/bin/env python3
"""A name inside a shared function must not be the name of a uniform of any shader that includes it.

Godot 4.7 then reads the uniform in place of the local: with different types the shader does not compile,
with the same type it draws with the wrong number and says nothing.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'addons/anka_world'
KIND = r'(?:float|int|uint|bool|[biu]?vec[234]|mat[234])'
BARE = re.compile(r'//[^\n]*|/\*.*?\*/', re.S)


def text_of(path):
    return BARE.sub('', path.read_text())


def parts(path, seen=None):
    """The file and everything it includes, each once."""
    seen = {} if seen is None else seen
    path = path.resolve()
    if path in seen:
        return seen
    seen[path] = text_of(path)
    for name in re.findall(r'#include\s+"([^"]+)"', seen[path]):
        found = ROOT / name.split('anka_world/', 1)[1] if name.startswith('res://') else path.parent / name
        if found.exists():
            parts(found, seen)
    return seen


def uniforms(text):
    return set(re.findall(r'\buniform\s+(?:(?:lowp|mediump|highp)\s+)?\w+\s+(\w+)', text))


def inner(text):
    """Names of parameters and locals: whatever is declared inside brackets of either sort."""
    names, depth = set(), 0
    for line in re.split(r'(?<=[;{}()])', text):
        if depth > 0:
            for found in re.finditer(r'\b' + KIND + r'\s+(\w+(?:\s*=[^;,]*)?(?:\s*,\s*\w+\s*(?==|,|;))*)', line):
                names.update(re.findall(r'(?:^|,)\s*(\w+)', found.group(1)))
        depth += line.count('{') + line.count('(') - line.count('}') - line.count(')')
    return names


def clashes(path):
    files = parts(path)
    found = []
    for one, text in files.items():
        for other, more in files.items():
            for name in sorted(inner(text) & uniforms(more)):
                found.append((one.name, other.name, name))
    return found


def main():
    assert inner('float f(vec2 way, float b) { vec2 a = way, c = way; return a.x; }') == {'way', 'b', 'a', 'c'}
    assert uniforms('uniform vec2 span = vec2(1.0); uniform sampler2D map : repeat_enable;') == {'span', 'map'}
    wrong = []
    shaders = sorted(ROOT.rglob('*.gdshader'))
    for shader in shaders:
        for inside, outside, name in clashes(shader):
            wrong.append(f'{shader.relative_to(ROOT)}: `{name}` in {inside} is a uniform of {outside}')
    if wrong:
        sys.exit('\n'.join(wrong))
    print(f'SHADER NAMES OK: {len(shaders)} shaders')


if __name__ == '__main__':
    main()
