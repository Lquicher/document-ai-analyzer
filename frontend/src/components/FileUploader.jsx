function FileUploader({ selectedFile, isBusy, onFileChange, onSubmit }) {
  return (
    <section className="card uploader">
      <h2>1. Carga de Documento</h2>
      <p className="muted">Sube un archivo PDF o imagen para ejecutar el analisis.</p>

      <div className="upload-row">
        <input
          type="file"
          accept=".pdf,.png,.jpg,.jpeg,.tiff,.bmp"
          onChange={onFileChange}
          disabled={isBusy}
        />
        <button type="button" onClick={onSubmit} disabled={isBusy || !selectedFile}>
          {isBusy ? "En proceso..." : "Analizar Documento"}
        </button>
      </div>

      <p className="file-name">{selectedFile ? `Archivo: ${selectedFile.name}` : "No hay archivo seleccionado."}</p>
    </section>
  );
}

export default FileUploader;

