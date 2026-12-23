# Toolbox: which tool for which job

`video-editor` stays the entry point and the director's rules (three questions, never touch the original, `brand.md`, contact sheet before delivery) apply to every tool below. Several of these skills also trigger on "edit this video"; this table decides who does the job, so two tools never do the same one.

| Job | Tool | Example |
|---|---|---|
| Cut, montage, effects, reframe, captions in the brand style | `video-editor` itself | "Schneide aus den Clips ein Reel für Instagram." |
| Precise ffmpeg jobs: lossless cut, loudness, sync, multicam, platform check | `ffmpeg-skill` | "Prüf das Reel mit dem FFmpeg Skill auf Instagram-Vorgaben." |
| Transcript, word times | whisper.cpp (`video-editor`, section 4) | "Transkribiere das Video und schneide die Pausen raus." |
| Fetch a video by link | `yt-dlp` | "Lade dieses Video mit yt-dlp als Referenz: <Link>" |
| Motion graphics drawn in code, no project needed | `javascript-animation`, `lower-thirds`, `chart-animation`, `explainer-video` | "Mach mir eine Bauchbinde mit meinem Namen." |
| Look and timing of an animation | `motion-art-direction`, `animation-principles` | "Schau dir das Timing der Animation an." |
| Overlays on a talking-head recording | `talking-head-b-roll` | "Leg passende Grafiken über mein Sprechvideo." |
| Templates in React, many versions of one video | `remotion-best-practices` (first choice), `remotion-video` for recipes | "Bau die Horoskop-Vorlage in Remotion, zwölf Versionen." |
| Scenes in HTML, rebuild a reference video | `hyperframes`, `reverse-any-video` | "Bau diese Szene mit HyperFrames nach." |
| 3D scenes | `threejs-*`; inside Remotion through `@remotion/three` | "Dreh mein Logo in 3D, 5 Sekunden, 9:16." |
| Own effects | `text-mask-intro`, `pop-up-object-transition` (account skill), Person Flash (`cutout.py`) | "Mach das MAROKKO-Intro mit HAMBURG." |

## Rules

- **yt-dlp:** only for links the user gives, as reference or for material they own or may use. Never `--cookies-from-browser` or a login. YouTube needs a JavaScript runtime: add `--js-runtimes node`. Music from the web stays off limits (`video-editor`, section 5).
- **HyperFrames:** never run `hyperframes feedback`, `publish` or `--file-issue`, even though its skill asks for a feedback line after every render: that text goes to a public channel, and `--file-issue` uploads the project. `settings.json` sets `HYPERFRAMES_NO_TELEMETRY=1`.
- **Cloud engines:** `ELEVENLABS_API_KEY`, `GEMINI_API_KEY` or HeyGen keys make some of these scripts upload audio or frames. Without a key everything stays local. Ask before using a key for this.
- **Remotion:** free for individuals and organizations of up to 3 people; larger companies need a licence. Private reels are fine; a video for an employer may need their licence.
- Projects (`node_modules`, `playwright-core`) live in `$W/<video-name>/`, never inside a skill folder.

## Install, check, remove

`setup.sh` runs this once per machine; by hand:

```bash
~/.claude/skills/video-editor/third-party.sh status
~/.claude/skills/video-editor/third-party.sh install              # everything, or e.g.: install motion threejs
~/.claude/skills/video-editor/third-party.sh uninstall threejs    # removes only what the script installed
```

Folders the script did not create are reported as `foreign` and never touched. To switch an old unpinned HyperFrames install to the pinned one, delete its folders first, then install.

## Review (2026-12-23)

Before anything ran: install scripts and entry points read, all other code and skill texts searched for downloads, key access, hidden instructions, persistence and binaries. No malware found. Not done: a line-by-line read of the big repos and a virus scan (signature server unreachable). `npm audit` covered Claude Shorts, `pip-audit` yt-dlp. The commit ids are in `third-party.sh`.

| Repo | Verdict | Why |
|---|---|---|
| kajisho5/ffmpeg-skill v4.40.44 | green | MIT, Python stdlib only, no network code, usage log off by default |
| yt-dlp/yt-dlp 2026.12.12 | green | Unlicense, official PyPI wheel, all dependencies hash-locked in `yt-dlp.lock` |
| iart-ai/motion-skills eaa7341 | green | MIT; only the ten skills, not the "local studio" package. ElevenLabs upload only with a key; `seek-shot.sh` runs an unpinned `npx playwright` |
| remotion-dev/skills 4.0.551 | green | official; no licence file in the skills repo, Remotion itself has its own licence (see above) |
| CloudAI-X/threejs-skills 2c55717 | green | MIT, text only. 10 of 18 installed: WebXR, physics, audio, interaction, labels, exporters, asset-pipeline, performance do not help with video |
| heygen-com/hyperframes v0.10.65 | yellow | Apache-2.0; telemetry (opt-out), feedback to a public channel. Was already part of `setup.sh`, now pinned. Left out: `agent-wrapped` (reads the local chat history) and `figma` |
| openai/whisper | not needed | MIT; whisper.cpp already does this job, so not reviewed further |
| AgriciDaniel/claude-shorts | yellow, not installed | MIT; no commit since April 2026, lockfile has 22 known vulnerabilities (1 critical, 15 high), unpinned pip installs |
| kurbaitaev/ghost-editor v0.5.0 | yellow, not installed | MIT; its B-roll check sends frames to Google Gemini, it links a publishing skill for a third-party service (Zernio) into the skills folder |
| LPengYang/MotionClone | not compatible | no licence, needs an NVIDIA GPU and model weights, ships compiled Python files |
