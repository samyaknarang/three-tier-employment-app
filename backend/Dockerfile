FROM python:3.12-slim
WORKDIR /app
COPY requirments.txt .
RUN pip install --no-cache-dir -r requirments.txt
COPY app.py .
RUN groupadd --system app && \
    useradd --system --gid app --create-home app  
USER app   
EXPOSE 5001
CMD ["gunicorn", "--bind", "0.0.0.0:5001", "--workers", "2", "--access-logfile", "-", "--error-logfile", "-", "app:app"]