import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type Status = "checking" | "online" | "offline";
function App() {
  const [status, setStatus] = useState<Status>("checking");
  async function check() {
    setStatus("checking");
    try {
      const response = await fetch("/healthz", { signal: AbortSignal.timeout(5000) });
      const data = await response.json();
      setStatus(response.ok && data.status === "ok" ? "online" : "offline");
    } catch { setStatus("offline"); }
  }
  useEffect(() => { void check(); }, []);
  return (
    <main>
      <header><span className="brand">twiggy<span> genie</span></span><span className="tag">Development</span></header>
      <section className="panel">
        <p className="eyebrow">PHASE 2</p>
        <h1>Project foundation</h1>
        <p>Verify the web application can reach the commerce backend.</p>
        <div className="status" role="status"><span className={`dot ${status}`}></span>Backend: {status}</div>
        <button onClick={() => void check()} disabled={status === "checking"}>Check connection</button>
        <p className="note">Food ordering, user accounts and live carts are not implemented yet.</p>
      </section>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
