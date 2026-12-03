#!/usr/bin/env python3
"""Cloud render worker, run by .github/workflows/render.yml.

    python3 worker.py RELEASE_ID             download the job files from the draft release, render, upload the videos
    python3 worker.py --failed RELEASE_ID    leave an error.txt on the release if the job died without reporting

n8n puts job.json, script.txt and the voiceover on a draft release. The worker adds the MP4 files and then result.json
(always last, so its presence means everything is ready). On failure it adds error.txt instead. It then writes a short
summary on the release and calls job.json's "callback_url" so the waiting n8n workflow wakes up.
The script text and the callback address are never printed to the build log.
"""
import json
import os
import shutil
import sys
import tempfile
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
API = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
AUDIO = (".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac")


class _NoTokenOnRedirect(urllib.request.HTTPRedirectHandler):
    """Asset downloads redirect to a storage host; the GitHub token must not travel there."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and urllib.parse.urlsplit(newurl).netloc != urllib.parse.urlsplit(req.full_url).netloc:
            new.headers.pop("Authorization", None)
            new.unredirected_hdrs.pop("Authorization", None)
        return new


OPENER = urllib.request.build_opener(_NoTokenOnRedirect)


def call(method, url, data=None, headers=None, save_to=None, tries=4):
    for attempt in range(1, tries + 1):
        h = {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "Accept": "application/vnd.github+json",
             "User-Agent": "techcm-render-worker", **(headers or {})}
        body = open(data, "rb") if isinstance(data, Path) else data
        if isinstance(data, Path):
            h["Content-Length"] = str(data.stat().st_size)
        try:
            with OPENER.open(urllib.request.Request(url, data=body, method=method, headers=h), timeout=600) as r:
                if save_to:
                    with open(save_to, "wb") as f:
                        shutil.copyfileobj(r, f)
                    return None
                raw = r.read()
                return json.loads(raw) if raw else None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            code = getattr(e, "code", None)
            if attempt == tries or (code and code < 500 and code not in (422, 429)):
                raise RuntimeError(f"GitHub {method} failed ({code or e})") from None
            time.sleep(5 * attempt)
        finally:
            if isinstance(data, Path):
                body.close()


class Release:
    def __init__(self, rid):
        self.repo = os.environ["GITHUB_REPOSITORY"]
        self.base = f"{API}/repos/{self.repo}/releases"
        self.id = str(int(rid))
        self.info = call("GET", f"{self.base}/{self.id}")
        self.upload_url = self.info["upload_url"].split("{")[0]

    def assets(self):
        return {a["name"]: a["id"] for a in call("GET", f"{self.base}/{self.id}/assets?per_page=100")}

    def delete(self, name):
        aid = self.assets().get(name)
        if aid:
            call("DELETE", f"{self.base}/assets/{aid}")

    def download(self, name, folder):
        aid = self.assets()[name]
        call("GET", f"{self.base}/assets/{aid}", headers={"Accept": "application/octet-stream"}, save_to=folder / name)

    def describe(self, text):
        try:
            call("PATCH", f"{self.base}/{self.id}", data=json.dumps({"body": text[:20000], "draft": True}).encode(),
                 headers={"Content-Type": "application/json"})
        except RuntimeError as e:                        # the videos matter more than the summary
            print(f"could not write the release summary: {e}")

    def upload(self, path, kind):
        url = self.upload_url + "?name=" + urllib.parse.quote(path.name)
        for attempt in (1, 2, 3):
            self.delete(path.name)                       # a half-finished or older upload blocks the name
            try:
                call("POST", url, data=path, headers={"Content-Type": kind}, tries=1)
                return
            except RuntimeError:
                if attempt == 3:
                    raise
                time.sleep(10 * attempt)


def run_link():
    server, repo, run = (os.environ.get(k, "") for k in ("GITHUB_SERVER_URL", "GITHUB_REPOSITORY", "GITHUB_RUN_ID"))
    return f"{server}/{repo}/actions/runs/{run}" if run else ""


def notify(url, release_id, ok):
    """Wake the n8n execution that is waiting for this job. No GitHub token is sent."""
    if not (isinstance(url, str) and url.startswith(("https://", "http://127.0.0.1"))):
        return
    body = json.dumps({"release_id": release_id, "ok": ok}).encode()
    for attempt in range(1, 5):
        try:
            request = urllib.request.Request(url, data=body, method="POST", headers={
                "Content-Type": "application/json", "User-Agent": "techcm-render-worker"})
            with urllib.request.urlopen(request, timeout=60):
                return
        except Exception:                               # never fail a finished render because n8n is unreachable
            time.sleep(5 * attempt)
    print("could not reach n8n; the workflow will check the release itself when its waiting time ends")


def report_failure(release, message, folder):
    text = f"{message[:1500]}\n\nRender log: {run_link()}\n"
    path = folder / "error.txt"
    path.write_text(text, encoding="utf-8")
    release.upload(path, "text/plain")
    release.describe("Render failed.\n\n" + text)


def callback_from(release, folder):
    try:
        if not (folder / "job.json").exists():
            release.download("job.json", folder)
        return json.loads((folder / "job.json").read_text(encoding="utf-8")).get("callback_url")
    except Exception:
        return None


def summary(result):
    lines = ["Render finished. Videos:"]
    lines += [f"- {v['name']} ({v['width']}x{v['height']}, {v['seconds']:.0f} s, {v['mb']} MB)" for v in result["videos"]]
    if result.get("warnings"):
        lines += ["", "Please check:"] + [f"- {w}" for w in result["warnings"]]
    return "\n".join(lines)


def main(argv):
    if not argv:
        sys.exit(__doc__)
    work = Path(tempfile.mkdtemp(prefix="render-"))
    release = Release(argv[-1])
    if not release.info.get("draft"):
        sys.exit("refusing to use a published release; job releases must be drafts")
    if argv[0] == "--failed":
        have = release.assets()
        if "result.json" not in have and "error.txt" not in have:
            report_failure(release, "The render stopped before finishing (time limit, cancellation or setup error).", work)
            notify(callback_from(release, work), release.id, False)
        return
    job_dir, out_dir = work / "job", work / "out"
    job_dir.mkdir()
    callback = None
    try:
        for old in ("result.json", "error.txt"):
            release.delete(old)
        names = release.assets()
        callback = callback_from(release, job_dir)
        voices = [n for n in names if n.startswith("voice.") and n.lower().endswith(AUDIO)]
        if "job.json" not in names or "script.txt" not in names or len(voices) != 1:
            raise SystemExit("the job needs job.json, script.txt and exactly one voice.mp3/.wav/.m4a file")
        for n in ("job.json", "script.txt", voices[0]):
            release.download(n, job_dir)
        job = json.loads((job_dir / "job.json").read_text(encoding="utf-8"))
        job["voice"] = voices[0]
        (job_dir / "job.json").write_text(json.dumps(job), encoding="utf-8")

        sys.path.insert(0, str(HERE / "studio"))
        import director
        result = director.run(job_dir, out_dir)

        for v in result["videos"]:
            print(f"uploading video ({v['mb']} MB)", flush=True)
            release.upload(out_dir / v["name"], "video/mp4")
        release.upload(out_dir / "result.json", "application/json")
        release.describe(summary(result))
        print(f"done: {len(result['videos'])} video(s)")
    except BaseException as e:                          # SystemExit carries the readable input errors
        if not isinstance(e, SystemExit):
            traceback.print_exc()
        message = str(e) if isinstance(e, SystemExit) else f"{type(e).__name__}: {e}"
        report_failure(release, message, work)
        notify(callback, release.id, False)
        sys.exit("render failed: " + message[:300])
    notify(callback, release.id, True)


if __name__ == "__main__":
    main(sys.argv[1:])
