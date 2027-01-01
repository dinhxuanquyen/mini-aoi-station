const BASE = "/api/labeling";

async function request(path, options) {
  const response = await fetch(BASE + path, options);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : `Máy chủ báo lỗi ${response.status}`);
  }
  return response.json();
}

export const fetchClasses = () => request("/classes");
export const fetchImages = () => request("/images");
export const fetchLabels = (name) => request(`/images/${name}`);
export const saveLabels = (name, boxes, approved) =>
  request(`/images/${name}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ boxes, approved }),
  });
export const imageUrl = (name, kind) => `${BASE}/images/${name}/${kind}.jpg`;
export const exampleUrl = (classId) => `${BASE}/classes/${classId}/example`;
