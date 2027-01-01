// Chữ trên màn hình: [tiếng Việt, tiếng Trung giản thể]. Mọi chữ của trạm và QC nằm ở đây để dễ soát lại.

export const TEXT = {
  station: ["Trạm kiểm tra", "检测站"],
  qc: ["QC xác nhận", "质检复判"],
  stats: ["Thống kê", "统计"],
  models: ["Model", "模型"],
  labeling: ["Gán nhãn", "标注"],
  datasets: ["Dữ liệu", "数据"],

  PASS: ["ĐẠT", "合格"],
  FAIL: ["LỖI", "不合格"],
  REVIEW: ["CẦN KIỂM TRA", "待复检"],
  none: ["Chưa có quyết định", "尚未判定"],

  day: ["Ca ngày", "白班"],
  night: ["Ca đêm", "夜班"],

  start: ["Chạy băng chuyền", "启动"],
  pause: ["Dừng băng chuyền", "暂停"],
  step: ["Đưa một bảng vào", "单板送入"],
  running: ["Băng chuyền đang chạy", "运行中"],
  paused: ["Băng chuyền đang dừng", "已暂停"],
  model: ["Cách kiểm tra đang dùng", "当前检测方法"],
  recent: ["Các bảng vừa qua trạm", "最近检测的板"],
  latest: ["Theo bảng mới nhất", "跟随最新"],
  openQc: ["Mở trong QC", "转到质检"],

  thresholds: ["Ngưỡng độ tin cậy", "置信度阈值"],
  reviewFrom: ["Từ mức này: cần kiểm tra", "高于此值：待复检"],
  failFrom: ["Từ mức này: lỗi", "高于此值：不合格"],
  saveThresholds: ["Áp dụng cho bảng tiếp theo", "应用于下一块板"],
  incidents: ["Sự cố giả lập", "模拟故障"],

  boardMap: ["Bản đồ bảng", "板面分布图"],
  missingImages: ["Thiếu ảnh", "缺图"],
  noBoxes: ["Không tìm thấy khung lỗi", "未发现缺陷"],
  bad_image: ["Ảnh hỏng, không mở được", "图像损坏，无法打开"],
  no_template: ["Thiếu ảnh mẫu", "缺少标准图"],
  size_mismatch: ["Ảnh và mẫu khác kích thước", "图像与标准图尺寸不符"],
  unknownType: ["chưa rõ loại", "未分类"],
  picture: ["Ảnh chụp", "实拍图"],
  template: ["Ảnh mẫu", "标准图"],

  waiting: ["Chờ xem", "待复判"],
  reviewed: ["Đã xem", "已复判"],
  all: ["Tất cả", "全部"],
  search: ["Tìm số seri", "查找序列号"],
  confirmed: ["Đúng lỗi", "确认缺陷"],
  false_alarm: ["Báo nhầm", "误报"],
  missed: ["Bỏ sót", "漏检"],
  drawMissed: ["Vẽ khung máy bỏ sót", "补画漏检框"],
  fixBox: ["Vẽ lại khung này", "重画此框"],
  cancel: ["Thôi vẽ", "取消"],
  remove: ["Bỏ xác nhận", "撤销"],
  note: ["Ghi chú", "备注"],
  defectType: ["Loại lỗi", "缺陷类型"],
  imageDone: ["Xem xong ảnh này", "本图复判完成"],
  allStations: ["Tất cả trạm", "全部工位"],
  rateByHour: ["Tỷ lệ bảng có khung lỗi theo giờ", "每小时缺陷板比例"],
  byType: ["Lỗi thật theo loại, QC xác nhận", "按类型统计（质检确认）"],
  alerts: ["Cảnh báo", "报警"],
  noAlerts: ["Không có giờ nào bất thường", "无异常"],
  weekly: ["Báo cáo tuần", "周报"],
  table: ["Xem dạng bảng", "表格"],
  compareModels: ["So các model trên cùng bộ ảnh", "同一图集上的模型对比"],
  byClass: ["So theo từng loại lỗi", "按缺陷类型对比"],
  inUse: ["Đang dùng", "使用中"],
  measure: ["Đo", "评估"],
  measureAgain: ["Đo lại", "重新评估"],
  activate: ["Đưa vào dùng", "启用"],
  rollback: ["Quay về bản trước", "回退到上一版本"],
  modelHistory: ["Lịch sử đổi model", "模型切换记录"],
  wrongImages: ["Ảnh máy làm sai, dùng để train lại", "误判图像（用于再训练）"],
  datasetParts: ["Các tập ảnh", "数据集划分"],
  qualityCheck: ["Kiểm tra chất lượng ảnh", "图像质量检查"],
  badImages: ["Ảnh có vấn đề", "问题图像"],
  duplicates: ["Ảnh trùng hoặc gần giống trong tập này", "本数据集内的重复图像"],
  leaks: ["Ảnh trùng với tập dùng để chấm điểm", "与评估集重复的图像"],
  exportLabels: ["Xuất nhãn", "导出标注"],
  broken: ["Hỏng", "损坏"],
  blank: ["Trơn một màu", "空白"],
  blurry: ["Mờ", "模糊"],
  dark: ["Tối", "过暗"],
  exactCopy: ["Giống hệt", "完全相同"],
  nearCopy: ["Gần giống", "相似"],
  isDone: ["Ảnh này đã xem xong", "本图已完成复判"],
};

export const vi = (key) => TEXT[key]?.[0] ?? key;
export const zh = (key) => TEXT[key]?.[1] ?? "";

export function shortTime(iso) {
  const [date, time] = iso.split("T");
  const [, month, day] = date.split("-");
  return `${time.slice(0, 5)}, ${day}/${month}`;
}
