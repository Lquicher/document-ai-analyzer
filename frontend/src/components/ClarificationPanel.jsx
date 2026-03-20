function ClarificationPanel({ needsClarification, questions }) {
  return (
    <section className="card clarification-card">
      <h2>5. Clarifying Questions</h2>
      {!needsClarification ? (
        <p className="muted">No se requieren aclaraciones adicionales.</p>
      ) : questions.length > 0 ? (
        <ul>
          {questions.map((question, index) => (
            <li key={`question-${index}`}>{question}</li>
          ))}
        </ul>
      ) : (
        <p className="muted">El backend marco aclaracion, pero no devolvio preguntas.</p>
      )}
    </section>
  );
}

export default ClarificationPanel;

