import { pictureUrl } from "../api/client.js";
import { vi } from "../i18n.js";

function describe(image) {
  if (image.problem) return vi(image.problem);
  const parts = [];
  if (image.box_count) parts.push(`${image.box_count} khung`);
  if (image.missed_count) parts.push(`${image.missed_count} bỏ sót`);
  if (image.done) parts.push("đã xem");
  return parts.join(", ") || vi("noBoxes");
}

/** Lưới các ảnh nhỏ theo đúng vị trí trên bảng. Ô trống là ảnh bị thiếu. */
export default function BoardMap({ board, selected, onSelect }) {
  const byCell = new Map(board.images.map((image) => [`${image.row}-${image.col}`, image]));
  const cells = [];
  for (let row = 0; row < board.rows; row += 1) {
    for (let col = 0; col < board.cols; col += 1) {
      const image = byCell.get(`${row}-${col}`);
      const place = `Hàng ${row + 1}, cột ${col + 1}`;
      if (!image) {
        cells.push(
          <div key={`${row}-${col}`} className="tile is-missing" title={`${place}: thiếu ảnh`}>
            {vi("missingImages")}
          </div>,
        );
        continue;
      }
      const count = image.box_count + image.missed_count;
      const state = image.problem ? "is-problem" : count ? "has-boxes" : "";
      cells.push(
        <button
          key={image.id}
          type="button"
          className={`tile ${state} ${image.done ? "is-done" : ""}`}
          aria-pressed={image.id === selected}
          aria-label={`${place}: ${describe(image)}`}
          title={`${place}: ${describe(image)}`}
          onClick={() => onSelect(image.id)}
        >
          {image.problem !== "bad_image" && <img src={pictureUrl(image.id)} alt="" />}
          {(image.problem || count > 0) && <b>{image.problem ? "!" : count}</b>}
          {image.done && <em aria-hidden="true">✓</em>}
        </button>,
      );
    }
  }
  return (
    <div className="board-map" style={{ gridTemplateColumns: `repeat(${board.cols}, 1fr)` }}>
      {cells}
    </div>
  );
}
