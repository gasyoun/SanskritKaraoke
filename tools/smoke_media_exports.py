"""Offline smoke test of positive media exports and unsupported native AAC.

Requires Python Playwright, Chromium, and a local copy of the mp4-muxer script
specified by index.html; ffprobe checks any produced MP4. No real user data.
"""
import argparse
import base64
import hashlib
import io
import json
import math
import mimetypes
from pathlib import Path
import struct
import subprocess
import tempfile
from html.parser import HTMLParser
from urllib.parse import unquote, urlsplit
import wave

from playwright.sync_api import sync_playwright


class MuxScript(HTMLParser):
    def handle_starttag(self, tag, attrs):
        spec = dict(attrs)
        if tag == "script" and "mp4-muxer" in spec.get("src", ""):
            self.url, self.integrity = spec["src"], spec["integrity"]


def synthetic_wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
        wav.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * 440 * i / 48000)))
                                for i in range(48000)))
    return buf.getvalue()


def fixture():
    labels = {"s1": ["ta", "ti"], "s2": ["tu", "te"]}
    syls = {k: [dict(syl=v, type="laghu", row=2, col=i, arrow="") for i, v in enumerate(row)]
            for k, row in labels.items()}
    times = {"s1": [0.1, 0.25], "s2": [0.5, 0.75]}
    return {"version": 1, "dev1": "तति", "dev2": "तुते", "syls": syls, "tapTimes": times,
            "padaBounds": [[.1, .23], [.25, .45], [.5, .7], [.75, .95]],
            "timingEvidence": {"version": 1, "mode": "tapped", "reviewed": False,
                               "labels": labels, "times": times, "confidence": {"s1": [], "s2": []}}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--chromium", required=True)
    parser.add_argument("--muxer-js", type=Path, required=True)
    args = parser.parse_args()
    root, muxer = args.root.resolve(), args.muxer_js.read_bytes()
    spec = MuxScript()
    spec.feed((root / "index.html").read_text(encoding="utf-8"))
    digest = "sha384-" + base64.b64encode(hashlib.sha384(muxer).digest()).decode()
    assert digest in spec.integrity.split(), "Local muxer does not match the site's integrity attribute"

    def serve(route):
        raw = route.request.url
        if raw == spec.url:
            route.fulfill(content_type="application/javascript", body=muxer,
                          headers={"Access-Control-Allow-Origin": "*"})
            return
        parsed = urlsplit(raw)
        if parsed.scheme in {"data", "blob"}:
            route.continue_()
            return
        if parsed.hostname != "authoring.invalid":
            route.abort()
            return
        f = (root / unquote(parsed.path.strip("/") or "index.html")).resolve()
        if not f.is_relative_to(root) or not f.is_file():
            route.fulfill(status=404, body="")
            return
        mime = "application/javascript" if f.suffix in {".mjs", ".js"} else mimetypes.guess_type(str(f))[0]
        route.fulfill(content_type=mime or "application/octet-stream", body=f.read_bytes())

    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
        browser = pw.chromium.launch(executable_path=args.chromium, headless=True,
                                     args=["--disable-background-networking", "--disable-component-update"])
        ctx = browser.new_context(service_workers="block", accept_downloads=True)
        ctx.route("**/*", serve)
        page = ctx.new_page()
        downloads, errors = [], []
        page.on("download", lambda d: downloads.append(d))
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto("https://authoring.invalid/", wait_until="domcontentloaded")
        page.wait_for_function("typeof window.downloadKaraokeMp4==='function' && typeof Mp4Muxer==='object'")
        caps = page.evaluate("""async () => {
          const c=new AudioContext(); const sampleRate=c.sampleRate; await c.close();
          const hasVideo=typeof VideoEncoder==='function';
          const supported=async(width,height,bitrate,framerate)=>hasVideo &&
            (await VideoEncoder.isConfigSupported({codec:'avc1.640028',width,height,bitrate,framerate})).supported;
          window.countVideoFrames=0;
          if(hasVideo) {const enc=VideoEncoder.prototype.encode;
            VideoEncoder.prototype.encode=function(...a){window.countVideoFrames++;return enc.apply(this,a)};}
          return {aac:typeof AudioEncoder==='function' && (await AudioEncoder.isConfigSupported(
            {codec:'mp4a.40.2',sampleRate,numberOfChannels:1,bitrate:128000})).supported,
            static:await supported(1920,1080,2000000,1),karaoke:await supported(1920,1080,4000000,30),
            story:await supported(1080,1920,6000000,24)};
        }""")
        page.locator("#audio-file").set_input_files(
            {"name": "synthetic.wav", "mimeType": "audio/wav", "buffer": synthetic_wav()})
        page.wait_for_function("Number.isFinite(document.getElementById('audio-preview').duration)")
        page.evaluate("(s)=>window._applySession(s)", fixture())

        for fn, kind in [("downloadPng", "png"), ("downloadMp4Muxer", "static"),
                         ("downloadKaraokeMp4", "karaoke"), ("downloadTelegramStoryMp4", "story")]:
            before, frames = len(downloads), page.evaluate("countVideoFrames")
            page.evaluate("""f=>{const original=window[f];window[f]=(...a)=>
                (window.exportDone=Promise.resolve(original(...a)));}""", fn)
            button = page.locator('[onclick="' + fn + '()"]').first
            produces_file = kind == "png" or (caps["aac"] and caps[kind])
            if produces_file:
                with page.expect_download(timeout=90000) as started:
                    button.dispatch_event("click")
                page.evaluate("()=>window.exportDone")
                download = started.value
                path = Path(tmp) / Path(download.suggested_filename).name
                download.save_as(path)
                if kind == "png":
                    assert path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
                else:
                    meta = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,codec_name,width,height,nb_frames,duration", "-of", "json", str(path)]))
                    assert sorted(s["codec_name"] for s in meta["streams"]) == ["aac", "h264"]
                    stream = next(s for s in meta["streams"] if s["codec_type"] == "video")
                    assert int(stream["nb_frames"]) == {"static": 1, "karaoke": 30, "story": 24}[kind]
                print("PASS file:", kind, path.stat().st_size)
            else:
                button.dispatch_event("click")
                page.evaluate("()=>window.exportDone")
                msg = page.locator("#msg").text_content() + page.locator("#msg-header").text_content()
                assert len(downloads) == before and page.evaluate("countVideoFrames") == frames, (kind, msg)
                if not caps["aac"]:
                    assert "AAC" in msg, msg
                else:
                    assert msg.strip(), "missing native video capability error"
                print("PASS unsupported:", kind, msg.strip())
        assert not errors, errors
        browser.close()


if __name__ == "__main__":
    main()
