const STATUS_META = {
  idle: {
    label: "IDLE",
    className: "status-badge status-idle",
    description: "Listo para analizar un nuevo archivo."
  },
  uploading: {
    label: "UPLOADING",
    className: "status-badge status-uploading",
    description: "Enviando archivo al backend..."
  },
  processing: {
    label: "PROCESSING",
    className: "status-badge status-processing",
    description: "El backend esta ejecutando el workflow agentic."
  },
  done: {
    label: "DONE",
    className: "status-badge status-done",
    description: "Analisis terminado."
  },
  error: {
    label: "ERROR",
    className: "status-badge status-error",
    description: "Ocurrio un error durante el analisis."
  }
};

function ProcessingStatus({ uiStatus, backendStatus, errorMessage }) {
  const meta = STATUS_META[uiStatus] || STATUS_META.idle;

  return (
    <section className="card">
      <h2>2. Estado de Procesamiento</h2>
      <div className="status-row">
        <span className={meta.className}>{meta.label}</span>
        <p>{meta.description}</p>
      </div>

      {backendStatus && (
        <p className="backend-status">
          Estado reportado por backend: <strong>{backendStatus}</strong>
        </p>
      )}

      {errorMessage && <p className="error-text">{errorMessage}</p>}
    </section>
  );
}

export default ProcessingStatus;

