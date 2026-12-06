FROM python:3.12-slim AS icons
WORKDIR /icons
RUN pip install --no-cache-dir "Pillow>=11,<13"
COPY frontend/public/icons/logo.webp ./logo.webp
COPY scripts/build_icons.py ./build_icons.py
RUN python build_icons.py logo.webp /icons/generated

FROM node:22-bookworm-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm install
COPY frontend/ ./
COPY --from=icons /icons/generated/ ./public/icons/
RUN npm run build -- --base=/static/

FROM python:3.12-slim
WORKDIR /app/backend
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
COPY --from=frontend /app/frontend/dist /app/frontend/dist
# Vite emits assets under /static/assets; preserve this directory structure.
RUN mkdir -p /app/backend/staticfiles && cp -r /app/frontend/dist/. /app/backend/staticfiles/ && rm -f /app/backend/staticfiles/index.html
EXPOSE 10000
CMD ["sh", "-c", "python manage.py migrate --noinput && exec daphne -b 0.0.0.0 -p ${PORT:-10000} ludo_backend.asgi:application"]
