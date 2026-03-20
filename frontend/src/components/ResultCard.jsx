function ResultCard({ result }) {
  if (!result) {
    return (
      <section className="card">
        <h2>3. Resultado Estructurado</h2>
        <p className="muted">Cuando termine el analisis, aqui veras el JSON estructurado.</p>
      </section>
    );
  }

  return (
    <section className="card">
      <h2>3. Resultado Estructurado</h2>

      <div className="summary-box">
        <h3>Summary</h3>
        <p>{result.summary || "Sin resumen disponible."}</p>
      </div>

      <div className="summary-grid">
        <div className="result-item">
          <h4>status</h4>
          <p>{result.status}</p>
        </div>
        <div className="result-item">
          <h4>document_type</h4>
          <p>{result.document_type}</p>
        </div>
        <div className="result-item">
          <h4>needs_clarification</h4>
          <p>{String(result.needs_clarification)}</p>
        </div>
      </div>

      <div className="json-panel">
        <h3>JSON estructurado</h3>
        <pre>{JSON.stringify(result, null, 2)}</pre>
      </div>
    </section>
  );
}

export default ResultCard;

