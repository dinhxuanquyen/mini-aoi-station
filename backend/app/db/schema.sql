-- Kết quả của máy (inspections, detections) và của QC (qc_reviews) nằm ở bảng riêng.
-- Không dòng nào của máy bị sửa sau khi QC xem, nên luôn truy lại được máy đã nói gì.

CREATE TABLE IF NOT EXISTS model_versions (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    method TEXT NOT NULL CHECK (method IN ('b1', 'b2')),
    weights_file TEXT,            -- tên file trong models/, B1 thì để trống
    weights_sha256 TEXT,          -- phát hiện file trọng số bị thay ruột
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS model_activations (  -- dòng mới nhất là model đang dùng
    id INTEGER PRIMARY KEY,
    model_version_id INTEGER NOT NULL REFERENCES model_versions (id),
    reason TEXT NOT NULL,
    activated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS model_evaluations (
    id INTEGER PRIMARY KEY,
    model_version_id INTEGER NOT NULL REFERENCES model_versions (id),
    dataset TEXT NOT NULL,        -- tập ảnh và ngưỡng đã dùng, hai model chỉ so được khi trùng nhau
    result TEXT NOT NULL,         -- JSON
    evaluated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS boards (
    id INTEGER PRIMARY KEY,
    serial TEXT NOT NULL UNIQUE,
    station TEXT NOT NULL,
    shift TEXT NOT NULL CHECK (shift IN ('day', 'night')),
    captured_at TEXT NOT NULL,    -- giờ giả lập
    rows INTEGER NOT NULL,
    cols INTEGER NOT NULL,
    expected_images INTEGER NOT NULL,
    machine_verdict TEXT,         -- NULL: chưa có quyết định
    final_verdict TEXT,           -- bằng machine_verdict cho đến khi QC xem
    verdict_note TEXT
);
CREATE INDEX IF NOT EXISTS boards_time ON boards (captured_at);

CREATE TABLE IF NOT EXISTS board_images (
    id INTEGER PRIMARY KEY,
    board_id INTEGER NOT NULL REFERENCES boards (id),
    row INTEGER NOT NULL,
    col INTEGER NOT NULL,
    file TEXT NOT NULL,           -- đường dẫn tính từ thư mục trạm
    template TEXT,                -- đường dẫn tính từ thư mục DeepPCB, NULL là không có mẫu
    source_name TEXT NOT NULL,    -- ảnh DeepPCB gốc
    sim_has_defect INTEGER NOT NULL,  -- sự thật của phần giả lập, máy không đọc cột này
    UNIQUE (board_id, row, col)
);

CREATE TABLE IF NOT EXISTS inspections (
    id INTEGER PRIMARY KEY,
    image_id INTEGER NOT NULL REFERENCES board_images (id),
    model_version_id INTEGER NOT NULL REFERENCES model_versions (id),
    review_from REAL NOT NULL,    -- ngưỡng lúc kiểm tra, đổi ngưỡng sau này không làm đổi dòng cũ
    fail_from REAL NOT NULL,
    verdict TEXT,
    problem TEXT CHECK (problem IN ('bad_image', 'no_template', 'size_mismatch')),  -- không soi được
    note TEXT,                    -- vì sao chưa có quyết định
    brightness REAL,              -- độ sáng trung bình của ảnh, từ 0 đến 255
    duration_ms REAL,
    inspected_at TEXT NOT NULL    -- giờ thật
);
CREATE INDEX IF NOT EXISTS inspections_image ON inspections (image_id);

CREATE TABLE IF NOT EXISTS detections (
    id INTEGER PRIMARY KEY,
    inspection_id INTEGER NOT NULL REFERENCES inspections (id),
    x1 INTEGER NOT NULL, y1 INTEGER NOT NULL, x2 INTEGER NOT NULL, y2 INTEGER NOT NULL,
    class_id INTEGER NOT NULL,    -- 0: máy không biết loại
    confidence REAL               -- NULL: máy không tự chấm điểm
);
CREATE INDEX IF NOT EXISTS detections_inspection ON detections (inspection_id);

CREATE TABLE IF NOT EXISTS qc_reviews (  -- chỉ thêm dòng; đổi ý thì dòng cũ được ghi voided_at
    id INTEGER PRIMARY KEY,
    image_id INTEGER NOT NULL REFERENCES board_images (id),
    detection_id INTEGER REFERENCES detections (id),
    action TEXT NOT NULL CHECK (action IN ('confirmed', 'false_alarm', 'missed', 'image_done')),
    x1 INTEGER, y1 INTEGER, x2 INTEGER, y2 INTEGER,
    class_id INTEGER,             -- loại lỗi do QC chọn, 0 là chưa chọn
    note TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    voided_at TEXT
);
CREATE INDEX IF NOT EXISTS qc_reviews_image ON qc_reviews (image_id);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL           -- JSON
);

-- Khung được tính đến với ngưỡng đã lưu lúc kiểm tra.
CREATE VIEW IF NOT EXISTS counted_detections AS
SELECT d.*, i.image_id
FROM detections d JOIN inspections i ON i.id = d.inspection_id
WHERE d.confidence IS NULL OR d.confidence >= i.review_from;
