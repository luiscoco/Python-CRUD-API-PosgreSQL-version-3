# Use official lightweight Python image
FROM python:3.10-slim

# Set the working directory
WORKDIR /app

# Upgrade pip and install requirements
COPY src/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY src/ /app/src/

# Set environment variables for observability and python
ENV PORT=8000
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Expose port
EXPOSE $PORT

# Run FastAPI server
CMD uvicorn src.main:app --host 0.0.0.0 --port $PORT
