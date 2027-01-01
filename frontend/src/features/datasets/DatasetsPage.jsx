import { useEffect, useState } from "react";

import { request } from "../../api/client.js";
import Bi from "../../components/Bi.jsx";
import { defectLabel } from "../../components/boxLabels.js";
import { useTask } from "../../components/hooks.js";
import "../stats/stats.css";
import "./datasets.css";
import { countProblems, summary } from "./summary.js";

const imageUrl = (source, name) =>
  `/api/datasets/${encodeURIComponent(source)}/images/${name.split("/").map(encodeURIComponent).join("/")}`;

export default function DatasetsPage({ defects }) {
  const [data, setData] = useState(null);
  const [source, setSource] = useState("");
  const [result, setResult] = useState(null); // { source, ...báo cáo }
  const { busy, error, run } = useTask();

  useEffect(() => {
    run(async () => {
      const overview = await request("/datasets");
      setData(overview);
      setSource(overview.lots.at(-1) ?? "train");
    });
  }, []);

  if (!data) return <p className="empty">{error ?? "Đang đọc dữ liệu"}</p>;

  const check = (event) => {
    event.preventDefault();
    run(async () => setResult({ source, ...(await request(`/datasets/${encodeURIComponent(source)}/quality`)) }));
  };

  return (
    <div className="stats">
      {error && <p className="alarm" role="alert">{error}</p>}
      <section className="sheet">
        <h2><Bi k="qualityCheck" /></h2>
        <form className="filters" onSubmit={check}>
          <label>
            Tập ảnh
            <select value={source} onChange={(event) => setSource(event.target.value)}>
              {data.lots.length > 0 && (
                <optgroup label="Lô mới nhận">
                  {data.lots.map((name) => <option key={name}>{name}</option>)}
                </optgroup>
              )}
              <optgroup label="DeepPCB">
                {data.parts.map((part) => <option key={part.name}>{part.name}</option>)}
              </optgroup>
            </select>
          </label>
          <button type="submit" className="primary" disabled={busy}>{busy ? "Đang kiểm tra" : "Kiểm tra"}</button>
          <span className="hint">Chỉ báo, không xóa hay sửa ảnh. Tập 800 ảnh mất khoảng 10 giây.</span>
        </form>
        {data.lots.length === 0 && (
          <p className="hint">Muốn kiểm tra ảnh của mình: chép vào <code>data/incoming/tên-lô/</code> rồi tải lại trang.</p>
        )}
        {result && <Result result={result} />}
      </section>

      <div className="stats-body">
        <Parts parts={data.parts} defects={defects} />
        <Export yoloReady={data.yolo_ready} parts={data.parts} />
      </div>
    </div>
  );
}

function Result({ result }) {
  const counts = countProblems(result.flagged);
  return (
    <div className="quality" aria-live="polite">
      <p className="strong">{result.source}: {summary(result)}</p>
      {result.overlap.length > 0 && (
        <>
          <h2><Bi k="leaks" /></h2>
          <p className="caution">
            Đem các ảnh này vào train thì model được xem trước đề thi, điểm cao lên mà không giỏi hơn.
          </p>
          <PairList pairs={result.overlap} left={result.source} />
        </>
      )}
      {result.flagged.length > 0 && (
        <>
          <h2>
            <Bi k="badImages" />
            <span>{counts.map(([problem, count]) => <b key={problem}><Bi k={problem} />: {count} </b>)}</span>
          </h2>
          <ul className="photo-list">
            {result.flagged.map((image) => (
              <li key={image.name}>
                {image.problems.includes("broken") ? (
                  <span className="no-photo">Không mở được</span>
                ) : (
                  <Photo source={result.source} name={image.name} />
                )}
                <b>{image.name}</b>
                <span>{image.problems.map((problem) => <Bi key={problem} k={problem} />)}</span>
                {image.brightness !== null && (
                  <small>nét {image.sharpness ?? "không đo được"}, sáng {image.brightness}</small>
                )}
              </li>
            ))}
          </ul>
          <p className="hint">
            Báo mờ khi độ nét dưới {result.limits.min_sharpness}, báo tối khi độ sáng dưới {result.limits.min_brightness}.
          </p>
        </>
      )}
      {result.pairs.length > 0 && (
        <>
          <h2><Bi k="duplicates" /></h2>
          <p className="hint">Gần giống chưa chắc là thừa: hai bảng cùng loại có thể mang lỗi khác nhau. Mở ra xem rồi mới bỏ.</p>
          <PairList pairs={result.pairs} left={result.source} />
        </>
      )}
    </div>
  );
}

