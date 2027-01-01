FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
# INSTALL_TRAIN=1 cài thêm Ultralytics để chạy model YOLO, ảnh Docker nặng hơn vài GB.
ARG INSTALL_TRAIN=0
RUN if [ "$INSTALL_TRAIN" = "1" ]; then pip install --no-cache-dir -e ".[app,llm,train]"; else pip install --no-cache-dir -e ".[app,llm]"; fi \
    # Máy chủ không có màn hình, nên dùng bản OpenCV không cần thư viện đồ họa.
    && pip uninstall -y opencv-python && pip install --no-cache-dir "opencv-python-headless>=4.9"
COPY configs ./configs
COPY docs/defects ./docs/defects
COPY docs/handbook ./docs/handbook
COPY backend ./backend
EXPOSE 8000
CMD ["uvicorn", "app.main:create_app", "--factory", "--app-dir", "backend", "--host", "0.0.0.0", "--port", "8000"]
