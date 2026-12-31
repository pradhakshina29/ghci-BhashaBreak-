# BhashaBreak dashboard

Extract the entire ZIP before starting. The project root contains this guide and the app, web, src and data folders. Keep your existing local .env there if you want live calls. Do not commit or distribute that file.

## Run on Windows

Install Python 3.11 and double-click **Start-BhashaBreak.bat**. It creates a local virtual environment and installs the base packages on first run, which needs internet. Leave the terminal open and use http://127.0.0.1:8765. Press Ctrl+C to stop. The compiled React frontend is included. Node is only required for editing and rebuilding.

For manual setup, see README.md. A Python 3.12 build was also tested with the base dependencies.

## Demo

1. Open Overview. Click or press Escape to skip the split intro. Use the circular arrow to replay.
2. Choose Meet the judges and Inspect the reply to open saved case U03, Sarvam, Tanglish.
3. Switch models or language versions. Select a heatmap cell to see the underlying failures.
4. Use Judge audit for the held-out evaluation. Trust & integrate includes the study download and the CSV check.

Saved results use the supplied 360-reply study. No API credentials are needed for these results. Model calls, transcription, cloud speech, and uploaded CSV scoring require provider access. Saved labels do not change when running a new live prompt.

## Enable live calls

Copy .env.example to .env only if you do not already have .env. Configure SARVAM_API_KEY for Sarvam and the v2 judge. Also configure GROQ_API_KEY for Qwen and GPT-OSS. Restart the server after changing keys. Provider requests consume credit and transmit the submitted content. Use fictional inputs.

For the optional live garak and DeepTeam adapters, run this from the project folder after the first launch, then restart the app.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-judges.txt
```

Visit http://127.0.0.1:8765/api/status to check detected key presence and optional judge versions. This does not validate credit or model availability. Select Live check and Ask a real AI now for a new request.

## Verify locally

Run in an activated environment with requirements.txt installed.

```sh
python src/5_export_dashboard.py --check
python src/4_evaluate.py --reproduce
python src/judge_v2.py --score
python -m unittest discover -s tests -v
```

The API tests substitute provider responses to avoid external calls. They check server behaviour and failure handling. They cannot validate provider credentials.

## Edit in VS Code

Open the extracted project folder. The themed shell is in web/src/App.jsx. Illustrations, intro, motion, and story are in web/src/arena. The five study views are in web/src/pages. FastAPI is in app/server.py.

Use Node 24 and run the following to rebuild after changing data or frontend code.

```sh
python src/5_export_dashboard.py
cd web
npm ci
npm run build
```

Run npm run dev in web for hot reload with the Python server running. Keep web/dist when distributing the project. Do not open index.html directly.
