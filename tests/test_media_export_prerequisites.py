"""Element namespaces for standalone images and fail-fast MP4 prerequisites.

Copy just the two browser ESM sources into a type=module fixture, so Node does
not depend on whether a checkout or parent directory has a package.json.
"""
import json
from pathlib import Path
import shutil
import subprocess
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]


def test_standalone_wave_svg_namespace(tmp_path):
    for name in ["layout.js", "svg.js"]:
        shutil.copyfile(ROOT / "src" / "core" / name, tmp_path / name)
    (tmp_path / "package.json").write_text('{"type":"module"}', encoding="utf-8")
    js = """
        import {buildWaveSvgString} from './svg.js';
        const populated = [{syl:'ta',type:'laghu',row:2,col:0,arrow:''}];
        console.log(JSON.stringify([
          buildWaveSvgString('s1', [], {}),
          buildWaveSvgString('s2', populated, {0:56}, {measureFn: () => 10})
        ]));
    """
    out = subprocess.check_output(
        ["node", "--input-type=module", "-e", js], cwd=tmp_path, encoding="utf-8"
    )
    empty, full = [ElementTree.fromstring(s) for s in json.loads(out)]
    svg_namespace = "{http://www.w3.org/2000/svg}"
    assert empty.tag == full.tag == svg_namespace + "svg"
    assert full.find(".//" + svg_namespace + "text") is not None


def test_aac_capability_checks_exact_format_before_use(tmp_path):
    shutil.copyfile(ROOT / "src/core/browser-aac.mjs", tmp_path / "aac.mjs")
    js = """
        import assert from 'node:assert/strict';
        import {browserAacConfig} from './aac.mjs';
        for (const Encoder of [null, class {}, class {
          static async isConfigSupported() { return {supported: false}; }
        }]) {
          await assert.rejects(browserAacConfig(48000, 1, Encoder), /AAC/);
        }
        let asked;
        class Supported {
          static async isConfigSupported(config) { asked=config;return {supported:true}; }
        }
        const cfg=await browserAacConfig(44100, 2, Supported);
        assert.equal(cfg, asked);
        assert.deepEqual(cfg, {codec:'mp4a.40.2',sampleRate:44100,numberOfChannels:2,bitrate:128000});
    """
    subprocess.run(["node", "--input-type=module", "-e", js], cwd=tmp_path, check=True)
