# # Dockerfile

# # Stage 1: Build stage
# FROM python:3.11-slim as builder
# WORKDIR /app

# # Install necessary system libraries for building (if any)
# RUN apt-get update && apt-get install -y --no-install-recommends \
#     build-essential \
#     && rm -rf /var/lib/apt/lists/*

# # Copy requirements file and install dependencies
# COPY requirements.txt .
# RUN pip install --upgrade pip
# RUN pip install --no-cache-dir -r requirements.txt
# RUN pip install --no-cache-dir uvicorn

# # Stage 2: Final image
# FROM python:3.11-slim
# WORKDIR /app

# #COPY --from=builder /usr/local/bin/ /usr/local/bin/

# # Copy only the installed packages from the builder stage
# COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages

# # Copy the application code
# COPY main.py .

# # Define the port Cloud Run expects
# ENV PORT 8080

# # Run the application using Uvicorn (the ASGI server)
# # The format is: uvicorn <module_name>:<fastapi_app_variable> --host 0.0.0.0 --port $PORT
# CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]

FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

# Copy your app
COPY . .

# Cloud Run uses port 8080
ENV PORT=8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
