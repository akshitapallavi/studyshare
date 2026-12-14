# StudyShare – The Luxury Student Library

A full-stack student resource library built with **HTML5, CSS3, JavaScript, Python Flask and SQLite**. No Node.js, npm, React, MySQL or separate database software is required.

## Features

- Student registration, secure password hashing, login, logout and server-side sessions.
- Upload academic resources with title, subject, subtopic, description and comma-separated tags.
- Search across title, subject, subtopic, description, tags and uploader; filter by subject.
- PDF and image previews, plus in-browser text/source previews for supported text formats.
- Download original files with their original filenames.
- SQLite database and tables are created automatically on first run.
- Unique internal upload filenames, extension allow-list, secure filename handling and 25 MB upload limit.
- Responsive dark-wood, cream and gold library-inspired interface.

## Requirements

- Windows 10/11 (or another OS with Python 3.10+)
- Python 3.10 or newer
- VS Code (recommended, not mandatory)

SQLite is included with Python. There is no database server to install.

## Run in VS Code (Windows)

1. Extract `StudyShare-Library.zip`.
2. Open the extracted `StudyShare-Library` folder in VS Code.
3. Open **Terminal → New Terminal**.
4. (Optional but recommended) Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

5. Install the dependencies:

   ```powershell
   py -m pip install -r requirements.txt
   ```

6. Start the application:

   ```powershell
   py app.py
   ```

7. Open **http://127.0.0.1:5000** in your browser and create your student account.

The first run automatically creates `studyshare.db`, the required tables and the `uploads` folder. Keep the terminal running while using the site. Press `Ctrl+C` to stop the server.

## Project structure

```text
StudyShare-Library/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
├── studyshare.db       # created automatically at first run
├── uploads/            # uploaded resources are stored here
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── index.html
│   ├── upload.html
│   ├── note_detail.html
│   ├── text_preview.html
│   └── 404.html
└── static/
    ├── css/style.css
    └── js/app.js
```

## Accepted file formats

PDF, DOC, DOCX, TXT, RTF, PPT, PPTX, XLS, XLSX, CSV, JPG, JPEG, PNG, GIF, WEBP, BMP, PY, JAVA, C, CPP, JS, HTML, CSS, JSON, XML, SQL, ZIP, RAR, 7Z, MP3, WAV, MP4, MD, IPYNB, TEX, ODT, ODS and ODP. Executable extensions are not accepted. Uploads are limited to 25 MB each.

## Preview notes

- PDF files and supported image formats open inline in the browser.
- Plain text, CSV and supported source-code formats show a syntax-neutral text preview (up to 1 MB).
- Office documents, archives, audio/video and other formats remain downloadable; the resource page explains when an inline preview is unavailable.

## Important before deployment

This is a college-project/demo application intended to run locally. Before hosting it publicly:

- Set a long, random `STUDYSHARE_SECRET` environment variable. The built-in development fallback secret is not suitable for production.
- Change `app.run(debug=True)` to a production WSGI server and keep debug mode disabled.
- Add HTTPS, CSRF protection, malware scanning and any institution-specific moderation/retention policies.
- Back up both `studyshare.db` and the `uploads/` directory together.

## Data location

The SQLite database and uploaded files live inside the project folder. Do not delete `studyshare.db` or the `uploads/` folder if you want to retain student accounts and shared materials.


## Cloud deployment (Render + SQLite + persistent disk)

This project can keep SQLite and uploaded files on one Render persistent disk. **A persistent disk requires a paid Render web service.** Render's free web services have an ephemeral filesystem, so SQLite data and uploaded files can disappear after a restart, spin-down, or redeploy. Do not deploy this SQLite version on a free instance if you need data to persist.

1. Create a GitHub repository and upload the project files. Do not upload `studyshare.db`, real student data, passwords, or private uploaded notes. The `.gitignore` file excludes the local database and uploads.
2. In Render, create **New → Web Service** and connect the repository.
3. Set **Build Command** to `pip install -r requirements.txt`.
4. Set **Start Command** to `gunicorn app:app`.
5. Choose a paid web-service plan that supports persistent disks. Add a persistent disk with mount path `/var/data` and an appropriate size.
6. Add environment variables: `STUDYSHARE_DATA_DIR=/var/data`, `STUDYSHARE_SECRET` (a long random secret), and `COOKIE_SECURE=true`. Keep secrets private.
7. Deploy. Open the `onrender.com` URL shown on the service page.

The app creates `/var/data/studyshare.db` and `/var/data/uploads` automatically. Both are inside the persistent disk mount, so they survive ordinary restarts and deploys. A disk is attached to one service instance; this setup is intended for a small demonstration, not a high-scale multi-instance production service. Back up the database and uploads regularly.

### Local use remains unchanged

On your laptop, leave `STUDYSHARE_DATA_DIR` unset and run `py -m pip install -r requirements.txt` followed by `py app.py`. The database and uploads remain in the project folder.
