import { useCallback, useEffect, useRef, useState } from "react";

/** Đường dẫn sau dấu #, ví dụ #/qc/12/34 thành ["qc", "12", "34"]. Tải lại trang vẫn ở đúng chỗ. */
export function useRoute() {
  const read = () => window.location.hash.replace(/^#\/?/, "").split("/").filter(Boolean);
  const [route, setRoute] = useState(read);
  useEffect(() => {
    const update = () => setRoute(read());
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  return route;
}

export const go = (...parts) => {
  window.location.hash = `#/${parts.join("/")}`;
};

/** Gọi load ngay và lặp lại mỗi vài giây. Lần gọi sau chờ lần trước xong, nên máy chủ chậm cũng không bị dồn. */
export function usePolling(load, seconds) {
  const latest = useRef(load);
  latest.current = load;
  useEffect(() => {
    let timer;
    let stopped = false;
    const tick = async () => {
      await latest.current();
      if (!stopped) timer = setTimeout(tick, seconds * 1000);
    };
    tick();
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [seconds]);
}

/** Chạy việc có gọi máy chủ, giữ lại câu báo lỗi gần nhất. */
export function useTask() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const run = useCallback(async (work) => {
    setBusy(true);
    try {
      const result = await work();
      setError(null);
      return result;
    } catch (problem) {
      setError(problem.message);
      return undefined;
    } finally {
      setBusy(false);
    }
  }, []);
  return { busy, error, run, setError };
}
