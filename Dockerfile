ARG BUILD_FROM

# Stage 1: Build frontend in a Node.js image
FROM node:20-alpine AS frontend-builder

WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm install --legacy-peer-deps
COPY frontend ./
RUN npm run build

# Stage 2: Final image with backend
FROM ${BUILD_FROM}

# Install system dependencies
RUN apk add --no-cache \
    python3 \
    py3-pip \
    git \
    git-lfs \
    openssh-client \
    mesa-gl \
    mesa-gles \
    && rm -rf /var/cache/apk/*

# Set up working directory
WORKDIR /app

# Copy built frontend from builder stage
COPY --from=frontend-builder /build/frontend/dist /app/frontend/dist

# Install backend
WORKDIR /app
COPY backend/requirements.txt /app/requirements.txt
RUN pip3 install --no-cache-dir -r requirements.txt

COPY backend/app /app/app

# Frontend dist already exists at /app/frontend/dist from previous steps - keep it!

# Environment variables
# Note: /data and /share will be mounted at runtime by Home Assistant, not available during build
# /data is dedicated add-on storage (persistent across rebuilds)
# /share is shared storage (can be accessed by other add-ons)
ENV PYTHONUNBUFFERED=1
ENV DATABASE_URL="sqlite:////data/printlib.db"
ENV DATA_DIR="/data"
ENV REPOS_DIR="/share/printlib/repos"
ENV CACHE_DIR="/data/cache"

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python3 -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Run server
CMD ["python3", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
