# 2D animation video maker

Turns a script and a voiceover into a 1920x1080 video and 1080x1920 short reels. An n8n workflow sends the job, GitHub Actions renders it, and the files come back on a draft release.

**Start here: [SETUP-GUIDE.md](SETUP-GUIDE.md).** Make your own private copy before using it.

| Path | What it is |
|---|---|
| `n8n-2d-animation-video-maker.json` | The n8n workflow to import |
| `.github/workflows/render.yml` | The cloud render job (started by n8n) |
| `worker.py` | Downloads the job, renders, uploads the videos, wakes n8n |
| `studio/director.py` | Builds the long video and the reels |
| `studio/planner.py` | Chooses scenes from the script |
| `studio/styles.py` | The four looks: stickman, documentary, empire, water |
| `studio/sync.py` | Matches sentences to the pauses in the voiceover |
| `engine/` | TechCM Creative 2D animation engine (unchanged), with its licences in `engine/LICENSE.txt`, `engine/licenses/` and `engine/references/credits.md` |

Render on your own computer (Python 3, numpy, pycairo and ffmpeg needed):

    python3 studio/director.py JOB_FOLDER OUTPUT_FOLDER            # add --stills for a quick preview

`JOB_FOLDER` holds `script.txt`, the voiceover and a `job.json` such as:

    {"title": "My video", "style": "stickman", "voice": "voice.mp3", "outputs": "both", "reels": 3, "captions": true, "music": true}
