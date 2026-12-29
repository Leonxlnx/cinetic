"""Optional Player regression. Install the kit with npm ci and use local Playwright/Chromium."""

import argparse
import subprocess as sp
import tempfile
from pathlib import Path

from studio import ROOT


FIXTURE = """
import React from 'react';
import { createRoot } from 'react-dom/client';
import { Player } from '@remotion/player';
import { AbsoluteFill } from 'remotion';
import { Pixelate } from './src/kit/turns';

const Scene = () => <Pixelate
    from={<AbsoluteFill style={{background: 'red'}}><span id="from">FROM</span></AbsoluteFill>}
    to={<AbsoluteFill style={{background: 'blue'}}><span id="to">TO</span></AbsoluteFill>}
    start={10} dur={8} max={128}
/>;
const ref = React.createRef();
createRoot(document.getElementById('root')).render(<Player
    ref={ref} component={Scene} compositionWidth={320} compositionHeight={180}
    durationInFrames={30} fps={30} controls={false} style={{width: 320, height: 180}}
/>);
window.checkPixelate = async () => {
    const wait = async (predicate) => {
        for (let i = 0; i < 100; i++) {
            if (predicate()) return;
            await new Promise((resolve) => setTimeout(resolve, 20));
        }
        throw Error('Pixelate preview did not render the requested shot');
    };
    await wait(() => ref.current && document.getElementById('from'));
    const seen = [];
    for (const [frame, shot, active] of [[12, 'from', true], [18, 'to', false], [4, 'from', false], [16, 'to', true]]) {
        ref.current.seekTo(frame);
        await wait(() => document.getElementById(shot) && Boolean(document.querySelector('filter[id^="px"]')) === active);
        seen.push(frame);
    }
    return seen;
};
"""


def bundle(out):
    kit = ROOT / "skills" / "cinetic" / "kit"
    # esbuild and @remotion/player are already pinned in the kit lockfile.
    sp.run([
        "node", "-e", """require('esbuild').buildSync({
            stdin: {contents: require('fs').readFileSync(0, 'utf8'), loader: 'tsx',
                    resolveDir: process.cwd(), sourcefile: 'fixture.tsx'},
            bundle: true, define: {'process.env.NODE_ENV': '\"development\"'}, outfile: process.argv[1]
        })""", str(out),
    ], cwd=kit, input=FIXTURE, text=True, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", help="Use installed Chrome with --channel chrome")
    parser.add_argument("--browser-executable", help="Path to a local Chromium executable")
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright

    with tempfile.TemporaryDirectory() as temp, sync_playwright() as pw:
        script = Path(temp) / "pixelate.js"
        bundle(script)
        browser = pw.chromium.launch(channel=args.channel, executable_path=args.browser_executable, headless=True)
        try:
            page = browser.new_page()
            page.set_content('<div id="root"></div>')
            page.add_script_tag(path=script)
            assert page.evaluate("window.checkPixelate()") == [12, 18, 4, 16]
        finally:
            browser.close()
    print("Pixelate preview seeks into, through and back across the transition.")


if __name__ == "__main__":
    main()
