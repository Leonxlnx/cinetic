"""A downloaded mark must not keep scripts, handlers or external references."""

import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
LOGOS = ROOT / "skills/cinetic/kit/scripts/logos.mjs"


def wrap(inner):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">{inner}</svg>'


CASES = {
    # References and script in the forms the href filter used to miss.
    "unquoted external href": wrap(
        '<image href=https://evil.example/x.png width="10" height="10"/>'
    ),
    "unquoted javascript href": wrap(
        '<a href=javascript:alert(1)><rect width="10" height="10"/></a>'
    ),
    "image src": wrap(
        '<image src="https://evil.example/x.png" width="10" height="10"/>'
    ),
    "SMIL set href": wrap(
        '<a href="#x"><set attributeName="href" to="javascript:alert(1)"/>'
        '<rect width="10" height="10"/></a>'
    ),
    "SMIL animate xlink:href": wrap(
        '<image width="10" height="10"><animate attributeName="xlink:href" '
        'values="https://evil.example/x.png" fill="freeze"/></image>'
    ),
    "entity-encoded SMIL target": wrap(
        '<a href="#x"><set attributeName="h&#114;ef" to="javascript:alert(1)"/>'
        '<rect width="10" height="10"/></a>'
    ),
    "unclosed script": wrap(
        '<script src="https://evil.example/x.js"><rect width="10" height="10"/>'
    ),
    "slash-separated handler": wrap(
        '<rect width="10" height="10"/onload="alert(1)"/>'
    ),
}

KEPT = {
    "internal use": wrap(
        '<defs><path id="m" d="M0 0h10v10z"/></defs><use href="#m"/>'
    ),
    "data image": wrap(
        '<image href="data:image/png;base64,iVBORw0KGgo=" width="10" height="10"/>'
    ),
    "ordinary animate": wrap(
        '<rect width="10" height="10">'
        '<animate attributeName="opacity" values="0;1" dur="1s"/></rect>'
    ),
}


@unittest.skipUnless(shutil.which("node"), "node is not available")
class SanitizeSvgTests(unittest.TestCase):
    def sanitize(self, cases):
        script = (
            f"import {{ sanitizeSvg }} from {json.dumps(LOGOS.as_uri())};"
            "let input = '';"
            "process.stdin.on('data', (chunk) => input += chunk);"
            "process.stdin.on('end', () => {"
            "  const cases = JSON.parse(input);"
            "  const out = {};"
            "  for (const [name, svg] of Object.entries(cases)) out[name] = sanitizeSvg(svg);"
            "  process.stdout.write(JSON.stringify(out));"
            "});"
        )
        run = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps(cases),
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(run.returncode, 0, run.stderr)
        return json.loads(run.stdout)

    def test_no_script_handler_or_external_reference_survives(self):
        for name, out in self.sanitize(CASES).items():
            with self.subTest(name=name):
                for forbidden in ("evil.example", "javascript:", "<script", "onload", "alert"):
                    self.assertNotIn(forbidden, out.lower())

    def test_internal_and_embedded_content_stays(self):
        out = self.sanitize(KEPT)
        self.assertIn('href="#m"', out["internal use"])
        self.assertIn("data:image/png;base64,", out["data image"])
        self.assertIn('attributeName="opacity"', out["ordinary animate"])


if __name__ == "__main__":
    unittest.main()
