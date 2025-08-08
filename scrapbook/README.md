# Digital Memory Scrapbook (Flask)

A beautiful, simple web app to celebrate a 60th birthday with an interactive timeline, gallery, and a message wall with audio greetings.

## Features
- Interactive timeline with captions, dates, and optional audio clips
- Gallery with lightbox
- Message wall with moderation, audio uploads (mp3/m4a/wav/aac/ogg)
- Admin panel protected by password

## Quickstart
1. Create and fill environment variables:
   ```bash
   cd /workspace/scrapbook
   cp .env.example .env
   # Edit .env to set SECRET_KEY and ADMIN_PASSWORD
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Initialize database:
   ```bash
   flask --app app:create_app init-db
   ```
4. Run the server:
   ```bash
   flask --app app:create_app run --host 0.0.0.0 --port 5000
   ```

## Adding Content
- Put images in `static/img/` and audio in `static/audio/`.
- Edit `data/timeline.json` and `data/gallery.json` to reference your file paths, e.g. `/static/img/your-photo.jpg`.
- Message audio uploads are stored in `static/audio/uploads/` automatically.

## Admin
- Visit `/admin` to log in with the password from `.env`.
- Approve messages to make them visible on the Message Wall.

## Deploying
- You can run on any server supporting Python. Consider `gunicorn` for production and a reverse proxy like Nginx. Ensure `instance/messages.db` is writable.