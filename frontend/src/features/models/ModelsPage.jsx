import { useEffect, useState } from "react";

import { request } from "../../api/client.js";
import Bi from "../../components/Bi.jsx";
import { defectLabel } from "../../components/boxLabels.js";
import { useTask } from "../../components/hooks.js";
import { localTime, score, whyNotComparable } from "./compare.js";
import "../stats/stats.css";
import "./models.css";

export default function ModelsPage({ defects }) {
  const [data, setData] = useState(null);
  const [images, setImages] = useState([]);
  const [chosenId, setChosenId] = useState(null);
  const [measuring, setMeasuring] = useState(null);
  const { busy, error, run } = useTask();

  const load = async () => {
    const [models, wrong] = await Promise.all([request("/models"), request("/retrain/images")]);
    setData(models);
    setImages(wrong);
  };
  useEffect(() => {
    run(load);
  }, []);

  if (!data) return <p className="empty">{error ?? "Đang đọc danh sách model"}</p>;

  const active = data.versions.find((m) => m.id === data.active_id);
  const others = data.versions.filter((m) => m.id !== active.id);
  const chosen = others.find((m) => m.id === chosenId) ?? others.at(-1);

  const measure = (model) =>
    run(async () => {
      setMeasuring(model.id);
      try {
        await request(`/models/${model.id}/evaluate`, "POST");
        await load();
      } finally {
        setMeasuring(null);
      }
    });
  const change = (path, reason) =>
    run(async () => {
      await request(path, "POST", { reason });
      await load();
      return true;
    });

  return (
    <div className="stats">
      {error && <p className="alarm" role="alert">{error}</p>}

      <section className="sheet">
        <h2><Bi k="compareModels" /></h2>
        <div className="table-scroll">
          <table className="model-table">
            <thead>
              <tr>
                <th>Model</th><th>Precision</th><th>Recall</th><th>Nhãn không khung nào chạm</th>
                <th>Khung không chạm nhãn nào</th><th>Ảnh lỗi bắt được</th><th>Ảnh tốt bị báo</th><th>Thời gian mỗi ảnh</th><th>Đo lúc</th><th />
              </tr>
            </thead>
            <tbody>
              {data.versions.map((m) => (
                <ModelRow
                  key={m.id}
                  model={m}
                  isActive={m.id === active.id}
                  measuring={measuring === m.id}
                  disabled={busy}
                  onMeasure={() => measure(m)}
                />
              ))}
            </tbody>
          </table>
        </div>
        <p className="hint">
          Đo trên ảnh val không chạy qua trạm. “Chạm” chỉ cần hai khung chồng lên nhau một chút, còn precision và recall đòi hai
          khung trùng nhau nhiều hơn và đúng loại. B1 không biết loại lỗi nên chỉ được chấm vị trí.
        </p>
        <p className="hint">
          Khi so, xem model chọn epoch tốt nhất trên ảnh nào. Model đã chọn epoch trên chính ảnh val thì điểm ở bảng này hơi đẹp
          hơn thực tế. Điểm trên tập test mới là điểm công bằng.
        </p>
      </section>

      <div className="stats-body">
        <section className="sheet">
          <h2><Bi k="activate" /></h2>
          {chosen ? (
            <>
              <label className="field">
                Model muốn dùng
                <select value={chosen.id} onChange={(event) => setChosenId(Number(event.target.value))}>
                  {others.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
                </select>
              </label>
              <ReasonForm
                label="activate"
                disabled={busy || !chosen.evaluation}
                onSubmit={(reason) => change(`/models/${chosen.id}/activate`, reason)}
              />
              {!chosen.evaluation && <p className="hint">Phải đo model này trước khi đưa vào dùng.</p>}
            </>
          ) : (
            <p>
              Mới có một cách kiểm tra. Train xong một model thì file nằm trong <code>models/</code> và tự hiện ở đây.
            </p>
          )}
          {data.previous && (
            <div className="rollback">
              <p>Bản dùng ngay trước đây: <b>{data.previous.name}</b></p>
              <ReasonForm label="rollback" disabled={busy} onSubmit={(reason) => change("/models/rollback", reason)} />
            </div>
          )}
          <p className="hint">Chỉ áp dụng cho bảng vào sau. Bảng cũ giữ nguyên kết quả và tên model đã kiểm tra nó.</p>
        </section>

        <section className="sheet">
          <h2><Bi k="modelHistory" /></h2>
          <ol className="model-history">
            {data.history.map((h) => (
              <li key={h.id}>
                <b>{h.name}</b> <span>{h.reason}</span> <small>{localTime(h.activated_at)}</small>
              </li>
            ))}
          </ol>
        </section>

        {chosen && <ClassTable current={active} next={chosen} defects={defects} />}
        <WrongImages images={images} />
      </div>
    </div>
  );
}

function ModelRow({ model, isActive, measuring, disabled, onMeasure }) {
  const e = model.evaluation;
  return (
    <tr>
      <th scope="row">
        {model.name} {isActive && <span className="in-use"><Bi k="inUse" /></span>}
        <small>{model.note}</small>
      </th>
      {e ? (
        <>
          <td>{score(e.precision)}</td><td>{score(e.recall)}</td>
          <td>{e.untouched_labels}/{e.labels}</td><td>{e.extra_boxes}/{e.found}</td>
          <td>{e.bad_images_caught}/{e.bad_images}</td><td>{e.good_images_flagged}/{e.good_images}</td><td>{e.median_ms} ms</td>
          <td>{localTime(e.evaluated_at)}<small>ngưỡng {e.min_confidence}</small></td>
        </>
      ) : (
        <td colSpan="8" className="not-measured">chưa đo</td>
      )}
      <td>
        <button type="button" disabled={disabled} onClick={onMeasure}>
          {measuring ? "Đang đo, có thể mất vài phút" : <Bi k={e ? "measureAgain" : "measure"} />}
        </button>
      </td>
    </tr>
  );
}

function ReasonForm({ label, disabled, onSubmit }) {
  const [reason, setReason] = useState("");
  const submit = async (event) => {
    event.preventDefault();
    if (await onSubmit(reason)) setReason("");
  };
  return (
    <form className="reason" onSubmit={submit}>
      <label className="field">
        Lý do (ít nhất 5 chữ cái)
        <input value={reason} minLength="5" maxLength="500" required onChange={(event) => setReason(event.target.value)} />
      </label>
      <button type="submit" disabled={disabled}><Bi k={label} /></button>
    </form>
  );
}

function ClassTable({ current, next, defects }) {
  const problem = whyNotComparable(current.evaluation, next.evaluation);
  return (
    <section className="sheet">
      <h2><Bi k="byClass" /></h2>
      {problem ? (
        <p>{problem}</p>
      ) : (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th rowSpan="2">Loại lỗi</th><th rowSpan="2">Số nhãn</th>
                <th colSpan="2">Recall</th><th colSpan="2">Nhãn không khung nào chạm</th>
              </tr>
              <tr><th>{current.name}</th><th>{next.name}</th><th>{current.name}</th><th>{next.name}</th></tr>
            </thead>
            <tbody>
              {Object.entries(current.evaluation.classes).map(([id, old]) => {
                const fresh = next.evaluation.classes[id];
                return (
                  <tr key={id}>
                    <th scope="row">{defectLabel(Number(id), defects)}</th>
                    <td>{old.labels}</td><td>{score(old.recall)}</td><td>{score(fresh.recall)}</td>
                    <td>{old.untouched}</td><td>{fresh.untouched}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function WrongImages({ images }) {
  const ready = images.filter((i) => i.ready).length;
  return (
    <section className="sheet">
      <h2><Bi k="wrongImages" /></h2>
      {images.length === 0 ? (
        <p>Chưa có ảnh nào. Ảnh hiện ở đây khi QC xem xong và thấy máy báo nhầm, bỏ sót hoặc nói sai loại.</p>
      ) : (
        <>
          <p>{ready}/{images.length} ảnh đã đủ nhãn để train lại.</p>
          <ul className="wrong-images">
            {images.map((i) => (
              <li key={i.id}>
                <a href={`#/qc/${i.board_id}/${i.id}`}>{i.serial.slice(-6)}, hàng {i.row + 1} cột {i.col + 1}</a>
                <span>{describe(i)}</span>
                {!i.ready && <b>Còn {i.without_type} khung chưa chọn loại</b>}
              </li>
            ))}
          </ul>
          <p>Ghép ảnh và train lại, chạy trong thư mục dự án:</p>
          <pre>{`python scripts/build_retrain_set.py --name vong1
python scripts/train_yolo.py --name v2 --data data/retrain/vong1/data.yaml`}</pre>
        </>
      )}
    </section>
  );
}

const describe = (i) =>
  [
    [i.false_alarms, "báo nhầm"],
    [i.missed, "bỏ sót"],
    [i.wrong_type, "sai loại"],
  ]
    .filter(([count]) => count > 0)
    .map(([count, name]) => `${count} ${name}`)
    .join(", ");
