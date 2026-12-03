# 2D Animation Video Maker: setup guide

## How it works

1. You open an n8n form and upload your **voiceover** and **script**.
2. n8n sends them to your own GitHub repository.
3. GitHub renders the videos. n8n Cloud cannot run the animation engine itself.
4. n8n emails you download links for the **long video (1920x1080)** and the **reels (1080x1920)**.

You need your own GitHub account, an n8n account and a Gmail account connected to n8n.

## Step 1: make your own private copy

1. Sign in to GitHub and open this repository.
2. Click **Use this template > Create a new repository**. If you do not see that button, choose **Code > Download ZIP**, unzip it, and upload everything (including the `.github` folder) to a new repository.
3. Name it `techcm-video-renderer`, choose **Private**, and create it.

Keep your copy **Private**: your voiceovers, scripts and videos are stored in it.

Check: the **Actions** tab of your copy lists a workflow called **render**. If the `.github` folder is missing, choose **Add file > Create new file**, name it `.github/workflows/render.yml`, and paste in the contents of that file from this repository.

## Step 2: create a GitHub token

1. GitHub **Settings > Developer settings > Personal access tokens > Fine-grained tokens > Generate new token**.
2. **Repository access:** Only select repositories > `techcm-video-renderer`.
3. **Repository permissions:** **Contents: Read and write** and **Actions: Read and write**.
4. Generate it and copy it. Note the expiry date; the workflow stops working when the token expires.

Treat the token like a password. Paste it only into the n8n credential.

## Step 3: set up n8n

1. **Credentials > Create credential > GitHub API**. Enter your GitHub username and the token, then save.
2. Create a new workflow, open the **...** menu, choose **Import from file**, and pick `n8n-2d-animation-video-maker.json` (download it from this repository first).
3. Open the **Settings** node and change:
   - `github_owner`: your GitHub username
   - `github_repo`: `techcm-video-renderer`
   - `github_branch`: `main`
   - `notify_email`: where the download links should go
   - Leave `resume_url` as it is.
4. Select your GitHub credential on these four nodes: **Create Draft Release**, **Upload Job Files**, **Start Render**, **Get Render Result**.
5. Open **Send Email** and select (or create) your Gmail credential.
6. **Publish** (activate) the workflow.
7. Open **Upload Script and Voiceover** and copy the **Production URL**. That is your video maker page. Bookmark it.

Anyone who has that link can start a render. Keep it private, or set **Authentication > Basic Auth** on the form node.

## Step 4: make your first video

Start with a 30 to 60 second voiceover to check the setup.

| Form field | What to enter |
|---|---|
| Video title | Shown on the video and used in the file names |
| Style | Stickman, Documentary, Empire or Water |
| Voiceover | mp3, wav or m4a. Use mp3 for long recordings (smaller upload) |
| Script | A `.txt` file or pasted text, matching the voiceover word for word |
| What to make | Long video and reels, long only, or reels only |
| Number of reels | 1 to 6. A voiceover under about a minute gives one reel |

Then wait for the email. In testing on a 2-core machine, a 2-minute voiceover took about 10 minutes for the long video plus 3 reels. Expect roughly 4 to 5 minutes of rendering per minute of audio, plus a minute or two to start.

**To download:** sign in to GitHub in your browser first, then click the links in the email. Without signing in, GitHub shows "Not Found".

## Optional: smarter scene choices

By default the renderer picks scenes using **English keywords** in your script. To have AI pick them:

1. Open **AI Scene Planner (optional)** and select a Google Gemini credential (or n8n credits, if offered).
2. Choose an available model from the list.
3. Enable the node and publish again.

The AI can only choose from the renderer's fixed list of scenes, icons and moods. If it fails, the video is still made with the keyword method. Using it sends your script to Google. Check empire maps, place positions and years before posting.

## Tips for better videos

- Pause briefly between sentences. The timing follows your pauses.
- Write short sentences, one idea each.
- Record only what is in the script. Do not put headings or notes in it.
- **Empire:** name real towns and years in the sentences. The built-in town list is limited; the AI planner can place others. Map borders are modern and approximate, so check them for historical topics.
- Other languages: timing and captions follow your script, but keyword scene choice is weak outside English, and some special letters may not display. Test a short clip first.
- The visuals are template scenes chosen automatically. Preview each video before you post it.

## Cost and housekeeping

- A private repository on GitHub Free includes $12 of runner use per month, about 2,000 minutes at $0.006 per minute (as of December 2026). That is roughly 400 minutes of narration. GitHub can change its prices.
- Each job is saved as a **draft release** under the repository's **Releases**. Download what you need and delete old ones.
- Limit: about 15 minutes of audio per job.

## If something goes wrong

| What you see | What to check |
|---|---|
| Form submits, no email, red execution in n8n | Open the execution. "Setup needed" means the **Settings** node is incomplete |
| Email: "job could not start", 401, 403 or 404 | Token permissions, token expiry, username and repository name |
| 404 or 422 at **Start Render** | `render.yml` must be at `.github/workflows/render.yml` on `main` |
| Email: "render failed" | Read the reason in the email, then the log under the repository's **Actions** tab |
| Email: "still not finished" | The 4-hour wait ended. Check **Actions** and **Releases** |
| Captions drift | Make the script match the recording and leave short pauses |
| Link shows "Not Found" | Sign in to GitHub with the account that owns the repository |
