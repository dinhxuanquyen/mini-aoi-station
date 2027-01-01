import { useEffect, useState } from "react";

import { request } from "../../api/client.js";
import Bi from "../../components/Bi.jsx";
import { defectLabel } from "../../components/boxLabels.js";
import { useTask } from "../../components/hooks.js";
import Verdict from "../../components/Verdict.jsx";
import { vi } from "../../i18n.js";
import { hourName, percent } from "./format.js";
import HourChart from "./HourChart.jsx";
import "./stats.css";
import WeeklyReport from "./WeeklyReport.jsx";

const RANGES = [
  [12, "12 giờ gần nhất"],
  [24, "24 giờ gần nhất"],
  [168, "7 ngày gần nhất"],
];

export default function StatsPage({ defects }) {
  const [hours, setHours] = useState(24);
  const [station, setStation] = useState("");
  const [data, setData] = useState(null);
  const [hour, setHour] = useState(null);
  const [boards, setBoards] = useState([]);
  const { busy, error, run } = useTask();

  const query = (extra) => new URLSearchParams({ ...(station && { station }), ...extra });
  const load = () => run(async () => setData(await request(`/stats?${query({ hours })}`)));
  useEffect(() => {
    load();
  }, [hours, station]);
  useEffect(() => {
    if (!hour) return;
    run(async () => setBoards(await request(`/boards?${query({ hour, limit: 500 })}`)));
  }, [hour, station]);

  if (!data) return <p className="empty">{error ?? "Đang đếm"}</p>;
  const latest = data.hours.at(-1)?.hour;

  return (
    <div className="stats">
      <div className="filters">
        <label>
          Khoảng thời gian
          <select value={hours} onChange={(event) => setHours(Number(event.target.value))}>
            {RANGES.map(([value, name]) => (
              <option key={value} value={value}>{name}</option>
            ))}
          </select>
        </label>
        <label>
          Trạm
          <select value={station} onChange={(event) => setStation(event.target.value)}>
            <option value="">{vi("allStations")}</option>
            {data.stations.map((name) => <option key={name}>{name}</option>)}
          </select>
        </label>
        <button type="button" disabled={busy} onClick={load}>Đếm lại</button>
        {latest && <span className="hint">Giờ giả lập mới nhất: {hourName(latest)}</span>}
      </div>
      {error && <p className="alarm" role="alert">{error}</p>}

      {data.hours.length === 0 ? (
        <p className="empty">
          Chưa có bảng nào. Chạy băng chuyền ở trang Trạm kiểm tra, hoặc chạy nhanh nhiều giờ bằng{" "}
          <code>python scripts/seed_station.py --hours 24</code>.
        </p>
      ) : (
        <div className={`stats-body ${busy ? "is-loading" : ""}`}>
          <section className="sheet wide">
            <h2><Bi k="rateByHour" /></h2>
            <HourChart hours={data.hours} selected={hour} onSelect={setHour} />
            <details>
              <summary>{vi("table")}</summary>
              <HourTable hours={data.hours} />
            </details>
            {hour && (
              <div className="hour-boards">
                <h2>
                  <span className="strong">{hourName(hour)}</span>
                  <span>{boards.length} bảng, bấm vào để mở trong QC</span>
                </h2>
                <ul>
                  {boards.map((board) => (
                    <li key={board.id}>
                      <a href={`#/qc/${board.id}`} className={board.box_count ? "has-boxes" : ""}>
                        {board.serial.slice(-6)} <small>{board.station}</small>{" "}
                        {board.box_count > 0 && <b>{board.box_count} khung</b>}
                        {board.final_verdict && <Verdict value={board.final_verdict} />}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>

          <section className="sheet">
            <h2><Bi k="alerts" /></h2>
            {data.alerts.length === 0 && <p>✓ <Bi k="noAlerts" /></p>}
            <ul className="alert-list">
              {data.alerts.map((item) => (
                <li key={`${item.hour}-${item.station}`}>
                  <button type="button" onClick={() => setHour(item.hour)}>
                    <b>▲ {item.station ?? "Cả dây chuyền"}, {hourName(item.hour)}</b>
                    <span>
                      {item.flagged}/{item.boards} bảng có khung lỗi, bình thường {percent(item.baseline)}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
            <p className="hint">
              Cảnh báo chỉ nói tỷ lệ tăng khác thường. Nó không phân biệt được lỗi thật tăng hay máy báo nhầm tăng.
            </p>
          </section>

          <section className="sheet">
            <h2><Bi k="byType" /></h2>
            <TypeBars types={data.types} defects={defects} />
            <dl className="qc-numbers">
              <div><dt>QC đã xem xong</dt><dd>{data.qc.image_done} ảnh</dd></div>
              <div><dt>Đúng lỗi</dt><dd>{data.qc.confirmed}</dd></div>
              <div><dt>Báo nhầm</dt><dd>{data.qc.false_alarm}</dd></div>
              <div><dt>Bỏ sót</dt><dd>{data.qc.missed}</dd></div>
              <div><dt>Precision theo QC</dt><dd>{percent(data.qc.precision)}</dd></div>
              <div><dt>Recall theo QC</dt><dd>{percent(data.qc.recall)}</dd></div>
            </dl>
            {data.qc.note && <p className="hint">Chưa có precision, recall: {data.qc.note}.</p>}
          </section>

          <WeeklyReport latest={latest} />
        </div>
      )}
    </div>
  );
}

function HourTable({ hours }) {
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Giờ</th><th>Bảng</th><th>Có khung lỗi</th><th>Tỷ lệ</th><th>Giới hạn</th><th>QC xác nhận lỗi</th>
            <th>Thiếu ảnh</th><th>ĐẠT</th><th>LỖI</th><th>CẦN KIỂM TRA</th><th>Chưa quyết định</th>
          </tr>
        </thead>
        <tbody>
          {hours.map((h) => (
            <tr key={h.hour}>
              <th scope="row">{h.alert && "▲ "}{hourName(h.hour)}</th>
              <td>{h.boards}</td><td>{h.flagged}</td><td>{percent(h.rate)}</td>
              <td>{h.limit === null ? "chưa có" : percent(h.limit)}</td><td>{h.confirmed}</td>
              <td>{h.incomplete}</td><td>{h.passed}</td><td>{h.failed}</td><td>{h.review}</td><td>{h.undecided}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function TypeBars({ types, defects }) {
  const known = types.filter((t) => t.class_id || t.qc);
  const most = Math.max(...known.map((t) => t.qc));
  if (most === 0) return <p>QC chưa xác nhận lỗi nào trong khoảng này.</p>;
  return (
    <ul className="type-bars">
      {[...known].sort((a, b) => b.qc - a.qc).map((t) => (
        <li key={t.class_id} title={`QC xác nhận ${t.qc}, máy báo ${t.machine}`}>
          <span>{t.class_id ? defectLabel(t.class_id, defects) : "chưa chọn loại"}</span>
          <i style={{ width: `${(t.qc / most) * 100}%` }} />
          <b>{t.qc}</b>
        </li>
      ))}
    </ul>
  );
}
