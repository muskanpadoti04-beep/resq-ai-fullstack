import React, { useEffect, useState } from "react";
import { SectionTitle, RiskPill } from "./Common.jsx";
import { getMlForecast, getMlModelInfo } from "../api/client.js";

const pct = (p) => `${Math.round(p * 100)}%`;

// Observed risk (rule engine, what the sensors say NOW) and ML forecast (what may happen in the
// next N minutes) are deliberately shown as two separate things.
export default function ForecastPanel({ refreshKey, onSelectRoom }) {
  const [forecasts, setForecasts] = useState(null);
  const [info, setInfo] = useState(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let off = false;
    getMlForecast()
      .then((d) => { if (!off) { setForecasts(d.forecasts); setFailed(false); } })
      .catch(() => { if (!off) setFailed(true); });
    return () => { off = true; };
  }, [refreshKey]);

  useEffect(() => {
    getMlModelInfo().then(setInfo).catch(() => {});
  }, []);

  const rows = (forecasts || []).filter((f) => f.available).slice(0, 5);
  const unavailable = (forecasts || []).filter((f) => !f.available).length;
  const ew = info?.test_metrics?.early_warning;

  return (
    <div className="glass-panel" style={{ padding: "14px 16px" }} data-testid="forecast-panel">
      <SectionTitle>ML Forecast · next {info?.horizon_minutes ?? 10} min</SectionTitle>
      <div style={{ fontSize: 11, color: "var(--text-muted)", margin: "-4px 0 6px" }}>
        Experimental · trained on simulated data{info?.model_version ? ` · ${info.model_version}` : ""}. Observed risk = rule engine, unchanged.
      </div>

      {failed && <div style={{ fontSize: 12, color: "#ffb020" }}>Forecast unavailable (backend did not return one).</div>}
      {!forecasts && !failed && <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Loading forecast...</div>}

      {rows.map((f) => {
        const alreadyHigh = f.observed_score > 60;
        const newWarning = f.flagged && !alreadyHigh;
        const tip = [
          alreadyHigh ? `Already ${f.observed_risk_level} now` : f.flagged ? `May reach High Risk within ${f.horizon_minutes} min` : "No escalation expected",
          f.trend_available === false ? "No recent trend data - less reliable" : null,
        ].filter(Boolean).join(" · ");
        return (
          <div key={f.room_id} onClick={() => onSelectRoom && onSelectRoom(f.room_id)} title={tip}
            style={{ cursor: "pointer", display: "flex", alignItems: "center", gap: 8, padding: "6px 0", borderTop: "1px solid rgba(255,255,255,0.05)" }}>
            <strong style={{ fontSize: 12.5, width: 52, flexShrink: 0 }}>{f.room_id}</strong>
            <RiskPill level={f.observed_risk_level} />
            <div style={{ flex: 1, minWidth: 40, height: 6, borderRadius: 3, background: "rgba(255,255,255,0.08)", overflow: "hidden" }}>
              <div style={{ width: pct(f.probability), height: "100%", background: f.flagged ? "#ff3b30" : "#20c8ff" }} />
            </div>
            <span style={{ fontSize: 12, fontWeight: 700, width: 38, textAlign: "right", flexShrink: 0, color: f.flagged ? "#ff3b30" : undefined }}>
              {pct(f.probability)}
            </span>
            <span style={{ width: 28, flexShrink: 0, fontSize: 11, textAlign: "left", color: newWarning ? "#ff3b30" : "var(--text-muted)" }}>
              {newWarning ? "⚠" : ""}{f.trend_available === false ? "~" : ""}
            </span>
          </div>
        );
      })}

      {forecasts && rows.length === 0 && !failed && (
        <div style={{ fontSize: 12, color: "var(--text-muted)" }}>No rooms with fresh sensor data to forecast.</div>
      )}
      {unavailable > 0 && <div style={{ fontSize: 11, color: "#ffb020", marginTop: 6 }}>{unavailable} room(s) skipped: sensor data stale or missing.</div>}

      <div style={{ fontSize: 10.5, color: "var(--text-muted)", marginTop: 8, borderTop: "1px solid rgba(255,255,255,0.05)", paddingTop: 6, lineHeight: 1.45 }}>
        Row = room · observed risk now · forecast chance of High Risk within {info?.horizon_minutes ?? 10} min. <span style={{ color: "#ff3b30" }}>⚠</span> may escalate · ~ no recent trend data (less reliable).
        {ew && <> Simulated test: catches {pct(ew.recall)} of escalations, {ew.fp_false_alarms} false alarms, {ew.fn_missed} missed. Not field accuracy.</>}
      </div>
    </div>
  );
}