function PairList({ pairs, left }) {
  return (
    <ul className="photo-pairs">
      {pairs.map((pair) => (
        <li key={`${pair.with ?? ""}${pair.first}|${pair.second}`}>
          <Photo source={left} name={pair.first} />
          <Photo source={pair.with ?? left} name={pair.second} />
          <b>{pair.first}</b>
          <b>{pair.with && `${pair.with}: `}{pair.second}</b>
          <span>{pair.exact ? <Bi k="exactCopy" /> : <><Bi k="nearCopy" /> {pair.similarity.toFixed(3)}</>}</span>
        </li>
      ))}
    </ul>
  );
}

const Photo = ({ source, name }) => (
  <a href={imageUrl(source, name)} target="_blank" rel="noreferrer">
    <img src={imageUrl(source, name)} alt={`Ảnh ${name}`} loading="lazy" />
  </a>
);

function Parts({ parts, defects }) {
  const classes = Object.keys(parts[0].classes);
  return (
    <section className="sheet">
      <h2><Bi k="datasetParts" /></h2>
      <div className="table-scroll">
        <table>
          <thead><tr><th />{parts.map((p) => <th key={p.name}>{p.name}</th>)}</tr></thead>
          <tbody>
            <tr><th scope="row">Ảnh</th>{parts.map((p) => <td key={p.name}>{p.images}</td>)}</tr>
            <tr><th scope="row">Khung lỗi</th>{parts.map((p) => <td key={p.name}>{p.boxes}</td>)}</tr>
            {classes.map((id) => (
              <tr key={id}>
                <th scope="row">{defectLabel(Number(id), defects)}</th>
                {parts.map((p) => <td key={p.name}>{p.classes[id] ?? 0}</td>)}
              </tr>
            ))}
            <tr><th scope="row">Nhóm bảng mạch</th>{parts.map((p) => <td key={p.name}>{p.groups.length}</td>)}</tr>
          </tbody>
        </table>
      </div>
      <p className="hint">
        Chia train và val theo nhóm bảng mạch, không chia ngẫu nhiên từng ảnh. Tập test theo cách chia gốc của DeepPCB và chỉ
        chấm một lần cuối.
      </p>
    </section>
  );
}

function Export({ yoloReady, parts }) {
  return (
    <section className="sheet">
      <h2><Bi k="exportLabels" /></h2>
      <p>COCO, một file JSON cho cả tập:</p>
      <ul className="downloads">
        {parts.map((p) => <li key={p.name}><a href={`/api/datasets/${p.name}/coco`} download>instances_{p.name}.json</a></li>)}
      </ul>
      <p>YOLO, mỗi ảnh một file:</p>
      {yoloReady ? (
        <pre>python scripts/prepare_yolo.py</pre>
      ) : (
        <p className="caution">
          Chưa xuất được: <code>src/aoi/data/yolo_format.py</code> chưa viết hoặc còn lỗi. Chấm bài bằng{" "}
          <code>pytest tests/exercises/test_yolo_format.py</code>.
        </p>
      )}
      <p>Nhãn tự vẽ ở trang Gán nhãn, chỉ ảnh đã duyệt:</p>
      <pre>python scripts/export_labels.py --format coco --labels mine</pre>
    </section>
  );
}
