import { lazy, Suspense, useEffect, useState } from "react";

import { request } from "./api/client.js";
import Bi from "./components/Bi.jsx";
import { useRoute } from "./components/hooks.js";

// Trang mới: thêm một dòng ở đây và tên hai thứ tiếng trong i18n.js.
const PAGES = {
  station: lazy(() => import("./features/station/StationPage.jsx")),
  qc: lazy(() => import("./features/qc/QcPage.jsx")),
  stats: lazy(() => import("./features/stats/StatsPage.jsx")),
  models: lazy(() => import("./features/models/ModelsPage.jsx")),
  labeling: lazy(() => import("./features/labeling/LabelingPage.jsx")),
  datasets: lazy(() => import("./features/datasets/DatasetsPage.jsx")),
  assistant: lazy(() => import("./features/assistant/AssistantPage.jsx")),
};

export default function App() {
  const [page = "station", ...rest] = useRoute();
  const [defects, setDefects] = useState([]);
  const Page = PAGES[page] ?? PAGES.station;

  useEffect(() => {
    let timer;
    const load = () =>
      request("/defects")
        .then(setDefects)
        .catch(() => {
          timer = setTimeout(load, 3000); // backend chưa bật thì thử lại
        });
    load();
    return () => clearTimeout(timer);
  }, []);

  return (
    <div className="shell">
      <header className="topbar">
        <strong>Mini AOI Factory</strong>
        <nav aria-label="Các trang">
          {Object.keys(PAGES).map((name) => (
            <a key={name} href={`#/${name}`} aria-current={page === name ? "page" : undefined}>
              <Bi k={name} />
            </a>
          ))}
        </nav>
        <p>Nhà máy và bảng mạch giả lập</p>
      </header>
      <main>
        <Suspense fallback={<p className="empty">Đang mở trang</p>}>
          <Page defects={defects} route={rest} />
        </Suspense>
      </main>
    </div>
  );
}
