/** Gọi máy chủ. Lỗi thì ném ra đúng câu máy chủ giải thích, để hiện cho người dùng. */
export async function request(path, method = "GET", body) {
  let response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("Không nối được máy chủ. Kiểm tra backend đã chạy chưa");
  }
  if (response.status === 204) return null;
  if (response.ok && response.headers.get("content-type")?.startsWith("text/")) return response.text();
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(explain(data?.detail) ?? `Máy chủ báo lỗi ${response.status}`);
  return data;
}

function explain(detail) {
  if (typeof detail === "string") return detail;
  // Lỗi kiểm tra dữ liệu của FastAPI là một danh sách.
  if (Array.isArray(detail)) return detail.map((d) => d.msg.replace("Value error, ", "")).join(". ");
  return undefined;
}

export const pictureUrl = (imageId) => `/api/images/${imageId}/picture`;
export const referenceUrl = (imageId) => `/api/images/${imageId}/reference`;
