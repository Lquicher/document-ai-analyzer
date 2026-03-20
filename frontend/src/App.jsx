import { useState } from "react";
import ClarificationPanel from "./components/ClarificationPanel";
import FileUploader from "./components/FileUploader";
import ProcessingStatus from "./components/ProcessingStatus";
import ResultCard from "./components/ResultCard";
import ToolTracePanel from "./components/ToolTracePanel";
import WarningList from "./components/WarningList";

const API_BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const REQUEST_TIMEOUT_MS = Number(import.meta.env.VITE_REQUEST_TIMEOUT_MS || 45000);

function App() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [uiStatus, setUiStatus] = useState("idle");
  const [requestError, setRequestError] = useState("");
  const [result, setResult] = useState(null);

  const isBusy = uiStatus === "uploading" || uiStatus === "processing";

  const handleFileChange = (event) => {
    const file = event.target.files?.[0] || null;
    setSelectedFile(file);
    setRequestError("");
    if (!isBusy) {
      setUiStatus("idle");
    }
  };

  const handleAnalyze = async () => {
    if (!selectedFile) {
      setRequestError("Selecciona un archivo antes de analizar.");
      setUiStatus("error");
      return;
    }

    setRequestError("");
    setResult(null);
    setUiStatus("uploading");

    const formData = new FormData();
    formData.append("file", selectedFile);
    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

    try {
      await new Promise((resolve) => setTimeout(resolve, 250));
      setUiStatus("processing");

      const response = await fetch(`${API_BASE_URL}/analyze`, {
        method: "POST",
        body: formData,
        signal: controller.signal
      });

      const data = await safeReadJson(response);
      if (!response.ok) {
        setRequestError(data?.summary || "El backend devolvio un error HTTP.");
        setResult(data || null);
        setUiStatus("error");
        return;
      }

      setResult(data);
      if (data?.status === "error") {
        setRequestError(data.summary || "Error en el analisis.");
        setUiStatus("error");
      } else {
        setUiStatus("done");
      }
    } catch (error) {
      if (error.name === "AbortError") {
        setRequestError(
          `La solicitud supero el tiempo limite (${Math.round(REQUEST_TIMEOUT_MS / 1000)}s). ` +
            "Revisa backend/OpenAI y vuelve a intentar."
        );
      } else {
        setRequestError(`No se pudo completar la solicitud: ${error.message}`);
      }
      setUiStatus("error");
    } finally {
      window.clearTimeout(timeoutId);
    }
  };

  return (
    <main className="page">
      <section className="hero">
        <h1>Analizador de Documentos Academicos</h1>
        <p>
          Interfaz React + Vite para subir PDF/imagen, seguir el estado de procesamiento y revisar resultados
          estructurados con trazabilidad de tools.
        </p>
      </section>

      <FileUploader
        selectedFile={selectedFile}
        isBusy={isBusy}
        onFileChange={handleFileChange}
        onSubmit={handleAnalyze}
      />

      <ProcessingStatus uiStatus={uiStatus} backendStatus={result?.status} errorMessage={requestError} />

      <ResultCard result={result} />
      <WarningList warnings={result?.warnings || []} />
      <ClarificationPanel
        needsClarification={Boolean(result?.needs_clarification)}
        questions={result?.clarifying_questions || []}
      />
      <ToolTracePanel trace={result?.tool_trace || []} />
    </main>
  );
}

export default App;

async function safeReadJson(response) {
  const raw = await response.text();
  if (!raw) {
    return null;
  }
  try {
    return JSON.parse(raw);
  } catch {
    return { summary: "Respuesta no valida del backend.", warnings: [raw] };
  }
}
