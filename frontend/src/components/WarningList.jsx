function WarningList({ warnings }) {
  return (
    <section className="card warning-card">
      <h2>4. Warnings</h2>
      {warnings.length > 0 ? (
        <ul className="warning-list">
          {warnings.map((warning, index) => (
            <li key={`warning-${index}`}>{warning}</li>
          ))}
        </ul>
      ) : (
        <p className="muted">No hay warnings para mostrar.</p>
      )}
    </section>
  );
}

export default WarningList;

