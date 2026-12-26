# Build and verify a release

The Studio download contains one folder, `cinetic-studio/`. The [Jump example](../../examples/jump), [loop](../../examples/loop), plugin manifests and Cinetic 2 kit stay in the repository. The launch film, English captions, credits and README preview live on the separate `media` branch. A normal installation only needs the Studio folder.

## Local check

From a clean 3.1 checkout, use Python 3.10 or later. The version passed to the packer must match both plugin manifests. These commands create new output directories and leave any existing builds intact. All paths are relative to the repository root.

```sh
python evals/release.py --tag v3.1.0 --out dist/package --package-only
(cd dist/package/assets && sha256sum --check SHA256SUMS.txt)
```

The packer uses the Python standard library. The portable install checks also need FFmpeg, ffprobe and the [Studio dependencies](../../README.md#install-studio).

```sh
python evals/studio.py --pack dist/tested.zip
python -m unittest discover -s evals -p 'test_*.py'
cmp dist/tested.zip dist/package/assets/cinetic-studio.zip
cmp dist/tested.zip dist/package/assets/cinetic-studio.skill
```

Both downloads are identical ZIP archives. Their file list is explicit and each path starts with `cinetic-studio/`. To check a specific download, compare its SHA-256 with the corresponding entry in the release’s `SHA256SUMS.txt`. On macOS use `shasum -a 256 -c SHA256SUMS.txt`. On Windows use `Get-FileHash -Algorithm SHA256` on each file and compare the results with the list.

To exercise the offline player and the Canvas exporter, run `python evals/studio_browser.py --export` with [the optional browser dependencies](../studio.md#check-the-standalone-pages). These checks use a local browser and temporary projects.

## Verify the 3.1 update film

Use the [3.1 media manifest](v3.1.0.sha256) and the files on the media branch for the film, preview, WebVTT captions and credits. The editable film project is a separate release asset. Keep the installation archive small by leaving footage and recordings outside it.

```sh
python evals/release.py --tag v3.1.0 --media ../release-media --out dist/complete-31
(cd dist/complete-31/assets && sha256sum --check SHA256SUMS.txt)
```

## Verify the original v3 launch film

To reproduce the **3.0.0** media check, run the following from a separate checkout of the original `v3.0.0` tag. Supply a directory containing the four files named in [the v3 media manifest](v3.0.0.sha256). Use the exact bytes, including LF line endings for captions and credits.

```sh
python evals/release.py --tag v3.0.0 --media ../release-media --out dist/complete
(cd dist/complete/assets && sha256sum --check SHA256SUMS.txt)
```

The command verifies every media file before it writes the finished directory. Read `dist/complete/RELEASE_NOTES.md`, test both downloads, play the MP4 through the end and check the captions with the sound off. Include the music and sound recording credits, license links and edit notes from the credits file wherever you post the video.

## What triggers publication

Local builds make no network requests and create no Git refs. The [release workflow](../../.github/workflows/release.yml) runs on a version tag push or a manual dispatch. If the release includes media, put the checked files on `media` first. Check that the release commit has passed CI, the versions in the [Codex](../../plugin.json) and [Claude Code](../../.claude-plugin/plugin.json) manifests match the proposed tag and the [changelog](../../CHANGELOG.md) contains one matching heading.

The workflow checks out the selected commit. It packages Studio, verifies the media against the manifest in that commit, appends the credits to the release notes and publishes the assets with their hashes. A prerelease gets the package only. After v3.0.0, releases without separate media can omit the manifest.

A manual run for an existing tag uses the tagged commit and replaces matching release assets. For a missing tag it can create one at the supplied commit or the workflow’s current SHA. To rebuild an older release, select the workflow from that tag so that it uses the appropriate packer.
