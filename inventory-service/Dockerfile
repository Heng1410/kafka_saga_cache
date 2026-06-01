# =========================================================
# BASE IMAGE
# =========================================================

# Use slim version to keep image smaller
# WHY NOT full python image?
# Full image is much larger and slower to build
FROM python:3.11-slim



# =========================================================
# PYTHON SETTINGS
# =========================================================

# Prevent Python from writing .pyc files
# WHY: unnecessary inside containers
ENV PYTHONDONTWRITEBYTECODE=1

# Force Python logs directly to terminal
# WHY: without this, logs may not appear immediately
ENV PYTHONUNBUFFERED=1



# =========================================================
# WORK DIRECTORY
# =========================================================

# Create /app folder inside container
# All future commands run from here
WORKDIR /app



# =========================================================
# SYSTEM PACKAGES
# =========================================================

RUN apt-get update && apt-get install -y \

    # PostgreSQL tools needed for psycopg2
    gcc \
    libpq-dev \
    netcat-openbsd \

    && rm -rf /var/lib/apt/lists/*



# =========================================================
# INSTALL PYTHON DEPENDENCIES
# =========================================================

# Copy requirements FIRST
# WHY: Docker cache optimization
# If code changes but requirements don't,
# Docker reuses cached dependency layer
COPY requirements.txt .



# Install Python packages
RUN pip install --no-cache-dir -r requirements.txt



# =========================================================
# COPY APPLICATION CODE
# =========================================================

# Copy everything into container
COPY app .



# =========================================================
# EXPOSE PORT
# =========================================================

# Document container port
EXPOSE 8002



# =========================================================
# START COMMAND
# =========================================================

CMD ["python", "manage.py", "runserver", "0.0.0.0:8002"]