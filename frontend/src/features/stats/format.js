export const percent = (value) => (value === null ? "chưa đo" : `${(value * 100).toFixed(1).replace(".", ",")}%`);

/** "2027-01-04T09" thành "9 giờ, 04/01". */
export function hourName(hour) {
  const [date, time] = hour.split("T");
  const [, month, day] = date.split("-");
  return `${Number(time)} giờ, ${day}/${month}`;
}

/** Thứ Hai của tuần chứa ngày này, dạng YYYY-MM-DD. */
export function mondayOf(isoDate) {
  const [year, month, day] = isoDate.slice(0, 10).split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  date.setUTCDate(date.getUTCDate() - ((date.getUTCDay() + 6) % 7));
  return date.toISOString().slice(0, 10);
}
