function ToolTracePanel({ trace }) {
  return (
    <section className="card">
      <h2>6. Tool Trace</h2>
      {trace.length === 0 ? (
        <p className="muted">Sin trazabilidad aun.</p>
      ) : (
        <div className="trace-wrapper">
          <table className="trace-table">
            <thead>
              <tr>
                <th>tool</th>
                <th>reason</th>
                <th>success</th>
              </tr>
            </thead>
            <tbody>
              {trace.map((entry, index) => (
                <tr key={`trace-${index}`}>
                  <td>{entry.tool}</td>
                  <td>{entry.reason}</td>
                  <td>{String(entry.success)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export default ToolTracePanel;

