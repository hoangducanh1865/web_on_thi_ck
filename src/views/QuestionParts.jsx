export function QuestionHead({ q, number, total }) {
  return (
    <>
      <p class="qnum small muted">
        Câu {number}/{total}
        {q.confidence === 'low' && <span class="tag warn">Độ tin cậy thấp</span>}
      </p>
      <div class="stem" dangerouslySetInnerHTML={{ __html: q.stem }} />
    </>
  );
}

export function Explanation({ q }) {
  return (
    <aside class="explain">
      <div dangerouslySetInnerHTML={{ __html: q.explanation }} />
      {q.refs?.length > 0 && (
        <p class="refs small">
          Slide:{' '}
          {q.refs.map((ref, i) => (
            <span key={i}>
              {i > 0 && '; '}
              {ref.url ? (
                <a href={ref.url} target="_blank" rel="noopener noreferrer">
                  {ref.label}
                </a>
              ) : (
                ref.label
              )}
            </span>
          ))}
        </p>
      )}
      {q.notes && (
        <details class="small">
          <summary>Ghi chú khôi phục đề</summary>
          <p dangerouslySetInnerHTML={{ __html: q.notes }} />
        </details>
      )}
    </aside>
  );
}
