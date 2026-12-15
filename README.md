# AutoFrame

**An AI pipeline that turns a news headline into a published YouTube Short.**

AutoFrame finds a story, writes and reviews the script, records the voiceover, edits the video with captions and music, and uploads it. I can let it run on a schedule or choose the story myself in Telegram.

![AutoFrame web app, with options for language, video shape and voice](assets/autoframe.png)

## How it works

```mermaid
flowchart LR
    A[Find a story<br/>GNews, Trends, Gemini] --> B[Write and review<br/>Gemini + web search]
    B --> C[Voice and visuals<br/>Cloud TTS, Pexels, Imagen]
    C --> D[Edit video<br/>MoviePy]
    D --> E[Upload and report<br/>YouTube, Telegram]
```

## Engineering highlights

- **Fact-grounded scripts.** News scripts use Gemini with web search. If search isn't available, the job falls back to standard generation.
- **A reviewer step.** A second model pass edits the script, title and caption, and keeps the video between 15 and 58 seconds.
- **Safe to retry.** Every job and scene is saved in Firestore. Duplicate tasks are skipped, and a restarted job can reuse finished scenes that are still on disk.
- **Handles failure.** API limits trigger waits and retries. If a YouTube upload fails, the finished video is sent to Telegram for manual posting.
- **Locked by default.** Starting a video needs a password, and stays off if none is set, so visitors can't run up API costs.
- **Two languages.** English and Hindi voiceovers, with a choice of 10 voices.
- **Tested.** Over 300 automated tests run on every push to `main`.

## Tech stack

| Part | Tools |
|---|---|
| AI models | Gemini 2.5 Flash and Imagen 3 on Vertex AI, Google Cloud Text-to-Speech |
| Backend | Python, FastAPI |
| Video | MoviePy, FFmpeg, Pillow |
| Data and storage | Firestore, Cloud Storage |
| Automation | GitHub Actions, Telegram Bot API, YouTube Data API |

## Run it locally

You need Python 3.10, FFmpeg and a Google Cloud project with Vertex AI, Text-to-Speech, Firestore and Cloud Storage turned on.

```bash
git clone https://github.com/rahulbohra57/youtube-video-generation-tool.git
cd youtube-video-generation-tool
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

export GCP_PROJECT_ID=your-project
export BUCKET_NAME=your-bucket
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
export ADMIN_DASHBOARD_SECRET=choose-a-long-password

uvicorn app.main:app --reload --port 8080
```

Then open http://localhost:8080. The app asks for that password before it generates anything. The Telegram, YouTube and news features need their own keys, listed in `app/config.py`.
