# Use an official Python runtime as a parent image
FROM python:3.11-slim

# Set the working directory in the container
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install OpenClaw core packages
RUN pip install --no-cache-dir \
    agentlightning \
    fastapi \
    uvicorn \
    aiohttp \
    requests \
    python-dotenv \
    pydantic

# Install ClawHub CLI for skill management and OpenClaw CLI
RUN curl -fsSL https://deb.nodesource.com/setup_20.x | bash - \
    && apt-get install -y nodejs \
    && npm install -g clawhub openclaw@latest

# Install ClawRouter plugin (pre-install to bake into image)
# We use a dummy init to create the directory structure first if needed
RUN mkdir -p /root/.openclaw && \
    npm install -g @blockrun/clawrouter --unsafe-perm=true || echo "Plugin install will happen at runtime if this fails"

# Copy the current directory contents into the container at /app
COPY . /app

# Create directory for skills
RUN mkdir -p /app/.agent/skills

# Expose the Lightning Store port
EXPOSE 45993

# Run the Windows-compatible runner (modified for container pathing)
CMD ["python", "run_store_server.py"]
