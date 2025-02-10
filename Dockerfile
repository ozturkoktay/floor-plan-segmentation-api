FROM python:3.10.0-slim

# Copy local directory to /app in container
COPY . /app/

# Change WORKDIR
WORKDIR /app

RUN pip install --upgrade pip

# Install Poppler utils for PDF processing
RUN apt-get update && apt-get install -y poppler-utils libgl1 libglib2.0-0

# Install dependencies
RUN pip install -r requirements.txt

# Expose port and run the application when the container is started
EXPOSE 5000

# Define the command to run your application
CMD ["python", "app.py"]