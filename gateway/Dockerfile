FROM python:3.12-slim

ARG INSTALL_PLAYWRIGHT_CHROME=false

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN playwright install chromium && playwright install-deps chromium \
 && if [ "$INSTALL_PLAYWRIGHT_CHROME" = "true" ]; then \
      playwright install chrome || true; \
      playwright install-deps chrome || true; \
    fi
COPY install_chrome.sh /tmp/install_chrome.sh
RUN if [ "$INSTALL_PLAYWRIGHT_CHROME" = "true" ]; then sh /tmp/install_chrome.sh; fi

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5000"]
